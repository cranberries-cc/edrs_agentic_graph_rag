# 当前病例 Clinical Decision Board

- 输入病例：`10_demo_patient_case.txt`
- PubMed 实体数：14
- PDF 实体数：9

## 临床问题清单
| 临床问题 | 患者事实 | Agent 判断 | 证据来源 | 缺失信息 | 风险级别 |
|---|---|---|---|---|---|
| 容量/血压与透析处方 | 病例未提供完整透析处方/容量数据 | 需要结合连续血压、透析间期体重和症状判断容量/脱水策略；当前证据不能单独决定处方调整。 | PubMed 11 条(core 11)；PDF 8 条(guideline_consensus:5/guideline_plus_label:3) | 透析间期体重增长；血压趋势；低血压症状；干体重 | 中 |
| 贫血与 ESA/铁代谢 | Hb/HGB 90 g/L | 存在贫血管理关注点；PDF/指南可支持 Hb 监测和 ESA 相关证据，但剂量调整需铁代谢、Hb 趋势和本地规范。 | PubMed 1 条(core 1)；PDF 8 条(guideline_consensus:7/guideline_plus_label:1) | 铁蛋白；转铁蛋白饱和度；ESA；Hb 趋势 | 中 |
| 钾钙磷与 CKD-MBD | K 5.8 mmol/L | 钾钙磷/CKD-MBD 需要结合本例化验、PTH、25-OH 维生素D和用药清单；图谱证据只做风险和监测提示。 | PubMed 2 条(core 2)；PDF 8 条(guideline_plus_label:6/drug_label:2) | PTH；25-OH；钙磷乘积；磷结合剂；活性维D | 中 |
| 血管通路/内瘘 | 病例未提供明确血管通路类型/检查记录 | 血管通路证据较多，适合作为透前检查清单提示；仍需现场通路体征和穿刺/血流记录。 | PubMed 2 条(core 2)；PDF 8 条(guideline_consensus:8) | 震颤；杂音；穿刺；渗血；感染；狭窄；血流量 | 中 |
| 抗凝与用药安全 | 阿哌沙班 | 存在抗凝/用药安全关注点；当前图谱不能自动判断具体剂量适宜性，必须回到原说明书、指南和本地规范。 | 未召回足够证据 | 过敏史；透析器凝血；出血史；血小板；压迫时间 | 高 |
| 糖尿病/合并症风险 | 2型糖尿病；高血压；房颤；心力衰竭 | 糖尿病/高血压/心血管合并症用于总体风险分层；不能据此直接推断个体预后或调整用药。 | PubMed 8 条(core 8)；PDF 8 条(guideline_consensus:6/guideline_plus_label:2) | HbA1c；血糖；低血糖；降糖药 | 中 |

## 证据对齐
### 容量/血压与透析处方
- 任务：`dialysis_prescription`
- PubMed / core / REQUIRES：end-stage renal disease REQUIRES maintenance hemodialysis。证据：METHODS: Using the database of Hemodialysis Center in Taizhou Second People's Hospital, 268 ESRD patients undergoing maintenance hemodialysis (MHD) f...
- PubMed / core / REQUIRES：renal failure REQUIRES dialysis。证据：It is the most common inherited cause of end-stage renal failure, with more than 50% of patients requiring dialysis by the age of 60 years.
- guideline consensus / core / treatment_or_indication：维持性血液透析 TREATS 高血压。证据：2015 年 《 中国血液透析充分性临床实践指南 》 提出维持性血液透析患者高血压控制的靶目标 ： 透析前收缩压＜ 160 mmHg 。
- guideline consensus / supporting / treatment_or_indication：血液透析 TREATS 高血压。证据：来自接受阿替洛尔和赖诺普利治疗的血液透析患者高血压 ( hemodialysis pa - tients treated with Atenolol and Lisinopril ， HDPAL) 研究表明 ： 将家庭收缩压降低到 140 mmHg •• 567 。

### 贫血与 ESA/铁代谢
- 任务：`anemia`
- PubMed / core / ASSOCIATED_WITH：Hb ASSOCIATED_WITH mortality。证据：Lower Hb levels were significantly associated with increased mortality risk (p for trend < 0.01).
- guideline plus label / core / monitoring_requirement：慢性肾脏病 REQUIRES 血红蛋白。证据：TREAT 研究是 1 项多中心 、 随机 、 对照试验 ， 涉及 4038 例中度贫血的糖尿病 CKD 患者 ， 试验组应用达依泊汀 - α ， 治疗目标 Hb 水平为 130 g/L ， 对照组为安慰剂 ， Hb 目标值为 90 g/L ， 结果未能显示目标 Hb 水平为 130 g/L 对心...
- guideline consensus / core / lab_effect：促红细胞生成素 IMPROVES 血红蛋白。证据：2021 年 《 中国肾性贫血诊治临床实践指南 》 中推荐 ： 高剂量 ESAs 增加心血管事件 、 死亡及肿瘤复发风险 ， Hb ≥ 90 g/L 合并 HF 的 CKD 患者不建议使用 ESAs 治疗 [ 122 ] 。

### 钾钙磷与 CKD-MBD
- 任务：`electrolyte_ckd_mbd`
- PubMed / core / ASSOCIATED_WITH：potassium ASSOCIATED_WITH chronic kidney disease。证据：BACKGROUND: Lower potassium intake is associated with a higher risk of chronic kidney disease (CKD) in the general population.
- PubMed / core / ASSOCIATED_WITH：hemodialysis ASSOCIATED_WITH phosphate。证据：Conversely, dialysis modality (OL-HDF vs HD) and substitution volume were not significantly associated with phosphate removal.
- guideline plus label / core / monitoring_requirement：高钙血症 REQUIRES 血清钙。证据：因此用中毒剂量的普通维生素 D 代替活性维生素 D 或其类似物时 ，需严密监测血钙 ，慎防高钙血症的发生 。
- drug label / core / treatment_or_indication：血液透析 TREATS 高磷血症。证据：• 在中国血液透析患者中，碳酸司维拉姆与安慰剂的平行试验在一个双盲、安慰剂对照试验中，205名在为期 2周磷结合剂洗脱期后出现高磷血症（血清磷水平> 1.78 mmol/L[5.5mg/dL]）的中国血液透析患者随机接受为期 8周的碳酸司维拉姆 （N=135）或安慰剂（N=70）治疗。

### 血管通路/内瘘
- 任务：`vascular_access`
- PubMed / core / REQUIRES：end-stage renal disease REQUIRES hemodialysis。证据：INTRODUCTION: This meta-analysis seeks to evaluate the efficacy of direct oral anticoagulants (DOACs) versus vitamin K antagonists (VKA) in individua...
- PubMed / core / REQUIRES：end-stage renal disease REQUIRES arteriovenous fistula。证据：METHODS: We included all ESRD patients undergoing first-time AVF creation between March and August 2024 at Haidian Hospital, Beijing (n = 249).
- guideline consensus / supporting / treatment_requirement：内瘘功能不良 REQUIRES 维持性血液透析。证据：② 维持性血液透析患者通路失功 ： 当维持性血液透析患者的自体动静脉内瘘 、 人工血管移植物或隧道式导管不能提供满足透析处方需求的血流量或因感染等原因无法继续使用时 ， 需要建立临时血管通路时
- guideline consensus / supporting / treatment_requirement：内瘘功能不良 REQUIRES 血液透析。证据：② 维持性血液透析患者通路失功 ： 当维持性血液透析患者的自体动静脉内瘘 、 人工血管移植物或隧道式导管不能提供满足透析处方需求的血流量或因感染等原因无法继续使用时 ， 需要建立临时血管通路时

### 抗凝与用药安全
- 任务：`anticoagulation_medication`
- 未召回可展示证据。

### 糖尿病/合并症风险
- 任务：`risk_prognosis`
- PubMed / core / INCREASES_RISK_OF：end-stage renal disease INCREASES_RISK_OF mortality。证据：BACKGROUND: Patients with end-stage renal disease (ESRD) face a significantly elevated risk of cardiovascular morbidity and mortality, with left vent...
- PubMed / core / INCREASES_RISK_OF：type 2 diabetes mellitus INCREASES_RISK_OF complications。证据：BACKGROUND: People living with alcohol use disorder (AUD) who develop type 2 diabetes (T2DM) may be at higher risk of diabetes complications.
- guideline plus label / core / risk_or_complication：慢性肾脏病 CAUSES 心力衰竭。证据：CKD 合并 LVH 的患者发生心力衰竭 (heart failure,HF) 、 心律失常及死亡风险均明显增加 [ 17 - 19 ] 。
- guideline plus label / core / monitoring_requirement：慢性肾脏病 REQUIRES 血红蛋白。证据：TREAT 研究是 1 项多中心 、 随机 、 对照试验 ， 涉及 4038 例中度贫血的糖尿病 CKD 患者 ， 试验组应用达依泊汀 - α ， 治疗目标 Hb 水平为 130 g/L ， 对照组为安慰剂 ， Hb 目标值为 90 g/L ， 结果未能显示目标 Hb 水平为 130 g/L 对心...

## 使用约束
- 本 Board 是证据召回和风险提示，不是医嘱。
- 具体剂量、禁忌、透析相关调整和给药时机必须回到原说明书、指南、本地规范和医生判断。
- ASSOCIATED_WITH 只表示相关，不能表述为因果。
- context-only 证据不能参与路径推理，只能作为解释或证据不足提示。
