# 患者A Clinical Decision Board

- 输入病例：`患者A_透析前诊疗资料与处方总结.md`
- PubMed 实体数：20
- PDF 实体数：17

## 临床问题清单
| 临床问题 | 患者事实 | Agent 判断 | 证据来源 | 缺失信息 | 风险级别 |
|---|---|---|---|---|---|
| 容量/血压与透析处方 | 透前 BP 153/85 mmHg；透后 BP 123/87 mmHg；体重 59.5 -> 58.4 kg；干体重 58.5 kg；设置脱水 1200 ml | 需要结合连续血压、透析间期体重和症状判断容量/脱水策略；当前证据不能单独决定处方调整。 | PubMed 11 条(core 11)；PDF 8 条(guideline_plus_label:4/guideline_consensus:4) | 透析间期体重增长；血压趋势；低血压症状；干体重 | 中 |
| 贫血与 ESA/铁代谢 | Hb/HGB 100 g/L；ESA/促红素用药：人促红素注射液 5000 IU | 存在贫血管理关注点；PDF/指南可支持 Hb 监测和 ESA 相关证据，但剂量调整需铁代谢、Hb 趋势和本地规范。 | PubMed 5 条(core 5)；PDF 8 条(guideline_consensus:6/guideline_plus_label:2) | 铁蛋白；转铁蛋白饱和度；ESA；Hb 趋势 | 中 |
| 钾钙磷与 CKD-MBD | K 4.30 mmol/L；Ca 2.27 mmol/L；Pi 1.81 mmol/L | 钾钙磷/CKD-MBD 需要结合本例化验、PTH、25-OH 维生素D和用药清单；图谱证据只做风险和监测提示。 | PubMed 5 条(core 5)；PDF 8 条(guideline_plus_label:6/guideline_consensus:2) | PTH；25-OH；钙磷乘积；磷结合剂；活性维D | 中 |
| 血管通路/内瘘 | 左前臂动静脉内瘘/自体内瘘 | 血管通路证据较多，适合作为透前检查清单提示；仍需现场通路体征和穿刺/血流记录。 | PubMed 2 条(core 2)；PDF 8 条(guideline_consensus:8) | 震颤；杂音；穿刺；渗血；感染；狭窄；血流量 | 中 |
| 抗凝与用药安全 | 低分子量肝素钠注射液 2000 IU 静脉注射 | 存在抗凝/用药安全关注点；当前图谱不能自动判断具体剂量适宜性，必须回到原说明书、指南和本地规范。 | PDF 7 条(guideline_consensus:7) | 过敏史；透析器凝血；出血史；血小板；压迫时间 | 高 |
| 糖尿病/合并症风险 | 肾性高血压；2型糖尿病 | 糖尿病/高血压/心血管合并症用于总体风险分层；不能据此直接推断个体预后或调整用药。 | PubMed 9 条(core 9)；PDF 8 条(guideline_plus_label:3/guideline_consensus:3/drug_label:2) | HbA1c；血糖；低血糖；降糖药 | 中 |

## 证据对齐
### 容量/血压与透析处方
- 任务：`dialysis_prescription`
- PubMed / core / REQUIRES：end-stage renal disease REQUIRES maintenance hemodialysis。证据：METHODS: Using the database of Hemodialysis Center in Taizhou Second People's Hospital, 268 ESRD patients undergoing maintenance hemodialysis (MHD) f...
- PubMed / core / REQUIRES：renal failure REQUIRES dialysis。证据：It is the most common inherited cause of end-stage renal failure, with more than 50% of patients requiring dialysis by the age of 60 years.
- guideline plus label / core / risk_or_complication：慢性肾脏病 CAUSES 贫血。证据：3 结语在 《 柳叶刀 》 杂志发表的 1990 — 2017 年全球慢性疾病负担系统分析中指出 ， 全球慢性肾脏病负担重 ， 中国罹患人数居全球首位 ， 贫血发生率超过 50 % ， 进入终末期肾脏病的贫血发生率超过 90 % ［ 14 ］ 。
- guideline consensus / core / treatment_or_indication：维持性血液透析 TREATS 高血压。证据：2015 年 《 中国血液透析充分性临床实践指南 》 提出维持性血液透析患者高血压控制的靶目标 ： 透析前收缩压＜ 160 mmHg 。

### 贫血与 ESA/铁代谢
- 任务：`anemia`
- PubMed / core / ASSOCIATED_WITH：hemoglobin ASSOCIATED_WITH survival。证据：Higher hemoglobin is associated with better survival in coronary artery disease, heart failure with reduced ejection fraction, and chronic kidney dis...
- PubMed / core / ASSOCIATED_WITH：eGFR ASSOCIATED_WITH anemia。证据：Severe anemia was associated with worse kidney function (median eGFR 28.9 vs 62.9 mL/min/1.73 m2 for non-anemic, p-value < 0.001) and higher initial ...
- guideline plus label / core / monitoring_requirement：慢性肾脏病 REQUIRES 血红蛋白。证据：TREAT 研究是 1 项多中心 、 随机 、 对照试验 ， 涉及 4038 例中度贫血的糖尿病 CKD 患者 ， 试验组应用达依泊汀 - α ， 治疗目标 Hb 水平为 130 g/L ， 对照组为安慰剂 ， Hb 目标值为 90 g/L ， 结果未能显示目标 Hb 水平为 130 g/L 对心...
- guideline plus label / core / risk_or_complication：慢性肾脏病 CAUSES 贫血。证据：3 结语在 《 柳叶刀 》 杂志发表的 1990 — 2017 年全球慢性疾病负担系统分析中指出 ， 全球慢性肾脏病负担重 ， 中国罹患人数居全球首位 ， 贫血发生率超过 50 % ， 进入终末期肾脏病的贫血发生率超过 90 % ［ 14 ］ 。

### 钾钙磷与 CKD-MBD
- 任务：`electrolyte_ckd_mbd`
- PubMed / core / ASSOCIATED_WITH：phosphate ASSOCIATED_WITH mortality。证据：In subgroup analyses, the lower adopted phosphate range was significantly associated with mortality only in patients <60 years.
- PubMed / core / ASSOCIATED_WITH：potassium ASSOCIATED_WITH chronic kidney disease。证据：BACKGROUND: Lower potassium intake is associated with a higher risk of chronic kidney disease (CKD) in the general population.
- guideline plus label / core / monitoring_requirement：高钙血症 REQUIRES 血清钙。证据：因此用中毒剂量的普通维生素 D 代替活性维生素 D 或其类似物时 ，需严密监测血钙 ，慎防高钙血症的发生 。
- guideline plus label / core / lab_effect：骨化三醇 IMPROVES 血清钙。证据：临床研究显示加用 rhPTH1- 84后，元素钙和骨化三醇用量可显著降低甚至停用 ，血磷水平显著降低， 尿钙水平不增加或维持正常范围

### 血管通路/内瘘
- 任务：`vascular_access`
- PubMed / core / REQUIRES：end-stage renal disease REQUIRES hemodialysis。证据：INTRODUCTION: This meta-analysis seeks to evaluate the efficacy of direct oral anticoagulants (DOACs) versus vitamin K antagonists (VKA) in individua...
- PubMed / core / REQUIRES：end-stage renal disease REQUIRES arteriovenous fistula。证据：METHODS: We included all ESRD patients undergoing first-time AVF creation between March and August 2024 at Haidian Hospital, Beijing (n = 249).
- guideline consensus / core / treatment_or_indication：动静脉内瘘 TREATS 血管通路狭窄。证据：6 AVG 并发症的处理 6 . 1 血管狭窄 [ 1 - 3 , 42 ] AVG 血管狭窄最常发生在静脉吻合口附近及穿刺部位 ， 检查方法同 AVF 。
- guideline consensus / core / treatment_or_indication：动静脉内瘘 TREATS 血栓形成。证据：内瘘重建等 ， 同时应注意治疗 / 去除血栓形成的病因 / 诱因 。

### 抗凝与用药安全
- 任务：`anticoagulation_medication`
- guideline consensus / core / treatment_or_indication：肝素 TREATS 血栓形成。证据：建议治疗前肝素化 ， 阻断血流时间不易过长 ， 以防止新鲜血栓形成 。
- guideline consensus / core / treatment_requirement：血栓形成 REQUIRES 肝素。证据：建议治疗前肝素化 ， 阻断血流时间不易过长 ， 以防止新鲜血栓形成 。

### 糖尿病/合并症风险
- 任务：`risk_prognosis`
- PubMed / core / INCREASES_RISK_OF：chronic kidney disease INCREASES_RISK_OF complications。证据：Vulnerable populations, including those with chronic obstructive pulmonary disease, heart disease, diabetes, chronic kidney disease, obesity, and the...
- PubMed / core / INCREASES_RISK_OF：chronic kidney disease INCREASES_RISK_OF mortality。证据：Compared with the general population, patients with CKD experience a higher risk of fracture and fracture-related morbidity and mortality.
- guideline plus label / core / risk_or_complication：慢性肾脏病 CAUSES 心力衰竭。证据：CKD 合并 LVH 的患者发生心力衰竭 (heart failure,HF) 、 心律失常及死亡风险均明显增加 [ 17 - 19 ] 。
- guideline plus label / core / monitoring_requirement：慢性肾脏病 REQUIRES 血红蛋白。证据：TREAT 研究是 1 项多中心 、 随机 、 对照试验 ， 涉及 4038 例中度贫血的糖尿病 CKD 患者 ， 试验组应用达依泊汀 - α ， 治疗目标 Hb 水平为 130 g/L ， 对照组为安慰剂 ， Hb 目标值为 90 g/L ， 结果未能显示目标 Hb 水平为 130 g/L 对心...

## 使用约束
- 本 Board 是证据召回和风险提示，不是医嘱。
- 具体剂量、禁忌、透析相关调整和给药时机必须回到原说明书、指南、本地规范和医生判断。
- ASSOCIATED_WITH 只表示相关，不能表述为因果。
- context-only 证据不能参与路径推理，只能作为解释或证据不足提示。
