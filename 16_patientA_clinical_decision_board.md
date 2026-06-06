# 患者A Clinical Decision Board

- 输入病例：`患者A_透析前诊疗资料与处方总结.md`
- PubMed 实体数：20
- PDF 实体数：17

## 临床问题清单
| 临床问题 | 患者事实 | Agent 判断 | 证据来源 | 缺失信息 | 风险级别 |
|---|---|---|---|---|---|
| 容量/血压与透析处方 | 透前 BP 153/85 mmHg；透后 BP 123/87 mmHg；体重 59.5 -> 58.4 kg；干体重 58.5 kg；设置脱水 1200 ml | 透前 SBP 153 mmHg，低于当前指南片段提到的透前 SBP 160 mmHg 控制界值；透后 SBP 123 mmHg，单次记录未提示明显透后低血压；本次体重下降约 1.1 kg；透后体重较干体重 -0.1 kg，已接近干体重；设置脱水量 1200 ml，与本次体重变化大致一致。基于这一次记录，更像是本次处方达到干体重附近且未见明显低血压信号；是否调整干体重/脱水量仍需看连续血压、透析间期体重增长和症状。 | PubMed 11 条(core 11)；PDF 5 条(guideline_plus_label:3/guideline_consensus:2) | 透析间期体重增长；血压趋势；低血压症状 | 中 |
| 贫血与 ESA/铁代谢 | Hb/HGB 100 g/L；ESA/促红素用药：人促红素注射液 5000 IU | Hb 100 g/L 提示仍处于贫血管理场景，且已有 ESA/促红素医嘱；当前可以判断为需要继续按贫血管理路径随访 Hb 趋势，但不能仅凭单次 Hb 自动调整 ESA 剂量，必须补铁蛋白、转铁蛋白饱和度和近期 ESA 调整记录。 | PubMed 5 条(core 5)；PDF 8 条(guideline_consensus:6/guideline_plus_label:2) | 铁蛋白；转铁蛋白饱和度；Hb 趋势 | 中 |
| 钾钙磷与 CKD-MBD | K 4.30 mmol/L；Ca 2.27 mmol/L；Pi 1.81 mmol/L | K 4.30 mmol/L，单次结果未提示明显高钾；Ca 2.27 mmol/L，单次结果未提示明显高钙或低钙；Pi 1.81 mmol/L，接近/超过 PDF 证据中高磷语境常见阈值 1.78 mmol/L，需关注磷管理。当前判断重点不是立即改处方，而是补 PTH、25-OH 维生素D、磷结合剂/活性维D用药和饮食依从性。 | PubMed 5 条(core 5)；PDF 8 条(guideline_plus_label:6/guideline_consensus:2) | PTH；25-OH；钙磷乘积；磷结合剂；活性维D | 中 |
| 血管通路/内瘘 | 左前臂动静脉内瘘/自体内瘘 | 本例使用左前臂动静脉内瘘/自体内瘘，这是当前透析可执行性的关键前提；但图谱只能提示内瘘/血管通路相关风险，不能判断本次通路是否通畅。透前需要现场确认震颤、杂音、穿刺困难、渗血、感染、狭窄或血流量记录。 | PubMed 2 条(core 2)；PDF 8 条(guideline_consensus:8) | 震颤；杂音；穿刺；渗血；感染；狭窄；血流量 | 中 |
| 抗凝与用药安全 | 低分子量肝素钠注射液 2000 IU 静脉注射 | 本例存在抗凝用药：低分子量肝素钠注射液 2000 IU。当前 PDF/指南可提示肝素化和血栓/出血相关风险，但没有召回“低分子量肝素钠 2000 IU 对本例是否合适”的直接剂量证据；因此只能标记为高优先级人工复核，不能自动给出剂量合适/不合适结论。 | PDF 7 条(guideline_consensus:7) | 过敏史；透析器凝血；出血史；压迫时间 | 高 |
| 糖尿病/合并症风险 | 肾性高血压；2型糖尿病 | 本例合并肾性高血压、2型糖尿病，应作为透析总体风险和用药安全背景；当前可提示心血管/代谢风险分层和需补充 HbA1c/血糖/降糖药信息，但不能据此直接调整降压或降糖治疗。 | PubMed 9 条(core 9)；PDF 8 条(guideline_plus_label:3/guideline_consensus:3/drug_label:2) | HbA1c；血糖；低血糖；降糖药 | 中 |

## LLM 增强层
- 状态：未启用
- Provider：deepseek
- Model：deepseek-v4-pro
- 逻辑 agent：病例解析、Query 规划、证据融合/审查；可以由同一个模型复用不同 prompt 实现。

## 证据对齐
### 容量/血压与透析处方
- 任务：`dialysis_prescription`
- guideline consensus / core / treatment_or_indication：维持性血液透析 TREATS 高血压。证据：2015 年 《 中国血液透析充分性临床实践指南 》 提出维持性血液透析患者高血压控制的靶目标 ： 透析前收缩压＜ 160 mmHg 。
- guideline consensus / supporting / treatment_or_indication：血液透析 TREATS 高血压。证据：来自接受阿替洛尔和赖诺普利治疗的血液透析患者高血压 ( hemodialysis pa - tients treated with Atenolol and Lisinopril ， HDPAL) 研究表明 ： 将家庭收缩压降低到 140 mmHg •• 567 。

### 贫血与 ESA/铁代谢
- 任务：`anemia`
- guideline consensus / core / lab_effect：促红细胞生成素 IMPROVES 血红蛋白。证据：2021 年 《 中国肾性贫血诊治临床实践指南 》 中推荐 ： 高剂量 ESAs 增加心血管事件 、 死亡及肿瘤复发风险 ， Hb ≥ 90 g/L 合并 HF 的 CKD 患者不建议使用 ESAs 治疗 [ 122 ] 。
- guideline consensus / core / treatment_or_indication：促红细胞生成素 TREATS 肾性贫血。证据：2021 年 《 中国肾性贫血诊治临床实践指南 》 中推荐 ： 高剂量 ESAs 增加心血管事件 、 死亡及肿瘤复发风险 ， Hb ≥ 90 g/L 合并 HF 的 CKD 患者不建议使用 ESAs 治疗 [ 122 ] 。
- PubMed / core / ASSOCIATED_WITH：hemoglobin ASSOCIATED_WITH anemia。证据：OBJECTIVES: To evaluate the prevalence and severity of anemia in patients with HF, identify independent predictors, and examine the association betwe...
- PubMed / core / ASSOCIATED_WITH：hemoglobin ASSOCIATED_WITH survival。证据：Higher hemoglobin is associated with better survival in coronary artery disease, heart failure with reduced ejection fraction, and chronic kidney dis...

### 钾钙磷与 CKD-MBD
- 任务：`electrolyte_ckd_mbd`
- guideline plus label / core / monitoring_requirement：低血磷性维生素D抵抗型佝偻病 REQUIRES 血清磷。证据：术后伴随低钙血症 ， 会出现低磷血症 ， 应鼓励病人高钙磷饮食 ， 如术前曾接受磷结合剂等治疗 ， 则应根据血磷水平调整药量或停药 ［ 3 , 41 - 42 ］ 。
- guideline consensus / core / monitoring_requirement：低钙血症 REQUIRES 血清钙。证据：其临床特征有低钙血症 、 高磷血症和由此引起的神经肌肉兴奋性增高及软组织异位钙化等 ，同时 PTH水平低于正常或处于与血钙水平不相应的 “正常” 范围 ［1- 2］ 。
- PubMed / core / ASSOCIATED_WITH：phosphate ASSOCIATED_WITH mortality。证据：In subgroup analyses, the lower adopted phosphate range was significantly associated with mortality only in patients <60 years.
- PubMed / core / ASSOCIATED_WITH：potassium ASSOCIATED_WITH chronic kidney disease。证据：BACKGROUND: Lower potassium intake is associated with a higher risk of chronic kidney disease (CKD) in the general population.

### 血管通路/内瘘
- 任务：`vascular_access`
- PubMed / core / REQUIRES：end-stage renal disease REQUIRES arteriovenous fistula。证据：METHODS: We included all ESRD patients undergoing first-time AVF creation between March and August 2024 at Haidian Hospital, Beijing (n = 249).
- guideline consensus / core / treatment_or_indication：动静脉内瘘 TREATS 血管通路狭窄。证据：6 AVG 并发症的处理 6 . 1 血管狭窄 [ 1 - 3 , 42 ] AVG 血管狭窄最常发生在静脉吻合口附近及穿刺部位 ， 检查方法同 AVF 。
- guideline consensus / supporting / treatment_or_indication：移植物动静脉内瘘 TREATS 血管通路狭窄。证据：6 AVG 并发症的处理 6 . 1 血管狭窄 [ 1 - 3 , 42 ] AVG 血管狭窄最常发生在静脉吻合口附近及穿刺部位 ， 检查方法同 AVF 。

### 抗凝与用药安全
- 任务：`anticoagulation_medication`
- guideline consensus / context_only / dose_or_effect_adjustment：肝素 REDUCES 血栓形成。证据：3 . 6 . 4 枸橼酸钠溶液封管活动性出血 、 严重出血倾向 、 肝素过敏或有肝素诱导的血栓性血小板减少症患者 ， 可以采用 4 % ～ 46 . 7 % 的枸橼酸钠封管 。
- guideline consensus / core / treatment_or_indication：肝素 TREATS 血栓形成。证据：建议治疗前肝素化 ， 阻断血流时间不易过长 ， 以防止新鲜血栓形成 。

### 糖尿病/合并症风险
- 任务：`risk_prognosis`
- PubMed / core / INCREASES_RISK_OF：type 2 diabetes mellitus INCREASES_RISK_OF complications。证据：BACKGROUND: People living with alcohol use disorder (AUD) who develop type 2 diabetes (T2DM) may be at higher risk of diabetes complications.
- PubMed / core / INCREASES_RISK_OF：BMI INCREASES_RISK_OF hypertension。证据：CONCLUSION: The high normal BMI was significantly associated with an increased risk of new-onset hypertension among Chinese adults, whether increasin...
- guideline plus label / core / risk_or_complication：慢性肾脏病 CAUSES 心力衰竭。证据：CKD 合并 LVH 的患者发生心力衰竭 (heart failure,HF) 、 心律失常及死亡风险均明显增加 [ 17 - 19 ] 。

## 使用约束
- 本 Board 是证据召回和风险提示，不是医嘱。
- 具体剂量、禁忌、透析相关调整和给药时机必须回到原说明书、指南、本地规范和医生判断。
- ASSOCIATED_WITH 只表示相关，不能表述为因果。
- context-only 证据不能参与路径推理，只能作为解释或证据不足提示。
