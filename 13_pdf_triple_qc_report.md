# PDF/说明书三元组 QC 与建图报告

## 输入
- 文件：`ckd_pdf_triple_summary.csv`
- 行数：1169
- 字段：`subject_normalized`, `subject_type`, `predicate`, `object_normalized`, `object_type`, `mention_count`, `source_doc_count`, `max_confidence`, `mean_confidence`, `evidence_sentences`, `source_files`, `source_categories`

## 重要发现
- 该文件并非纯药品说明书：包含 `指南共识`、`药品说明书` 以及二者混合来源。
- `source_doc_count=1` 且 `mention_count=1` 的边较多，不能因为来源是 PDF 就直接作为高确定性事实。
- `REQUIRES + Biomarker_LabIndicator` 在本数据中多表示“需要监测某指标”，后续报告应解释为监测需求，而不是治疗因果。
- `Drug_Chemical CAUSES Disease/Outcome` 在说明书语境中可作为不良反应候选，但若与同一药物的治疗关系冲突，则进入 review。

## 图谱分层
- 节点：118
- 主图边：487
- Context/review 证据：682

## Graph Action
- context_only: 465
- include_supporting: 380
- review: 217
- include_core: 107

## Graph Tier
- context_only: 465
- supporting: 380
- review: 217
- core: 107

## 来源权威层
- guideline_consensus: 867
- drug_label: 277
- guideline_plus_label: 25

## 证据角色
- risk_or_complication: 297
- association: 212
- treatment_requirement: 147
- treatment_or_indication: 105
- comparison_context: 85
- drug_association: 57
- dose_or_effect_adjustment: 55
- other: 47
- monitoring_requirement: 38
- biomarker: 38
- drug_safety_or_adverse_event: 36
- prevention: 22
- lab_effect: 18
- mechanism_or_metabolism: 12

## 关系分布
- ASSOCIATED_WITH: 269
- REQUIRES: 185
- CAUSES: 164
- TREATS: 141
- COMPLICATES: 87
- COMPARED_WITH: 85
- REDUCES: 55
- BIOMARKER_OF: 38
- PREDICTS: 34
- IMPROVES: 31
- INCREASES_RISK_OF: 31
- REGULATES: 23
- PREVENTS: 22
- CONTRIBUTES_TO: 2
- DECREASES_RISK_OF: 2

## QC Flags
- single_source_single_mention: 938
- low_confidence: 400
- predicate_conflict: 94
- adverse_condition_requires_drug_extraction_risk: 67
- semantic_risk: 45
- treats_or_requires_outcome: 41
- requires_lab_means_monitoring: 38
- drug_adverse_event_candidate: 33
- reverse_same_predicate_conflict: 20
- active_outcome_subject: 15
- conflicting_extraction_present: 12

## 高频来源文件
- 02_中国血液透析用血管通路专家共识(第2版)_金其庄.txt: 264
- 05_甲状旁腺功能减退症临床诊疗指南.txt: 189
- 03_慢性肾脏病相关心肌病综合管理中国专家共识(2024版)_慢性肾脏病相关心肌病综合管理中国专家共识工作组.txt: 181
- 01_慢性肾脏病继发甲状旁腺功能亢进外科临床实践中国专家共识（2021版）_贺青卿.txt: 156
- 04_维持性血液透析肾性贫血管理流程专家建议_李贵森.txt: 126
- 07_碳酸司维拉姆片.txt: 121
- 06_罗沙司他胶囊.txt: 75
- 09_骨化三醇软胶囊说明书.txt: 65
- 10_帕立骨化醇注射液说明书.txt: 35
- 08_左卡尼汀注射液说明书.txt: 11

## 可入图说明书样例
- 罗沙司他 IMPROVES 血红蛋白 (lab_effect, core)：罗沙司他与吉非罗齐或丙磺舒合并用药时会增加罗沙司他血浆暴露量，有导致 Hb 水平上升过快的潜在风险。 || 在 PPS 人群中，罗沙司他同时达到非劣效和优效标准， 罗沙司他组Hb 水平的改善 。 || 按基线 C-反应蛋白（CRP，一种炎症标志物）进行的亚组分析显示，任何 CRP 水平下罗沙司他均能有效升高和维持 Hb 水平，且所用的剂量没有明显差异。
- 高钙血症 REQUIRES 血清钙 (monitoring_requirement, core)：因此用中毒剂量的普通维生素 D 代替活性维生素 D 或其类似物时 ，需严密监测血钙 ，慎防高钙血症的发生 。 || 常规治疗往往因治疗不足导致长期肌肉抽搐或治疗过度导致高血钙或高尿钙 ，因此需长期监测血钙和尿钙 。 || 由于 rhPTH1- 84非常昂贵，美国内分泌学会 ［13］ 推荐 rhPTH1- 84做为钙剂和维生素 D 制剂的补充治疗，用于单纯传统治疗效果不佳的患者 ，包括: (1)血钙波动较大，经常出现明显的低钙血症或高钙...
- 骨化三醇 IMPROVES 血清钙 (lab_effect, core)：临床研究显示加用 rhPTH1- 84后，元素钙和骨化三醇用量可显著降低甚至停用 ，血磷水平显著降低， 尿钙水平不增加或维持正常范围 || 如2~4周内生化指标及病情未见明显改善，则每隔2~4周将本品的每日用量增加0.25wg，在此期间至少每周测定血钙两次。 || 由于骨化三醇的生物半衰期较短，其药代动力学研究表明，停药或减量数天后升高的血钙即恢复正常范围，这一过程比维生素D3快许多。
- 罗沙司他 TREATS 贫血 (treatment_or_indication, core)：中国已完成的临床试验中的不良反应 FGCL-4592-806 是一项关于罗沙司他治疗接受透析的 CKD 受试者贫血的有效性和安全性的随机、开放、阳性对照（阿法依泊汀）的 III 期研究。 || 尚不能排除使用罗沙司他治疗贫血期间血压升高的可能。 || 16 图 3. 慢性肾脏病透析患者中按是否合并使用他汀类药物分组的总胆固醇水平 III 期非透析研究 FGCL-4592-808 808 研究是一项随机、多中心、双盲、安慰剂对照研究，证...
- 骨化三醇 CAUSES 高钙血症 (drug_safety_or_adverse_event, core)：由于骨化三醇作用时间短，如治疗期间血钙过高 ，停药后血钙很快回降，而双氢速甾醇作用时间长 ，一旦发生高钙血症，停药后血钙回降较慢 ［47］ ，阿法骨化醇介于两者之间 。 || 大多数患者最佳用量为每日0.5至1.0wg 由于骨化三醇能产生维生素D的作用，所以可能发生的不良反应与维生素D过量相似，如高血钙综合征或钙中毒（取决于高血钙的严重程度及持续时间）。 || 长达15年临床使用骨化三醇胶丸治疗所有适应症后报告的不良反应中，结果显示不...
- 甲状旁腺功能亢进 REQUIRES 甲状旁腺激素 (monitoring_requirement, core)：2018 年中华医学会肾脏病学分会颁布的 CKD-MBD 诊治指南中提出甲状旁腺切除术手术指征如下 ： CKD G 3 a ～ 5 D 合并药物治疗无效的严重甲状旁腺功能亢进 ， 建议行甲状旁腺切除术 ： ① 全段甲状旁腺激素 (iPTH) 持续＞ 800 pg/ml( 正常值 16 ～ 62 pg/ml) || 表 3 低钙血症的病因甲状旁腺相关疾病其他病因表 1 所列病因在骨骼过度沉积维生素 D 相关疾病成骨性恶性肿瘤维生素 D ...
- 血清钙 BIOMARKER_OF 高钙血症 (biomarker, core)：因此用中毒剂量的普通维生素 D 代替活性维生素 D 或其类似物时 ，需严密监测血钙 ，慎防高钙血症的发生 。 || 常规治疗往往因治疗不足导致长期肌肉抽搐或治疗过度导致高血钙或高尿钙 ，因此需长期监测血钙和尿钙 。 || 一旦出现药物过量 ， 应监测高钙血症 ( 血钙水平 ) 的症状和体征并向医生报告 。
- 慢性肾脏病 CAUSES 心力衰竭 (risk_or_complication, core)：CKD 合并 LVH 的患者发生心力衰竭 (heart failure,HF) 、 心律失常及死亡风险均明显增加 [ 17 - 19 ] 。 || 表 6. 中国临床试验（II 期和 III 期）中罗沙司他组受试者的心血管事件发生率心血管事件透析 CKD 受试者非透析 CKD 受试者心力衰竭 1.5% 2.5% 。 || 表 7. 已发表的 ESAs 临床试验中报告的心血管事件发生率心血管事件 (/100 PEY) 透析 CKD 受试...

## Review 样例
- 血管通路狭窄 REQUIRES 经皮腔内血管成形术 (adverse_condition_requires_drug_extraction_risk)：中国血液净化 2019 年 6 月第 18 卷第 6 期 Chin J Blood Purif,June , 2019 ,Vol. 18 ,No. 6 5 . 1 . 3 . 3 关于 PTA 术的一些建议参照球囊的工作压力和爆破压力 ， 扩张程序可反复进行 ， 尽可能至狭窄消除 || 中心静脉狭窄首选的治疗是 PTA ， 在以下情况时可以考虑支架植入 ： ① 血管成形术后弹性回缩 ( 残余狭窄超过 50 %) || 如合并瘤后狭窄 ...
- 司维拉姆 ASSOCIATED_WITH 并发症 (low_confidence;predicate_conflict)：但考虑到本品活性成分与盐酸司维拉姆的活性成分相同， 两种药物的不良反应特征应该相似。 || 与司维拉姆可能或很可能相关的最频繁发生的（≥ 5%患者）不良反应均为胃肠系统疾病（按系统器官分类）。 || 这些试验中，与司维拉姆可能或很可能相关的不良反应数据按发生频率列出如下。
- 并发症 REQUIRES 血液透析 (active_outcome_subject;adverse_condition_requires_drug_extraction_risk)：自患者选择血液透析开始 ， 通路小组成员即应全程参与患者血管通路的建立 、 评估与监测 、 并发症处理等 。 || 同时，在一项血液透析患者参加的交叉研究中，治疗持续 8 周并且两组之间无清洗期的情况下，碳酸司维拉姆片剂组发生的不良反应与盐酸司维拉姆组相似。 || 【适应症】 适用于慢性肾衰长期血透病人因继发性肉碱缺乏产生的一系列并发症状， 临床表现如心肌病、 骨骼肌病、 心律失常、 高脂血症， 以及低血压和透析中肌痉挛等。
- 感染 REQUIRES 动静脉内瘘 (adverse_condition_requires_drug_extraction_risk)：4 . 1 AVF 与 AVG 的评估与监测 4 . 1 . 1 专家组推荐的 AVF 评估与监测方案 ① 物理检查 ： 建议每次透析时均进行检查 ， 包括视诊 、 触诊 、 听诊 ， 如内瘘杂音及震颤强弱与性质 、 有无感染 、 肢体水肿情况 、 有无瘤样扩张或动脉瘤 、 有无胸壁静脉曲张 、 拔针后压迫时间是否延长等 ， 以及搏动增强实验 、 举臂实验等 ( 见表 1 ) || 6 . 2 感染 [ 1 - 5 , 44 , 45...
- 高钙血症 REQUIRES 骨化三醇 (adverse_condition_requires_drug_extraction_risk)：【规格】0.25Mg 未知免疫系统疾病代谢及营养类疾病超敏荨麻疹高钙血症食欲减退烦渴脱水糈神病类情感淡漠各类神经系统头痛肌无力疾病感觉障碍胄肠系统疾病腹痈便秘恶心呕吐上腹痛皮肤及皮下组织类疾病皮疹红斑应根据每个患者血钙水平谨慎制定本品的每日最佳剂量。 || 大多数患者最佳用量为每日0.5至1.0wg 由于骨化三醇能产生维生素D的作用，所以可能发生的不良反应与维生素D过量相似，如高血钙综合征或钙中毒（取决于高血钙的严重程度及持续时间）。...
- 动静脉内瘘 TREATS 并发症 (treats_or_requires_outcome;semantic_risk)：5 AVF 并发症的处理定期的血管通路监测及早期干预 ， 可以减少并发症的发生并降低住院率 。 || 6 AVG 并发症的处理 6 . 1 血管狭窄 [ 1 - 3 , 42 ] AVG 血管狭窄最常发生在静脉吻合口附近及穿刺部位 ， 检查方法同 AVF 。 || 6 . 3 透析通路相关性肢端缺血综合征见 AVF 并发症处理 。
- 促红细胞生成素 CAUSES 贫血 (predicate_conflict;drug_adverse_event_candidate)：（ 4 ） 造血系统 ： 因骨髓纤维化及促红细胞生成素抵抗引起中重度贫血等 。 || 长期透析患者可能出现促红细胞生成素抵抗 、 铁利用障碍 ， 进一步造成肾性贫血 ， 出现难以纠正的问题 。 || 9 心血管事件透析 CKD 受试者非透析 CKD 受试者心肌梗死 0.4% 0.0% 血栓形成 4.2% 1.2% 高血压（严重） 0.4% 1.6% 已发表的 ESAs 在 CKD 贫血患者中进行的临床试验中报告的心血管事件发生率列于表...
- 司维拉姆 CAUSES 并发症 (predicate_conflict;drug_adverse_event_candidate)：同时，在一项血液透析患者参加的交叉研究中，治疗持续 8 周并且两组之间无清洗期的情况下，碳酸司维拉姆片剂组发生的不良反应与盐酸司维拉姆组相似。 || 与司维拉姆可能或很可能相关的最频繁发生的（≥ 5%患者）不良反应均为胃肠系统疾病（按系统器官分类）。 || 这些试验中，与司维拉姆可能或很可能相关的不良反应数据按发生频率列出如下。

## 输出文件
- `13_pdf_triple_qc_flagged.csv`
- `13_pdf_graph_nodes.csv`
- `13_pdf_graph_edges.csv`
- `13_pdf_context_evidence_pool.csv`
