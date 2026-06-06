# 患者A Agentic Graph RAG 透析前辅助报告

## 定位
本报告是基于 PubMed curated knowledge graph 的证据召回和风险提示原型，不是医嘱。剂量、禁忌、给药时机和透析处方适宜性必须结合说明书、指南、本地规范和医生判断。

## Agent 流程
1. PatientStructuringAgent：结构化病例、透析处方、化验和用药。
2. EntityLinkingAgent：将中文病例词汇链接到 curated PubMed 图谱实体。
3. QueryPlanningAgent：围绕风险、透析处方、贫血、钾钙磷、血管通路和抗凝生成检索任务。
4. EvidenceRetrievalAgent：从主图召回一跳/二跳证据，并从 context-only 证据池补充安全证据。
5. EvidenceCriticAgent：评估证据强弱、关系语义风险和缺失信息。
6. ReportAgent：生成可审计的透析前辅助报告。

## 患者摘要
- 基本信息：女，79岁。
- 主要诊断：
  - 慢性肾功能不全（尿毒症期）
  - 慢性肾脏病贫血
  - 肾性高血压
  - 血液透析状态
  - 左前臂动静脉内瘘成形术后
  - 2型糖尿病
- 透析背景：维持性血液透析；透析频率：每周3次；每次4小时
- 血管通路：左前臂动静脉内瘘/自体内瘘
- 近期化验：HGB 100 g/L，K 4.30 mmol/L，Ca 2.27 mmol/L，Pi 1.81 mmol/L。
- 本次透析：透前 BP 153/85 mmHg，透后 BP 123/87 mmHg；透前体重 59.5 kg，透后体重 58.4 kg，干体重 58.5 kg，设置脱水 1200 ml。
- 用药/医嘱：
  - 低分子量肝素钠注射液：2000 IU，静脉注射，透析抗凝
  - 0.9%氯化钠注射液 + 左卡尼汀注射液：10 ml + 5 ml（1g），静脉注射，透析后/医嘱给药
  - 人促红素注射液：5000 IU，皮下注射，肾性贫血治疗
  - 0.9%氯化钠注射液：1500 ml，冲管，预冲/冲管/回血相关
  - 血液透析 HD：1次，治疗，本次透析治疗

## 识别到的图谱实体
- calcium (Biomarker_LabIndicator), matched: `钙`
- hemoglobin (Biomarker_LabIndicator), matched: `hgb`
- phosphate (Biomarker_LabIndicator), matched: `磷`
- potassium (Biomarker_LabIndicator), matched: `血钾`
- anemia (Disease), matched: `贫血`
- chronic kidney disease (Disease), matched: `慢性肾脏病`
- diabetes (Disease), matched: `糖尿病`
- end-stage renal disease (Disease), matched: `尿毒症期`
- hypertension (Disease), matched: `肾性高血压`
- renal anemia (Disease), matched: `慢性肾脏病贫血`
- type 2 diabetes mellitus (Disease), matched: `2型糖尿病`
- Heparin (Drug_Chemical), matched: `肝素`
- erythropoietin (Drug_Chemical), matched: `促红素`
- arteriovenous fistula (Procedure_Treatment), matched: `左前臂动静脉内瘘`
- dialysis (Procedure_Treatment), matched: `透析`
- fluid restriction (Procedure_Treatment), matched: `容量负荷`
- hemodialysis (Procedure_Treatment), matched: `血液透析`
- maintenance hemodialysis (Procedure_Treatment), matched: `维持性血液透析`
- vascular access (Procedure_Treatment), matched: `血管通路`
- dialysate (RiskFactor_Exposure), matched: `透析液`

## 总体风险和预后
**检索问题：** 该患者的 ESRD/CKD、糖尿病和高血压相关风险有哪些文献证据？

**证据强度：** moderate_pubmed_graph；召回边 12 条，其中 core 12 条，supporting 0 条。

**透析前辅助解读：**
- 患者为 ESRD/CKD 合并糖尿病和高血压，图谱提示这些实体与死亡、并发症和心血管事件风险相关。报告应将其作为风险提示，不直接推断个体预后。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| chronic kidney disease | INCREASES_RISK_OF | complications | core | 10 | 0.944 | Vulnerable populations, including those with chronic obstructive pulmonary disease, heart disease, diabetes, chronic kidney disease, obesity, and the elderly, face an increased ri... |
| end-stage renal disease | INCREASES_RISK_OF | complications | core | 11 | 0.901 | Multivariate regression analysis showed that compared to normal eGFR (>90), patients with ESRD or moderate to severe kidney loss had a significantly higher risk of complications (... |
| chronic kidney disease | INCREASES_RISK_OF | mortality | core | 37 | 0.844 | Compared with the general population, patients with CKD experience a higher risk of fracture and fracture-related morbidity and mortality. |
| chronic kidney disease | INCREASES_RISK_OF | death | core | 17 | 0.845 | BACKGROUND: Individuals with chronic kidney disease are at markedly increased risk of incident cardiovascular diseases (CVDs) and premature death. |
| chronic kidney disease | INCREASES_RISK_OF | cardiovascular events | core | 9 | 0.879 | CONCLUSION: Among patients with CKD, those with a lower SBP-TTR had a higher risk of cardiovascular events, mortality, and progression to ESKD. |
| end-stage renal disease | INCREASES_RISK_OF | mortality | core | 10 | 0.804 | BACKGROUND: Patients with end-stage renal disease (ESRD) face a significantly elevated risk of cardiovascular morbidity and mortality, with left ventricular (LV) systolic dysfunct... |
| obesity | INCREASES_RISK_OF | chronic kidney disease | core | 9 | 0.850 | This article will provide a discussion of the definition of obesity, its etiology, and its importance as a risk factor for CKD and other kidney-associated problems. |
| end-stage renal disease | INCREASES_RISK_OF | death | core | 8 | 0.867 | Compared with the low-slowly rising group, all proteinuria trajectory groups were associated with higher risks of subsequent ESKD, but only the high-slowly rising group was associ... |

**证据使用警告：**
- 无额外警告。

## 透析处方和容量/血压
**检索问题：** 本次透析处方、容量负荷和透前血压需要关注哪些证据路径？

**证据强度：** moderate_pubmed_graph；召回边 12 条，其中 core 12 条，supporting 0 条。

**透析前辅助解读：**
- 透前血压 153/85 mmHg，透后 123/87 mmHg，透后体重 58.4 kg 接近干体重 58.5 kg。应结合透析间期体重增长、症状和连续血压趋势判断容量负荷与脱水策略。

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
**检索问题：** HGB 100 g/L 和促红素治疗相关的证据与缺失信息是什么？

**证据强度：** moderate_pubmed_graph；召回边 6 条，其中 core 6 条，supporting 0 条。

**透析前辅助解读：**
- HGB 100 g/L 且使用人促红素，图谱可支持 hemoglobin/renal anemia 的证据召回，但 ESA 剂量调整需要铁代谢和指南/本地规范。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| anemia | ASSOCIATED_WITH | chronic kidney disease | core | 9 | 0.924 | Proteinuria, metabolic acidosis, hyperparathyroidism, hypertension, anemia, and hyperphosphatemia were significantly associated with CKD progression. |
| hemoglobin | ASSOCIATED_WITH | survival | core | 4 | 0.945 | Higher hemoglobin is associated with better survival in coronary artery disease, heart failure with reduced ejection fraction, and chronic kidney disease.. |
| eGFR | ASSOCIATED_WITH | anemia | core | 3 | 0.943 | Severe anemia was associated with worse kidney function (median eGFR 28.9 vs 62.9 mL/min/1.73 m2 for non-anemic, p-value < 0.001) and higher initial cardiac troponin T levels (85.... |
| hemoglobin | ASSOCIATED_WITH | anemia | core | 3 | 0.937 | OBJECTIVES: To evaluate the prevalence and severity of anemia in patients with HF, identify independent predictors, and examine the association between hemoglobin levels and B-typ... |
| hemoglobin | ASSOCIATED_WITH | death | core | 3 | 0.903 | However, after adjusted for age, history of cardiovascular disease, serum sodium, prealbumin, albumin, hemoglobin level and standardized ultrafiltration volume, high intradialytic... |
| hemoglobin | ASSOCIATED_WITH | chronic kidney disease | core | 2 | 0.937 | CONCLUSIONS: A higher baseline admission hemoglobin value was associated with lower all-cause mortality in subjects with significant CAD, HFrEF, and CKD. |

**证据使用警告：**
- ASSOCIATED_WITH 只能表述为相关，不能表述为因果。

## 钾钙磷和透析液
**检索问题：** K/Ca/Pi 和透析液配置相关的风险或证据是什么？

**证据强度：** moderate_pubmed_graph；召回边 5 条，其中 core 5 条，supporting 0 条。

**透析前辅助解读：**
- K 4.30、Ca 2.27、Pi 1.81 mmol/L；图谱可提示钾钙磷相关证据，但具体目标范围和透析液 K/Ca 设置应依赖指南与本地透析规范。

**证据路径：**
| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |
|---|---|---|---|---:|---:|---|
| phosphate | ASSOCIATED_WITH | mortality | core | 2 | 0.950 | In subgroup analyses, the lower adopted phosphate range was significantly associated with mortality only in patients <60 years. |
| potassium | ASSOCIATED_WITH | chronic kidney disease | core | 2 | 0.950 | BACKGROUND: Lower potassium intake is associated with a higher risk of chronic kidney disease (CKD) in the general population. |
| hemodialysis | ASSOCIATED_WITH | phosphate | core | 2 | 0.903 | Conversely, dialysis modality (OL-HDF vs HD) and substitution volume were not significantly associated with phosphate removal. |
| calcium | ASSOCIATED_WITH | chronic kidney disease | core | 2 | 0.950 | REMS disturbances in CKD mice correlated with serum levels of creatinine, urea nitrogen, and calcium. |
| calcium | ASSOCIATED_WITH | end-stage renal disease | core | 2 | 0.940 | Age, dialysis vintage, troponin I, creatinine, and serum calcium levels may be associated with CAC in ESRD. |

**证据使用警告：**
- ASSOCIATED_WITH 只能表述为相关，不能表述为因果。

## 血管通路和内瘘
**检索问题：** 左前臂动静脉内瘘和血管通路需要关注哪些并发症证据？

**证据强度：** moderate_pubmed_graph；召回边 12 条，其中 core 12 条，supporting 0 条。

**透析前辅助解读：**
- 左前臂自体内瘘是主要通路。图谱和 context 证据提示血管通路与透析并发症相关，透前应关注震颤、杂音、穿刺点出血/感染和血流问题。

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
**检索问题：** 低分子量肝素钠抗凝在 PubMed 图谱中有哪些可用证据，哪些必须依赖说明书/本地规范？

**证据强度：** insufficient；召回边 0 条，其中 core 0 条，supporting 0 条。

**透析前辅助解读：**
- 当前低分子量肝素钠 2000 IU 用于透析抗凝。PubMed 图谱对具体剂量适宜性支持不足，应结合凝血、出血风险、透析器凝血和说明书/本地规范判断。

**证据路径：**
- 未召回低分子量肝素钠透析抗凝剂量相关的可靠主图边；本系统已避免用肝素涂层导管或病例报道等间接证据替代说明书证据。

**证据使用警告：**
- 剂量/处方适宜性需要说明书、指南或本地透析规范；PubMed 图谱不能单独判断。
- 当前 curated PubMed 图谱未召回低分子量肝素钠透析抗凝剂量的直接证据；已过滤肝素涂层导管等间接证据。


## Context-only 补充证据
- dialysis ASSOCIATED_WITH vascular access (pmid_count=1, score=3.0200)：INTRODUCTION: The prevalence of end-stage renal disease (ESRD) has increased since 2001 (808,536 people in 2021 versus 409,226 in 2001).1 About 14% of the United States population...
- hemoglobin BIOMARKER_OF anemia (pmid_count=1, score=2.4575)：Recently, mean corpuscular hemoglobin (MCH) has gained attention as an indicator for improving anemia care.
- hemoglobin BIOMARKER_OF renal anemia (pmid_count=1, score=2.3375)：Hemoglobin (Hb) is currently used as the primary biomarker for renal anemia management.
- hypertension ASSOCIATED_WITH myocardial infarction (pmid_count=1, score=2.0200)：The presence of COPD in patients with hypertension, regardless of gender and age, was statistically significantly associated with higher odds of having coronary artery disease [od...
- end-stage renal disease PREDICTS survival (pmid_count=1, score=1.9375)：AIMS: The NULL-PLEASE score (Non-shockable rhythm, Unwitnessed arrest, Long no-flow or Long low-flow period, blood pH <7.2, Lactate >7.0 mmol/L, End-stage renal disease on dialysi...
- dialysate INCREASES_RISK_OF heart failure (pmid_count=1, score=1.8175)：Cumulative exposure (in month) to dialysate sodium ��138 mmol/l was associated with an elevated risk of death from heart failure (HR peaking at 6.0, 95%CI: 1.9-18.3) and a moderat...
- hypotension INCREASES_RISK_OF end-stage renal disease (pmid_count=1, score=1.8125)：In ESRD, ARNi was linked to significant LVEF improvement (+4.20%, P < .001) and reduced systolic blood pressure (-7.13 mm Hg, P = .008), without increased risk of hyperkalemia or ...
- dialysis ASSOCIATED_WITH kidney replacement therapy (pmid_count=1, score=1.7800)：After adjusting for sex, age, ethnicity, KRT start year, residency economic level, insurance type, cancer type, and cancer stage, kidney transplantation was associated with decrea...
- hemodialysis ASSOCIATED_WITH iron (pmid_count=1, score=1.7800)：This narrative review explores the divergent impacts of kidney replacement therapies (KRT)-hemodialysis (HD) and peritoneal dialysis (PD)-on gut microbiota dynamics: HD is associa...
- hemoglobin INCREASES_RISK_OF death (pmid_count=1, score=1.6725)：In fully adjusted models (including hemoglobin), compared to TSAT >30-��40%, time-updated TSAT ��20% was associated with a 2-fold higher risk of the primary outcome (HR 2.13, 95% ...

## 需要补充/复核的信息
- 药物过敏史仍为不详，透析抗凝和其他用药前需补充。
- 透析间期体重增长、近几次透前/透后血压趋势和低血压症状。
- 铁代谢指标：铁蛋白、转铁蛋白饱和度、近期 ESA 调整记录。
- PTH、25-OH 维生素D、钙磷乘积和磷结合剂/活性维D使用情况。
- 内瘘近期震颤/杂音、穿刺困难、渗血、感染、狭窄或血流量记录。
- 抗凝相关：透析器凝血、穿刺点压迫时间、出血史、血小板趋势。
- 糖尿病控制：空腹/餐后血糖、HbA1c、低血糖事件和降糖药清单。

## 使用约束
- `ASSOCIATED_WITH` 只表示相关。
- `CAUSES` 在本系统中是文献抽取候选因果，回答时应降级为“提示风险/可能相关”。
- `supporting` 边不能单独支撑临床建议。
- context-only 证据不能参与路径推理，只能作为解释、提示或证据不足说明。
- 当前尚未接入药品说明书和指南库，所以不能自动判断低分子量肝素钠 2000 IU、人促红素 5000 IU 或左卡尼汀 1g 的处方适宜性。
