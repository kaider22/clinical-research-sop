# 临床医学科研 12 阶段实战 SOP（WorkBuddy & 豆包双引擎版）

> **适用对象**：临床医生、住院医师、规培生及医学研究生  
> **维护实体**：**仝学科研（TongXue MedResearch）**（独立临床科研方法学品牌实体 · [官网](https://med.kaixinstudy.cn/) · [免费在线科研工具台](https://med.kaixinstudy.cn/tools) · [在线交互核查卡](https://kaider22.github.io/clinical-research-sop/)）  
> **核心理念**：不折腾命令行、不背英文提示词，把患者脱敏表、论文 PDF 或测序矩阵直接拖进 **WorkBuddy** 或 **豆包**，按本 SOP（配套 **12 个核心技能**）从 **P01（读懂一篇好论文）** 一步步走到 **P12（拿到期刊投稿回执）**。

---

## 十二阶段全景总览

| 阶段 | 阶段名称 | 核心目标 | 对应本库技能 | 关键交付物 |
| :--- | :--- | :--- | :--- | :--- |
| **P01** | 吃透起始论文 | 拆解 1 篇标杆论文的设计、指标与局限 | `med-lit-triage` | `seed-paper-notes.md` |
| **P02** | 扩展检索与查新 | 摸清国内外研究现状，定位真实研究空白 | `med-topic-gap-finder` | `evidence-map.csv`、`gap-assessment.md` |
| **P03** | 锁定临床科学问题 | 确定 1 个可检验的主问题与可行性边界 | `med-topic-gap-finder` | `research-brief.md` |
| **P04** | 制定研究方案与统计计划 | 锁死入排标准、终点、样本量与统计方法 | `med-topic-gap-finder` / `med-sample-size-psm` + 豆包 `03_样本量估算与统计方案.md` | `protocol.md`、`analysis-plan.md` |
| **P05** | 数据脱敏与质控清洗 | 核对样本量、单位、异常值与缺失规则 | `med-table1-baseline` | `qc-report.md`、`data-manifest.csv` |
| **P06** | 执行专业统计/生信分析 | 跑出基线表、生存曲线、预测模型、Meta 分析或差异基因 | `med-table1-baseline` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff` / `med-meta-prisma` | `analysis-results/`、核心统计表 |
| **P07** | 稳健性验证与偏倚审查 | PSM 匹配、敏感性分析、亚组检验、混杂与过拟合排查 | `med-sample-size-psm` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff` | `validation-report.md` |
| **P08** | 冻结结果与出版级出图 | 锁定最终版本号，生成 300 DPI 可追溯图表 | `med-pub-figure-polish` | `final-figures/`、`results-trace.csv` |
| **P09** | 撰写完整论文与核对引文 | 按 IMRaD/CARE 撰写正文，确保每个数字有出处 | `med-care-case-report` / `med-manuscript-self-review` | `manuscript-draft.md`、`references.bib` |
| **P10** | 内部模拟审稿与复算 | 模拟严苛审稿人挑刺，复跑关键统计指标 | `med-manuscript-self-review` / `med-rebuttal-response` | `internal-review.md`、`revision-log.md` |
| **P11** | 选刊适配与投稿材料打包 | 对照期刊官网作者须知改格式、备齐声明 | `med-manuscript-self-review` | `submission-checklist.md`、投稿文件包 |
| **P12** | 作者核准与正式投稿回执 | 通讯作者签字确认、系统提交并归档回执 | `med-manuscript-self-review` / `med-rebuttal-response` | `submission-receipt`（稿号与确认页） |

---

## 分阶段执行手册（P01 – P12）

### P01｜吃透起始论文，确定研究入口

- **输入物**：1 篇目标领域的高质量英文/中文论文 PDF（或 DOI / 标题），若暂无论文则提供 1 个临床关注方向。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：把论文 PDF 拖进对话窗口，输入：`「用 med-lit-triage 拆解这篇论文，按研究人群、暴露/干预、结局指标、统计方法和局限性输出结构化笔记，标出原文页码。」`
  - **豆包**：上传 PDF 附件后粘贴 `doubao-prompts/01_文献精读与证据分级.md` 话术，要求逐段核对样本量与统计学方法。
- **对应本库技能**：`med-lit-triage`
- **交付产物**：`seed-paper-notes.md`（论文拆解表、关键数值来源位置、可复用思路清单）。
- **防学术造假 / 统计学踩坑红线**：
  - 只有摘要没有全文时，严禁让 AI 脑补作者未报告的入排标准、亚组数据或 P 值。
  - 必须逐项标注“原文出处位置”，避免把讨论区的推测当成研究实证。

---

### P02｜扩展检索与查新，核对研究空白

- **输入物**：P01 的论文拆解表、核心关键词（疾病名 + 干预/标志物 + 结局）。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「用 med-topic-gap-finder 基于这份拆解笔记，整理 PubMed 近 5 年同类研究、相反结论和在研临床试验，输出证据地图表。」`
  - **豆包**：`「参考 doubao-prompts/02_临床研究选题与PICO拆解.md，帮我梳理【疾病+指标】近 5 年主要争议点：哪些人群做过、哪些终点没人做、常见混杂因素是什么，列出检索式供我在 PubMed 复核。」`
- **对应本库技能**：`med-topic-gap-finder`
- **交付产物**：`evidence-map.csv`（文献证据对比表）、`gap-assessment.md`（研究空白评估）。
- **防学术造假 / 统计学踩坑红线**：
  - 严禁“只看前 10 篇就宣称国内外空白”；未实际检索过的数据库不得写入“未见报道”。
  - 警惕 AI 编造不存在的 PMID 或作者年份，所有用于立题的文献必须在 PubMed / ClinicalTrials 实名核验。

---

### P03｜确定可检验的临床问题与可行性

- **输入物**：P02 证据地图、本科室实际可获取的数据条件（样本量、随访时长、化验/影像指标）。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「结合我们科室能拿到的【约 N 例样本、含随访/基线字段】，用 med-topic-gap-finder 设计 3 个可检验的临床选题，评估各自的数据缺口和退稿风险。」`
  - **豆包**：`「我有【X 例回顾性病历】，主要记录了【字段列表】，请用 PICOS 框架帮我收口 1 个主问题，并指出哪几个指标缺失会直接卡死投稿。」`
- **对应本库技能**：`med-topic-gap-finder`
- **交付产物**：`research-brief.md`（1 个主问题、主要假设、预期临床贡献、拟投文章类型）。
- **防学术造假 / 统计学踩坑红线**：
  - 回顾性队列只能检验“关联”或“预测”，严禁把选题写成因果“疗效证实”。
  - 缺关键终点或样本量明显不足时，必须在此阶段果断换题，禁止先抓数据再凑假设（HARKing）。

---

### P04｜锁定研究方案与统计分析计划

- **输入物**：P03 研究简报、准备提取的数据字典草案。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「结合 med-topic-gap-finder 的研究简报，为这个选题生成完整研究方案和统计分析计划，给出样本量估算依据，并匹配 STROBE/TRIPOD/CONSORT 报告规范。」`
  - **豆包**：粘贴 `doubao-prompts/03_样本量估算与统计方案.md`，输入：`「请帮我把这项【回顾性/前瞻性】研究写成可直接提交伦理审查的方案摘要，写清主终点、次终点、缺失值处理和预设亚组。」`
- **对应本库技能**：`med-topic-gap-finder` / `med-sample-size-psm`（配套 `doubao-prompts/03_样本量估算与统计方案.md`）
- **交付产物**：`protocol.md`（研究方案）、`analysis-plan.md`（统计分析计划）、`data-dictionary.csv`（变量字典）。
- **防学术造假 / 统计学踩坑红线**：
  - 方案未由临床负责人（PI）签字确认前，不得进入正式统计。
  - 预测模型必须满足 **EPV ≥ 10**（阳性事件数至少为自变量个数的 10 倍），防止小样本塞入过多特征导致严重过拟合。
  - 真实伦理批件号或临床试验注册号由医院伦理委员会/官方平台出具，严禁占位符充当正式批件。

---

### P05｜数据脱敏与质量核对（QC）

- **输入物**：从医院 HIS/LIS 或公开数据库导出的原始 Excel / CSV（**必须先去除姓名、身份证号、住院号、手机号等 PII 信息**）。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：直接拖入脱敏后的 CSV，输入：`「用 med-table1-baseline 的数据体检功能（--qc）检查这份数据的缺失率、重复 ID、极端值、疑似缺失码和文本数字混杂，生成核对报告；你只提示问题，不要擅自修改或删除任何数据。」`
  - **豆包**：上传脱敏表格后输入：`「帮我全面体检这份临床表格：列出每个字段的缺失比例、疑似录入错误（如年龄>120或负值）、分类变量命名不统一的地方。」`
- **对应本库技能**：`med-table1-baseline`
- **交付产物**：`qc-report.md`（脚本 `--qc` 生成的数据质量报告）、`data-manifest.csv`（清洗前后样本流转对账单，需你与 AI 对话整理）、合格分析数据集。单位统一、逻辑矛盾（如出院早于入院）这类问题脚本查不了，请用豆包体检话术逐项人工确认。
- **防学术造假 / 统计学踩坑红线**：
  - **患者隐私铁律**：严禁将含真实姓名、住院号、联系方式的原始病历表直接上传至任何公网 AI 平台！必须先完成本地脱敏编码（如 `PT001`）。
  - 剔除每一例样本都必须有预设排除标准支撑并记入流程图，严禁为了“凑出 P < 0.05”暗中删掉离群病例。

---

### P06｜执行专业统计与生信分析

- **输入物**：P05 质控合格的数据集、P04 锁定的统计分析计划。
- **怎么用 WorkBuddy / 豆包一句话干活**（按研究类型四选一）：
  - **基线与分组比较**（如 `examples/demo_baseline_cohort.csv`）：  
    `「用 med-table1-baseline 对这份数据按 group 分组生成出版级 Table 1，自动做正态性检验，正态用均值±标准差，偏态用中位数(IQR)，输出完整 P 值表。」`
  - **生存预后分析**（如 `examples/demo_survival_cohort.csv`）：  
    `「用 med-survival-km-cox 绘制按 treatment 分层的 Kaplan-Meier 曲线（含 Risk Table 和 Log-rank P 值），并做单因素及多因素 Cox 回归。」`
  - **临床预测模型**（如 `examples/demo_prediction_cohort.csv`）：  
    `「用 med-clinical-prediction-roc 构建二分类预测模型，按 7:3 划分训练/验证集，输出 ROC 曲线（含 AUC 和 95%CI）、校准曲线、DCA 决策曲线和多因素 OR 表。」`（列线图不在脚本内，需另用 R 的 rms 包）
  - **转录组生信分析**（如 `examples/demo_rnaseq_counts.csv`）：  
    `「用 med-bulk-rna-diff 对这份表达矩阵做 Ctrl vs Treat 差异分析，按 |log2FC|>1 且 padj<0.05 筛选基因并绘制火山图。」`（本库脚本是 t 检验+BH 的初筛，**不含 GO/KEGG 富集**；正式发表请用 DESeq2/edgeR/limma 复核，富集可把差异基因表交给 clusterProfiler / Enrichr）
- **豆包用户**：直接复制 `doubao-prompts/04_基线表Table1与组间比较.md`、`05_生存分析与预后模型.md`（含预测模型部分）或 `06_Bulk_RNA差异分析与火山图.md`。
- **对应本库技能**：`med-table1-baseline` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff` / `med-meta-prisma`
- **交付产物**：核心统计结果表、模型参数对象、可复现执行日志与初版图表。
- **防学术造假 / 统计学踩坑红线**：
  - 偏态指标（如 CRP、住院天数、费用）误用 t 检验汇报均值±标准差，是临床论文高频退稿雷区。
  - Cox 回归必须检验等比例风险假定（PH assumption，脚本已自动输出）；预测模型必须报告验证集指标，不能只报训练集虚高 AUC；最佳截断值只能在训练集上确定。
  - 生存分析的结局列若是 1/2 编码，务必确认哪个数字代表“发生事件”。

---

### P07｜稳健性验证、敏感性与偏倚审查

- **输入物**：P06 初步统计/生信结果、混杂协变量或外部验证队列。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「针对刚才 P06 的主分析结果，做敏感性分析（如剔除缺失值插补前后的对比、PSM 倾向性评分匹配或亚组交互检验），检查是否存在反向因果或混杂偏倚。」`
  - **豆包**：`「请站在统计学审稿人的角度，检查我刚才这组分析有没有忽视混杂因素、时间偏倚（Immortal Time Bias）或多重比较校正。」`
- **对应本库技能**：`med-sample-size-psm` / `med-survival-km-cox` / `med-clinical-prediction-roc` / `med-bulk-rna-diff`
- **交付产物**：`validation-report.md`（验证与敏感性分析报告）、主张—证据边界清单。
- **防学术造假 / 统计学踩坑红线**：
  - 只有内部交叉验证不能写成“外部验证”；生信筛选出的候选靶点没有做 qPCR/WB 湿实验，不能写成“机制已证实”。
  - 阴性结果或与主假设不符的亚组必须如实记录并在讨论中解释，严禁选择性隐藏。

---

### P08｜冻结结果并制作可追溯图表

- **输入物**：P07 复核通过的全部最终结果。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「用 med-pub-figure-polish 冻结当前分析版本，将所有主图和补充图统一按期刊 300 DPI 标准与色盲友好配色重新导出，并生成数值溯源表（results-trace.csv）。」`
  - **豆包**：粘贴 `doubao-prompts/08_科研图表配色与排版美化.md`，规范化英文图题（Figure Legend），确保样本量 N、检验方法、误差线含义和 P 值标注完整一致。
- **对应本库技能**：`med-pub-figure-polish`
- **交付产物**：`final-figures/`（主图/补充图）、`final-tables/`（三线表）、`results-trace.csv`（数字溯源台账）。
- **防学术造假 / 统计学踩坑红线**：
  - 图表定稿冻结后，严禁在修图软件（PS/AI）中手动拉扯数据点、修改坐标轴刻度或涂改 P 值。
  - 正文、摘要、Table 和 Figure 中的同一个数字必须 100% 一致，分母（n/N）必须逐一对齐。

---

### P09｜撰写完整论文与核对引用

- **输入物**：P01–P08 全部冻结产物与目标投稿文章类型。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「基于冻结的结果表和图表，按 IMRaD（或用 med-care-case-report 按 CARE 规范）撰写论文初稿，所有数字严格从 results-trace.csv 提取，再用 med-manuscript-self-review 核查引文与数值一致性。」`
  - **豆包**：`「根据我提供的结果表和研究方案，帮我起草 Results 和 Discussion 部分，要求学术英语地道、不夸大结论，并严格区分关联与因果。」`
- **对应本库技能**：`med-care-case-report` / `med-manuscript-self-review`
- **交付产物**：`manuscript-draft.md`（完整稿件）、`references.bib`（已核验参考文献）、图表说明。
- **防学术造假 / 统计学踩坑红线**：
  - **严禁 AI 编造参考文献**！每一条引文必须核实真实 DOI/PMID 且作者确实表达过该观点。
  - 严禁把“计划未来开展的随访”写成已完成的结果；讨论部分必须诚实列出局限性（如单中心、回顾性、样本量有限）。

---

### P10｜内部模拟审稿、复算与修改

- **输入物**：P09 完整草稿、分析代码/日志与报告规范清单（如 STROBE / TRIPOD）。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「用 med-manuscript-self-review 模拟目标期刊审稿人和统计编辑，对这篇稿件做全量质控审查；收到真实外审意见后用 med-rebuttal-response 逐条撰写高情商回复信。」`
  - **豆包**：粘贴 `doubao-prompts/09_投稿前自查与指南核对.md` 或 `10_审稿意见逐条回复.md`，逐段挑刺逻辑漏洞、统计学硬伤与英文表达问题。
- **对应本库技能**：`med-manuscript-self-review` / `med-rebuttal-response`
- **交付产物**：`internal-review.md`（模拟审稿意见）、`revision-log.md`（逐条修改记录）、定稿文件。
- **防学术造假 / 统计学踩坑红线**：
  - AI 内部审稿不能替代人类作者对科学真实性与署名合规性的把关。
  - 遇到影响核心结论的统计瑕疵，必须回到 P06/P07 重跑真实分析或主动收窄结论，绝不能用文字话术掩盖硬伤。

---

### P11｜最终选刊与投稿材料打包

- **输入物**：P10 定稿、目标期刊官网 Author Guidelines 链接或文档。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy**：`「用 med-manuscript-self-review 对照目标期刊官网的格式、字数、伦理声明、数据共享和 AI 使用披露要求，生成投稿核对清单并撰写 Cover Letter。」`
  - **豆包**：`「帮我把这份稿件按【目标期刊名称】的格式要求检查一遍：摘要结构、关键词数量、Highlights、伦理声明、利益冲突与 AI 辅助声明是否齐全。」`
- **对应本库技能**：`med-manuscript-self-review`
- **交付产物**：`submission-checklist.md`、`Cover_Letter.md`、完整投稿文件集（Title Page、Manuscript、Figures、Tables、Reporting Checklist）。
- **防学术造假 / 统计学踩坑红线**：
  - 如实按期刊最新政策披露 AI 辅助情况（如语言润色或代码辅助），AI 不得作为共同作者署名。
  - 必须核对目标期刊官网当年最新要求，不可沿用几年前的旧模板。

---

### P12｜作者核准、正式提交与回执归档

- **输入物**：P11 完整投稿包、通讯作者投稿系统账号、全体作者确认邮件/签字。
- **怎么用 WorkBuddy / 豆包一句话干活**：
  - **WorkBuddy / 豆包**：`「用 med-manuscript-self-review 生成最终投稿前 10 项终检清单，协助核对系统生成的合并 PDF 预览页顺序、作者邮箱与单位拼写。」`
- **对应本库技能**：`med-manuscript-self-review` / `med-rebuttal-response`
- **交付产物**：`submission-receipt`（期刊稿号 / Manuscript ID、提交时间戳、系统确认邮件与最终上传文件存档）。
- **防学术造假 / 统计学踩坑红线**：
  - **必须由通讯作者或获正式授权的研究者本人登录期刊系统核准提交**，禁止一稿多投。
  - 只有拿到期刊系统的真实投稿回执（Manuscript ID）才算完成 P12；仅本地打包或生成预览页不算已投稿。
