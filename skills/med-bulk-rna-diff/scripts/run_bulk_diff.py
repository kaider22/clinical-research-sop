#!/usr/bin/env python3
"""
轻量 Bulk RNA-seq 差异表达初筛（Welch t 检验 + BH 校正）与 300 DPI 火山图。
依赖：pandas, numpy, scipy, matplotlib。

定位：适合 n 较小、无 R 环境时做“初筛 + 出图”。正式投稿的差异分析建议使用
DESeq2 / edgeR / limma-voom（基于计数的负二项或经验贝叶斯模型）；本脚本不含通路富集。
"""

import argparse
import os
import sys
import warnings
from typing import List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

warnings.filterwarnings("ignore", category=RuntimeWarning)


CTRL_PREFIXES = ("ctrl", "control", "normal", "healthy", "wt", "nc", "sham", "mock")
TREAT_PREFIXES = ("treat", "treated", "case", "tumor", "cancer", "disease", "model", "exp", "ko", "oe")


def benjamini_hochberg(pvals: np.ndarray) -> np.ndarray:
    """Compute Benjamini-Hochberg FDR adjusted p-values handling NaNs."""
    pvals = np.asarray(pvals, dtype=float)
    padj = np.full_like(pvals, np.nan, dtype=float)
    valid_mask = np.isfinite(pvals)
    valid_p = pvals[valid_mask]
    n = len(valid_p)
    if n == 0:
        return padj

    order = np.argsort(valid_p)
    ranked_p = valid_p[order]
    ranks = np.arange(1, n + 1, dtype=float)
    q = ranked_p * n / ranks
    # Enforce monotonicity from largest to smallest p-value
    q = np.minimum.accumulate(q[::-1])[::-1]
    q = np.clip(q, 0.0, 1.0)

    valid_padj = np.empty_like(valid_p)
    valid_padj[order] = q
    padj[valid_mask] = valid_padj
    return padj


def read_table(path: str) -> pd.DataFrame:
    """读取 CSV / Excel，CSV 自动尝试 UTF-8(BOM) 与 GB18030。"""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"找不到文件：{path}")
    if path.lower().endswith((".xlsx", ".xls")):
        try:
            return pd.read_excel(path)
        except ImportError as exc:
            raise RuntimeError("读取 Excel 需要 openpyxl（pip install openpyxl），或另存为 CSV。") from exc
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return pd.read_csv(path, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise RuntimeError("无法识别文件编码，请另存为 UTF-8 CSV。")


def infer_groups(
    sample_cols: List[str],
    meta_path: Optional[str],
    ctrl_name: Optional[str],
    treat_name: Optional[str],
) -> Tuple[List[str], List[str], str, str]:
    """Determine control and treatment sample columns from metadata or column names."""
    if meta_path:
        meta = read_table(meta_path)
        cols_lower = {c.lower(): c for c in meta.columns}
        sample_col = cols_lower.get("sample") or cols_lower.get("sample_id") or meta.columns[0]
        group_col = cols_lower.get("group") or cols_lower.get("condition") or meta.columns[1]

        meta[sample_col] = meta[sample_col].astype(str).str.strip()
        meta[group_col] = meta[group_col].astype(str).str.strip()

        available = set(sample_cols)
        meta = meta[meta[sample_col].isin(available)]
        groups = list(dict.fromkeys(meta[group_col].tolist()))
        if len(groups) < 2:
            raise ValueError(f"元数据中与表达矩阵匹配的分组少于 2 个，当前只有：{groups}")

        if bool(ctrl_name) != bool(treat_name):
            raise ValueError("--ctrl-name 与 --treat-name 需要同时指定（或都不指定）。")
        if ctrl_name and treat_name:
            for g in (ctrl_name, treat_name):
                if g not in groups:
                    raise ValueError(f"元数据里没有名为 '{g}' 的分组，现有分组：{groups}")
            g_ctrl, g_treat = ctrl_name, treat_name
        else:
            if len(groups) > 2:
                print(f"[提示] 元数据有 {len(groups)} 个分组 {groups}，未指定时只比较前两个；请用 --ctrl-name/--treat-name 明确。", file=sys.stderr)
            # Prefer recognizable control label if present
            g_ctrl = next((g for g in groups if g.lower().startswith(CTRL_PREFIXES)), groups[0])
            g_treat = next((g for g in groups if g != g_ctrl), groups[1])

        ctrl_samples = meta.loc[meta[group_col] == g_ctrl, sample_col].tolist()
        treat_samples = meta.loc[meta[group_col] == g_treat, sample_col].tolist()
        return ctrl_samples, treat_samples, g_ctrl, g_treat

    ctrl_samples = [c for c in sample_cols if c.lower().startswith(CTRL_PREFIXES)]
    treat_samples = [c for c in sample_cols if c.lower().startswith(TREAT_PREFIXES)]

    if ctrl_samples and treat_samples:
        print(f"[提示] 按列名前缀自动分组：对照 {ctrl_samples}；处理 {treat_samples}。如不对请用 --meta 指定。", file=sys.stderr)
        return ctrl_samples, treat_samples, "Control", "Treatment"

    raise ValueError(
        "无法从列名自动区分对照组与处理组。请提供 --meta 元数据 CSV（含 sample,group 两列），"
        "或把样本列名改成以 Ctrl_/Control_ 与 Treat_/Case_ 开头。"
    )


def plot_volcano(
    df: pd.DataFrame,
    out_png: str,
    log2fc_cutoff: float,
    padj_cutoff: float,
    top_labels: int,
    ctrl_label: str,
    treat_label: str,
) -> None:
    """Generate a 300 DPI publication-style volcano plot with English labels."""
    plot_df = df.dropna(subset=["log2FoldChange", "padj"]).copy()
    # Floor padj to avoid -log10(0)
    min_nonzero = plot_df.loc[plot_df["padj"] > 0, "padj"].min()
    floor_val = min_nonzero * 0.1 if pd.notna(min_nonzero) else 1e-300
    plot_df["neg_log10_padj"] = -np.log10(np.maximum(plot_df["padj"].values, floor_val))

    up_df = plot_df[plot_df["regulation"] == "Up"]
    down_df = plot_df[plot_df["regulation"] == "Down"]
    ns_df = plot_df[plot_df["regulation"] == "Not Significant"]

    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.linewidth": 1.0,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
    })

    fig, ax = plt.subplots(figsize=(7.2, 6.0), dpi=300)

    ax.scatter(
        ns_df["log2FoldChange"], ns_df["neg_log10_padj"],
        c="#BDBDBD", s=12, alpha=0.55, edgecolors="none",
        label=f"NS (n={len(ns_df)})", zorder=1
    )
    ax.scatter(
        down_df["log2FoldChange"], down_df["neg_log10_padj"],
        c="#2166AC", s=18, alpha=0.80, edgecolors="none",
        label=f"Down (n={len(down_df)})", zorder=2
    )
    ax.scatter(
        up_df["log2FoldChange"], up_df["neg_log10_padj"],
        c="#B2182B", s=18, alpha=0.80, edgecolors="none",
        label=f"Up (n={len(up_df)})", zorder=3
    )

    thresh_y = -np.log10(padj_cutoff)
    ax.axhline(thresh_y, color="#4D4D4D", linestyle="--", linewidth=0.9, alpha=0.8)
    ax.axvline(log2fc_cutoff, color="#4D4D4D", linestyle="--", linewidth=0.9, alpha=0.8)
    ax.axvline(-log2fc_cutoff, color="#4D4D4D", linestyle="--", linewidth=0.9, alpha=0.8)

    # Annotate top up and down genes
    half_n = max(1, top_labels // 2)
    top_up = up_df.nsmallest(half_n, "padj")
    top_down = down_df.nsmallest(half_n, "padj")
    to_label = pd.concat([top_up, top_down], axis=0)

    y_span = max(plot_df["neg_log10_padj"].max() - plot_df["neg_log10_padj"].min(), 1.0)
    for idx, (_, row) in enumerate(to_label.iterrows()):
        dx = 0.12 if row["log2FoldChange"] >= 0 else -0.12
        ha = "left" if row["log2FoldChange"] >= 0 else "right"
        dy = (idx % 3 - 1) * 0.025 * y_span
        ax.annotate(
            str(row["gene"]),
            xy=(row["log2FoldChange"], row["neg_log10_padj"]),
            xytext=(row["log2FoldChange"] + dx, row["neg_log10_padj"] + dy),
            fontsize=8,
            fontweight="bold",
            color="#222222",
            ha=ha,
            va="center",
            arrowprops=dict(arrowstyle="-", color="#666666", lw=0.6, alpha=0.7),
            zorder=4,
        )

    ax.set_xlabel(f"log2 Fold Change ({treat_label} vs {ctrl_label})", fontsize=11, fontweight="bold")
    ax.set_ylabel("-log10 (Adjusted P-value)", fontsize=11, fontweight="bold")
    ax.set_title(
        f"Differential Expression Volcano Plot\n(|log2FC| >= {log2fc_cutoff}, FDR < {padj_cutoff})",
        fontsize=12, fontweight="bold", pad=12
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(frameon=False, loc="upper right", fontsize=9, markerscale=1.3)

    plt.tight_layout()
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)


def run_diff(args: argparse.Namespace) -> None:
    os.makedirs(args.outdir, exist_ok=True)
    df = read_table(args.input)
    if df.shape[1] < 5:
        raise ValueError("输入表至少需要 1 列基因名 + 4 列样本（每组至少 2 个重复）。")

    gene_col = args.gene_col if args.gene_col else df.columns[0]
    if gene_col not in df.columns:
        raise ValueError(f"找不到基因列 '{gene_col}'，现有列: {list(df.columns)}")

    df = df.dropna(subset=[gene_col]).copy()
    df[gene_col] = df[gene_col].astype(str).str.strip()
    n_dup = int(df.duplicated(subset=[gene_col]).sum())
    if n_dup:
        print(f"[提示] 发现 {n_dup} 个重复基因名，仅保留首次出现的行（建议先按平均表达合并）。", file=sys.stderr)
    df = df.drop_duplicates(subset=[gene_col], keep="first")

    sample_cols = [c for c in df.columns if c != gene_col]
    # 只保留数值列，自动剔除 gene_name / description 之类的注释列
    numeric_cols = [c for c in sample_cols if pd.to_numeric(df[c], errors="coerce").notna().mean() >= 0.9]
    dropped = [c for c in sample_cols if c not in numeric_cols]
    if dropped:
        print(f"[提示] 以下非数值列被视为注释列并忽略：{dropped}", file=sys.stderr)
    sample_cols = numeric_cols

    if (args.ctrl_name or args.treat_name) and not args.meta:
        raise ValueError("--ctrl-name/--treat-name 需要配合 --meta 分组表使用；没有分组表时请把样本列名改成 Ctrl_*/Treat_* 前缀。")
    ctrl_cols, treat_cols, ctrl_label, treat_label = infer_groups(
        sample_cols, args.meta, args.ctrl_name, args.treat_name
    )
    if len(ctrl_cols) < 2 or len(treat_cols) < 2:
        raise ValueError(f"每组至少需要 2 个重复样本。当前对照 {len(ctrl_cols)} 个、处理 {len(treat_cols)} 个。")
    if len(ctrl_cols) < 3 or len(treat_cols) < 3:
        print("[提示] 每组不足 3 个重复，t 检验功效极低，结果仅供探索，不宜用于发表结论。", file=sys.stderr)

    expr = df[ctrl_cols + treat_cols].apply(pd.to_numeric, errors="coerce")
    if (expr.min().min() < 0) and not args.is_log2:
        raise ValueError("表达矩阵含负值，疑似已做过标准化/中心化的数据；请确认后加 --is-log2 或改用原始计数/TPM。")

    # 过滤：每组至少 2 个有效值；非 log2 数据还要求不是全 0
    valid_rows = (expr[ctrl_cols].notna().sum(axis=1) >= 2) & (expr[treat_cols].notna().sum(axis=1) >= 2)
    if not args.is_log2:
        valid_rows &= (expr.fillna(0).sum(axis=1) > 0)
    n_filtered = int((~valid_rows).sum())
    if n_filtered:
        print(f"[提示] 已过滤 {n_filtered} 个全 0/有效值不足的基因。", file=sys.stderr)
    expr = expr.loc[valid_rows]
    genes = df.loc[valid_rows, gene_col].values
    if len(genes) == 0:
        raise ValueError("过滤后没有可检验的基因，请检查输入矩阵。")

    # 归一化与 log2 转换
    max_val = float(np.nanmax(expr.values))
    is_integer = bool(np.all(np.isclose(expr.fillna(0).values, np.round(expr.fillna(0).values))))
    norm = args.norm
    if norm == "auto":
        norm = "cpm" if (is_integer and max_val > 50 and not args.is_log2 and len(genes) >= 1000) else "none"
    if args.is_log2:
        expr_log2 = expr.copy()
        print("[Info] 按 --is-log2 处理：输入视为已 log2 转换，不再做归一化。")
    elif norm == "cpm":
        lib = expr.sum(axis=0)
        cpm = expr.divide(lib, axis=1) * 1e6
        expr_log2 = np.log2(cpm + 1.0)
        # 低表达过滤：平均 CPM < 1 的基因不检验
        keep = cpm.mean(axis=1) >= 1.0
        print(f"[Info] 检测到原始计数：已按文库大小做 CPM 归一化并 log2(CPM+1)；低表达（平均 CPM<1）基因 {int((~keep).sum())} 个被过滤。")
        expr_log2 = expr_log2.loc[keep]
        genes = genes[keep.values]
        if len(genes) == 0:
            raise ValueError("低表达过滤后没有基因保留，请检查输入。")
    elif max_val > 50:
        if is_integer:
            print(f"[提示] 数据看似原始计数但基因数不足 1000（可能是小面板/示例数据），已跳过 CPM 归一化，仅做 log2(x+1)；真实全转录组请用 --norm cpm。", file=sys.stderr)
        print(f"[Info] 最大值 {max_val:.1f} > 50，按 log2(x+1) 转换。")
        expr_log2 = np.log2(np.maximum(expr, 0.0) + 1.0)
    else:
        print("[Info] 最大值 ≤ 50，按已 log2 转换的数据处理（若实为原始值，请核对）。")
        expr_log2 = expr.copy()

    ctrl_mat = expr_log2[ctrl_cols].values
    treat_mat = expr_log2[treat_cols].values

    mean_ctrl = np.nanmean(ctrl_mat, axis=1)
    mean_treat = np.nanmean(treat_mat, axis=1)
    log2fc = mean_treat - mean_ctrl

    _, pvals = stats.ttest_ind(treat_mat, ctrl_mat, axis=1, equal_var=False, nan_policy="omit")
    padj = benjamini_hochberg(pvals)

    res = pd.DataFrame({
        "gene": genes,
        f"mean_log2_{ctrl_label}": np.round(mean_ctrl, 4),
        f"mean_log2_{treat_label}": np.round(mean_treat, 4),
        "log2FoldChange": np.round(log2fc, 4),
        "pvalue": pvals,
        "padj": padj,
    })

    conditions = [
        (res["padj"] < args.padj_cutoff) & (res["log2FoldChange"] >= args.log2fc_cutoff),
        (res["padj"] < args.padj_cutoff) & (res["log2FoldChange"] <= -args.log2fc_cutoff),
    ]
    res["regulation"] = np.select(conditions, ["Up", "Down"], default="Not Significant")

    res = res.sort_values(by=["padj", "log2FoldChange"], ascending=[True, False]).reset_index(drop=True)

    all_csv = os.path.join(args.outdir, "diff_genes_all.csv")
    sig_csv = os.path.join(args.outdir, "diff_genes_sig.csv")
    volcano_png = os.path.join(args.outdir, "volcano_plot.png")

    res.to_csv(all_csv, index=False)
    sig_df = res[res["regulation"].isin(["Up", "Down"])].copy()
    sig_df.to_csv(sig_csv, index=False)

    plot_volcano(
        res, volcano_png,
        log2fc_cutoff=args.log2fc_cutoff,
        padj_cutoff=args.padj_cutoff,
        top_labels=args.top_labels,
        ctrl_label=ctrl_label,
        treat_label=treat_label,
    )

    n_up = int((res["regulation"] == "Up").sum())
    n_down = int((res["regulation"] == "Down").sum())
    print(f"[Done] Tested {len(res)} genes | Up: {n_up} | Down: {n_down}")
    print(f"[Output] {all_csv}")
    print(f"[Output] {sig_csv}")
    print(f"[Output] {volcano_png}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bulk RNA-seq Differential Expression & 300 DPI Volcano Plot")
    parser.add_argument("--input", required=True, help="Input expression matrix CSV (gene column + sample columns)")
    parser.add_argument("--outdir", required=True, help="Output directory for CSV results and volcano_plot.png")
    parser.add_argument("--meta", default=None, help="Optional sample metadata CSV with 'sample' and 'group' columns")
    parser.add_argument("--gene-col", default=None, help="Gene symbol/ID column name (defaults to first column)")
    parser.add_argument("--ctrl-name", default=None, help="Control group name in metadata")
    parser.add_argument("--treat-name", default=None, help="Treatment group name in metadata")
    parser.add_argument("--log2fc-cutoff", type=float, default=1.0, help="Absolute log2FC cutoff (default: 1.0)")
    parser.add_argument("--padj-cutoff", type=float, default=0.05, help="Adjusted p-value FDR cutoff (default: 0.05)")
    parser.add_argument("--top-labels", type=int, default=10, help="Total top up/down genes to label (default: 10)")
    parser.add_argument("--is-log2", action="store_true", help="Skip auto-log2 check if input is already log2")
    parser.add_argument("--norm", choices=["auto", "cpm", "none"], default="auto",
                        help="原始计数的归一化：auto=基因数≥1000 且为整数计数时用 CPM；cpm=强制；none=不归一化")
    return parser.parse_args()


if __name__ == "__main__":
    try:
        run_diff(parse_args())
    except Exception as exc:
        print(f"[错误] {exc}", file=sys.stderr)
        sys.exit(1)
