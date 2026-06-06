# 患者A PubMed + PDF Agentic Graph RAG 透析前辅助报告

## 定位
本报告整合 PubMed curated knowledge graph 与 PDF/说明书/指南三元组证据，用于证据召回和风险提示原型，不是医嘱。剂量、禁忌、给药时机和透析处方适宜性必须结合说明书、指南、本地规范和医生判断。

## Agent 流程
1. PatientStructuringAgent：结构化病例、透析处方、化验和用药。
2. EntityLinkingAgent：将中文病例词汇链接到 curated PubMed 图谱实体。
3. QueryPlanningAgent：围绕风险、透析处方、贫血、钾钙磷、血管通路和抗凝生成检索任务。
4. EvidenceRetrievalAgent：从主图召回一跳/二跳证据，并从 context-only 证据池补充安全证据。
5. EvidenceCriticAgent：评估证据强弱、关系语义风险和缺失信息。
6. ReportAgent：生成可审计的透析前辅助报告。

## 患者摘要
- 基本信息：，岁。
- 主要诊断：

- 透析背景：
- 血管通路：
- 近期化验：HGB  g/L，K  mmol/L，Ca  mmol/L，Pi  mmol/L。
- 本次透析：透前 BP  mmHg，透后 BP  mmHg；透前体重  kg，透后体重  kg，干体重  kg，设置脱水  ml。
- 用药/医嘱：


## 识别到的图谱实体
- Hb (Biomarker_LabIndicator), matched: `hb`
- albumin (Biomarker_LabIndicator), matched: `白蛋白`
- creatinine (Biomarker_LabIndicator), matched: `肌酐`
- potassium (Biomarker_LabIndicator), matched: `血钾`
- atrial fibrillation (Disease), matched: `房颤`
- diabetes (Disease), matched: `糖尿病`
- end-stage renal disease (Disease), matched: `终末期肾病`
- heart failure (Disease), matched: `心力衰竭`
- hypertension (Disease), matched: `高血压`
- type 2 diabetes mellitus (Disease), matched: `2型糖尿病`
- apixaban (Drug_Chemical), matched: `阿哌沙班`
- dialysis (Procedure_Treatment), matched: `透析`
- hemodialysis (Procedure_Treatment), matched: `血液透析`
- maintenance hemodialysis (Procedure_Treatment), matched: `维持性血液透析`

## 总体风险和预后
**检索问题：** 该患者的 ESRD/CKD、糖尿病和高血压相关风险有哪些文献证据？

**证据强度：** moderate_pubmed_graph；召回边 12 条，其中 core 12 条，supporting 0 条。

**透析前辅助解读：**
- 图谱提示 ESRD/CKD、糖尿病、高血压等实体与死亡、并发症和心血管事件风险相关；报告应作为风险提示，不直接推断个体预后。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| end-stage renal disease | INCREASES_RISK_OF | complications | core | 11 | 0.901 | Multivariate regression analysis showed that compared to normal eGFR (>90), patients with ESRD or moderate to severe kidney loss had a significantly higher risk of complications (... |
| end-stage renal disease | INCREASES_RISK_OF | mortality | core | 10 | 0.804 | BACKGROUND: Patients with end-stage renal disease (ESRD) face a significantly elevated risk of cardiovascular morbidity and mortality, with left ventricular (LV) systolic dysfunct... |
| end-stage renal disease | INCREASES_RISK_OF | death | core | 8 | 0.867 | Compared with the low-slowly rising group, all proteinuria trajectory groups were associated with higher risks of subsequent ESKD, but only the high-slowly rising group was associ... |
| type 2 diabetes mellitus | INCREASES_RISK_OF | complications | core | 5 | 0.920 | BACKGROUND: People living with alcohol use disorder (AUD) who develop type 2 diabetes (T2DM) may be at higher risk of diabetes complications. |
| infection | INCREASES_RISK_OF | end-stage renal disease | core | 5 | 0.906 | Individuals with end-stage renal disease (ESRD), a potential complication of PCT, also exhibit an increased risk of infection. |
| BMI | INCREASES_RISK_OF | hypertension | core | 3 | 0.910 | CONCLUSION: The high normal BMI was significantly associated with an increased risk of new-onset hypertension among Chinese adults, whether increasing or fluctuating trajectory. |
| eGFR | INCREASES_RISK_OF | end-stage renal disease | core | 3 | 0.900 | Multivariate regression analysis showed that compared to normal eGFR (>90), patients with ESRD or moderate to severe kidney loss had a significantly higher risk of complications (... |
| end-stage renal disease | INCREASES_RISK_OF | major adverse cardiovascular events | core | 3 | 0.915 | After adjustment for covariates, the ESKD group had a significantly higher risk of MACE (HR=1.52; 95% CI 1.08 to 2.16) compared with the non-ESKD group. |

**证据使用警告：**
- 无额外警告。

## 透析处方和容量/血压
**检索问题：** 本次透析处方、容量负荷和透前血压需要关注哪些证据路径？

**证据强度：** moderate_pubmed_graph；召回边 12 条，其中 core 12 条，supporting 0 条。

**透析前辅助解读：**
- 应结合透析间期体重增长、透前/透后血压趋势、低血压症状和干体重记录判断容量负荷与脱水策略。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| end-stage renal disease | REQUIRES | maintenance hemodialysis | core | 26 | 0.900 | METHODS: Using the database of Hemodialysis Center in Taizhou Second People's Hospital, 268 ESRD patients undergoing maintenance hemodialysis (MHD) for more than 3 months between ... |
| renal failure | REQUIRES | dialysis | core | 12 | 0.900 | It is the most common inherited cause of end-stage renal failure, with more than 50% of patients requiring dialysis by the age of 60 years. |
| end-stage renal disease | REQUIRES | hemodialysis | core | 93 | 0.898 | INTRODUCTION: This meta-analysis seeks to evaluate the efficacy of direct oral anticoagulants (DOACs) versus vitamin K antagonists (VKA) in individuals with chronic kidney disease... |
| chronic kidney disease | REQUIRES | hemodialysis | core | 36 | 0.897 | INTRODUCTION: This meta-analysis seeks to evaluate the efficacy of direct oral anticoagulants (DOACs) versus vitamin K antagonists (VKA) in individuals with chronic kidney disease... |
| acute kidney injury | REQUIRES | dialysis | core | 25 | 0.897 | The development of AKI was associated with worsened outcomes, including increased complications, a greater need for invasive therapies (dialysis, ventilator support), prolonged ho... |
| kidney failure | REQUIRES | dialysis | core | 20 | 0.897 | This review aims to provide an update on the available studies on the pathophysiology and prevention of sudden cardiac death in patients with kidney failure undergoing dialysis an... |
| end-stage renal disease | REQUIRES | dialysis | core | 50 | 0.895 | PATIENTS AND METHODS: This prospective study was conducted during the period from May 2020 till May 2022 and included 87 patients with end-stage renal disease (ESRD) on regular he... |
| chronic kidney disease | REQUIRES | dialysis | core | 39 | 0.889 | With the ongoing development of the Chinese economy, the occurrence of chronic kidney disease (CKD) has experienced a remarkable upsurge recently, and due to uremia caused by CKD,... |

**证据使用警告：**
- 剂量/处方适宜性需要说明书、指南或本地透析规范；PubMed 图谱不能单独判断。

## 贫血和促红素
**检索问题：** 贫血/Hb 相关的证据与缺失信息是什么？

**证据强度：** limited_pubmed_graph；召回边 1 条，其中 core 1 条，supporting 0 条。

**透析前辅助解读：**
- 若存在贫血或 Hb 降低，图谱可支持 hemoglobin/anemia 的证据召回；治疗调整需要铁代谢、Hb 趋势和指南/本地规范。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| Hb | ASSOCIATED_WITH | mortality | core | 3 | 0.950 | Lower Hb levels were significantly associated with increased mortality risk (p for trend < 0.01). |

**证据使用警告：**
- ASSOCIATED_WITH 只能表述为相关，不能表述为因果。

## 钾钙磷和透析液
**检索问题：** K/Ca/Pi 和透析液配置相关的风险或证据是什么？

**证据强度：** limited_pubmed_graph；召回边 2 条，其中 core 2 条，supporting 0 条。

**透析前辅助解读：**
- 图谱可提示钾、钙、磷和 CKD-MBD 相关证据；具体目标范围和透析液 K/Ca 设置应依赖指南与本地透析规范。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| potassium | ASSOCIATED_WITH | chronic kidney disease | core | 2 | 0.950 | BACKGROUND: Lower potassium intake is associated with a higher risk of chronic kidney disease (CKD) in the general population. |
| hemodialysis | ASSOCIATED_WITH | phosphate | core | 2 | 0.903 | Conversely, dialysis modality (OL-HDF vs HD) and substitution volume were not significantly associated with phosphate removal. |

**证据使用警告：**
- ASSOCIATED_WITH 只能表述为相关，不能表述为因果。

## 血管通路和内瘘
**检索问题：** 左前臂动静脉内瘘和血管通路需要关注哪些并发症证据？

**证据强度：** moderate_pubmed_graph；召回边 12 条，其中 core 12 条，supporting 0 条。

**透析前辅助解读：**
- 若患者使用动静脉内瘘、移植物或导管作为通路，应关注震颤、杂音、穿刺点出血/感染、狭窄和血流问题。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| renal failure | REQUIRES | dialysis | core | 12 | 0.900 | It is the most common inherited cause of end-stage renal failure, with more than 50% of patients requiring dialysis by the age of 60 years. |
| end-stage renal disease | REQUIRES | hemodialysis | core | 93 | 0.898 | INTRODUCTION: This meta-analysis seeks to evaluate the efficacy of direct oral anticoagulants (DOACs) versus vitamin K antagonists (VKA) in individuals with chronic kidney disease... |
| chronic kidney disease | REQUIRES | hemodialysis | core | 36 | 0.897 | INTRODUCTION: This meta-analysis seeks to evaluate the efficacy of direct oral anticoagulants (DOACs) versus vitamin K antagonists (VKA) in individuals with chronic kidney disease... |
| acute kidney injury | REQUIRES | dialysis | core | 25 | 0.897 | The development of AKI was associated with worsened outcomes, including increased complications, a greater need for invasive therapies (dialysis, ventilator support), prolonged ho... |
| kidney failure | REQUIRES | dialysis | core | 20 | 0.897 | This review aims to provide an update on the available studies on the pathophysiology and prevention of sudden cardiac death in patients with kidney failure undergoing dialysis an... |
| end-stage renal disease | REQUIRES | dialysis | core | 50 | 0.895 | PATIENTS AND METHODS: This prospective study was conducted during the period from May 2020 till May 2022 and included 87 patients with end-stage renal disease (ESRD) on regular he... |
| chronic kidney disease | REQUIRES | dialysis | core | 39 | 0.889 | With the ongoing development of the Chinese economy, the occurrence of chronic kidney disease (CKD) has experienced a remarkable upsurge recently, and due to uremia caused by CKD,... |
| end-stage renal disease | REQUIRES | arteriovenous fistula | core | 12 | 0.900 | METHODS: We included all ESRD patients undergoing first-time AVF creation between March and August 2024 at Haidian Hospital, Beijing (n = 249). |

**证据使用警告：**
- 无额外警告。

## 抗凝和用药
**检索问题：** 病例中的抗凝/用药风险在 PubMed 图谱中有哪些可用证据，哪些必须依赖说明书/本地规范？

**证据强度：** insufficient；召回边 0 条，其中 core 0 条，supporting 0 条。

**透析前辅助解读：**
- 当前 PubMed 图谱对透析抗凝具体剂量适宜性支持不足；如病例存在肝素/低分子肝素等抗凝用药，应结合凝血、出血风险、透析器凝血和说明书/本地规范判断。

**证据路径：**
- 未召回当前病例抗凝/用药相关的可靠主图边；需要补充说明书、指南或更明确的用药知识源。

**证据使用警告：**
- 剂量/处方适宜性需要说明书、指南或本地透析规范；PubMed 图谱不能单独判断。
- 当前 curated PubMed 图谱未召回低分子量肝素钠透析抗凝剂量的直接证据；已过滤肝素涂层导管等间接证据。


## Context-only 补充证据
- creatinine ASSOCIATED_WITH dialysis (pmid_count=1, score=2.3000)：In the multivariable Cox regression analysis, pre-dialysis MSW support (hazard ratio 0.58, 95% confidence interval 0.34-0.98, p = 0.04) was associated with lower patient mortality...
- end-stage renal disease PREDICTS survival (pmid_count=1, score=1.4575)：AIMS: The NULL-PLEASE score (Non-shockable rhythm, Unwitnessed arrest, Long no-flow or Long low-flow period, blood pH <7.2, Lactate >7.0 mmol/L, End-stage renal disease on dialysi...
- Hb BIOMARKER_OF acute kidney injury (pmid_count=1, score=1.4575)：INTRODUCTION: The hemoglobin/red blood cell distribution width (Hb/RDW) ratio has emerged as a potential biomarker for acute kidney injury (AKI), particularly in patients with car...
- Hb BIOMARKER_OF renal anemia (pmid_count=1, score=1.4575)：Hemoglobin (Hb) is currently used as the primary biomarker for renal anemia management.
- Hb INCREASES_RISK_OF mortality (pmid_count=1, score=1.4575)：In patients with HbA1c < 5% and 5 - 5.9%, lower Hb levels (< 11 g/dL) were associated with a higher risk of mortality (p for trend < 0.05).
- dialysate INCREASES_RISK_OF heart failure (pmid_count=1, score=1.4575)：Cumulative exposure (in month) to dialysate sodium ��138 mmol/l was associated with an elevated risk of death from heart failure (HR peaking at 6.0, 95%CI: 1.9-18.3) and a moderat...
- atrial fibrillation PREDICTS rehospitalization (pmid_count=1, score=1.3375)：CONCLUSION: Atrial fibrillation independently predicts long-term heart failure-related rehospitalization after coronary angiography, highest in permanent followed by persistent at...
- hypertension INCREASES_RISK_OF all-cause mortality (pmid_count=1, score=1.3375)：Young-Onset Hypertension Confers Higher Risk of Cardiovascular Disease, Kidney Disease, and All-Cause Mortality in Individuals With Type 2 Diabetes: A Propensity Score-Matched Coh...
- hypertension INCREASES_RISK_OF death (pmid_count=1, score=1.3375)：Hypertension is the single most important modifiable risk factor for preventable disability and death worldwide and disproportionately affects socially disadvantaged populations.
- IL-6 PREDICTS heart failure (pmid_count=1, score=1.3375)：Simultaneously, elevated IL-6 levels predict adverse outcomes in acute coronary syndromes and heart failure.

## 需要补充/复核的信息
- 药物过敏史仍为不详，透析抗凝和其他用药前需补充。
- 透析间期体重增长、近几次透前/透后血压趋势和低血压症状。
- 铁代谢指标：铁蛋白、转铁蛋白饱和度、近期 ESA 调整记录。
- PTH、25-OH 维生素D、钙磷乘积和磷结合剂/活性维D使用情况。
- 内瘘近期震颤/杂音、穿刺困难、渗血、感染、狭窄或血流量记录。
- 抗凝相关：透析器凝血、穿刺点压迫时间、出血史、血小板趋势。
- 糖尿病控制：空腹/餐后血糖、HbA1c、低血糖事件和降糖药清单。

## PDF/说明书/指南证据补充
该部分来自 `ckd_pdf_triple_summary.csv` 的 QC 后图谱。它与 PubMed 图谱分开展示：说明书/指南证据优先用于剂量、禁忌、监测、不良反应和本地流程提示；PubMed 图谱优先用于疾病风险和文献背景。

### 识别到的 PDF 图谱实体
- 白蛋白 (Biomarker_LabIndicator), matched: `白蛋白`
- 血红蛋白 (Biomarker_LabIndicator), matched: `Hb`
- 心力衰竭 (Disease), matched: `心力衰竭`
- 糖尿病 (Disease), matched: `2型糖尿病`
- 终末期肾病 (Disease), matched: `终末期肾病`
- 高血压 (Disease), matched: `高血压`
- 并发症 (Outcome), matched: `并发症`
- 维持性血液透析 (Procedure_Treatment), matched: `维持性血液透析`
- 血液透析 (Procedure_Treatment), matched: `血液透析`

### 患者A用药直接核查
- 低分子量肝素钠/肝素：病例文本未直接出现该药；不做剂量核查。
- 人促红素/ESA：病例文本未直接出现该药；如仅有 Hb 降低，仍需补充贫血治疗史。
- 左卡尼汀：病例文本未直接出现该药；不做用药核查。
- 阿哌沙班：PubMed 图谱可识别该用药，但当前 PDF/说明书图谱尚未提供足够的阿哌沙班说明书证据。

### 任务级 PDF 证据
#### 总体风险和预后
- PDF 证据：8 条；主图 8 条，review 0 条。
- 来源层：guideline_consensus=6；guideline_plus_label=2
- 证据角色：monitoring_requirement=4；risk_or_complication=2；lab_effect=1；treatment_or_indication=1

- PDF 指南共识补充 CKD 相关心血管、贫血、CKD-MBD 和通路并发症证据；仍只能作为风险提示，不输出个体预后。

| Source | Predicate | Target | Tier | Role | Source Type | Evidence |
|---|---|---|---|---|---|---|
| 慢性肾脏病 | CAUSES | 心力衰竭 | core | risk_or_complication | guideline plus label | CKD 合并 LVH 的患者发生心力衰竭 (heart failure,HF) 、 心律失常及死亡风险均明显增加 [ 17 - 19 ] 。 |
| 慢性肾脏病 | REQUIRES | 血红蛋白 | core | monitoring_requirement | guideline plus label | TREAT 研究是 1 项多中心 、 随机 、 对照试验 ， 涉及 4038 例中度贫血的糖尿病 CKD 患者 ， 试验组应用达依泊汀 - α ， 治疗目标 Hb 水平为 130 g/L ， 对照组为安慰剂 ， Hb 目标值为 90 g/L ， 结果未能显示目标 Hb 水平为 130 g/L 对心血管事件或死亡的益处 [ 111 ] 。 |
| 贫血 | REQUIRES | 血红蛋白 | core | monitoring_requirement | guideline consensus | 4 . 4 贫血管理实践要点实践要点 44 .. 44 .. 11 ：： 对于对于 CKDCKD 相关心肌病患者相关心肌病患者 ，， 我们我们推荐血红蛋白推荐血红蛋白 (( HbHb )) 的目标值维持在的目标值维持在 110110 ～～ 120120 g/Lg/L 。 |
| 糖尿病 | REQUIRES | 血红蛋白 | supporting | monitoring_requirement | guideline consensus | TREAT 研究是 1 项多中心 、 随机 、 对照试验 ， 涉及 4038 例中度贫血的糖尿病 CKD 患者 ， 试验组应用达依泊汀 - α ， 治疗目标 Hb 水平为 130 g/L ， 对照组为安慰剂 ， Hb 目标值为 90 g/L ， 结果未能显示目标 Hb 水平为 130 g/L 对心血管事件或死亡的益处 [ 111 ] 。 |
| 促红细胞生成素 | IMPROVES | 血红蛋白 | core | lab_effect | guideline consensus | 2021 年 《 中国肾性贫血诊治临床实践指南 》 中推荐 ： 高剂量 ESAs 增加心血管事件 、 死亡及肿瘤复发风险 ， Hb ≥ 90 g/L 合并 HF 的 CKD 患者不建议使用 ESAs 治疗 [ 122 ] 。 |
| 肾性贫血 | REQUIRES | 血红蛋白 | core | monitoring_requirement | guideline consensus | 2021 年 《 中国肾性贫血诊治临床实践指南 》 中推荐 ： 高剂量 ESAs 增加心血管事件 、 死亡及肿瘤复发风险 ， Hb ≥ 90 g/L 合并 HF 的 CKD 患者不建议使用 ESAs 治疗 [ 122 ] 。 |

#### 透析处方和容量/血压
- PDF 证据：8 条；主图 8 条，review 0 条。
- 来源层：guideline_consensus=5；guideline_plus_label=3
- 证据角色：treatment_or_indication=4；monitoring_requirement=2；risk_or_complication=1；lab_effect=1

- PDF 证据补充了血液透析、容量/并发症和通路监测语境，但透析液 K/Ca、脱水量和干体重仍需本地透析规范和连续记录。

| Source | Predicate | Target | Tier | Role | Source Type | Evidence |
|---|---|---|---|---|---|---|
| 维持性血液透析 | TREATS | 高血压 | core | treatment_or_indication | guideline consensus | 2015 年 《 中国血液透析充分性临床实践指南 》 提出维持性血液透析患者高血压控制的靶目标 ： 透析前收缩压＜ 160 mmHg 。 |
| 血液透析 | TREATS | 高血压 | supporting | treatment_or_indication | guideline consensus | 来自接受阿替洛尔和赖诺普利治疗的血液透析患者高血压 ( hemodialysis pa - tients treated with Atenolol and Lisinopril ， HDPAL) 研究表明 ： 将家庭收缩压降低到 140 mmHg •• 567 。 |
| 血液透析 | TREATS | 甲状旁腺功能亢进 | core | treatment_or_indication | guideline plus label | 对于使用活化和非活化 ( 营养 ) 维生素 D 治疗的透析人群进行的几项关于心血管终点的研究发现静脉注射骨化三醇治疗继发性甲状旁腺功能亢进的血液透析患者可使心肌肥厚逆转 ， 心脏收缩和舒张功能改善 。 |
| 血液透析 | TREATS | 继发性甲状旁腺功能亢进 | core | treatment_or_indication | guideline plus label | 对于使用活化和非活化 ( 营养 ) 维生素 D 治疗的透析人群进行的几项关于心血管终点的研究发现静脉注射骨化三醇治疗继发性甲状旁腺功能亢进的血液透析患者可使心肌肥厚逆转 ， 心脏收缩和舒张功能改善 。 |
| 贫血 | REQUIRES | 血红蛋白 | core | monitoring_requirement | guideline consensus | 4 . 4 贫血管理实践要点实践要点 44 .. 44 .. 11 ：： 对于对于 CKDCKD 相关心肌病患者相关心肌病患者 ，， 我们我们推荐血红蛋白推荐血红蛋白 (( HbHb )) 的目标值维持在的目标值维持在 110110 ～～ 120120 g/Lg/L 。 |
| 慢性肾脏病 | CAUSES | 心力衰竭 | core | risk_or_complication | guideline plus label | CKD 合并 LVH 的患者发生心力衰竭 (heart failure,HF) 、 心律失常及死亡风险均明显增加 [ 17 - 19 ] 。 |

#### 贫血和促红素
- PDF 证据：8 条；主图 8 条，review 0 条。
- 来源层：guideline_consensus=7；guideline_plus_label=1
- 证据角色：monitoring_requirement=3；lab_effect=2；risk_or_complication=2；biomarker=1

- PDF/指南证据补足了 PubMed 图谱缺口：促红细胞生成素改善血红蛋白、治疗贫血/肾性贫血可作为贫血任务的本地证据；但 5000 IU 具体剂量仍需结合 Hb 趋势、铁代谢、血压和本地流程。

| Source | Predicate | Target | Tier | Role | Source Type | Evidence |
|---|---|---|---|---|---|---|
| 慢性肾脏病 | REQUIRES | 血红蛋白 | core | monitoring_requirement | guideline plus label | TREAT 研究是 1 项多中心 、 随机 、 对照试验 ， 涉及 4038 例中度贫血的糖尿病 CKD 患者 ， 试验组应用达依泊汀 - α ， 治疗目标 Hb 水平为 130 g/L ， 对照组为安慰剂 ， Hb 目标值为 90 g/L ， 结果未能显示目标 Hb 水平为 130 g/L 对心血管事件或死亡的益处 [ 111 ] 。 |
| 促红细胞生成素 | IMPROVES | 血红蛋白 | core | lab_effect | guideline consensus | 2021 年 《 中国肾性贫血诊治临床实践指南 》 中推荐 ： 高剂量 ESAs 增加心血管事件 、 死亡及肿瘤复发风险 ， Hb ≥ 90 g/L 合并 HF 的 CKD 患者不建议使用 ESAs 治疗 [ 122 ] 。 |
| 贫血 | REQUIRES | 血红蛋白 | core | monitoring_requirement | guideline consensus | 4 . 4 贫血管理实践要点实践要点 44 .. 44 .. 11 ：： 对于对于 CKDCKD 相关心肌病患者相关心肌病患者 ，， 我们我们推荐血红蛋白推荐血红蛋白 (( HbHb )) 的目标值维持在的目标值维持在 110110 ～～ 120120 g/Lg/L 。 |
| 肾性贫血 | REQUIRES | 血红蛋白 | core | monitoring_requirement | guideline consensus | 2021 年 《 中国肾性贫血诊治临床实践指南 》 中推荐 ： 高剂量 ESAs 增加心血管事件 、 死亡及肿瘤复发风险 ， Hb ≥ 90 g/L 合并 HF 的 CKD 患者不建议使用 ESAs 治疗 [ 122 ] 。 |
| 血红蛋白 | BIOMARKER_OF | 贫血达标率 | supporting | biomarker | guideline consensus | 本流程尽可能根据患者自身用药 、 Hb 波动情况对药物调整 、 启动及停止做出建议 ， 旨在使透析患者的 Hb 维持在指南所建议的 110 ~ 130 g/L 达标范围内 ， 致力于提升血液透析患者 Hb 、 铁代谢指标的达标率 。 |
| 维持性血液透析 | CAUSES | 贫血 | supporting | risk_or_complication | guideline consensus | 造成维持性血液透析患者贫血的原因众多 ， 包括促红细胞生成素生成不足 、 绝对性铁缺乏或利用障碍 、 透析不充分 、 钙磷代谢紊乱 、 穿刺相关性失血 ， 也与铁调素的生成 、 机体微炎症状态 、 低氧诱导因子反馈回路受损等因素有关 ［ 15 - 20 ］ 。 |

#### 钾钙磷和透析液
- PDF 证据：8 条；主图 8 条，review 0 条。
- 来源层：guideline_plus_label=6；drug_label=2
- 证据角色：treatment_or_indication=3；monitoring_requirement=2；lab_effect=1；biomarker=1；dose_or_effect_adjustment=1

- PDF 证据可支持钙磷/PTH 监测和活性维生素D、磷结合剂相关风险提示；具体解释需要结合本例钙磷/PTH 数值、本地 CKD-MBD 目标范围和用药清单。

| Source | Predicate | Target | Tier | Role | Source Type | Evidence |
|---|---|---|---|---|---|---|
| 高钙血症 | REQUIRES | 血清钙 | core | monitoring_requirement | guideline plus label | 因此用中毒剂量的普通维生素 D 代替活性维生素 D 或其类似物时 ，需严密监测血钙 ，慎防高钙血症的发生 。 |
| 血液透析 | TREATS | 高磷血症 | core | treatment_or_indication | drug label | • 在中国血液透析患者中，碳酸司维拉姆与安慰剂的平行试验在一个双盲、安慰剂对照试验中，205名在为期 2周磷结合剂洗脱期后出现高磷血症（血清磷水平> 1.78 mmol/L[5.5mg/dL]）的中国血液透析患者随机接受为期 8周的碳酸司维拉姆 （N=135）或安慰剂（N=70）治疗。 |
| 骨化三醇 | IMPROVES | 血清钙 | core | lab_effect | guideline plus label | 临床研究显示加用 rhPTH1- 84后，元素钙和骨化三醇用量可显著降低甚至停用 ，血磷水平显著降低， 尿钙水平不增加或维持正常范围 |
| 低血磷性维生素D抵抗型佝偻病 | REQUIRES | 血清磷 | core | monitoring_requirement | guideline plus label | 术后伴随低钙血症 ， 会出现低磷血症 ， 应鼓励病人高钙磷饮食 ， 如术前曾接受磷结合剂等治疗 ， 则应根据血磷水平调整药量或停药 ［ 3 , 41 - 42 ］ 。 |
| 血清钙 | BIOMARKER_OF | 高钙血症 | core | biomarker | guideline plus label | 因此用中毒剂量的普通维生素 D 代替活性维生素 D 或其类似物时 ，需严密监测血钙 ，慎防高钙血症的发生 。 |
| 血液透析 | TREATS | 高钙血症 | supporting | treatment_or_indication | drug label | 对伴有临床显著意义的高钙血症的患者的治疗包括 : 立即减少帕立骨化醇的治疗剂量或中止用药 ， 同时接受低钙饮食 、 停用钙补充剂 、 鼓励患者活动、注意有无液体和电解质失衡、评估心电图异常 ( 对于接受洋地黄药物的患者极为重要 ) ， 并在必要时采用不含钙的透析液进行血液透析和腹膜透析。 |

#### 血管通路和内瘘
- PDF 证据：8 条；主图 8 条，review 0 条。
- 来源层：guideline_consensus=8
- 证据角色：treatment_requirement=5；treatment_or_indication=1；monitoring_requirement=1；biomarker=1

- PDF 指南共识对动静脉内瘘、血管通路狭窄、感染和血栓形成有较多证据，可用于透前内瘘检查和通路风险提示。

| Source | Predicate | Target | Tier | Role | Source Type | Evidence |
|---|---|---|---|---|---|---|
| 内瘘功能不良 | REQUIRES | 维持性血液透析 | supporting | treatment_requirement | guideline consensus | ② 维持性血液透析患者通路失功 ： 当维持性血液透析患者的自体动静脉内瘘 、 人工血管移植物或隧道式导管不能提供满足透析处方需求的血流量或因感染等原因无法继续使用时 ， 需要建立临时血管通路时 |
| 内瘘功能不良 | REQUIRES | 血液透析 | supporting | treatment_requirement | guideline consensus | ② 维持性血液透析患者通路失功 ： 当维持性血液透析患者的自体动静脉内瘘 、 人工血管移植物或隧道式导管不能提供满足透析处方需求的血流量或因感染等原因无法继续使用时 ， 需要建立临时血管通路时 |
| 动静脉内瘘 | TREATS | 心力衰竭 | core | treatment_or_indication | guideline consensus | 5 . 5 . 2 透析通路相关高输出量心力衰竭的处理方法通常采用减少内瘘血流量的方案 ， 包括缩窄内瘘流出道 ( 环阻法 、 折叠缩窄法和插入较细的移植物血管 ) 、 建立旁路减流 、 结扎内瘘等 。 |
| 终末期肾病 | REQUIRES | eGFR | supporting | monitoring_requirement | guideline consensus | 第 3 章动静脉内瘘 1 动静脉内瘘建立前准备 1 . 1 肾脏替代治疗及血液透析血管通路宣教 、 向血管通路医师转诊及血管通路建立的时机 [ 2 , 9 ] 1 . 1 . 1 eGFR ＜ 30 ml ／ (min · 1 . 73 m 2 ) 的患者 ( 包括首次就诊时即诊断需要维持性透析治疗的患者 ) ， 应接受终末期肾病管理以及治疗方式选择的教育... |
| 终末期肾病 | REQUIRES | 动静脉内瘘 | supporting | treatment_requirement | guideline consensus | 第 3 章动静脉内瘘 1 动静脉内瘘建立前准备 1 . 1 肾脏替代治疗及血液透析血管通路宣教 、 向血管通路医师转诊及血管通路建立的时机 [ 2 , 9 ] 1 . 1 . 1 eGFR ＜ 30 ml ／ (min · 1 . 73 m 2 ) 的患者 ( 包括首次就诊时即诊断需要维持性透析治疗的患者 ) ， 应接受终末期肾病管理以及治疗方式选择的教育... |
| 终末期肾病 | REQUIRES | 腹膜透析 | supporting | treatment_requirement | guideline consensus | 第 3 章动静脉内瘘 1 动静脉内瘘建立前准备 1 . 1 肾脏替代治疗及血液透析血管通路宣教 、 向血管通路医师转诊及血管通路建立的时机 [ 2 , 9 ] 1 . 1 . 1 eGFR ＜ 30 ml ／ (min · 1 . 73 m 2 ) 的患者 ( 包括首次就诊时即诊断需要维持性透析治疗的患者 ) ， 应接受终末期肾病管理以及治疗方式选择的教育... |

#### 抗凝和用药
- PDF 证据：8 条；主图 4 条，review 0 条。
- 来源层：guideline_consensus=8
- 证据角色：association=3；treatment_or_indication=3；treatment_requirement=1；drug_association=1

- 病例包含阿哌沙班；当前 PDF/说明书图谱尚未提供足够的阿哌沙班说明书证据，应补充对应药品说明书和透析/肾功能用药规则。

| Source | Predicate | Target | Tier | Role | Source Type | Evidence |
|---|---|---|---|---|---|---|
| 并发症 | ASSOCIATED_WITH | 血栓形成 | context_only | association | guideline consensus | 3 . 6 . 3 低分子肝素封管普通肝素有不良反应患者可以采用低分子肝素长期中心静脉导管相关菌血症或真菌血症复杂性感染非复杂性感染隧道感染或脓肿脓毒血症 、 血栓 、 心内膜炎 、 骨髓炎凝固酶阴性葡萄球菌金黄色葡萄球菌肠球菌革兰氏阴性杆菌念珠菌属拔除导管 ， 且抗生素治疗 7 ～ 10 d 。 |
| 抗生素 | TREATS | 血栓形成 | core | treatment_or_indication | guideline consensus | 3 . 6 . 3 低分子肝素封管普通肝素有不良反应患者可以采用低分子肝素长期中心静脉导管相关菌血症或真菌血症复杂性感染非复杂性感染隧道感染或脓肿脓毒血症 、 血栓 、 心内膜炎 、 骨髓炎凝固酶阴性葡萄球菌金黄色葡萄球菌肠球菌革兰氏阴性杆菌念珠菌属拔除导管 ， 且抗生素治疗 7 ～ 10 d 。 |
| 肝素 | TREATS | 血栓形成 | core | treatment_or_indication | guideline consensus | 建议治疗前肝素化 ， 阻断血流时间不易过长 ， 以防止新鲜血栓形成 。 |
| 血栓形成 | REQUIRES | 肝素 | core | treatment_requirement | guideline consensus | 建议治疗前肝素化 ， 阻断血流时间不易过长 ， 以防止新鲜血栓形成 。 |
| 外科手术 | TREATS | 心力衰竭 | core | treatment_or_indication | guideline consensus | 6 . 1 生命体征监测甲状旁腺切除术 （ PTx ） 后因为血 PTH 水平迅速下降 ， 骨骼快速摄钙导致低血钙 ， 麻醉 、 手术应激反应等原因 ， 部分病人易出现乏力 、 嗜睡 、 恶心 、 呕吐等症状 ， 此外 ， 由于长期透析导致心脑血管异位钙化 、 心室肥厚及泵血功能异常等原因 ， 循环系统的自身调节能力降低 ， 因此须预防低血压 、 心力衰竭... |
| 并发症 | ASSOCIATED_WITH | 感染 | context_only | association | guideline consensus | 3 . 5 . 2 隧道式导管的远期常见并发症包括导管功能不良 、 导管感染以及中心静脉狭窄 / 闭塞 。 |


## 使用约束
- `ASSOCIATED_WITH` 只表示相关。
- `CAUSES` 在本系统中是文献抽取候选因果，回答时应降级为“提示风险/可能相关”。
- `supporting` 边不能单独支撑临床建议。
- context-only 证据不能参与路径推理，只能作为解释、提示或证据不足说明。
- 当前已接入 PDF/说明书/指南三元组证据，但这些仍是抽取候选边；具体药物剂量、禁忌、透析相关调整和给药时机必须回到原说明书、指南、本地规范和医生判断。
