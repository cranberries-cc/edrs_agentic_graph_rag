# Graph RAG Evidence Pack

## 输入病例/查询
# 患者A透析前诊疗资料与处方总结

数据来源：`患者A-温江中心(1).xlsx`

说明：本总结以最新一次病程记录 `2026-02-11` 为单次透析场景；长期诊断和固定透析方案参考 `2026-01-30` 阶段小结。结构化“治疗记录单/医嘱”最新到 `2025-12-31`，但“病历-病程”更新到 `2026-02-11`。

## 一、透析前医生需要掌握的资料

| 类别 | 资料 |
|---|---|
| 基本信息 | 患者A，女，79岁；药物过敏史：不详 |
| 长期诊断 | 慢性肾功能不全/尿毒症期、慢性肾脏病贫血、肾性高血压、血液透析状态、左前臂动静脉内瘘成形术后、2型糖尿病 |
| 透析背景 | 维持性血液透析；透析频率：每周3次；每次4小时 |
| 血管通路 | 左前臂动静脉内瘘/自体内瘘 |
| 干体重/尿量 | 干体重 58.5 kg；阶段小结记尿量 100 ml，病程中也有“无尿”记录，需临床复核 |
| 近期化验 | 2026-02-06：WBC 6.08 x10^9/L，HGB 100 g/L，PLT 259 x10^9/L；K 4.30 mmol/L，Ca 2.27 mmol/L，Pi 1.81 mmol/L |
| 本次透析前状态 | 2026-02-11：体温 36.0℃，透前血压 153/85 mmHg，脉率 74 次/分，神志清，查体配合，透前体重 59.5 kg |
| 重点判断 | 容量负荷/脱水量、血压控制、贫血治疗、钾钙磷状态、内瘘保护、抗凝剂量是否合适 |

## 二、医生最终诊断

- 慢性肾功能不全（尿毒症期）
- 慢性肾脏病贫血
- 肾性高血压
- 血液透析状态
- 左前臂动静脉内瘘成形术后
- 2型糖尿病

## 三、透析处方

| 项目 | 处方/记录 |
|---|---|
| 治疗方式 | 血液透析 HD |
| 频率 | 每周3次 |
| 时间 | 240 min / 4小时 |
| 透析器 | HF16 空心纤维透析器 |
| 透析液 | K 2.0 mmol/L，Ca 1.5 mmol/L，碳酸氢根 30 mmol/L |
| 透析液流量 | 500 ml/min |
| 电导度 | 13.8 ms/cm |
| 温度 | 36.5℃ |
| 抗凝 | 低分子量肝素钠注射液 2000 IU |
| 本次脱水 | 设置脱水量 1200 ml |
| 本次体重变化 | 透前 59.5 kg，透后 58.4 kg |
| 透后生命体征 | 血压 123/87 mmHg，心率 74 次/分 |
| 透析过程 | 顺利，安全下机 |

## 四、用药医嘱

| 药品/项目 | 剂量 | 用法 | 作用场景 |
|---|---:|---|---|
| 低分子量肝素钠注射液 | 2000 IU | 静脉注射 | 透析抗凝 |
| 0.9%氯化钠注射液 + 左卡尼汀注射液 | 10 ml + 5 ml（1g） | 静脉注射 | 透析后/医嘱给药 |
| 人促红素注射液 | 5000 IU | 皮下注射 | 肾性贫血治疗 |
| 0.9%氯化钠注射液 | 1500 ml | 冲管 | 预冲/冲管/回血相关 |
| 血液透析 HD | 1次 | 治疗 | 本次透析治疗 |

## 五、临床关注点

- 本次透析前血压偏高，需要结合容量状态、降压药使用和透析间期体重增长判断。
- 近期血红蛋白 100 g/L，仍需继续贫血管理，并结合铁代谢指标调整治疗。
- 血钾、血钙基本正常，血磷仍需关注，继续低钾低磷饮食和钙磷代谢管理。
- 左前臂内瘘为主要血管通路，需持续保护，避免挤压、负重和穿刺相关问题。
- 抗凝剂量为低分子量肝素钠 2000 IU，后续应结合透析器凝血情况和出血风险动态调整。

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

## 检索策略
- 使用 curated PubMed 主图：`09_curated_pubmed_graph_edges_esrd.csv`
- 先召回病例实体的一跳边，再补充病例实体邻域内部的两跳边。
- `core` 优先于 `supporting`，同时按 predicate 临床价值、graph weight、PMID 数排序。
- `context-only` 只作为证据池，不参与路径推理。

## 风险/预后相关图谱边
| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |
|---|---|---|---|---:|---:|---:|---:|
| chronic kidney disease | INCREASES_RISK_OF | complications | core | 0.960 | 10 | 0.944 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | complications | core | 0.935 | 11 | 0.901 | 1 |
| chronic kidney disease | INCREASES_RISK_OF | mortality | core | 0.930 | 37 | 0.844 | 1 |
| chronic kidney disease | INCREASES_RISK_OF | death | core | 0.930 | 17 | 0.845 | 1 |
| chronic kidney disease | INCREASES_RISK_OF | cardiovascular events | core | 0.898 | 9 | 0.879 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | mortality | core | 0.897 | 10 | 0.804 | 1 |
| obesity | INCREASES_RISK_OF | chronic kidney disease | core | 0.892 | 9 | 0.850 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | death | core | 0.876 | 8 | 0.867 | 1 |
| type 2 diabetes mellitus | INCREASES_RISK_OF | complications | core | 0.805 | 5 | 0.920 | 1 |
| infection | INCREASES_RISK_OF | end-stage renal disease | core | 0.798 | 5 | 0.906 | 1 |
| chronic kidney disease | INCREASES_RISK_OF | major adverse cardiovascular events | core | 0.763 | 5 | 0.802 | 1 |
| BMI | INCREASES_RISK_OF | hypertension | core | 0.741 | 3 | 0.910 | 1 |
| blood pressure | INCREASES_RISK_OF | chronic kidney disease | core | 0.727 | 3 | 0.943 | 1 |
| BMI | INCREASES_RISK_OF | chronic kidney disease | core | 0.724 | 3 | 0.937 | 1 |
| eGFR | INCREASES_RISK_OF | end-stage renal disease | core | 0.723 | 3 | 0.900 | 1 |
| eGFR | INCREASES_RISK_OF | chronic kidney disease | core | 0.722 | 4 | 0.825 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | major adverse cardiovascular events | core | 0.722 | 3 | 0.915 | 1 |
| hypertension | INCREASES_RISK_OF | mortality | core | 0.719 | 3 | 0.927 | 1 |
## 治疗/干预相关图谱边
| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |
|---|---|---|---|---:|---:|---:|---:|
| kidney transplantation | TREATS | end-stage renal disease | core | 0.950 | 10 | 0.950 | 1 |
| peritoneal dialysis | TREATS | end-stage renal disease | core | 0.950 | 10 | 0.950 | 1 |
| renal replacement therapy | TREATS | end-stage renal disease | core | 0.949 | 11 | 0.932 | 1 |
| hemodialysis | TREATS | end-stage renal disease | core | 0.946 | 29 | 0.881 | 1 |
| dialysis | TREATS | chronic kidney disease | core | 0.935 | 10 | 0.878 | 1 |
| end-stage renal disease | REQUIRES | maintenance hemodialysis | core | 0.955 | 26 | 0.900 | 1 |
| renal failure | REQUIRES | dialysis | core | 0.955 | 12 | 0.900 | 1 |
| end-stage renal disease | REQUIRES | hemodialysis | core | 0.954 | 93 | 0.898 | 1 |
| chronic kidney disease | REQUIRES | hemodialysis | core | 0.954 | 36 | 0.897 | 1 |
| end-stage renal disease | REQUIRES | kidney transplantation | core | 0.954 | 26 | 0.900 | 1 |
| acute kidney injury | REQUIRES | dialysis | core | 0.954 | 25 | 0.897 | 1 |
| kidney failure | REQUIRES | dialysis | core | 0.954 | 20 | 0.897 | 1 |
| end-stage renal disease | REQUIRES | dialysis | core | 0.953 | 50 | 0.895 | 1 |
| end-stage renal disease | REQUIRES | peritoneal dialysis | core | 0.952 | 18 | 0.900 | 1 |
| chronic kidney disease | REQUIRES | dialysis | core | 0.950 | 39 | 0.889 | 1 |
| dialysis | TREATS | end-stage renal disease | core | 0.909 | 12 | 0.850 | 1 |
| chronic kidney disease | REQUIRES | renal replacement therapy | core | 0.948 | 13 | 0.895 | 1 |
| chronic kidney disease | REQUIRES | kidney replacement therapy | core | 0.939 | 12 | 0.874 | 1 |
## 指标/实验室相关图谱边
| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |
|---|---|---|---|---:|---:|---:|---:|
| eGFR | ASSOCIATED_WITH | chronic kidney disease | core | 0.919 | 9 | 0.910 | 1 |
| UACR | BIOMARKER_OF | chronic kidney disease | core | 0.700 | 2 | 0.950 | 1 |
| eGFR | BIOMARKER_OF | chronic kidney disease | core | 0.700 | 2 | 0.950 | 1 |
| eGFR | ASSOCIATED_WITH | diabetes | core | 0.862 | 6 | 0.932 | 1 |
| eGFR | ASSOCIATED_WITH | hypertension | core | 0.855 | 6 | 0.936 | 1 |
| sodium | ASSOCIATED_WITH | chronic kidney disease | core | 0.806 | 5 | 0.922 | 1 |
| hemoglobin | ASSOCIATED_WITH | survival | core | 0.776 | 4 | 0.945 | 1 |
| eGFR | ASSOCIATED_WITH | end-stage renal disease | core | 0.767 | 4 | 0.950 | 1 |
| BMI | ASSOCIATED_WITH | chronic kidney disease | core | 0.761 | 3 | 0.930 | 1 |
| ferritin | ASSOCIATED_WITH | chronic kidney disease | core | 0.755 | 3 | 0.917 | 1 |
| proteinuria | ASSOCIATED_WITH | end-stage renal disease | core | 0.752 | 3 | 0.950 | 1 |
| BMI | ASSOCIATED_WITH | hypertension | core | 0.748 | 3 | 0.926 | 1 |
| albumin | ASSOCIATED_WITH | hemodialysis | core | 0.730 | 3 | 0.950 | 1 |
| creatinine | ASSOCIATED_WITH | chronic kidney disease | core | 0.730 | 3 | 0.950 | 1 |
| creatinine | ASSOCIATED_WITH | end-stage renal disease | core | 0.727 | 3 | 0.950 | 1 |
| eGFR | ASSOCIATED_WITH | anemia | core | 0.727 | 3 | 0.943 | 1 |
| hemoglobin | ASSOCIATED_WITH | anemia | core | 0.724 | 3 | 0.937 | 1 |
| albumin | ASSOCIATED_WITH | maintenance hemodialysis | core | 0.719 | 3 | 0.927 | 1 |
## 其他关联图谱边
| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |
|---|---|---|---|---:|---:|---:|---:|
| dialysis | ASSOCIATED_WITH | mortality | core | 0.976 | 23 | 0.947 | 1 |
| hemodialysis | ASSOCIATED_WITH | mortality | core | 0.974 | 26 | 0.942 | 1 |
| chronic kidney disease | ASSOCIATED_WITH | complications | core | 0.970 | 16 | 0.933 | 1 |
| chronic kidney disease | ASSOCIATED_WITH | mortality | core | 0.969 | 60 | 0.931 | 1 |
| end-stage renal disease | ASSOCIATED_WITH | mortality | core | 0.968 | 20 | 0.933 | 1 |
| dialysis | ASSOCIATED_WITH | hemodialysis | core | 0.968 | 15 | 0.929 | 1 |
| chronic kidney disease | ASSOCIATED_WITH | kidney failure | core | 0.964 | 12 | 0.921 | 1 |
| dialysis | ASSOCIATED_WITH | survival | core | 0.961 | 11 | 0.947 | 1 |
| all-cause mortality | ASSOCIATED_WITH | chronic kidney disease | core | 0.959 | 15 | 0.909 | 1 |
| acute kidney injury | ASSOCIATED_WITH | chronic kidney disease | core | 0.959 | 14 | 0.919 | 1 |
| chronic kidney disease | ASSOCIATED_WITH | diabetes | core | 0.958 | 13 | 0.928 | 1 |
| diabetes | ASSOCIATED_WITH | mortality | core | 0.957 | 12 | 0.938 | 1 |
| cardiovascular disease | ASSOCIATED_WITH | chronic kidney disease | core | 0.955 | 12 | 0.933 | 1 |
| dialysis | ASSOCIATED_WITH | death | core | 0.954 | 11 | 0.930 | 1 |

## Context-only 证据池补充
- dialysis ASSOCIATED_WITH vascular access (score=3.0200, pmid_count=1): INTRODUCTION: The prevalence of end-stage renal disease (ESRD) has increased since 2001 (808,536 people in 2021 versus 409,226 in 2001).1 About 14% of the United States population has a decreased glomerular filtration rate (GFR), and the overall presence of ESRD in the population as of 2021 was 2,219 per million population.1 As of 2021, 87.7% of patients receiving dialysis were on hemodialysis.2 Around 60% of dialysis patients use a fistula for access.3 Patients with ESRD have a high emergency department utilization rate, and emergencies related to dialysis include hyperkalemia, volume overload, bleeding at the dialysis site, infection, aneurysm, and pseudoaneurysm .4-9 It is important for emergency medicine (EM) physicians to be able to intervene quickly on life-threatening complications related to dialysis, including vascular access hemorrhage.
- hemoglobin BIOMARKER_OF anemia (score=2.4575, pmid_count=1): Recently, mean corpuscular hemoglobin (MCH) has gained attention as an indicator for improving anemia care.
- hemoglobin BIOMARKER_OF renal anemia (score=2.3375, pmid_count=1): Hemoglobin (Hb) is currently used as the primary biomarker for renal anemia management.
- hypertension ASSOCIATED_WITH myocardial infarction (score=2.0200, pmid_count=1): The presence of COPD in patients with hypertension, regardless of gender and age, was statistically significantly associated with higher odds of having coronary artery disease [odds ratio (OR) 2.21, 95% confidence interval (CI) 2.06-2.38; p<0.001], a history of myocardial infarction (OR 1.73, 95% CI 1.59-1.87; p<0.001), chronic heart failure (OR 1.95, 95% CI 1.82-2.1; p<0.001), a history of acute cerebrovascular accident (OR 1.25, 95% CI 1.07-1.46; p=0.004), transient ischemic attack (OR 2.9, 95% CI 2.31-3.59; p<0.001), atrial fibrillation (OR 1.68, 95% CI 1.45-1.93; p<0.001).
- end-stage renal disease PREDICTS survival (score=1.9375, pmid_count=1): AIMS: The NULL-PLEASE score (Non-shockable rhythm, Unwitnessed arrest, Long no-flow or Long low-flow period, blood pH <7.2, Lactate >7.0 mmol/L, End-stage renal disease on dialysis, Age ��85 years, Still resuscitation, and Extracardiac cause) was developed to predict survival in out-of-hospital cardiac arrest (OHCA) patients.
- dialysate INCREASES_RISK_OF heart failure (score=1.8175, pmid_count=1): Cumulative exposure (in month) to dialysate sodium ��138 mmol/l was associated with an elevated risk of death from heart failure (HR peaking at 6.0, 95%CI: 1.9-18.3) and a moderate increase in sudden cardiac death (HR peaking at 2.7, 95%CI: 1.3-5.6).
- hypotension INCREASES_RISK_OF end-stage renal disease (score=1.8125, pmid_count=1): In ESRD, ARNi was linked to significant LVEF improvement (+4.20%, P < .001) and reduced systolic blood pressure (-7.13 mm Hg, P = .008), without increased risk of hyperkalemia or hypotension.
- dialysis ASSOCIATED_WITH kidney replacement therapy (score=1.7800, pmid_count=1): After adjusting for sex, age, ethnicity, KRT start year, residency economic level, insurance type, cancer type, and cancer stage, kidney transplantation was associated with decreased overall mortality (hazard ratio [HR] = 0.542, 95% CI: 0.338-0.871, P = 0.011) compared with dialysis.
- hemodialysis ASSOCIATED_WITH iron (score=1.7800, pmid_count=1): This narrative review explores the divergent impacts of kidney replacement therapies (KRT)-hemodialysis (HD) and peritoneal dialysis (PD)-on gut microbiota dynamics: HD is associated with Firmicutes and Proteobacteria enrichment, reduced butyrate-producing taxa (eg, Faecalibacterium, Roseburia), and systemic microbial translocation; whereas PD-driven glucose absorption and iron supplementation foster pathogenic proliferation (eg, Enterobacteriaceae) and impair short-chain fatty acid (SCFA) metabolism.
- hemoglobin INCREASES_RISK_OF death (score=1.6725, pmid_count=1): In fully adjusted models (including hemoglobin), compared to TSAT >30-��40%, time-updated TSAT ��20% was associated with a 2-fold higher risk of the primary outcome (HR 2.13, 95% CI 1.62-2.80), with similar associations observed for HFH (HR 1.97, 95% CI 1.40-2.79) and for cardiovascular death (HR 2.19, 95% CI 1.45-3.29), as well as all-cause mortality (HR 1.60, 95% CI 1.25-2.03).
- creatinine ASSOCIATED_WITH dialysis (score=1.6600, pmid_count=1): In the multivariable Cox regression analysis, pre-dialysis MSW support (hazard ratio 0.58, 95% confidence interval 0.34-0.98, p = 0.04) was associated with lower patient mortality in addition to age, male sex, serum albumin levels 1 month before hemodialysis initiation, and serum creatinine levels 1 month before hemodialysis initiation.
- diabetes ASSOCIATED_WITH endothelial dysfunction (score=1.6600, pmid_count=1): Some of the main pathophysiological mechanisms for each phenotype of primary HFpEF are as follows: arterial hypertension, which promotes left ventricular hypertrophy and fibrosis; obesity, which contributes through systemic inflammation and metabolic dysregulation; aging, which leads to ventricular-vascular stiffening; gender differences, with women experiencing changes due to smaller heart size and hormonal shifts; ID, which affects mitochondrial function; CAD, which impairs myocardial blood flow; diabetes, which is associated with hyperglycemia, lipotoxicity, insulin resistance, and microvascular rarefaction; CKD, which leads to hypertension, metabolic disturbance, systemic inflammation, and endothelial dysfunction; sleep apnea, which induces cardiac changes through pressure swings and hypoxia; and chronotropic incompetence, which is due to reduced cardiac ��-receptor responsiveness.

## 建议补充的信息
- 近期血钾、钙磷、PTH、白蛋白、Hb、eGFR/肌酐趋势
- 透析处方：频率、时长、超滤量、透析液钾/钙浓度
- 完整用药清单、剂量、给药时间与透析日安排
- 抗凝适应证、出血史、血栓史、血管通路类型和近期通路问题
- 近期感染、住院、心衰加重、低血压或高钾事件

## 给后续 LLM Agent 的安全约束
- 不把 `ASSOCIATED_WITH` 表述为因果。
- `CAUSES` 在 PubMed 抽取图中只作为文献因果表述候选，回答时优先表述为“提示风险/可能相关”，除非有说明书或指南支持。
- `supporting` 边只能作为弱证据，不能单独支撑临床建议。
- context-only 证据只能用于解释或提示证据不足，不能参与主图路径推理。
