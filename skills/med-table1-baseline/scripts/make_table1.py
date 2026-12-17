#!/usr/bin/env python3
"""Generate a publication-ready clinical baseline Table 1 (Markdown + CSV + 300 DPI PNG)."""

import argparse
import logging
import os
import re
import sys
import unicodedata
import warnings
from typing import List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore", category=RuntimeWarning)

GROUP_ALIASES = [
    "group", "grp", "arm", "treatment", "treat", "cohort", "exposure",
    "组别", "分组", "研究组", "治疗组", "暴露组", "组"
]
EXCLUDE_ALIASES = {
    "id", "patient_id", "subject_id", "pid", "case_id", "编号", "患者编号", "病历号", "住院号"
}


def setup_chinese_font() -> Optional[str]:
    """Configure matplotlib Chinese font fallback for macOS/Linux."""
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


def detect_group_column(df: pd.DataFrame, user_group: Optional[str]) -> str:
    """Resolve the grouping column from user flag or common aliases."""
    if user_group:
        if user_group not in df.columns:
            raise ValueError(f"指定的分组列 '{user_group}' 不存在，可用列: {list(df.columns)}")
        return user_group

    lower_map = {str(c).strip().lower(): c for c in df.columns}
    for alias in GROUP_ALIASES:
        if alias.lower() in lower_map:
            return lower_map[alias.lower()]

    raise ValueError(
        f"未自动识别到分组列（如 group/组别/分组）。请使用 --group 指定，当前列名: {list(df.columns)}"
    )


def is_continuous(series: pd.Series) -> bool:
    """Determine whether a column should be treated as continuous."""
    if pd.api.types.is_bool_dtype(series):
        return False
    if pd.api.types.is_numeric_dtype(series):
        non_null = series.dropna()
        if non_null.empty:
            return False
        if pd.api.types.is_float_dtype(non_null):
            # Float with only 0/1-like integers is categorical
            if set(non_null.unique()).issubset({0.0, 1.0}):
                return False
            return non_null.nunique() > 5
        return non_null.nunique() > 10
    return False


def check_normality(groups_data: List[np.ndarray]) -> bool:
    """Return True if all groups look approximately normal."""
    for arr in groups_data:
        if len(arr) < 3:
            return False
        sample = arr if len(arr) <= 5000 else np.random.default_rng(42).choice(arr, 5000, replace=False)
        if np.std(sample) == 0:
            return False
        _, p = stats.shapiro(sample)
        if p < 0.05:
            return False
    return True


def calc_smd_continuous(a: np.ndarray, b: np.ndarray) -> float:
    """Calculate absolute Standardized Mean Difference for continuous variable."""
    if len(a) < 2 or len(b) < 2:
        return np.nan
    s_pool = np.sqrt((np.var(a, ddof=1) + np.var(b, ddof=1)) / 2.0)
    if s_pool == 0:
        return 0.0
    return float(abs(np.mean(a) - np.mean(b)) / s_pool)


def calc_smd_categorical(s_a: pd.Series, s_b: pd.Series) -> float:
    """Calculate SMD for binary or multiclass categorical variable (max pairwise/Mahalanobis approx)."""
    cats = sorted(set(s_a.dropna().astype(str)).union(set(s_b.dropna().astype(str))))
    if len(cats) <= 1:
        return 0.0
    if len(cats) == 2:
        p1 = (s_a.astype(str) == cats[1]).mean()
        p2 = (s_b.astype(str) == cats[1]).mean()
        denom = np.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / 2.0)
        return 0.0 if denom == 0 else float(abs(p1 - p2) / denom)
    # Multiclass: max binary SMD across levels as a conservative, interpretable summary
    smds = []
    for c in cats:
        p1 = (s_a.astype(str) == c).mean()
        p2 = (s_b.astype(str) == c).mean()
        denom = np.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / 2.0)
        smds.append(0.0 if denom == 0 else abs(p1 - p2) / denom)
    return float(max(smds))


def format_p(p: float) -> str:
    if pd.isna(p):
        return "-"
    if p < 0.001:
        return "<0.001"
    return f"{p:.3f}"


def generate_table1(
    df: pd.DataFrame, group_col: str, exclude_cols: List[str]
) -> Tuple[pd.DataFrame, List[Tuple[str, float]]]:
    """Compute Table 1 summary dataframe and SMD list."""
    df_clean = df.dropna(subset=[group_col]).copy()
    df_clean[group_col] = df_clean[group_col].astype(str)
    groups = sorted(set(df_clean[group_col].tolist()), key=natural_key)
    if len(groups) < 2:
        raise ValueError(f"分组列 '{group_col}' 有效组别数少于 2（当前仅 {groups}），无法进行组间比较。")

    exclude_set = set(exclude_cols) | {group_col}
    for col in df_clean.columns:
        if str(col).strip().lower() in EXCLUDE_ALIASES:
            exclude_set.add(col)

    features = [c for c in df_clean.columns if c not in exclude_set]
    rows = []
    smd_records: List[Tuple[str, float]] = []

    total_n = len(df_clean)
    group_counts = {g: int((df_clean[group_col] == g).sum()) for g in groups}

    for col in features:
        series = df_clean[col]
        if not pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
            non_null_n = int(series.notna().sum())
            converted = pd.to_numeric(series, errors="coerce")
            if non_null_n > 0 and converted.notna().sum() >= 0.9 * non_null_n and converted.nunique() > 10:
                print(f"[提示] 列 '{col}' 为文本但 ≥90% 可转为数字（如含 '<5'、单位等），已按连续变量处理，无法转换的值视为缺失，请人工核对。", file=sys.stderr)
                df_clean[col] = converted
                series = converted
            elif series.nunique(dropna=True) > 20 and series.nunique(dropna=True) > 0.5 * max(non_null_n, 1):
                print(f"[提示] 列 '{col}' 取值过于分散（疑似姓名/日期/自由文本），已跳过；如需纳入请先编码为分类。", file=sys.stderr)
                continue
        miss_n = int(series.isna().sum())
        miss_pct = miss_n / total_n * 100.0
        miss_str = f"{miss_n} ({miss_pct:.1f}%)" if miss_n > 0 else "0 (0.0%)"

        if is_continuous(series):
            num_series = pd.to_numeric(series, errors="coerce")
            grp_arrays = [num_series[df_clean[group_col] == g].dropna().to_numpy() for g in groups]
            if any(len(a) == 0 for a in grp_arrays):
                continue
            normal = check_normality(grp_arrays)

            row = {"特征变量": col, "缺失值 n(%)": miss_str}
            all_arr = num_series.dropna().to_numpy()
            if normal:
                row["总体 (N={})".format(total_n)] = f"{np.mean(all_arr):.2f} ± {np.std(all_arr, ddof=1):.2f}"
                for g, arr in zip(groups, grp_arrays):
                    row[f"{g} (n={group_counts[g]})"] = f"{np.mean(arr):.2f} ± {np.std(arr, ddof=1):.2f}"
                if len(groups) == 2:
                    _, p_val = stats.ttest_ind(grp_arrays[0], grp_arrays[1], equal_var=False)
                    method = "Welch t 检验"
                else:
                    _, p_val = stats.f_oneway(*grp_arrays)
                    method = "单因素 ANOVA"
            else:
                q25, q50, q75 = np.percentile(all_arr, [25, 50, 75])
                row["总体 (N={})".format(total_n)] = f"{q50:.2f} ({q25:.2f}, {q75:.2f})"
                for g, arr in zip(groups, grp_arrays):
                    gq25, gq50, gq75 = np.percentile(arr, [25, 50, 75])
                    row[f"{g} (n={group_counts[g]})"] = f"{gq50:.2f} ({gq25:.2f}, {gq75:.2f})"
                if len(groups) == 2:
                    _, p_val = stats.mannwhitneyu(grp_arrays[0], grp_arrays[1], alternative="two-sided")
                    method = "Mann-Whitney U"
                else:
                    _, p_val = stats.kruskal(*grp_arrays)
                    method = "Kruskal-Wallis"

            smd = calc_smd_continuous(grp_arrays[0], grp_arrays[1]) if len(groups) == 2 else np.nan
            if not pd.isna(smd):
                smd_records.append((col, smd))
            row["P 值"] = format_p(p_val)
            row["SMD"] = f"{smd:.3f}" if not pd.isna(smd) else "-"
            row["检验方法"] = method
            rows.append(row)
        else:
            cat_series = series.dropna().astype(str)
            if cat_series.empty:
                continue
            levels = sorted(cat_series.unique(), key=natural_key)
            ct = pd.crosstab(cat_series, df_clean.loc[cat_series.index, group_col])
            ct = ct.reindex(index=levels, columns=groups, fill_value=0)

            p_val = np.nan
            method = "卡方检验"
            if ct.shape[0] >= 2 and ct.shape[1] >= 2:
                chi2, p_chi, _, expected = stats.chi2_contingency(ct)
                if ct.shape == (2, 2) and (expected < 5).any():
                    _, p_val = stats.fisher_exact(ct)
                    method = "Fisher 精确检验"
                else:
                    p_val = p_chi
                    if (expected < 5).any():
                        method = "卡方检验(含期望<5)"

            smd = (
                calc_smd_categorical(
                    df_clean.loc[df_clean[group_col] == groups[0], col].dropna(),
                    df_clean.loc[df_clean[group_col] == groups[1], col].dropna(),
                )
                if len(groups) == 2
                else np.nan
            )
            if not pd.isna(smd):
                smd_records.append((col, smd))

            # Header row for categorical variable
            header_row = {
                "特征变量": f"**{col}**",
                "缺失值 n(%)": miss_str,
                f"总体 (N={total_n})": "",
                **{f"{g} (n={group_counts[g]})": "" for g in groups},
                "P 值": format_p(p_val),
                "SMD": f"{smd:.3f}" if not pd.isna(smd) else "-",
                "检验方法": method,
            }
            rows.append(header_row)

            for lvl in levels:
                lvl_total = int(ct.loc[lvl].sum())
                lvl_total_pct = lvl_total / max(len(cat_series), 1) * 100.0
                sub_row = {
                    "特征变量": f"  {lvl}",
                    "缺失值 n(%)": "",
                    f"总体 (N={total_n})": f"{lvl_total} ({lvl_total_pct:.1f}%)",
                }
                for g in groups:
                    cnt = int(ct.loc[lvl, g])
                    denom = int(ct[g].sum())
                    pct = (cnt / denom * 100.0) if denom > 0 else 0.0
                    sub_row[f"{g} (n={group_counts[g]})"] = f"{cnt} ({pct:.1f}%)"
                sub_row["P 值"] = ""
                sub_row["SMD"] = ""
                sub_row["检验方法"] = ""
                rows.append(sub_row)

    return pd.DataFrame(rows), smd_records


def plot_smd_or_summary(
    smd_records: List[Tuple[str, float]], df: pd.DataFrame, out_png: str
) -> None:
    """Plot 300 DPI Love Plot for 2 groups, or missingness summary for >2 groups."""
    setup_chinese_font()
    fig, ax = plt.subplots(figsize=(7.5, max(4.0, len(smd_records) * 0.42 + 1.5)), dpi=300)

    if smd_records:
        sorted_rec = sorted(smd_records, key=lambda x: x[1])
        labels = [r[0] for r in sorted_rec]
        vals = [r[1] for r in sorted_rec]
        colors = ["#D9534F" if v >= 0.1 else "#2E7D32" for v in vals]

        y_pos = np.arange(len(labels))
        ax.hlines(y=y_pos, xmin=0, xmax=vals, color="#CBD5E1", linewidth=1.8, zorder=1)
        ax.scatter(vals, y_pos, c=colors, s=65, zorder=2, edgecolors="white", linewidth=0.8)
        ax.axvline(0.1, color="#D9534F", linestyle="--", linewidth=1.3, label="均衡阈值 (SMD = 0.10)")
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=10)
        ax.set_xlabel("标准化均数差 (Absolute SMD)", fontsize=10.5)
        ax.set_title("基线特征组间均衡性评估（Love Plot）", fontsize=12, fontweight="bold", pad=12)
        ax.set_xlim(0, max(max(vals) * 1.18, 0.25))
        ax.grid(axis="x", linestyle=":", alpha=0.5)
        ax.legend(loc="lower right", frameon=True, fontsize=9.5)
    else:
        miss_rates = (df.isna().mean() * 100).sort_values()
        y_pos = np.arange(len(miss_rates))
        ax.barh(y_pos, miss_rates.values, color="#3B82F6", height=0.6)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(miss_rates.index, fontsize=9.5)
        ax.set_xlabel("缺失率 (%)", fontsize=10.5)
        ax.set_title("各基线变量数据缺失率概览", fontsize=12, fontweight="bold", pad=12)
        ax.grid(axis="x", linestyle=":", alpha=0.5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    plt.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def df_to_markdown(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    lines = [
        "| " + " | ".join(cols) + " |",
        "| " + " | ".join([":---"] + [":---:" for _ in cols[1:]]) + " |",
    ]
    for _, row in df.iterrows():
        vals = [str(row[c]).replace("|", "\\|") for c in cols]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def build_qc_report(df: pd.DataFrame, group_col: str) -> str:
    """数据体检报告（P05）：缺失率、重复 ID/整行重复、数值范围与极端值、可疑录入、常量列。"""
    n = len(df)
    lines = ["# 数据质量体检报告（QC）", "", f"- 总行数 {n}，总列数 {df.shape[1]}；分组列 `{group_col}`：",]
    for g, c in df[group_col].value_counts(dropna=False).items():
        lines.append(f"  - {g}：{c} 例")
    id_cols = [c for c in df.columns if str(c).strip().lower() in EXCLUDE_ALIASES]
    issues = []
    for c in id_cols:
        dup = int(df[c].duplicated(keep=False).sum())
        if dup:
            issues.append(f"ID 列 `{c}` 有 {dup} 行重复，请核对是否同一患者重复录入。")
    full_dup = int(df.duplicated().sum())
    if full_dup:
        issues.append(f"存在 {full_dup} 行整行完全重复。")
    lines += ["", "## 一、逐列体检", "", "| 列名 | 类型 | 缺失 n(%) | 唯一值数 | 最小值 | 中位数 | 最大值 | 极端值数(±3IQR) |", "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |"]
    for c in df.columns:
        s_ = df[c]
        miss = int(s_.isna().sum())
        nun = int(s_.nunique(dropna=True))
        if nun <= 1 and c != group_col:
            issues.append(f"列 `{c}` 取值恒定或全缺失，无分析价值。")
        if miss / max(n, 1) > 0.2:
            issues.append(f"列 `{c}` 缺失率 {miss / n * 100:.1f}% > 20%，请评估是否纳入/如何填补并在方法学中说明。")
        if pd.api.types.is_numeric_dtype(s_) and not pd.api.types.is_bool_dtype(s_) and s_.notna().any():
            q1, q3 = s_.quantile(0.25), s_.quantile(0.75)
            iqr = q3 - q1
            ext = int(((s_ < q1 - 3 * iqr) | (s_ > q3 + 3 * iqr)).sum()) if iqr > 0 else 0
            name = str(c).strip().lower()
            if name in {"age", "年龄"} and ((s_ < 0) | (s_ > 120)).any():
                issues.append(f"列 `{c}` 存在不合理年龄（<0 或 >120）。")
            if (s_ < 0).any() and name not in {"delta", "change", "变化量"}:
                issues.append(f"列 `{c}` 含负值 {int((s_ < 0).sum())} 个，请确认是否为录入错误或缺失码（如 -1、-999）。")
            if (s_.isin([999, 9999, -999, -9999])).any():
                issues.append(f"列 `{c}` 含疑似缺失码（999/9999/-999），请先改为空值再分析。")
            if ext:
                issues.append(f"列 `{c}` 有 {ext} 个极端值（超出 Q1/Q3 ±3×IQR），请回病历核对，**不得未经预设标准直接删除**。")
            lines.append(f"| {c} | 数值 | {miss} ({miss / n * 100:.1f}%) | {nun} | {s_.min():.4g} | {s_.median():.4g} | {s_.max():.4g} | {ext} |")
        else:
            lines.append(f"| {c} | 文本/分类 | {miss} ({miss / n * 100:.1f}%) | {nun} | - | - | - | - |")
            vals = s_.dropna().astype(str)
            if len(vals):
                conv = pd.to_numeric(vals, errors="coerce")
                if conv.notna().mean() >= 0.9 and conv.nunique() > 10:
                    issues.append(f"列 `{c}` 是文本但绝大多数是数字（含 '<5'、单位或特殊符号？），请清洗为纯数字，否则会被当成分类变量。")
                if vals.str.strip().str.lower().nunique() < vals.nunique():
                    issues.append(f"列 `{c}` 存在大小写/空格不一致的同一取值，需统一写法。")
    lines += ["", "## 二、需要人工处理的问题", ""]
    lines += [f"- {i}" for i in issues] if issues else ["- 未发现明显问题（仍请人工抽查 5–10 例原始病历核对）。"]
    lines += ["", "> 本报告只做自动体检，不会改动原始数据；任何剔除/修正都必须有预设标准并记录在案。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="生成临床基线表 Table 1 与 SMD 均衡性图")
    parser.add_argument("--input", required=True, help="输入 CSV/Excel 文件路径")
    parser.add_argument("--outdir", required=True, help="输出目录路径")
    parser.add_argument("--group", default=None, help="手动指定分组列名")
    parser.add_argument("--exclude", default="", help="排除的列名，逗号分隔")
    parser.add_argument("--qc", action="store_true", help="同时输出数据质量体检报告 qc_report.md（缺失/重复/极端值/可疑录入）")
    args = parser.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    df = read_csv_auto(args.input)
    if df.empty:
        raise ValueError("输入表格为空（没有数据行）。")
    group_col = detect_group_column(df, args.group)
    exclude_cols = [c.strip() for c in args.exclude.split(",") if c.strip()]

    t1_df, smd_records = generate_table1(df, group_col, exclude_cols)

    md_path = os.path.join(args.outdir, "table1_baseline.md")
    csv_path = os.path.join(args.outdir, "table1_baseline.csv")
    png_path = os.path.join(args.outdir, "table1_smd_plot.png")

    md_content = (
        f"# 临床基线特征表（Table 1，按 `{group_col}` 分组）\n\n"
        + df_to_markdown(t1_df)
        + "\n\n> 注：正态连续变量以 Mean ± SD 表示，偏态连续变量以 Median (Q1, Q3) 表示，分类变量以 n (%) 表示；两组比较的 2×2 表在期望频数<5 时用 Fisher 精确检验；SMD < 0.10 提示组间均衡性良好（偏态变量的 SMD 按均数/标准差计算，仅供参考）。\n"
    )
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    t1_df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    if args.qc:
        qc_path = os.path.join(args.outdir, "qc_report.md")
        with open(qc_path, "w", encoding="utf-8") as f:
            f.write(build_qc_report(df, group_col))
        print(f"数据体检报告: {qc_path}")
    plot_smd_or_summary(smd_records, df, png_path)

    print(f"Table 1 生成完成：分组列={group_col}，总样本={len(df.dropna(subset=[group_col]))}")
    print(f"输出文件: {md_path}, {csv_path}, {png_path}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        sys.exit(1)
