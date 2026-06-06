# Graph RAG Evidence Pack

## 输入病例/查询
患者，男，68岁，终末期肾病，维持性血液透析3年，每周3次。
合并2型糖尿病、高血压、房颤和心力衰竭。
近期血钾5.8 mmol/L，Hb 90 g/L，白蛋白32 g/L，肌酐升高。
当前用药包括阿哌沙班和降压药。希望评估透析相关风险、用药风险、并发症和需要补充的检查信息。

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

## 检索策略
- 使用 curated PubMed 主图：`09_curated_pubmed_graph_edges_esrd.csv`
- 先召回病例实体的一跳边，再补充病例实体邻域内部的两跳边。
- `core` 优先于 `supporting`，同时按 predicate 临床价值、graph weight、PMID 数排序。
- `context-only` 只作为证据池，不参与路径推理。

## 风险/预后相关图谱边
| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |
|---|---|---|---|---:|---:|---:|---:|
| end-stage renal disease | INCREASES_RISK_OF | complications | core | 0.935 | 11 | 0.901 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | mortality | core | 0.897 | 10 | 0.804 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | death | core | 0.876 | 8 | 0.867 | 1 |
| heart failure | INCREASES_RISK_OF | mortality | core | 0.869 | 8 | 0.819 | 1 |
| eGFR | INCREASES_RISK_OF | heart failure | core | 0.833 | 5 | 0.936 | 1 |
| type 2 diabetes mellitus | INCREASES_RISK_OF | complications | core | 0.805 | 5 | 0.920 | 1 |
| infection | INCREASES_RISK_OF | end-stage renal disease | core | 0.798 | 5 | 0.906 | 1 |
| heart failure | INCREASES_RISK_OF | readmission | core | 0.763 | 4 | 0.886 | 1 |
| BMI | INCREASES_RISK_OF | hypertension | core | 0.741 | 3 | 0.910 | 1 |
| heart failure | INCREASES_RISK_OF | major adverse cardiovascular events | core | 0.737 | 3 | 0.900 | 1 |
| atrial fibrillation | INCREASES_RISK_OF | mortality | core | 0.730 | 3 | 0.915 | 1 |
| eGFR | INCREASES_RISK_OF | end-stage renal disease | core | 0.723 | 3 | 0.900 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | major adverse cardiovascular events | core | 0.722 | 3 | 0.915 | 1 |
| hypertension | INCREASES_RISK_OF | mortality | core | 0.719 | 3 | 0.927 | 1 |
| atrial fibrillation | INCREASES_RISK_OF | death | core | 0.700 | 3 | 0.867 | 1 |
| eGFR | INCREASES_RISK_OF | diabetes | core | 0.700 | 2 | 0.943 | 1 |
| end-stage renal disease | INCREASES_RISK_OF | all-cause mortality | core | 0.700 | 2 | 0.867 | 1 |
| infection | INCREASES_RISK_OF | heart failure | core | 0.700 | 2 | 0.817 | 1 |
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
| end-stage renal disease | REQUIRES | arteriovenous fistula | core | 0.937 | 12 | 0.900 | 1 |
| kidney failure | REQUIRES | hemodialysis | core | 0.934 | 10 | 0.900 | 1 |
## 指标/实验室相关图谱边
| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |
|---|---|---|---|---:|---:|---:|---:|
| albumin | ASSOCIATED_WITH | mortality | core | 0.904 | 8 | 0.945 | 1 |
| creatinine | ASSOCIATED_WITH | eGFR | core | 0.897 | 8 | 0.911 | 1 |
| eGFR | ASSOCIATED_WITH | diabetes | core | 0.862 | 6 | 0.932 | 1 |
| eGFR | ASSOCIATED_WITH | hypertension | core | 0.855 | 6 | 0.936 | 1 |
| creatinine | ASSOCIATED_WITH | mortality | core | 0.816 | 5 | 0.946 | 1 |
| eGFR | ASSOCIATED_WITH | heart failure | core | 0.811 | 5 | 0.934 | 1 |
| albumin | ASSOCIATED_WITH | death | core | 0.776 | 4 | 0.945 | 1 |
| creatinine | ASSOCIATED_WITH | death | core | 0.774 | 4 | 0.940 | 1 |
| Hb | ASSOCIATED_WITH | mortality | core | 0.770 | 3 | 0.950 | 1 |
| eGFR | ASSOCIATED_WITH | end-stage renal disease | core | 0.767 | 4 | 0.950 | 1 |
| proteinuria | ASSOCIATED_WITH | end-stage renal disease | core | 0.752 | 3 | 0.950 | 1 |
| BMI | ASSOCIATED_WITH | hypertension | core | 0.748 | 3 | 0.926 | 1 |
| albumin | ASSOCIATED_WITH | creatinine | core | 0.746 | 4 | 0.878 | 1 |
| albumin | ASSOCIATED_WITH | hemodialysis | core | 0.730 | 3 | 0.950 | 1 |
| creatinine | ASSOCIATED_WITH | chronic kidney disease | core | 0.730 | 3 | 0.950 | 1 |
| albumin | ASSOCIATED_WITH | survival | core | 0.727 | 3 | 0.943 | 1 |
| creatinine | ASSOCIATED_WITH | end-stage renal disease | core | 0.727 | 3 | 0.950 | 1 |
| creatinine | ASSOCIATED_WITH | acute kidney injury | core | 0.724 | 3 | 0.937 | 1 |
## 其他关联图谱边
| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |
|---|---|---|---|---:|---:|---:|---:|
| dialysis | ASSOCIATED_WITH | mortality | core | 0.976 | 23 | 0.947 | 1 |
| hemodialysis | ASSOCIATED_WITH | mortality | core | 0.974 | 26 | 0.942 | 1 |
| end-stage renal disease | ASSOCIATED_WITH | mortality | core | 0.968 | 20 | 0.933 | 1 |
| dialysis | ASSOCIATED_WITH | hemodialysis | core | 0.968 | 15 | 0.929 | 1 |
| heart failure | ASSOCIATED_WITH | mortality | core | 0.964 | 14 | 0.921 | 1 |
| dialysis | ASSOCIATED_WITH | survival | core | 0.961 | 11 | 0.947 | 1 |
| chronic kidney disease | ASSOCIATED_WITH | diabetes | core | 0.958 | 13 | 0.928 | 1 |
| diabetes | ASSOCIATED_WITH | mortality | core | 0.957 | 12 | 0.938 | 1 |
| dialysis | ASSOCIATED_WITH | death | core | 0.954 | 11 | 0.930 | 1 |
| chronic kidney disease | ASSOCIATED_WITH | hypertension | core | 0.952 | 12 | 0.927 | 1 |
| chronic kidney disease | ASSOCIATED_WITH | heart failure | core | 0.948 | 11 | 0.931 | 1 |
| hemodialysis | REGULATES | chronic kidney disease | core | 0.860 | 6 | 0.947 | 1 |
| dialysis | ASSOCIATED_WITH | acute kidney injury | core | 0.928 | 9 | 0.946 | 1 |
| hemodialysis | ASSOCIATED_WITH | peritoneal dialysis | core | 0.924 | 9 | 0.921 | 1 |

## Context-only 证据池补充
- creatinine ASSOCIATED_WITH dialysis (score=2.3000, pmid_count=1): In the multivariable Cox regression analysis, pre-dialysis MSW support (hazard ratio 0.58, 95% confidence interval 0.34-0.98, p = 0.04) was associated with lower patient mortality in addition to age, male sex, serum albumin levels 1 month before hemodialysis initiation, and serum creatinine levels 1 month before hemodialysis initiation.
- end-stage renal disease PREDICTS survival (score=1.4575, pmid_count=1): AIMS: The NULL-PLEASE score (Non-shockable rhythm, Unwitnessed arrest, Long no-flow or Long low-flow period, blood pH <7.2, Lactate >7.0 mmol/L, End-stage renal disease on dialysis, Age ��85 years, Still resuscitation, and Extracardiac cause) was developed to predict survival in out-of-hospital cardiac arrest (OHCA) patients.
- Hb BIOMARKER_OF acute kidney injury (score=1.4575, pmid_count=1): INTRODUCTION: The hemoglobin/red blood cell distribution width (Hb/RDW) ratio has emerged as a potential biomarker for acute kidney injury (AKI), particularly in patients with cardiovascular conditions.
- Hb BIOMARKER_OF renal anemia (score=1.4575, pmid_count=1): Hemoglobin (Hb) is currently used as the primary biomarker for renal anemia management.
- Hb INCREASES_RISK_OF mortality (score=1.4575, pmid_count=1): In patients with HbA1c < 5% and 5 - 5.9%, lower Hb levels (< 11 g/dL) were associated with a higher risk of mortality (p for trend < 0.05).
- dialysate INCREASES_RISK_OF heart failure (score=1.4575, pmid_count=1): Cumulative exposure (in month) to dialysate sodium ��138 mmol/l was associated with an elevated risk of death from heart failure (HR peaking at 6.0, 95%CI: 1.9-18.3) and a moderate increase in sudden cardiac death (HR peaking at 2.7, 95%CI: 1.3-5.6).
- atrial fibrillation PREDICTS rehospitalization (score=1.3375, pmid_count=1): CONCLUSION: Atrial fibrillation independently predicts long-term heart failure-related rehospitalization after coronary angiography, highest in permanent followed by persistent atrial fibrillation.
- hypertension INCREASES_RISK_OF all-cause mortality (score=1.3375, pmid_count=1): Young-Onset Hypertension Confers Higher Risk of Cardiovascular Disease, Kidney Disease, and All-Cause Mortality in Individuals With Type 2 Diabetes: A Propensity Score-Matched Cohort Analysis..
- hypertension INCREASES_RISK_OF death (score=1.3375, pmid_count=1): Hypertension is the single most important modifiable risk factor for preventable disability and death worldwide and disproportionately affects socially disadvantaged populations.
- IL-6 PREDICTS heart failure (score=1.3375, pmid_count=1): Simultaneously, elevated IL-6 levels predict adverse outcomes in acute coronary syndromes and heart failure.
- male sex INCREASES_RISK_OF diabetes (score=1.3375, pmid_count=1): Male sex was shown to be a risk factor for both endpoints, diabetes mellitus for the mortality endpoint and diuretic use for the major clinical event endpoints.
- obesity INCREASES_RISK_OF end-stage renal disease (score=1.3375, pmid_count=1): Obesity is a major risk factor for chronic kidney disease (CKD) and end-stage renal disease (ESRD), largely mediated by renal lipotoxicity, oxidative stress, and mitochondrial dysfunction.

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
