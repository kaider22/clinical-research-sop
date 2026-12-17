# Clinical Research SOP & Skills（临床医学科研全流程开源工具库）

🌐 **Language**: **简体中文** | [English](README_EN.md)

> **专为国内临床医生、住院医师与医学研究生打造**：无需配置复杂英文终端环境，拖入脱敏数据或论文 PDF，**30 秒在 WorkBuddy / 豆包跑通从读论文到 SCI 投稿的 12 阶段全流程**。

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Workflow](https://img.shields.io/badge/SOP-P01%20to%20P12-emerald.svg)](sop/12-stage-clinical-sop.md)
[![Skills](https://img.shields.io/badge/Skills-12%20Core%20Modules-teal.svg)](#12-个核心技能清单)
[![Platform](https://img.shields.io/badge/Ready%20For-WorkBuddy%20%7C%20%E8%B1%86%E5%8C%85-orange.svg)](#30-秒快速上手)

> **在线交互入口（零配置直达）**：
> - 📋 **GitHub Pages 交互式核查清单（P01–P12 SOP + 5 大顶刊报告规范）**：[https://kaider22.github.io/clinical-research-sop/](https://kaider22.github.io/clinical-research-sop/)
> - 🧰 **仝学科研（TongXue MedResearch）免费在线科研工具台**：[https://med.kaixinstudy.cn/tools](https://med.kaixinstudy.cn/tools)
> - 🏛️ **品牌实体声明**：本项目由独立临床科研方法学品牌实体 **「仝学科研（TongXue MedResearch）」**（官网：[https://med.kaixinstudy.cn/](https://med.kaixinstudy.cn/)）维护与开源，专注临床科研规范化与方法学质量控制。

---

## 为什么做这个库？

海外开源的医学科研 AI 库大多面向**全英文终端极客**（要求熟练使用 CLI、环境变量、英文 Prompt 编排与多脚本串联），对日常忙碌于门诊、查房、手术的国内临床医生极不友好：

| 对比维度 | 传统英文终端科研库 | 本库（Clinical Research SOP） |
| :--- | :--- | :--- |
| **交互门槛** | 需敲英文命令行、调 Python/R 报错 | **拖入文件 + 一句中文大白话**即可直出结果 |
| **适配平台** | 偏重海外纯命令行/英文 IDE | 原生适配国内 **WorkBuddy** 与 **豆包** |
| **流程覆盖** | 零散统计脚本，缺少立题与投稿闭环 | 完整 **P01–P12 十二阶段临床科研 SOP** |
| **学术防坑** | 容易直接生成幻觉数据或错误检验 | 内置**正态性/PH假定/EPV/引文溯源**硬性红线 |
| **开箱示例** | 缺少中文临床对照示例数据 | 自带 **4 套脱敏合成临床队列 CSV**，下载即测 |

---

## 12 阶段临床科研地图（P01 – P12）

完整操作手册、每步话术与防踩坑细则请见 👉 [sop/12-stage-clinical-sop.md](sop/12-stage-clinical-sop.md)

| 阶段 | 阶段名称 | 核心输入 | 关键交付产物 | 对应技能 |
| :--- | :--- | :--- | :--- | :--- |
| **P01** | 吃透起始论文 | 标杆论文 PDF / DOI | `seed-paper-notes.md` | `med-lit-triage` |
| **P02** | 扩展检索与查新 | 疾病与指标关键词 | `evidence-map.csv`、`gap-assessment.md` | `med-topic-gap-finder` |
| **P03** | 锁定科学问题 | 证据地图 + 科室数据条件 | `research-brief.md`（PICOS 主问题） | `med-topic-gap-finder` |
| **P04** | 制定研究方案 | 研究简报 + 变量草案 | `protocol.md`、`analysis-plan.md` | `med-topic-gap-finder` / `med-sample-size-psm` |
| **P05** | 数据脱敏与质控 | 脱敏后原始队列 CSV/Excel | `qc-report.md`、`data-manifest.csv` | `med-table1-baseline` |
| **P06** | 执行专业统计/生信 | 合格数据集 + 分析计划 | 统计表、模型、差异基因表 | `med-table1-baseline` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff` / `med-meta-prisma` |
| **P07** | 稳健性与偏倚审查 | 主分析结果 + 协变量 | `validation-report.md` | `med-sample-size-psm` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff` |
| **P08** | 冻结结果与出图 | 复核通过的最终数据 | 300 DPI 主图/附图、`results-trace.csv` | `med-pub-figure-polish` |
| **P09** | 论文撰写与引文核对 | P01–P08 全部冻结产物 | `manuscript-draft.md`、`references.bib` | `med-care-case-report` / `med-manuscript-self-review` |
| **P10** | 内部审稿与复算 | 完整初稿 + 分析日志 | `internal-review.md`、`revision-log.md` | `med-manuscript-self-review` / `med-rebuttal-response` |
| **P11** | 选刊与投稿材料打包 | 定稿 + 期刊作者须知 | `submission-checklist.md`、投稿包 | `med-manuscript-self-review` |
| **P12** | 作者核准与正式提交 | 通讯作者确认 + 投稿账号 | `submission-receipt`（真实稿号） | `med-manuscript-self-review` / `med-rebuttal-response` |

---

## 12 个核心技能清单

| 编号 | 技能名称（`skills/`） | 核心能力 | 适用场景 / 配套示例数据 |
| :--- | :--- | :--- | :--- |
| 01 | `med-lit-triage` | 论文精读拆解、证据分级与研究入口定位 | 拖入任意中英文临床论文 PDF |
| 02 | `med-topic-gap-finder` | PubMed/临床试验查新、PICOS 选题与研究缺口论证 | 立题查新与研究方案设计 |
| 03 | `med-table1-baseline` | 出版级基线特征表（自动正态性/非参数检验）与数据体检（`--qc`） | [`examples/demo_baseline_cohort.csv`](examples/demo_baseline_cohort.csv)（120例） |
| 04 | `med-survival-km-cox` | KM 生存曲线（Risk Table）+ 单/多因素 Cox + PH 假定检验 | [`examples/demo_survival_cohort.csv`](examples/demo_survival_cohort.csv)（150例） |
| 05 | `med-clinical-prediction-roc` | Logistic/随机森林预测模型、ROC/AUC、校准曲线、DCA、OR 表（不含列线图） | [`examples/demo_prediction_cohort.csv`](examples/demo_prediction_cohort.csv)（200例） |
| 06 | `med-bulk-rna-diff` | Bulk RNA-seq 差异表达初筛（t 检验+BH）与火山图（不含通路富集） | [`examples/demo_rnaseq_counts.csv`](examples/demo_rnaseq_counts.csv)（60基因×6样本） |
| 07 | `med-care-case-report` | CARE 病例报告结构化撰写、时间轴整理与质控 | 临床罕见病例/疑难病例投稿 |
| 08 | `med-pub-figure-polish` | 科研图表 300 DPI 出版级排版、色盲友好配色与规范化 | 论文主图/附图美化冻结 |
| 09 | `med-manuscript-self-review` | 投稿前全量自查、报告规范核对与引文/数值一致性校验 | 投稿前终审与格式适配 |
| 10 | `med-rebuttal-response` | 审稿意见逐条拆解、补分析策略与高情商回复信撰写 | 期刊大修（Major Revision）返修 |
| 11 | `med-meta-prisma` | PRISMA 2020 系统综述与 Meta 分析流程、偏倚风险评估与异质性检验 | 系统综述/Meta 分析选题与撰写 |
| 12 | `med-sample-size-psm` | 临床研究样本量/EPV 估算与倾向性评分匹配（PSM）混杂控制 | 研究方案设计与回顾性队列稳健性验证 |

---

## 30 秒快速上手

### 方式一：WorkBuddy 用户（30 秒安装与拖文件直出）

1. **克隆或下载本仓库到本地**：
   ```bash
   git clone https://github.com/kaider22/clinical-research-sop.git
   ```
2. **导入技能**：打开 WorkBuddy，将仓库中的 `skills/` 目录导入（或添加到你的工作区技能目录）。
3. **拖文件干活**：把本库自带的 [`examples/demo_baseline_cohort.csv`](examples/demo_baseline_cohort.csv) 拖进对话框，直接发送：
   > 「用 `med-table1-baseline` 对这份数据按 `group` 分组生成出版级 Table 1，自动判断正态性并输出统计结果表。」

### 方式二：豆包用户（30 秒复制即用）

1. 打开 `doubao-prompts/` 目录，选择你当前所处阶段对应的提示词文件（如基线表、生存分析或论文拆解）。
2. **复制全文**粘贴到豆包对话框，同时把你的脱敏 Excel/CSV 或论文 PDF 作为附件上传。
3. 回车等待豆包自动分析并输出三线表、Python/R 可复现代码或结构化论文笔记。

---

## 运行环境（只在本地跑脚本时需要）

- Python 3.9 及以上，安装依赖：`pip install pandas numpy scipy matplotlib scikit-learn`
- 可选：`pip install lifelines`（生存分析更完整）、`pip install openpyxl`（直接读 Excel）
- 不会装环境也没关系：在 WorkBuddy / 豆包里让 AI 代跑即可。**示例数据均为合成数据，跑出的结果仅用于演示流程，不代表任何真实医学结论。**

---

## 仓库目录结构

```text
clinical-research-sop/
├── README.md                         # 项目首页与快速上手指南
├── LICENSE                           # MIT 开源协议（仝学科研 / TongXue MedResearch）
├── docs/
│   └── index.html                    # GitHub Pages 在线 SOP 与五大报告规范交互核查卡
├── sop/
│   └── 12-stage-clinical-sop.md      # 12 阶段（P01–P12）临床科研全流程 SOP
├── examples/                         # 4 套脱敏合成临床示例数据（可安全用于测试）
│   ├── demo_baseline_cohort.csv      # 120 例基线队列（对照组 vs 治疗组）
│   ├── demo_survival_cohort.csv      # 150 例生存随访队列（含时间与结局事件）
│   ├── demo_prediction_cohort.csv    # 200 例临床预测模型队列
│   └── demo_rnaseq_counts.csv        # 60 基因 × 6 样本模拟转录组计数矩阵
├── skills/                           # WorkBuddy 核心技能集（12 个标准技能）
└── doubao-prompts/                   # 豆包一键复制即用提示词模板
```

---

## 合规与学术诚信声明

1. **患者隐私保护铁律**：本仓库 `examples/` 下所有数据均为**合成脱敏示例数据**，不包含任何真实患者信息。在实际科研中使用 AI 工具前，**严禁上传包含患者真实姓名、身份证号、住院号、手机号等个人身份信息（PII）的原始病历**，必须先在本地完成去标识化编码。
2. **严守学术诚信**：本工具库仅用于辅助文献梳理、方案规范化、统计计算复核与语言表达优化。**严禁利用 AI 编造实验数据、伪造参考文献、篡改 P 值或虚构研究内容**；所有统计结果、临床解释与论文署名均须由人类研究者与通讯作者亲自核对并承担最终责任。
3. **非医疗诊断声明**：本仓库所有脚本与提示词仅用于临床科学研究与教学演示，不构成任何临床诊疗建议。

---

## 交流与共建

- **问题反馈与功能建议**：欢迎直接在本仓库提交 [GitHub Issue](../../issues)，附上你使用的阶段（P01–P12）与脱敏后的报错截图。
- **科研方法交流**：欢迎临床医生、生物统计师与生信研究者通过 Pull Request 共同完善各专科 SOP 与报告清单模板。
- **维护实体**：**仝学科研（TongXue MedResearch）**（独立临床科研方法学品牌实体）｜官网：[https://med.kaixinstudy.cn/](https://med.kaixinstudy.cn/)｜免费在线工具台：[https://med.kaixinstudy.cn/tools](https://med.kaixinstudy.cn/tools)
