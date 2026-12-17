---
name: med-bulk-rna-diff
description: Bulk RNA-seq 差异表达基因分析与出版级火山图绘制。适用于临床医生与医学生处理转录组表达矩阵（TPM/FPKM/log2 标准化矩阵或原始表达表）、筛选上调/下调差异基因（DEGs）、计算 log2FC 与 Benjamini-Hochberg FDR 校正 P 值、绘制 300 DPI 火山图。触发词：Bulk RNA、转录组差异分析、火山图、DEGs、log2FC、差异基因筛选、RNA-seq 表达矩阵。
---

# Bulk RNA-seq 差异分析与火山图（`med-bulk-rna-diff`）

本技能用于对批量转录组（Bulk RNA-seq）表达矩阵执行标准化差异表达分析，并一键生成符合 SCI 期刊排版要求的 300 DPI 火山图与差异基因结果表。

## 1. 输入数据与前置校验

1. **表达矩阵 CSV**（必填）：
   - 第一列为基因标识（如 `gene` / `GeneSymbol`），其余列为样本名。
   - 若未提供分组元数据，样本列名需带有清晰分组前缀（对照组：`Ctrl_` / `Control_` / `Normal_` / `Healthy_` / `NC_`；实验/疾病组：`Treat_` / `Case_` / `Tumor_` / `Disease_` / `Model_`）。
2. **分组元数据 CSV**（可选，当样本名无统一前缀时使用）：
   - 至少包含 `sample` 和 `group` 两列，样本名需与表达矩阵列名完全一致。
3. **数据尺度核查**：
   - 脚本会自动检测：整数原始 Counts 且基因数 ≥1000 时，先按文库大小做 CPM 归一化、过滤低表达基因（平均 CPM<1），再 `log2(CPM+1)`；TPM/FPKM（最大值 >50）直接 `log2(x+1)`；已 log2 的矩阵请加 `--is-log2`。基因数很少的小面板/示例数据不做 CPM（会提示）；可用 `--norm cpm|none` 强制。
   - 非数值列（如 gene_name 注释列）自动忽略；每组至少 2 个重复，不足 3 个会提示功效极低。
   - 重要提示：若输入为整数原始 Read Counts 且样本量较小，正式投稿建议在有 R 环境时用 `DESeq2` / `edgeR` 做负二项分布检验；本内置脚本采用轻量级 `Welch t-test + BH FDR` 方案，零 R/Bioconductor 依赖，适合快速探索与常规标准化矩阵分析。

## 2. 一键执行命令

直接运行内置脚本 `scripts/run_bulk_diff.py`（仅依赖 `pandas`、`numpy`、`scipy`、`matplotlib`）：

```bash
python3 scripts/run_bulk_diff.py \
  --input <表达矩阵.csv> \
  --outdir <输出目录> \
  --log2fc-cutoff 1.0 \
  --padj-cutoff 0.05 \
  --top-labels 10
```

常用可选参数：
- `--meta <分组表.csv>`：指定样本分组表。
- `--ctrl-name <对照组名> --treat-name <实验组名>`：显式指定对比方向（默认为 `实验组 vs 对照组`）。
- `--gene-col <列名>`：指定基因列名（默认读取第一列）。
- `--is-log2`：声明输入矩阵已完成 log2 转换；
- `--norm auto|cpm|none`：原始计数的归一化方式（默认 auto）。

> 本脚本**不含通路富集（GO/KEGG）**，也不是 DESeq2/edgeR：t 检验在每组仅 3 个重复时统计功效很低，结果适合“初筛 + 出图”。正式发表请用 DESeq2/edgeR/limma-voom 复核，富集分析可把 `diff_genes_sig.csv` 的基因列表交给 clusterProfiler 或 Enrichr。

## 3. 输出物清单

运行完成后，输出目录下将生成以下 3 个文件：
1. `diff_genes_all.csv`：全部检测基因的统计结果（含对照组均值、实验组均值、`log2FoldChange`、原始 `pvalue`、BH 校正 `padj` 及 `regulation` 分组标签）。
2. `diff_genes_sig.csv`：满足阈值（默认 `|log2FC| >= 1.0` 且 `padj < 0.05`）的显著差异基因子集，按 `padj` 升序排列。
3. `volcano_plot.png`：300 DPI 出版级火山图（红/蓝/灰高对比色盲友好配色、虚线阈值线、Top 基因防重叠标注、全英文坐标轴与图例）。

## 4. 临床科研解读与质控红线

- **严禁混淆对比方向**：确认 `log2FoldChange > 0` 代表疾病/处理组相对对照组上调，写作前务必核对 `--ctrl-name` 与 `--treat-name`。
- **警惕极小 P 值截断**：脚本已对 `padj = 0` 做对数下限保护，不会出现 `inf` 导致绘图崩溃。
- **汇报口径**：正文方法学部分需如实写明差异检验方法（Welch's t-test with Benjamini-Hochberg FDR correction）及筛选阈值，不可夸大或篡改统计方法。
