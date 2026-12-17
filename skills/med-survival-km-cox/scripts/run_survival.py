#!/usr/bin/env python3
"""Kaplan-Meier curve, Log-Rank test, and Cox PH forest plot (lifelines with scipy/numpy fallback)."""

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
from scipy.optimize import minimize

warnings.filterwarnings("ignore", category=RuntimeWarning)

try:
    from lifelines import CoxPHFitter, KaplanMeierFitter
    from lifelines.statistics import logrank_test, multivariate_logrank_test
    HAS_LIFELINES = True
except ImportError:
    HAS_LIFELINES = False

TIME_ALIASES = [
    "time", "time_months", "time_days", "os_time", "pfs_time", "dfs_time",
    "followup_time", "follow_up", "survival_time", "时间", "随访时间", "生存时间", "月数", "随访月数", "天数"
]
EVENT_ALIASES = [
    "event", "status", "outcome", "death", "os_status", "os", "endpoint",
    "结局", "状态", "终点", "结局事件", "死亡", "是否死亡"
]
GROUP_ALIASES = [
    "group", "grp", "arm", "treatment", "treat", "cohort", "exposure",
    "组别", "分组", "研究组", "治疗组", "暴露组", "组"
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


def detect_column(df: pd.DataFrame, user_col: Optional[str], aliases: List[str], label: str) -> str:
    if user_col:
        if user_col not in df.columns:
            raise ValueError(f"指定的{label}列 '{user_col}' 不存在，可用列: {list(df.columns)}")
        return user_col
    lower_map = {str(c).strip().lower(): c for c in df.columns}
    for alias in aliases:
        if alias.lower() in lower_map:
            return lower_map[alias.lower()]
    raise ValueError(f"未自动识别到{label}列，请使用参数手动指定。当前列名: {list(df.columns)}")


def normalize_event(series: pd.Series) -> pd.Series:
    """把结局列统一成 0/1（1=发生终点事件）。兼容 R 风格 1=删失/2=事件 的编码。"""
    if pd.api.types.is_numeric_dtype(series):
        vals = pd.to_numeric(series, errors="coerce")
        uniq = set(vals.dropna().unique())
        if uniq and uniq.issubset({1, 2}) and 2 in uniq:
            warn("结局列取值为 1/2，已按 R 生存分析习惯处理为：1=删失，2=发生事件。如实际 1=事件，请先改成 0/1 再运行。")
            return (vals == 2).astype(float).where(vals.notna())
        return (vals > 0).astype(float).where(vals.notna())
    mapping_pos = {"1", "true", "yes", "dead", "death", "event", "死亡", "发生", "复发", "进展", "是"}
    mapping_neg = {"0", "false", "no", "alive", "censored", "none", "存活", "未发生", "删失", "否"}
    out = []
    for val in series:
        if pd.isna(val):
            out.append(np.nan)
            continue
        s = str(val).strip().lower()
        if s in mapping_pos:
            out.append(1.0)
        elif s in mapping_neg:
            out.append(0.0)
        else:
            try:
                out.append(1.0 if float(s) > 0 else 0.0)
            except ValueError:
                out.append(np.nan)
    res = pd.Series(out, index=series.index)
    if res.isna().sum() > series.isna().sum():
        warn("结局列中有无法识别的取值，已视为缺失；请核对是否应为 0/1 编码。")
    return res


def km_numpy(times: np.ndarray, events: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute Kaplan-Meier survival curve and Greenwood 95% CI in pure numpy."""
    order = np.argsort(times)
    t_sorted = times[order]
    e_sorted = events[order]

    unique_times = np.unique(t_sorted[e_sorted == 1])
    s_t = [0.0]
    s_prob = [1.0]
    ci_low = [1.0]
    ci_high = [1.0]

    surv = 1.0
    greenwood_sum = 0.0
    for t in unique_times:
        n_risk = np.sum(t_sorted >= t)
        n_event = np.sum((t_sorted == t) & (e_sorted == 1))
        if n_risk <= 0:
            continue
        surv *= (1.0 - n_event / n_risk)
        if n_risk > n_event:
            greenwood_sum += n_event / (n_risk * (n_risk - n_event))
        se = surv * np.sqrt(greenwood_sum)
        s_t.append(float(t))
        s_prob.append(float(surv))
        ci_low.append(float(max(0.0, surv - 1.96 * se)))
        ci_high.append(float(min(1.0, surv + 1.96 * se)))

    max_t = float(np.max(t_sorted))
    if s_t[-1] < max_t:
        s_t.append(max_t)
        s_prob.append(s_prob[-1])
        ci_low.append(ci_low[-1])
        ci_high.append(ci_high[-1])

    return np.array(s_t), np.array(s_prob), np.array(ci_low), np.array(ci_high)


def logrank_numpy(df_km: pd.DataFrame, time_col: str, event_col: str, group_col: str) -> float:
    """K-sample Mantel-Haenszel Log-Rank test in pure numpy/scipy."""
    groups = list(dict.fromkeys(df_km[group_col].astype(str).tolist()))
    k = len(groups)
    if k < 2:
        return np.nan
    times = df_km[time_col].to_numpy()
    events = df_km[event_col].to_numpy()
    grp_arr = df_km[group_col].astype(str).to_numpy()

    event_times = np.unique(times[events == 1])
    O = np.zeros(k)
    E = np.zeros(k)
    V = np.zeros((k, k))

    for t in event_times:
        at_risk = times >= t
        n_total = np.sum(at_risk)
        d_total = np.sum((times == t) & (events == 1))
        if n_total <= 1 or d_total == 0:
            continue
        n_g = np.array([np.sum(at_risk & (grp_arr == g)) for g in groups], dtype=float)
        d_g = np.array([np.sum((times == t) & (events == 1) & (grp_arr == g)) for g in groups], dtype=float)
        O += d_g
        e_g = n_g * (d_total / n_total)
        E += e_g
        factor = d_total * (n_total - d_total) / (n_total * n_total * (n_total - 1))
        for i in range(k):
            for j in range(k):
                if i == j:
                    V[i, j] += factor * n_g[i] * (n_total - n_g[i])
                else:
                    V[i, j] -= factor * n_g[i] * n_g[j]

    diff = (O - E)[: k - 1]
    V_sub = V[: k - 1, : k - 1]
    try:
        stat = float(diff.T @ np.linalg.pinv(V_sub) @ diff)
        return float(stats.chi2.sf(max(stat, 0.0), df=k - 1))
    except Exception:
        return np.nan


def fit_cox_numpy(
    X: np.ndarray, time: np.ndarray, event: np.ndarray
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Breslow 近似的 Cox 偏似然，解析梯度/Hessian + 牛顿法（带步长折半）。

    返回 (beta, se, schoenfeld_resid, event_times)；Schoenfeld 残差为标准化尺度下的未缩放残差，
    用于降级模式的比例风险(PH)检验。
    """
    n, p = X.shape
    order = np.argsort(-time, kind="stable")
    t_s, e_s, X_s = time[order], event[order], X[order]
    stds = np.std(X_s, axis=0)
    stds[stds == 0] = 1.0
    Z = (X_s - np.mean(X_s, axis=0)) / stds
    d = e_s == 1
    # 并列时间(ties)：风险集 = 所有时间 >= 当前时间的个体，取同一并列块的最后一个下标
    last_idx = np.searchsorted(-t_s, -t_s, side="right") - 1

    def parts(beta: np.ndarray):
        eta = np.clip(Z @ beta, -30, 30)
        w = np.exp(eta)
        S0 = np.cumsum(w)[last_idx]
        S1 = np.cumsum(w[:, None] * Z, axis=0)[last_idx]
        S2 = np.cumsum(w[:, None, None] * Z[:, :, None] * Z[:, None, :], axis=0)[last_idx]
        ll = float(np.sum(eta[d] - np.log(S0[d])))
        xbar = S1[d] / S0[d, None]
        grad = np.sum(Z[d] - xbar, axis=0)
        info = np.sum(S2[d] / S0[d, None, None] - xbar[:, :, None] * xbar[:, None, :], axis=0)
        return ll, grad, info, xbar

    beta = np.zeros(p)
    ll, grad, info, xbar = parts(beta)
    for _ in range(60):
        try:
            step = np.linalg.solve(info + 1e-10 * np.eye(p), grad)
        except np.linalg.LinAlgError:
            step = np.linalg.pinv(info) @ grad
        scale = 1.0
        while scale > 1e-4:
            new_beta = beta + scale * step
            new_ll, new_grad, new_info, new_xbar = parts(new_beta)
            if np.isfinite(new_ll) and new_ll >= ll - 1e-12:
                break
            scale /= 2.0
        converged = abs(new_ll - ll) < 1e-9
        beta, ll, grad, info, xbar = new_beta, new_ll, new_grad, new_info, new_xbar
        if converged:
            break
    else:
        warn("Cox 降级引擎未完全收敛，结果请谨慎解读（可能存在完全分离/共线性），建议安装 lifelines 复核。")

    try:
        cov_z = np.linalg.inv(info)
    except np.linalg.LinAlgError:
        cov_z = np.linalg.pinv(info)
        warn("Cox 信息矩阵奇异（变量共线或某水平无事件），标准误可能不可靠。")
    se_z = np.sqrt(np.maximum(np.diag(cov_z), 1e-12))
    resid = Z[d] - xbar
    return beta / stds, se_z / stds, resid, t_s[d]


def ph_test_numpy(resid: np.ndarray, event_times: np.ndarray, names: List[str]) -> Dict[str, float]:
    """降级模式的 PH 检验：Schoenfeld 残差与事件时间秩的相关检验（近似 Grambsch-Therneau）。"""
    out: Dict[str, float] = {}
    m = resid.shape[0]
    if m < 5:
        return {nm: np.nan for nm in names}
    ranks = stats.rankdata(event_times)
    for j, nm in enumerate(names):
        col = resid[:, j]
        if np.std(col) == 0:
            out[nm] = np.nan
            continue
        r = float(np.corrcoef(col, ranks)[0, 1])
        r = max(min(r, 0.999999), -0.999999)
        t_stat = r * np.sqrt((m - 2) / (1 - r * r))
        out[nm] = float(2 * stats.t.sf(abs(t_stat), df=m - 2))
    return out


def prepare_cox_matrix(
    df: pd.DataFrame, time_col: str, event_col: str, cov_cols: List[str]
) -> Tuple[pd.DataFrame, List[str]]:
    """把协变量编码成数值设计矩阵：连续变量原样；2–6 水平分类变量做哑变量（参照水平=自然排序第一个，如 I 期）。"""
    work = df[[time_col, event_col]].copy()
    kept_names: List[str] = []
    for col in cov_cols:
        s = df[col]
        if pd.api.types.is_bool_dtype(s):
            s = s.astype(float)
        if pd.api.types.is_numeric_dtype(s):
            if s.nunique(dropna=True) <= 1:
                warn(f"变量 '{col}' 只有一个取值，已跳过。")
                continue
            work[col] = pd.to_numeric(s, errors="coerce")
            kept_names.append(col)
        else:
            levels = sorted(s.dropna().astype(str).unique(), key=natural_key)
            if 2 <= len(levels) <= 6:
                cat = pd.Categorical(s.astype(str).where(s.notna()), categories=levels)
                dummies = pd.get_dummies(cat, prefix=col, drop_first=True, dtype=float)
                dummies.index = s.index
                for dc in dummies.columns:
                    work[dc] = dummies[dc].where(s.notna())
                    kept_names.append(dc)
                warn(f"分类变量 '{col}' 以 '{levels[0]}' 为参照水平。")
            else:
                warn(f"变量 '{col}' 为文本且水平数={len(levels)}（需 2–6 个），已跳过；请先合并/编码后再纳入。")
    n_before = len(work)
    work = work.dropna()
    if len(work) < n_before:
        warn(f"Cox 回归采用完整病例分析：因协变量缺失剔除 {n_before - len(work)} 例，实际纳入 {len(work)} 例。")
    return work, kept_names


def _fit_lifelines(sub: pd.DataFrame, time_col: str, event_col: str) -> "CoxPHFitter":
    cph = CoxPHFitter()
    try:
        cph.fit(sub, duration_col=time_col, event_col=event_col)
    except Exception:  # 收敛失败时才启用极小岭惩罚，并明示
        warn("lifelines 无惩罚拟合未收敛，已改用 penalizer=0.01 重拟合，HR 会略向 1 收缩，请在方法学中说明。")
        cph = CoxPHFitter(penalizer=0.01)
        cph.fit(sub, duration_col=time_col, event_col=event_col)
    return cph


def run_cox_analysis(
    df_cox: pd.DataFrame, time_col: str, event_col: str, cov_names: List[str]
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """单因素 + 多因素 Cox，并返回多因素模型的 PH 检验表。"""
    uni_rows = []
    for col in cov_names:
        sub = df_cox[[time_col, event_col, col]].dropna()
        if HAS_LIFELINES:
            cph = _fit_lifelines(sub, time_col, event_col)
            row_s = cph.summary.iloc[0]
            hr, low, high, p = row_s["exp(coef)"], row_s["exp(coef) lower 95%"], row_s["exp(coef) upper 95%"], row_s["p"]
        else:
            beta, se, _, _ = fit_cox_numpy(sub[[col]].to_numpy(dtype=float), sub[time_col].to_numpy(dtype=float), sub[event_col].to_numpy(dtype=float))
            b, s = beta[0], se[0]
            hr, low, high = float(np.exp(b)), float(np.exp(b - 1.96 * s)), float(np.exp(b + 1.96 * s))
            p = float(2 * stats.norm.sf(abs(b / s))) if s > 0 else np.nan
        uni_rows.append({"变量": col, "HR": hr, "CI_low": low, "CI_high": high, "P": p})

    multi_rows = []
    ph_rows = []
    if cov_names:
        data = df_cox[[time_col, event_col] + cov_names]
        if HAS_LIFELINES:
            cph = _fit_lifelines(data, time_col, event_col)
            for col in cov_names:
                row_s = cph.summary.loc[col]
                multi_rows.append({
                    "变量": col, "HR": float(row_s["exp(coef)"]),
                    "CI_low": float(row_s["exp(coef) lower 95%"]),
                    "CI_high": float(row_s["exp(coef) upper 95%"]), "P": float(row_s["p"]),
                })
            try:
                from lifelines.statistics import proportional_hazard_test
                ph = proportional_hazard_test(cph, data, time_transform="rank").summary
                for col in cov_names:
                    ph_rows.append({"变量": col, "P": float(ph.loc[col, "p"])})
            except Exception as exc:  # noqa: BLE001
                warn(f"PH 检验未能完成：{exc}")
        else:
            beta, se, resid, ev_times = fit_cox_numpy(
                data[cov_names].to_numpy(dtype=float),
                data[time_col].to_numpy(dtype=float),
                data[event_col].to_numpy(dtype=float),
            )
            for idx, col in enumerate(cov_names):
                b, s = beta[idx], se[idx]
                multi_rows.append({
                    "变量": col, "HR": float(np.exp(b)),
                    "CI_low": float(np.exp(b - 1.96 * s)), "CI_high": float(np.exp(b + 1.96 * s)),
                    "P": float(2 * stats.norm.sf(abs(b / s))) if s > 0 else np.nan,
                })
            for col, pv in ph_test_numpy(resid, ev_times, cov_names).items():
                ph_rows.append({"变量": col, "P": pv})

    return pd.DataFrame(uni_rows), pd.DataFrame(multi_rows), pd.DataFrame(ph_rows)


def plot_km_curve(
    df_km: pd.DataFrame, time_col: str, event_col: str, group_col: str, out_png: str
) -> Tuple[float, Dict[str, Optional[float]]]:
    setup_chinese_font()
    groups = list(dict.fromkeys(df_km[group_col].astype(str).tolist()))
    palette = ["#1D4ED8", "#DC2626", "#059669", "#D97706", "#7C3AED"]

    fig = plt.figure(figsize=(8.0, 6.2), dpi=300)
    gs = fig.add_gridspec(2, 1, height_ratios=[4.2, 1.3], hspace=0.28)
    ax = fig.add_subplot(gs[0])
    ax_risk = fig.add_subplot(gs[1], sharex=ax)

    median_surv: Dict[str, Optional[float]] = {}

    for idx, g in enumerate(groups):
        sub = df_km[df_km[group_col].astype(str) == g]
        color = palette[idx % len(palette)]
        if HAS_LIFELINES:
            kmf = KaplanMeierFitter()
            kmf.fit(sub[time_col], event_observed=sub[event_col], label=f"{g} (n={len(sub)})")
            kmf.plot_survival_function(ax=ax, ci_show=True, color=color, linewidth=2.0)
            med = kmf.median_survival_time_
            median_surv[g] = None if np.isinf(med) or pd.isna(med) else float(med)
        else:
            t_arr, s_arr, low_arr, high_arr = km_numpy(sub[time_col].to_numpy(), sub[event_col].to_numpy())
            ax.step(t_arr, s_arr, where="post", color=color, linewidth=2.0, label=f"{g} (n={len(sub)})")
            ax.fill_between(t_arr, low_arr, high_arr, step="post", color=color, alpha=0.14)
            below = np.where(s_arr <= 0.5)[0]
            median_surv[g] = float(t_arr[below[0]]) if len(below) > 0 else None

    if HAS_LIFELINES:
        if len(groups) == 2:
            g1 = df_km[df_km[group_col].astype(str) == groups[0]]
            g2 = df_km[df_km[group_col].astype(str) == groups[1]]
            p_lr = float(logrank_test(g1[time_col], g2[time_col], g1[event_col], g2[event_col]).p_value)
        else:
            p_lr = float(multivariate_logrank_test(df_km[time_col], df_km[group_col], df_km[event_col]).p_value)
    else:
        p_lr = logrank_numpy(df_km, time_col, event_col, group_col)

    p_text = "Log-Rank P < 0.001" if (not pd.isna(p_lr) and p_lr < 0.001) else f"Log-Rank P = {p_lr:.3f}"
    ax.text(0.04, 0.12, p_text, transform=ax.transAxes, fontsize=11, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.35", facecolor="white", edgecolor="#CBD5E1", alpha=0.9))

    ax.set_ylim(0, 1.05)
    ax.set_ylabel("生存概率 (Survival Probability)", fontsize=10.5)
    ax.set_title(f"Kaplan-Meier 生存曲线（按 {group_col} 分组）", fontsize=12, fontweight="bold", pad=10)
    ax.grid(linestyle=":", alpha=0.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="upper right", frameon=True, fontsize=9.5)

    # Number at risk table
    max_t = float(df_km[time_col].max())
    raw_step = max_t / 6.0 if max_t > 0 else 1.0
    mag = 10 ** np.floor(np.log10(raw_step))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw_step)
    ticks = np.arange(0, max_t + 1e-9, step)
    ax.set_xticks(ticks)
    ax.set_xlim(-0.02 * max_t, max_t * 1.03)
    ax_risk.set_xlim(ax.get_xlim())
    ax_risk.set_ylim(-0.5, len(groups) - 0.5)
    ax_risk.set_yticks(range(len(groups)))
    ax_risk.set_yticklabels(groups, fontsize=9.5)
    ax_risk.invert_yaxis()
    ax_risk.set_xlabel(f"随访时间 ({time_col})", fontsize=10.5)
    ax_risk.set_title("风险人数表 (Number at Risk)", fontsize=9.5, loc="left", pad=4)
    for row_i, g in enumerate(groups):
        sub_t = df_km.loc[df_km[group_col].astype(str) == g, time_col].to_numpy()
        for tk in ticks:
            n_at_risk = int(np.sum(sub_t >= tk))
            ax_risk.text(tk, row_i, str(n_at_risk), ha="center", va="center", fontsize=9)
    for spine in ("top", "right"):
        ax_risk.spines[spine].set_visible(False)

    plt.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return p_lr, median_surv


def plot_cox_forest(multi_df: pd.DataFrame, out_png: str) -> None:
    setup_chinese_font()
    if multi_df.empty:
        return
    multi_df = multi_df.dropna(subset=["HR", "CI_low", "CI_high"])
    if multi_df.empty:
        return
    df_p = multi_df.iloc[::-1].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(8.5, max(3.8, len(df_p) * 0.55 + 1.5)), dpi=300)

    y_pos = np.arange(len(df_p))
    hrs = df_p["HR"].to_numpy()
    lows = df_p["CI_low"].to_numpy()
    highs = df_p["CI_high"].to_numpy()
    pvals = df_p["P"].to_numpy()

    colors = ["#DC2626" if p < 0.05 else "#475569" for p in pvals]
    ax.axvline(1.0, color="#64748B", linestyle="--", linewidth=1.2)

    for i in range(len(df_p)):
        ax.plot([lows[i], highs[i]], [y_pos[i], y_pos[i]], color=colors[i], linewidth=2.0)
        ax.scatter(hrs[i], y_pos[i], color=colors[i], s=55, zorder=3)
        p_str = "<0.001" if pvals[i] < 0.001 else f"{pvals[i]:.3f}"
        label_txt = f"HR={hrs[i]:.2f} ({lows[i]:.2f}-{highs[i]:.2f}), P={p_str}"
        ax.text(max(highs) * 1.08, y_pos[i], label_txt, va="center", fontsize=9)

    ax.set_xscale("log")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(df_p["变量"].tolist(), fontsize=10)
    ax.set_xlabel("风险比 HR (95% CI, 对数坐标)", fontsize=10.5)
    ax.set_title("多因素 Cox 比例风险回归森林图", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlim(max(0.05, min(lows) * 0.7), max(highs) * 3.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", linestyle=":", alpha=0.45)

    plt.tight_layout()
    plt.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def format_cox_md(df_cox: pd.DataFrame) -> str:
    lines = ["| 变量 | HR | 95% CI | P 值 |", "| :--- | :---: | :---: | :---: |"]
    for _, r in df_cox.iterrows():
        p_str = "-" if pd.isna(r["P"]) else ("<0.001" if r["P"] < 0.001 else f"{r['P']:.3f}")
        lines.append(f"| {r['变量']} | {r['HR']:.2f} | {r['CI_low']:.2f} – {r['CI_high']:.2f} | {p_str} |")
    return "\n".join(lines)


def format_ph_md(ph_df: pd.DataFrame) -> str:
    if ph_df.empty:
        return "（未能计算 PH 检验）"
    lines = ["| 变量 | PH 检验 P 值 | 判断 |", "| :--- | :---: | :---: |"]
    for _, r in ph_df.iterrows():
        if pd.isna(r["P"]):
            lines.append(f"| {r['变量']} | - | 无法检验 |")
        else:
            p_str = "<0.001" if r["P"] < 0.001 else f"{r['P']:.3f}"
            lines.append(f"| {r['变量']} | {p_str} | {'可能违反' if r['P'] < 0.05 else '基本满足'} |")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="KM 生存曲线、Log-Rank、单/多因素 Cox 与 PH 假定检验")
    parser.add_argument("--input", required=True, help="输入 CSV/Excel 文件路径")
    parser.add_argument("--outdir", required=True, help="输出目录")
    parser.add_argument("--time", default=None, help="随访时间列名")
    parser.add_argument("--event", default=None, help="结局事件列名（1=发生事件，0=删失）")
    parser.add_argument("--group", default=None, help="KM 分组列名")
    parser.add_argument("--covariates", default="", help="纳入 Cox 回归的协变量列名，逗号分隔（默认=除时间/结局/ID 外的全部列）")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    if not HAS_LIFELINES:
        print("提示：未检测到 lifelines，已自动切换至内置 scipy/numpy 生存分析引擎；如需完整 Cox 诊断建议运行: pip install lifelines")

    df = read_csv_auto(args.input)
    if df.empty:
        raise ValueError("输入表格为空（没有数据行）。")
    time_col = detect_column(df, args.time, TIME_ALIASES, "时间")
    event_col = detect_column(df, args.event, EVENT_ALIASES, "结局")
    group_col = detect_column(df, args.group, GROUP_ALIASES, "分组")

    df[time_col] = pd.to_numeric(df[time_col], errors="coerce")
    df[event_col] = normalize_event(df[event_col])
    n_raw = len(df)
    df_km = df.dropna(subset=[time_col, event_col, group_col]).copy()
    n_bad_time = int((df_km[time_col] < 0).sum())
    df_km = df_km[df_km[time_col] >= 0]
    if n_raw - len(df_km) > 0:
        warn(f"因时间/结局/分组缺失或时间为负，剔除 {n_raw - len(df_km)} 例（含负时间 {n_bad_time} 例），请核对原始数据。")
    if len(df_km) == 0:
        raise ValueError("清洗后没有可用样本，请检查时间列、结局列、分组列是否选对。")
    n_events = int(df_km[event_col].sum())
    if n_events == 0:
        raise ValueError("终点事件数为 0，无法做生存分析；请检查结局列编码（应为 1=事件，0=删失）。")
    n_groups = df_km[group_col].astype(str).nunique()
    if n_groups < 2:
        raise ValueError(f"分组列 '{group_col}' 只有 1 个取值，无法比较生存曲线。")
    if n_groups > 6:
        raise ValueError(f"分组列 '{group_col}' 有 {n_groups} 个取值，疑似选错列（连续变量请先按截断值分组）。")
    time_zero = int((df_km[time_col] == 0).sum())
    if time_zero:
        warn(f"有 {time_zero} 例随访时间为 0，请确认是否应剔除（如入组当天失访）。")

    km_png = os.path.join(args.outdir, "km_curve.png")
    p_lr, median_surv = plot_km_curve(df_km, time_col, event_col, group_col, km_png)

    if args.covariates.strip():
        req = [c.strip() for c in args.covariates.split(",") if c.strip()]
        missing = [c for c in req if c not in df_km.columns]
        if missing:
            raise ValueError(f"协变量列不存在：{missing}；可用列: {list(df_km.columns)}")
        raw_covs = req
    else:
        exclude = {time_col, event_col} | {c for c in df_km.columns if str(c).strip().lower() in ID_ALIASES}
        raw_covs = [c for c in df_km.columns if c not in exclude]

    df_cox_mat, cov_names = prepare_cox_matrix(df_km, time_col, event_col, raw_covs)
    if not cov_names:
        raise ValueError("没有可用于 Cox 回归的协变量，请用 --covariates 指定。")
    n_cox = len(df_cox_mat)
    events_cox = int(df_cox_mat[event_col].sum())
    epv = events_cox / max(len(cov_names), 1)
    uni_df, multi_df, ph_df = run_cox_analysis(df_cox_mat, time_col, event_col, cov_names)

    forest_png = os.path.join(args.outdir, "cox_forest.png")
    plot_cox_forest(multi_df, forest_png)

    med_lines = [
        f"- **{g}**：中位生存时间 = {('未达到 (NR)' if m is None else f'{m:.2f}')}（单位同 `{time_col}`）"
        for g, m in median_surv.items()
    ]
    p_lr_str = "N/A" if pd.isna(p_lr) else ("<0.001" if p_lr < 0.001 else f"{p_lr:.3f}")
    engine_note = "lifelines" if HAS_LIFELINES else "内置 scipy/numpy 降级引擎"

    notes = []
    if epv < 10:
        notes.append(f"⚠️ 多因素 Cox 每个自变量仅对应约 {epv:.1f} 个事件（EPV<10），模型过拟合风险高，请减少变量或扩大样本。")
    if not ph_df.empty:
        viol = ph_df[ph_df["P"] < 0.05]["变量"].tolist()
        if viol:
            notes.append(f"⚠️ 以下变量 PH 假定检验 P<0.05，可能不满足比例风险：{', '.join(viol)}；建议分层 Cox、加时间交互项或报告受限平均生存时间(RMST)。")
        else:
            notes.append("PH 假定检验未见明显违反（所有变量 P≥0.05），仍建议结合 Schoenfeld 残差图目视确认。")
    if not HAS_LIFELINES:
        notes.append("当前为降级引擎：Cox 用 Breslow 并列处理，PH 检验为 Schoenfeld 残差-时间秩相关的近似检验；正式发表前建议安装 lifelines 复核。")

    md_path = os.path.join(args.outdir, "survival_results.md")
    md_text = (
        f"# 临床生存分析报告（{engine_note}）\n\n"
        f"- **KM/Log-Rank 样本量**：N = {len(df_km)}，终点事件数 = {n_events}\n"
        f"- **Cox 回归样本量**（完整病例）：N = {n_cox}，事件数 = {events_cox}，纳入变量 {len(cov_names)} 个\n"
        f"- **Log-Rank 检验**（按 `{group_col}`）：P = {p_lr_str}\n"
        + "\n".join(med_lines)
        + "\n\n## 一、单因素 Cox 比例风险回归\n\n"
        + format_cox_md(uni_df)
        + "\n\n## 二、多因素 Cox 比例风险回归\n\n"
        + format_cox_md(multi_df)
        + "\n\n## 三、比例风险(PH)假定检验（多因素模型）\n\n"
        + format_ph_md(ph_df)
        + "\n\n## 四、解读提示\n\n"
        + "\n".join(f"- {n}" for n in notes)
        + "\n\n> 分类变量以自然排序的第一个水平为参照（如 I 期）；HR>1 表示风险更高。结果需由研究者复核后方可用于论文。\n"
    )
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_text)

    print(f"生存分析完成 ({engine_note})：N={len(df_km)}, Events={n_events}, Log-Rank P={p_lr_str}")
    print(f"输出文件: {md_path}, {km_png}, {forest_png}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        sys.exit(1)
