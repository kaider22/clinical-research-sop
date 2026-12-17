# Clinical Research SOP & Skills

🌐 **Language**: [简体中文](README.md) | **English**

> **End-to-End 12-Stage Clinical Research Workflow for Clinicians, Residents, IMGs, and Medical Researchers**: Drop in de-identified cohort data or a benchmark paper PDF and run a complete, reproducible workflow from literature triage (P01) to journal submission (P12).

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Workflow](https://img.shields.io/badge/SOP-P01%20to%20P12-emerald.svg)](sop/12-stage-clinical-sop.md)
[![Skills](https://img.shields.io/badge/Skills-12%20Core%20Modules-teal.svg)](#core-skills-skills)
[![Compatible](https://img.shields.io/badge/Agents-Claude%20Code%20%7C%20Codex%20CLI%20%7C%20Cursor%20%7C%20WorkBuddy-orange.svg)](#quick-start)

> **Online Interactive Entry Points**:
> - 📋 **GitHub Pages Interactive Checklist (P01–P12 SOP & 5 Reporting Guidelines)**: [https://kaider22.github.io/clinical-research-sop/](https://kaider22.github.io/clinical-research-sop/)
> - 🧰 **Free Online Clinical Research Toolkit**: [https://med.kaixinstudy.cn/tools](https://med.kaixinstudy.cn/tools)
> - 🏛️ **Brand Entity**: Maintained by **TongXue MedResearch（仝学科研）** ([https://med.kaixinstudy.cn/](https://med.kaixinstudy.cn/)), an independent clinical research methodology entity.

---

## Why This Repository?

Most general-purpose AI research templates stop at ad-hoc prompts. Clinical research demands strict epidemiological structure, reproducible biostatistics, reporting guideline compliance (CONSORT, STROBE, TRIPOD, CARE), and zero-fabrication traceability.

This repository packages:
1. A standardized **12-Stage Clinical Research SOP (P01–P12)** ([`sop/12-stage-clinical-sop.md`](sop/12-stage-clinical-sop.md)) and an interactive web checklist ([GitHub Pages](https://kaider22.github.io/clinical-research-sop/)).
2. **12 modular AI Agent Skills** ([`skills/`](skills/)) compatible with **Claude Code**, **Codex CLI**, **Cursor**, and **WorkBuddy**.
3. **4 runnable Python biostatistics & bioinformatics pipelines** with **4 de-identified synthetic datasets** ([`examples/`](examples/)) so you can verify every calculation locally.
4. A **Doubao Zero-Code Prompt Pack** ([`doubao-prompts/`](doubao-prompts/)) tailored for Chinese-speaking clinicians who prefer a no-terminal web interface.

---

## 12-Stage Clinical Research SOP (P01–P12)

| Stage | Milestone | Core Objective | Mapped Skill(s) | Key Deliverables |
| :--- | :--- | :--- | :--- | :--- |
| **P01** | Benchmark Paper Triage | Deconstruct design, endpoints, statistics, and limitations | `med-lit-triage` | `seed-paper-notes.md` |
| **P02** | Literature Expansion & Gap Scan | Map current evidence and locate a genuine clinical gap | `med-topic-gap-finder` | `evidence-map.csv`, `gap-assessment.md` |
| **P03** | Clinical Question Lock-in | Define a testable PICO/PECO question and feasibility scope | `med-topic-gap-finder` | `research-brief.md` |
| **P04** | Protocol & Statistical Plan | Freeze eligibility criteria, endpoints, sample size, and tests | `med-topic-gap-finder` / `med-sample-size-psm` | `protocol.md`, `analysis-plan.md` |
| **P05** | De-identification & Data QC | Audit sample counts, units, outliers, and missingness rules | `med-table1-baseline` | `qc-report.md`, `data-manifest.csv` |
| **P06** | Core Statistical / Omics Analysis | Generate Table 1, KM/Cox, ROC/DCA, Meta-analysis, or Bulk RNA-seq DEG | `med-table1-baseline` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff` / `med-meta-prisma` | `analysis-results/`, summary tables |
| **P07** | Robustness & Bias Check | Run PSM, sensitivity, subgroup, confounding, and overfitting checks | `med-sample-size-psm` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff` | `validation-report.md` |
| **P08** | Result Freeze & Publication Figures | Lock final versions and render 300 DPI traceable figures | `med-pub-figure-polish` | `final-figures/`, `results-trace.csv` |
| **P09** | Manuscript Drafting & Citation Audit | Draft IMRaD/CARE text with number-to-table traceability | `med-care-case-report` / `med-manuscript-self-review` | `manuscript-draft.md`, `references.bib` |
| **P10** | Internal Mock Peer Review | Simulate strict reviewer critique and recompute key metrics | `med-manuscript-self-review` / `med-rebuttal-response` | `internal-review.md`, `revision-log.md` |
| **P11** | Journal Formatting & Submission Pack | Align with target journal author guidelines and checklists | `med-manuscript-self-review` | `submission-checklist.md` |
| **P12** | Author Sign-off & Submission Receipt | Final corresponding-author approval, submission, and archiving | `med-manuscript-self-review` / `med-rebuttal-response` | `submission-receipt` |

---

## Core Skills (`skills/`)

All 12 core skills follow the standard `SKILL.md` specification and work seamlessly in **Claude Code**, **Codex CLI**, **Cursor**, and **WorkBuddy**:

| Skill | Purpose | Included Script |
| :--- | :--- | :--- |
| [`med-lit-triage`](skills/med-lit-triage/SKILL.md) | Structured paper deconstruction (PICO, study design, stats, limitations) | — |
| [`med-topic-gap-finder`](skills/med-topic-gap-finder/SKILL.md) | Evidence mapping, clinical research gap identification, and PICO framing | — |
| [`med-table1-baseline`](skills/med-table1-baseline/SKILL.md) | Data QC audit, normality-aware Table 1 generation, and group comparisons | [`make_table1.py`](skills/med-table1-baseline/scripts/make_table1.py) |
| [`med-survival-km-cox`](skills/med-survival-km-cox/SKILL.md) | Kaplan-Meier curves, log-rank test, uni/multivariable Cox regression, PH check | [`run_survival.py`](skills/med-survival-km-cox/scripts/run_survival.py) |
| [`med-clinical-prediction-roc`](skills/med-clinical-prediction-roc/SKILL.md) | Clinical prediction modeling, ROC/AUC, calibration, and decision curve analysis | [`run_prediction.py`](skills/med-clinical-prediction-roc/scripts/run_prediction.py) |
| [`med-bulk-rna-diff`](skills/med-bulk-rna-diff/SKILL.md) | Bulk RNA-seq differential expression analysis, FDR adjustment, and volcano plot | [`run_bulk_diff.py`](skills/med-bulk-rna-diff/scripts/run_bulk_diff.py) |
| [`med-care-case-report`](skills/med-care-case-report/SKILL.md) | CARE-compliant clinical case report drafting and timeline structuring | — |
| [`med-pub-figure-polish`](skills/med-pub-figure-polish/SKILL.md) | Publication-grade color palettes, typography, layout, and 300 DPI figure QA | — |
| [`med-manuscript-self-review`](skills/med-manuscript-self-review/SKILL.md) | Pre-submission audit against STROBE/CONSORT/TRIPOD/CARE and internal consistency | — |
| [`med-rebuttal-response`](skills/med-rebuttal-response/SKILL.md) | Point-by-point peer-review rebuttal matrix and polite academic response drafting | — |
| `med-meta-prisma` | PRISMA 2020 systematic review & meta-analysis workflow, RoB assessment, heterogeneity | — |
| `med-sample-size-psm` | Sample size / EPV estimation and Propensity Score Matching (PSM) confounding control | — |

---

## De-identified Example Datasets (`examples/`)

All files in `examples/` are **100% synthetic and de-identified** for safe local testing:

- [`demo_baseline_cohort.csv`](examples/demo_baseline_cohort.csv) — 120-patient baseline cohort (Control vs. Treatment) for Table 1 & data QC.
- [`demo_survival_cohort.csv`](examples/demo_survival_cohort.csv) — 150-patient longitudinal survival cohort with follow-up time and event status.
- [`demo_prediction_cohort.csv`](examples/demo_prediction_cohort.csv) — 200-patient binary outcome cohort for clinical prediction modeling & ROC.
- [`demo_rnaseq_counts.csv`](examples/demo_rnaseq_counts.csv) — 60-gene × 6-sample simulated bulk RNA-seq count matrix.

> **For Chinese-speaking clinicians**: A zero-code prompt pack is also provided in [`doubao-prompts/`](doubao-prompts/) (10 copy-paste templates for Doubao).

---

## Quick Start

### 1. Use with AI Coding / Research Agents
Clone the repository and open it in **Claude Code**, **Codex CLI**, **Cursor**, or **WorkBuddy**. The agent will automatically discover [`skills/`](skills/) and [`sop/12-stage-clinical-sop.md`](sop/12-stage-clinical-sop.md).

Example prompt:
> *"Read `sop/12-stage-clinical-sop.md` and use `med-table1-baseline` to run a QC check and generate Table 1 for `examples/demo_baseline_cohort.csv`."*

### 2. Run the 4 Python Analysis Pipelines Directly

Create a virtual environment and install common scientific Python dependencies (`pandas`, `numpy`, `scipy`, `matplotlib`, `statsmodels`, `scikit-learn`, `lifelines`), then run any of the 4 scripts against `examples/`:

```bash
# 1. Baseline Table 1 & Data QC Report
python3 skills/med-table1-baseline/scripts/make_table1.py \
  --input examples/demo_baseline_cohort.csv \
  --outdir outputs/table1 \
  --qc

# 2. Kaplan-Meier & Cox Proportional Hazards Survival Analysis
python3 skills/med-survival-km-cox/scripts/run_survival.py \
  --input examples/demo_survival_cohort.csv \
  --outdir outputs/survival

# 3. Clinical Prediction Model (ROC / Calibration / DCA)
python3 skills/med-clinical-prediction-roc/scripts/run_prediction.py \
  --input examples/demo_prediction_cohort.csv \
  --outdir outputs/prediction

# 4. Bulk RNA-seq Differential Expression & Volcano Plot
python3 skills/med-bulk-rna-diff/scripts/run_bulk_diff.py \
  --input examples/demo_rnaseq_counts.csv \
  --outdir outputs/bulk_rna
```

---

## Academic Integrity, Privacy & Statistical Rigor Disclaimer

1. **Zero Patient Privacy Exposure (HIPAA / GDPR / Local Compliance)**: Never upload raw electronic health records containing personally identifiable information (names, national IDs, MRNs, phone numbers, dates of birth, or institutional identifiers) to external AI services. Always de-identify data locally before analysis.
2. **Strict Academic Integrity**: This toolkit is designed solely for workflow standardization, statistical verification, and manuscript quality control. **Never use AI to fabricate data, invent references, p-hack, or generate fraudulent studies.** All statistical outputs, clinical interpretations, and authorship responsibilities remain strictly with human investigators and the corresponding author.
3. **Statistical Rigor**: Automated scripts provide baseline analyses and assumption diagnostics; always verify model assumptions (e.g., normality, proportional hazards, missing-data mechanisms, multiple-testing correction, and sample size/EPV limits) before publication.
4. **Not Medical Advice**: All code, SOPs, and templates in this repository are intended for clinical research and educational demonstration only and do not constitute clinical diagnosis or treatment advice.

---

## License & Brand Entity

Released under the [MIT License](LICENSE) by **TongXue MedResearch（仝学科研）**, an independent clinical research methodology brand entity ([https://med.kaixinstudy.cn/](https://med.kaixinstudy.cn/) | Online Tools: [https://med.kaixinstudy.cn/tools](https://med.kaixinstudy.cn/tools)).
