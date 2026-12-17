#!/usr/bin/env python3
"""Clinical binary prediction models (Logistic Regression & Random Forest) with ROC & Calibration curves."""

import argparse
import logging
import os
import re
import sys
import unicodedata
import warnings
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore")

try:
    from sklearn.calibration import calibration_curve
    from sklearn.compose import ColumnTransformer
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import brier_score_loss, confusion_matrix, roc_auc_score, roc_curve
    from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
except ImportError as exc:
    print(f"错误：缺少 scikit-learn（{exc}）。请先运行以下命令安装：\n  pip install scikit-learn")
    sys.exit(1)

OUTCOME_ALIASES = [
    "outcome", "event", "label", "target", "status", "y", "class",
    "结局", "标签", "目标", "结局事件", "是否发生", "阳性", "死亡", "确诊"
]
ID_ALIASES = {"id", "patient_id", "subject_id", "pid", "case_id", "编号", "患者编号", "病历号", "住院号"}


def setup_chinese_font() -> Optional[str]:
    candidates = [
        "PingFang SC", "Hiragino Sans GB", "Heiti SC", "STHeiti",
        "Arial Unicode MS", "SimHei", "Microsoft YaHei",
        "WenQuanYi Micro Hei", "Noto Sans CJK SC", "Noto Sans SC",
        "Source Han Sans SC", "Droid Sans Fallback"
    ]
    available = {f.name for f in font_manager.fontManager.ttflist}
    chosen = [name for name in candidates if name in available]
    if chosen:
        plt.rcParams["font.sans-serif"] = chosen + ["DejaVu Sans"]
    else:
        plt.rcParams["font.sans-serif"] = ["DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    if not chosen:
        print("[提示] 未找到中文字体，图中中文可能显示为方块；请安装 Noto Sans CJK SC / 思源黑体 或在 Windows 上使用 SimHei/微软雅黑。", file=sys.stderr)
    return chosen[0] if chosen else None


def read_csv_auto(path: str) -> pd.DataFrame:
    """读取 CSV / Excel；CSV 自动尝试 UTF-8(含BOM) 与 GBK/GB18030 编码。"""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"找不到输入文件：{path}")
    if path.lower().endswith((".xlsx", ".xls")):
        try:
            return pd.read_excel(path)
        except ImportError as exc:
            raise RuntimeError("读取 Excel 需要 openpyxl，请先运行: pip install openpyxl；或把表格另存为 CSV 再试。") from exc
    last_err: Optional[Exception] = None
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError as exc:
            last_err = exc
            continue
    raise RuntimeError(f"无法识别文件编码（已尝试 UTF-8 / GB18030），请另存为 UTF-8 CSV。原始错误：{last_err}")


_ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10}


_CTRL_CN = ("对照", "安慰剂", "标准", "常规", "否", "无", "未", "阴性", "正常")
_CTRL_EN = ("control", "ctrl", "placebo", "standard", "no", "none", "negative", "normal", "wt")


def natural_key(value) -> tuple:
    """排序规则（用于分类水平/分组/参照水平）：对照类标签优先；其次分期 I<II<III<IV；数字按数值；其余按字典序。"""
    s = unicodedata.normalize("NFKC", str(value)).strip()
    low = s.lower()
    ctrl = 0 if (s.startswith(_CTRL_CN) or low.startswith(_CTRL_EN)) else 1
    m = re.match(r"^([IVX]+)([A-Ca-c]?)", s)
    if m and m.group(1) in _ROMAN:
        return (ctrl, 0, _ROMAN[m.group(1)], m.group(2).upper(), s)
    m = re.match(r"^\s*(-?\d+(?:\.\d+)?)", s)
    if m:
        return (ctrl, 1, float(m.group(1)), "", s)
    return (ctrl, 2, 0.0, "", s)


def warn(msg: str) -> None:
    print(f"[提示] {msg}", file=sys.stderr)


def detect_outcome_column(df: pd.DataFrame, user_col: Optional[str]) -> str:
    if user_col:
        if user_col not in df.columns:
            raise ValueError(f"指定的结局列 '{user_col}' 不存在，可用列: {list(df.columns)}")
        return user_col
    lower_map = {str(c).strip().lower(): c for c in df.columns}
    for alias in OUTCOME_ALIASES:
        if alias.lower() in lower_map:
            return lower_map[alias.lower()]
    raise ValueError(f"未自动识别到结局列（如 outcome/结局/label），请用 --outcome 指定。当前列名: {list(df.columns)}")


def normalize_binary_target(series: pd.Series) -> pd.Series:
    if pd.api.types.is_numeric_dtype(series):
        vals = pd.to_numeric(series, errors="coerce")
        uniq = set(vals.dropna().unique())
        if uniq.issubset({0, 1, 0.0, 1.0}):
            return vals
        shown = [float(x) for x in sorted(uniq)[:6]]
        more = "…" if len(uniq) > 6 else ""
        raise ValueError(f"结局列必须为二分类（0/1），当前有 {len(uniq)} 种取值，如: {shown}{more}。请确认选对了结局列；若为 1/2 编码，请先改成 0/1（1=发生结局）。")
    pos = {"1", "true", "yes", "positive", "event", "dead", "是", "阳性", "发生", "死亡", "确诊"}
    neg = {"0", "false", "no", "negative", "none", "alive", "否", "阴性", "未发生", "存活", "正常"}
    out = []
    for v in series:
        if pd.isna(v):
            out.append(np.nan)
            continue
        s = str(v).strip().lower()
        if s in pos:
            out.append(1.0)
        elif s in neg:
            out.append(0.0)
        else:
            raise ValueError(f"无法识别的二分类结局取值 '{v}'，请转换为 0/1。")
    return pd.Series(out, index=series.index)


def bootstrap_auc_ci(y_true: np.ndarray, y_prob: np.ndarray, n_boot: int = 500, seed: int = 42) -> Tuple[float, float]:
    rng = np.random.default_rng(seed)
    aucs = []
    n = len(y_true)
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        aucs.append(roc_auc_score(y_true[idx], y_prob[idx]))
    if not aucs:
        return np.nan, np.nan
    return float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))


def youden_cutoff(y_true: np.ndarray, y_prob: np.ndarray) -> float:
    """在给定数据（应为训练集）上按 Youden 指数求最佳截断值。"""
    fpr, tpr, thresholds = roc_curve(y_true, y_prob)
    return float(thresholds[int(np.argmax(tpr - fpr))])


def evaluate_binary_metrics(y_true: np.ndarray, y_prob: np.ndarray, cutoff: float) -> Dict[str, float]:
    """cutoff 必须来自训练集，验证集只套用、不得重新寻优（否则属于数据泄露）。"""
    auc = float(roc_auc_score(y_true, y_prob))
    ci_l, ci_h = bootstrap_auc_ci(y_true, y_prob)
    y_pred = (y_prob >= cutoff).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    sens = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    spec = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    ppv = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    npv = tn / (tn + fn) if (tn + fn) > 0 else 0.0
    brier = float(brier_score_loss(y_true, y_prob))
    return {
        "AUC": auc, "CI_low": ci_l, "CI_high": ci_h, "Cutoff": float(cutoff),
        "Sensitivity": sens, "Specificity": spec, "PPV": ppv, "NPV": npv, "Brier": brier,
    }


def logit_irls(X: np.ndarray, y: np.ndarray, max_iter: int = 100) -> Tuple[np.ndarray, np.ndarray, bool]:
    """无惩罚 Logistic 回归（IRLS/牛顿法），返回 (含截距系数, 标准误, 是否收敛)。"""
    Xd = np.column_stack([np.ones(len(X)), X])
    beta = np.zeros(Xd.shape[1])
    ok = False
    for _ in range(max_iter):
        eta = np.clip(Xd @ beta, -30, 30)
        pr = 1.0 / (1.0 + np.exp(-eta))
        w = pr * (1 - pr)
        H = Xd.T @ (Xd * w[:, None]) + 1e-8 * np.eye(Xd.shape[1])
        step = np.linalg.solve(H, Xd.T @ (y - pr))
        beta = beta + step
        if np.max(np.abs(step)) < 1e-8:
            ok = True
            break
    eta = np.clip(Xd @ beta, -30, 30)
    pr = 1.0 / (1.0 + np.exp(-eta))
    w = pr * (1 - pr)
    cov = np.linalg.pinv(Xd.T @ (Xd * w[:, None]))
    return beta, np.sqrt(np.maximum(np.diag(cov), 0.0)), ok


def build_or_table(X: pd.DataFrame, y: pd.Series, num_cols: List[str], cat_cols: List[str]) -> Tuple[pd.DataFrame, int]:
    """多因素 Logistic 的 OR (95%CI)，完整病例；分类变量参照=自然排序第一个水平。连续变量为“每增加 1 个单位”。"""
    parts = [X[num_cols].astype(float)]
    for c in cat_cols:
        levels = sorted(X[c].dropna().astype(str).unique(), key=natural_key)
        cat = pd.Categorical(X[c].astype(str).where(X[c].notna()), categories=levels)
        dm = pd.get_dummies(cat, prefix=c, drop_first=True, dtype=float)
        dm.index = X.index
        parts.append(dm.where(X[c].notna(), np.nan))
    design = pd.concat(parts, axis=1)
    keep = design.notna().all(axis=1)
    design, yy = design[keep], y[keep]
    if len(design) < 10 or yy.nunique() < 2:
        return pd.DataFrame(), int(keep.sum())
    beta, se, ok = logit_irls(design.to_numpy(float), yy.to_numpy(float))
    if not ok or np.max(np.abs(beta)) > 15:
        warn("Logistic 回归未收敛或疑似完全分离（系数极端大），OR 值不可信，请减少变量或合并稀疏类别。")
    rows = []
    for k, name in enumerate(design.columns, start=1):
        z = beta[k] / se[k] if se[k] > 0 else np.nan
        rows.append({
            "变量": name, "OR": float(np.exp(beta[k])),
            "CI_low": float(np.exp(beta[k] - 1.96 * se[k])), "CI_high": float(np.exp(beta[k] + 1.96 * se[k])),
            "P": float(2 * stats.norm.sf(abs(z))) if np.isfinite(z) else np.nan,
        })
    return pd.DataFrame(rows), int(keep.sum())


def calibration_slope_intercept(y_true: np.ndarray, y_prob: np.ndarray) -> Tuple[float, float]:
    """校准斜率（理想=1）与截距（理想=0）：y ~ logit(p)。"""
    p = np.clip(y_prob, 1e-6, 1 - 1e-6)
    lp = np.log(p / (1 - p))
    beta, _, _ = logit_irls(lp.reshape(-1, 1), y_true.astype(float))
    return float(beta[1]), float(beta[0])


def net_benefit(y_true: np.ndarray, y_prob: np.ndarray, thresholds: np.ndarray) -> np.ndarray:
    n = len(y_true)
    nb = []
    for t in thresholds:
        pred = y_prob >= t
        tp = np.sum(pred & (y_true == 1))
        fp = np.sum(pred & (y_true == 0))
        nb.append(tp / n - fp / n * (t / (1 - t)))
    return np.array(nb)


def style_ax(ax) -> None:
    ax.grid(linestyle=":", alpha=0.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def main():
    parser = argparse.ArgumentParser(description="临床二分类预测模型：Logistic OR 表、ROC/AUC、校准曲线、DCA 决策曲线")
    parser.add_argument("--input", required=True, help="输入 CSV/Excel 文件路径")
    parser.add_argument("--outdir", required=True, help="输出目录")
    parser.add_argument("--outcome", default=None, help="二分类结局列名（1=发生结局）")
    parser.add_argument("--features", default="", help="纳入建模的特征列名，逗号分隔（默认=除结局/ID 外全部列）")
    parser.add_argument("--test-size", type=float, default=0.3, help="内部验证集比例 (默认 0.3)")
    args = parser.parse_args()
    if not 0.1 <= args.test_size <= 0.5:
        raise ValueError("--test-size 建议在 0.1–0.5 之间。")

    os.makedirs(args.outdir, exist_ok=True)
    df = read_csv_auto(args.input)
    if df.empty:
        raise ValueError("输入表格为空（没有数据行）。")
    outcome_col = detect_outcome_column(df, args.outcome)
    df[outcome_col] = normalize_binary_target(df[outcome_col])
    df = df.dropna(subset=[outcome_col]).copy()
    y = df[outcome_col].astype(int)
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    if min(n_pos, n_neg) < 10:
        raise ValueError(f"结局两类样本过少（阳性 {n_pos}，阴性 {n_neg}），少数类不足 10 例无法稳定建模与验证。")

    if args.features.strip():
        req = [c.strip() for c in args.features.split(",") if c.strip()]
        missing = [c for c in req if c not in df.columns]
        if missing:
            raise ValueError(f"特征列不存在：{missing}；可用列: {list(df.columns)}")
        feat_cols = [c for c in req if c != outcome_col]
    else:
        exclude = {outcome_col} | {c for c in df.columns if str(c).strip().lower() in ID_ALIASES}
        feat_cols = [c for c in df.columns if c not in exclude and df[c].nunique(dropna=True) > 1]

    X = df[feat_cols].copy()
    num_cols = [c for c in feat_cols if pd.api.types.is_numeric_dtype(X[c]) or pd.api.types.is_bool_dtype(X[c])]
    for c in num_cols:
        X[c] = pd.to_numeric(X[c].astype(float), errors="coerce")
    cat_cols = []
    for c in feat_cols:
        if c in num_cols:
            continue
        if 2 <= X[c].nunique(dropna=True) <= 15:
            cat_cols.append(c)
        else:
            warn(f"文本列 '{c}' 取值数为 {X[c].nunique(dropna=True)}（需 2–15），已跳过；请先编码/合并。")
    X = X[num_cols + cat_cols]
    if X.shape[1] == 0:
        raise ValueError("没有可用的特征列，请用 --features 指定。")

    # 泄露/共线提示：与结局几乎完全相关的数值特征
    for c in num_cols:
        valid = X[c].notna()
        if valid.sum() > 10 and X.loc[valid, c].nunique() > 1:
            r = abs(np.corrcoef(X.loc[valid, c], y[valid])[0, 1])
            if r > 0.9:
                warn(f"特征 '{c}' 与结局相关系数高达 {r:.2f}，请确认它不是结局本身或结局之后才产生的指标（数据泄露）。")

    n_param = len(num_cols) + sum(max(X[c].nunique(dropna=True) - 1, 1) for c in cat_cols)
    epv = min(n_pos, n_neg) / max(n_param, 1)
    miss_rates = X.isna().mean()
    high_miss = miss_rates[miss_rates > 0.2]
    if len(high_miss):
        warn("以下特征缺失率 >20%，中位数/众数填补可能引入偏倚：" + ", ".join(f"{k}({v*100:.0f}%)" for k, v in high_miss.items()))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=42, stratify=y
    )

    def make_preprocessor() -> ColumnTransformer:
        return ColumnTransformer(
            transformers=[
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), num_cols),
                ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore"))]), cat_cols),
            ]
        )

    def make_models() -> Dict[str, Pipeline]:
        return {
            # C 很大 ≈ 不加惩罚的经典 Logistic 回归
            "Logistic 回归": Pipeline([("prep", make_preprocessor()), ("clf", LogisticRegression(C=1e6, max_iter=2000))]),
            "随机森林 (RF)": Pipeline([("prep", make_preprocessor()), ("clf", RandomForestClassifier(n_estimators=300, max_depth=5, min_samples_leaf=5, random_state=42))]),
        }

    models = make_models()
    eval_rows = []
    test_probs: Dict[str, np.ndarray] = {}
    cutoffs: Dict[str, float] = {}

    for name, pipe in models.items():
        pipe.fit(X_train, y_train)
        prob_tr = pipe.predict_proba(X_train)[:, 1]
        prob_te = pipe.predict_proba(X_test)[:, 1]
        test_probs[name] = prob_te
        cutoffs[name] = youden_cutoff(y_train.to_numpy(), prob_tr)  # 截断值只在训练集上确定
        for split_label, yt, yp in [("训练集", y_train.to_numpy(), prob_tr), ("验证集", y_test.to_numpy(), prob_te)]:
            m = evaluate_binary_metrics(yt, yp, cutoffs[name])
            eval_rows.append({"模型": name, "数据集": split_label, **m})

    # 5 折交叉验证 AUC（全样本，对单次划分的随机性做补充）
    cv_rows = []
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    for name, pipe in make_models().items():
        prob_cv = cross_val_predict(pipe, X, y, cv=skf, method="predict_proba")[:, 1]
        lo, hi = bootstrap_auc_ci(y.to_numpy(), prob_cv)
        cv_rows.append({"模型": name, "AUC": float(roc_auc_score(y, prob_cv)), "CI_low": lo, "CI_high": hi})

    or_df, n_or = build_or_table(X, y, num_cols, cat_cols)

    setup_chinese_font()
    colors = {"Logistic 回归": "#1D4ED8", "随机森林 (RF)": "#DC2626"}

    # 1. ROC curve (Validation Set)
    roc_png = os.path.join(args.outdir, "roc_comparison.png")
    fig, ax = plt.subplots(figsize=(6.8, 6.0), dpi=300)
    for name, prob_te in test_probs.items():
        fpr, tpr, _ = roc_curve(y_test, prob_te)
        row_te = [r for r in eval_rows if r["模型"] == name and r["数据集"] == "验证集"][0]
        lbl = f"{name} (AUC = {row_te['AUC']:.3f}, 95%CI: {row_te['CI_low']:.3f}–{row_te['CI_high']:.3f})"
        ax.plot(fpr, tpr, color=colors[name], linewidth=2.2, label=lbl)
    ax.plot([0, 1], [0, 1], linestyle="--", color="#94A3B8", linewidth=1.2, label="随机猜测参考线 (AUC = 0.500)")
    ax.set_xlabel("1 - 特异度 (False Positive Rate)", fontsize=10.5)
    ax.set_ylabel("灵敏度 (True Positive Rate)", fontsize=10.5)
    ax.set_title("内部验证集临床预测模型 ROC 曲线对比", fontsize=12, fontweight="bold", pad=12)
    ax.legend(loc="lower right", frameon=True, fontsize=8.5)
    style_ax(ax)
    plt.tight_layout()
    plt.savefig(roc_png, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 2. Calibration curve (Validation Set)
    cal_png = os.path.join(args.outdir, "calibration_curve.png")
    fig, ax = plt.subplots(figsize=(6.8, 6.0), dpi=300)
    ax.plot([0, 1], [0, 1], linestyle="--", color="#64748B", linewidth=1.2, label="理想校准线 (45°)")
    cal_info: Dict[str, Tuple[float, float]] = {}
    for name, prob_te in test_probs.items():
        n_bins = min(8, max(3, len(y_test) // 15))
        prob_true, prob_pred = calibration_curve(y_test, prob_te, n_bins=n_bins, strategy="quantile")
        brier = brier_score_loss(y_test, prob_te)
        cal_info[name] = calibration_slope_intercept(y_test.to_numpy(), prob_te)
        ax.plot(prob_pred, prob_true, marker="o", linewidth=2.0, color=colors[name],
                label=f"{name} (Brier = {brier:.3f})")
    ax.set_xlabel("模型预测概率 (Predicted Probability)", fontsize=10.5)
    ax.set_ylabel("实际观测发生率 (Observed Proportion)", fontsize=10.5)
    ax.set_title("内部验证集临床预测模型校准曲线", fontsize=12, fontweight="bold", pad=12)
    ax.legend(loc="upper left", frameon=True, fontsize=9.5)
    style_ax(ax)
    plt.tight_layout()
    plt.savefig(cal_png, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 3. Decision curve analysis (Validation Set)
    dca_png = os.path.join(args.outdir, "dca_curve.png")
    thr = np.linspace(0.02, 0.80, 79)
    prevalence = float(y_test.mean())
    nb_all = prevalence - (1 - prevalence) * (thr / (1 - thr))
    fig, ax = plt.subplots(figsize=(6.8, 6.0), dpi=300)
    for name, prob_te in test_probs.items():
        ax.plot(thr, net_benefit(y_test.to_numpy(), prob_te, thr), color=colors[name], linewidth=2.1, label=name)
    ax.plot(thr, nb_all, color="#64748B", linestyle="--", linewidth=1.4, label="全部干预 (Treat all)")
    ax.axhline(0, color="#111827", linewidth=1.2, label="全不干预 (Treat none)")
    ax.set_ylim(-0.05, max(0.05, prevalence * 1.1))
    ax.set_xlabel("阈值概率 (Threshold Probability)", fontsize=10.5)
    ax.set_ylabel("净获益 (Net Benefit)", fontsize=10.5)
    ax.set_title("内部验证集决策曲线分析（DCA）", fontsize=12, fontweight="bold", pad=12)
    ax.legend(loc="upper right", frameon=True, fontsize=9.5)
    style_ax(ax)
    plt.tight_layout()
    plt.savefig(dca_png, dpi=300, bbox_inches="tight")
    plt.close(fig)

    # 4. Markdown report
    notes = []
    if epv < 10:
        notes.append(f"⚠️ 每个自变量参数仅对应约 {epv:.1f} 个少数类事件（EPV<10），Logistic 模型过拟合风险高，请减少变量或扩大样本。")
    if len(y_test) < 100:
        notes.append(f"⚠️ 内部验证集仅 {len(y_test)} 例，AUC 置信区间较宽，校准曲线分箱较粗，结论宜保守。")
    notes.append("截断值、标准化与填补参数均仅在训练集上确定，验证集只做套用，避免数据泄露。")
    notes.append("这是内部验证（单次划分 + 5 折交叉验证），不等于外部验证；论文中请如实表述，并建议补充独立中心的外部验证。")
    notes.append("列线图（Nomogram）不在本脚本范围，需要时可用 R 的 rms 包，基于上方 OR 表的变量构建。")

    md_lines = [
        "# 临床预测模型评估报告",
        "",
        f"- **总样本量**：N = {len(df)}（阳性事件 {n_pos} 例，占比 {y.mean()*100:.1f}%）",
        f"- **数据划分**：训练集 n = {len(X_train)}，内部验证集 n = {len(X_test)}（分层随机划分，seed=42）",
        f"- **纳入特征（{len(num_cols) + len(cat_cols)} 个）**：{', '.join(num_cols + cat_cols)}",
        f"- **EPV（少数类事件数/自变量参数数）**：{epv:.1f}",
        "",
        "## 一、模型区分度与校准度汇总",
        "",
        "| 模型 | 数据集 | AUC (95% CI，bootstrap) | 截断值(训练集 Youden) | 灵敏度 | 特异度 | PPV | NPV | Brier 评分 |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in eval_rows:
        md_lines.append(
            f"| {r['模型']} | {r['数据集']} | {r['AUC']:.3f} ({r['CI_low']:.3f}–{r['CI_high']:.3f}) | "
            f"{r['Cutoff']:.3f} | {r['Sensitivity']:.3f} | {r['Specificity']:.3f} | "
            f"{r['PPV']:.3f} | {r['NPV']:.3f} | {r['Brier']:.3f} |"
        )
    md_lines += ["", "## 二、5 折交叉验证 AUC（全样本）", "", "| 模型 | AUC (95% CI，bootstrap) |", "| :--- | :---: |"]
    for r in cv_rows:
        md_lines.append(f"| {r['模型']} | {r['AUC']:.3f} ({r['CI_low']:.3f}–{r['CI_high']:.3f}) |")
    md_lines += ["", "## 三、验证集校准斜率/截距（理想：斜率=1，截距=0）", "", "| 模型 | 校准斜率 | 校准截距 |", "| :--- | :---: | :---: |"]
    for name, (slope, icpt) in cal_info.items():
        md_lines.append(f"| {name} | {slope:.2f} | {icpt:.2f} |")
    md_lines += ["", f"## 四、多因素 Logistic 回归 OR 表（完整病例 n = {n_or}，连续变量为每增加 1 个单位）", ""]
    if or_df.empty:
        md_lines.append("（样本不足，未能拟合）")
    else:
        md_lines += ["| 变量 | OR | 95% CI | P 值 |", "| :--- | :---: | :---: | :---: |"]
        for _, r in or_df.iterrows():
            p_str = "-" if pd.isna(r["P"]) else ("<0.001" if r["P"] < 0.001 else f"{r['P']:.3f}")
            md_lines.append(f"| {r['变量']} | {r['OR']:.2f} | {r['CI_low']:.2f}–{r['CI_high']:.2f} | {p_str} |")
    md_lines += ["", "## 五、解读提示", ""] + [f"- {n}" for n in notes]

    md_path = os.path.join(args.outdir, "prediction_results.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    print(f"预测模型评估完成：N={len(df)}, Events={n_pos}, EPV={epv:.1f}")
    print(f"输出文件: {md_path}, {roc_png}, {cal_png}, {dca_png}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        sys.exit(1)
