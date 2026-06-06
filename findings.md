# 三元组质量控制发现

## 已知初始观察
- CSV 字段包括：`subject_normalized`, `subject_type`, `predicate`, `object_normalized`, `object_type`, `mention_count`, `pmid_count`, `max_confidence`, `mean_confidence`, `evidence_sentences`。
- 数据量：9967 条。
- 初始样例显示存在疑似反向因果边，例如 `end-stage renal disease CAUSES diabetic kidney disease`。

## 待补充
- 字段完整性与数值分布。
- 反向冲突规模。
- 低证据/低置信边规模。
- 自环、重复、类型不合理边规模。

## 数据体检结果
- 字段无空值。
- `mention_count` 分布：min=1, p50=1, p75=2, p90=4, p99=20, max=120。
- `pmid_count` 分布：min=1, p50=1, p75=2, p90=3, p99=17, max=118。
- `mean_confidence` 分布：min=0.70, p25=0.83, p50=0.90, p75=0.95, max=0.95。
- 无 subject/object 自环。
- 按大小写归一后的 `(subject, predicate, object)` 存在 870 个重复 key，合计 941 条重复行。
- 有方向关系中存在 838 对同谓词反向冲突；主要包括 `CAUSES` 338 对、`INCREASES_RISK_OF` 129 对、`CONTRIBUTES_TO` 106 对、`COMPLICATES` 97 对、`IMPROVES` 67 对、`PREDICTS` 66 对。
- 典型反向冲突：`diabetic kidney disease CAUSES end-stage renal disease` 与 `end-stage renal disease CAUSES diabetic kidney disease` 同时存在。

## 低证据与关系类型发现
- `pmid_count=1`：7083 条。
- `mention_count=1`：6486 条。
- `mean_confidence<0.80`：1865 条。
- `pmid_count=1 且 mean_confidence<0.80`：1386 条。
- `pmid_count=1 且 mention_count=1`：6486 条。
- `ASSOCIATED_WITH` 存在 1478 对反向重复；`COMPARED_WITH` 存在 205 对反向重复。建议作为对称关系处理，只保留一个规范方向。
- 未发现超长实体或含明显异常标点实体。
- 类型组合整体符合抽取任务，但部分组合需降权复核，例如 `Disease PREDICTS Disease`、`Biomarker IMPROVES Disease` 可能混入语义方向错误或指标变化关系。

## 实体噪声发现
- 唯一实体数：457。
- 大小写变体组：150，例如 `end-stage renal disease` 有 5 种大小写写法。
- 高频实体中存在疑似单位节点：`mg` 出现 169 次，示例包括 `creatinine COMPARED_WITH mg`、`mg IMPROVES acute kidney injury`。
- `albumin`、`creatinine`、`sodium` 等实验室指标/化学物在当前类型中常被标为 `Drug_Chemical`，后续实体标准化时需要结合词典修正类型。
- 过短实体不宜全部删除：`AF`、`T2DM`、`Hb`、`PM10` 有明确医学含义；`SE/se` 更可能是统计量或抽取噪声，应标记复核。

## 自动 QC 输出统计
- 全部标注文件：9967 条。
- `keep`：1880 条。
- `keep_low_evidence`：3154 条。
- `review`：2189 条。
- `drop_candidate`：2744 条。
- `05_triple_qc_pass_esrd.csv`：5034 条，包含 `keep` 与 `keep_low_evidence` 的规范首选边。
- `05_reverse_conflict_pairs_esrd.csv`：838 对有方向关系同谓词反向冲突。
- `review` 中 `CAUSES` 最多，共 777 条；这些边多为方向冲突，需人工或 LLM 根据 evidence sentence 判定方向。
- `drop_candidate` 主要来自对称关系反向重复、重复非首选边和单位实体。

## 入图判定结果
- 输入：`05_triple_qc_pass_esrd.csv` 共 5034 条。
- `include_core`：1429 条，来自证据较强的 `keep`。
- `include_supporting`：2261 条，包括 451 条 `keep` 和 1810 条低证据但可作为弱图边的 `keep_low_evidence`。
- `context_only`：1344 条，全部来自 `keep_low_evidence`，不进入主图推理，只进入证据池。
- 低证据的 `TREATS`、`CAUSES`、`PREDICTS`、`INCREASES_RISK_OF`、`DECREASES_RISK_OF`、`BIOMARKER_OF` 等高风险关系被降为 `context_only`。
- 低证据且语义可疑的变化关系被降为 `context_only`，例如 `IMPROVES` 指向死亡/住院/高钾等不良结局，或 `REDUCES` 指向生存/生活质量等获益结局。

## PubMed 图谱输入
- 节点：256 个。
- 主图边：3690 条，其中 core 1429 条、supporting 2261 条。
- context-only 证据池：1344 条。
- 主图关系分布前三：`ASSOCIATED_WITH` 1443 条、`REDUCES` 637 条、`IMPROVES` 474 条。
- 后续实体标准化仍需处理类型错误：例如 `albumin`、`creatinine`、`sodium` 在当前数据中常被标为 `Drug_Chemical`。

## 可视化建图结果
- 生成交互式 HTML：`08_pubmed_graph_explorer.html`，内嵌 256 个节点和 3690 条主图边。
- HTML 已改为引用本地脚本 `assets/cytoscape.min.js` 和 `assets/lucide.min.js`，汇报时不依赖外部 CDN。
- HTML 默认以 `end-stage renal disease` 为中心展示邻域，避免全量图直接变成高密度毛线团。
- 支持按中心实体、core/supporting、predicate、最大边数和搜索词筛选。
- 点击节点显示实体类型、degree、weighted degree、core/supporting 边数；点击边显示关系、图层级、权重、PMID 数、mention 数、置信度和 evidence sentences。
- 生成 GraphML：`08_pubmed_esrd.graphml`，可导入 Gephi 或 Cytoscape Desktop。
- 生成 Neo4j 导入脚本：`08_neo4j_import.cypher`，使用 `Entity` 节点和 `PUBMED_RELATION` 关系，predicate 作为关系属性。

## 图谱合理性初查
- 结构完整性通过：节点 256、主图边 3690，无缺失端点、无自环、无重复 directed SPO。
- 当前主图中未发现有方向关系的同谓词反向冲突。
- 图谱为 1 个连通分量，无孤立节点。
- 主要问题转向医学语义层，而不是图结构层。
- 高频 hub 符合 ESRD/透析主题：`chronic kidney disease`、`mortality`、`dialysis`、`hemodialysis`、`end-stage renal disease`。
- 发现明显类型问题：`albumin`、`calcium`、`creatinine`、`cystatin C`、`iron`、`phosphate`、`phosphorus`、`potassium`、`sodium`、`urea`、`uric acid` 当前被标为 `Drug_Chemical`，但在病例决策中多应作为 `Biomarker_LabIndicator` 或 lab analyte 处理。

## 图谱语义审计发现
- 发现 190 条 `IMPROVES/REDUCES` 语义可疑边，其中 132 条原本在 core。典型问题包括 `dialysis IMPROVES mortality`、`hemodialysis REDUCES survival`、`eGFR IMPROVES mortality`。
- 发现 14 组需要合并或映射的同义词/缩写节点，例如 `AF/atrial fibrillation`、`T2DM/type 2 diabetes/type 2 diabetes mellitus`、`CVD/cardiovascular disease`、`AVF/arteriovenous fistula`、`CRP/C-reactive protein`。
- `REQUIRES` 存在 81 条以 `Outcome` 为主语的边，例如 `mortality REQUIRES hemodialysis`、`quality of life REQUIRES hemodialysis`。这通常来自“患者正在接受某治疗”的上下文误抽，不应作为临床事实边。
- `TREATS` 存在指向结局的可疑边，例如 `hemodialysis TREATS death`、`kidney transplantation TREATS survival`。
- 实验室指标/分析物被误标为 `Drug_Chemical` 后产生大量误导性干预边，例如 `sodium TREATS chronic kidney disease`、`creatinine IMPROVES acute kidney injury`。
- 结论：当前 07/08 图谱结构合理，但临床语义还不能直接进入 Agentic Graph RAG 主推理。需要生成 curated graph：合并同义词、修正实验室指标类型，并将高风险语义边降为 context-only。

## Curated Graph 审计结果
- 生成 curated graph，后续推荐使用 `09_curated_*` 文件，而不是 07/08 原图。
- 从主图移出 694 条可疑边到 context-only。
- 实体标准化候选 26 条：16 组同义词合并，10 个实体类型修正。
- 标准化后节点：238；主图边：2787；context-only 证据池：2038。
- 验证通过：无缺失端点、自环、重复 directed SPO、同谓词反向冲突。
- 用同一套语义风险规则复扫 curated graph，剩余需要移出主图的高风险语义边为 0。

## Graph RAG 检索原型
- 生成 `10_graph_rag_retriever.py`，基于 `09_curated_*` 文件做确定性证据召回。
- Demo 病例识别到 14 个实体，包括 ESRD、血液透析、2 型糖尿病、高血压、房颤、心衰、血钾、Hb、白蛋白、肌酐、阿哌沙班等。
- Demo 召回 80 条主图边和 16 条 context-only 证据，输出 `10_demo_evidence_pack.md`。
- 检索结果按风险/预后、治疗/干预、指标/实验室、其他关联分组。
- context-only 普通补充证据限制为较安全谓词：`ASSOCIATED_WITH`、`PREDICTS`、`BIOMARKER_OF`、`INCREASES_RISK_OF`、`COMPARED_WITH`，不展示低证据治疗/因果类抽取作为补充事实。

## 患者A证据召回
- 输入文件：`患者A_透析前诊疗资料与处方总结.md`。
- 预运行识别到 10 个实体，漏掉内瘘、肾性贫血、肝素、促红素、钙磷、透析液等。
- 已补充中文别名：慢性肾功能不全、慢性肾脏病贫血、肾性高血压、动静脉内瘘/自体内瘘、低分子量肝素钠、人促红素、血钙、血磷、透析液等。
- 正式运行识别到 20 个实体，召回 80 条主图边和 16 条 context-only 证据。
- 输出：`11_patientA_evidence_pack.md`。

## Agentic Graph RAG 原型
- 生成 `12_agentic_graph_rag.py`，在确定性 Graph RAG 检索器之上增加 6 个 agent：病例结构化、实体链接、查询规划、证据检索、证据质控和报告生成。
- 患者A运行结果：识别实体 20 个，生成 6 个任务，候选主图边 140 条，context-only 证据 28 条。
- 任务级证据分派结果：总体风险/预后 12 条、透析处方和容量/血压 12 条、贫血和促红素 6 条、钾钙磷和透析液 5 条、血管通路和内瘘 12 条、抗凝和用药 0 条。
- 抗凝和用药任务被判为 `insufficient`：当前 curated PubMed 图谱只有肝素涂层导管等间接弱证据，不能支撑“低分子量肝素钠 2000 IU 透析抗凝剂量是否合适”的判断。
- 输出报告：`12_patientA_agentic_graph_rag_report.md`；输出可审计 trace：`12_patientA_agent_trace.json`。
- 当前版本仍为 PubMed-only；说明书库和指南库未接入前，不能自动判断低分子量肝素钠、人促红素、左卡尼汀等处方剂量、禁忌和给药时机。

## PDF/说明书三元组
- 新增输入：`ckd_pdf_triple_summary.csv`，共 1169 条三元组。
- 字段与 PubMed 汇总相近，但 `pmid_count` 替换为 `source_doc_count`，并新增 `source_files`、`source_categories`。
- 文件不是纯药品说明书：867 条为 `指南共识`，277 条为 `药品说明书`，25 条为二者混合。
- `source_doc_count=1` 且 `mention_count=1` 的边有 938 条；不能因为来源是 PDF 就直接当作强事实。
- 已生成 `13_process_pdf_triples.py`，按证据角色分层：治疗/适应证、实验室改善、监测需求、不良反应/安全风险、治疗需求、普通相关、比较语境等。
- 最终 PDF 图谱：节点 118 个，主图边 487 条，context/review 证据 682 条；结构验证无缺失端点、自环和重复 directed SPO。
- 重要 QC 处理：`REQUIRES + Biomarker_LabIndicator` 解释为监测需求；`Drug_Chemical CAUSES Disease/Outcome` 在说明书语境中可作为不良反应候选；明显副作用语境误抽如 `高钙血症 REQUIRES 骨化三醇`、`超敏反应 REQUIRES 左卡尼汀`、`肝素 TREATS 感染` 已降级。

## PubMed + PDF Agentic Graph RAG
- 生成 `14_agentic_graph_rag_with_pdf.py`，在 PubMed Agentic Graph RAG 基础上加入 `PdfEvidenceAgent` 和 PDF 报告段落。
- 输出综合报告：`14_patientA_agentic_graph_rag_with_pdf_report.md`；输出 trace：`14_patientA_agentic_graph_rag_with_pdf_trace.json`。
- 患者A综合运行结果：PubMed 实体 20 个，PDF 实体 17 个；6 个任务均生成 PDF 证据补充。
- PDF 证据补足了 PubMed-only 版本的主要缺口：促红细胞生成素治疗贫血/肾性贫血、血红蛋白监测、钙磷/PTH 监测、血管通路和肝素/血栓形成相关证据。
- 抗凝结论仍保持谨慎：PDF 图谱检出肝素/血栓形成相关指南片段，但未检出“低分子量肝素钠 2000 IU”直接说明书剂量证据，不能自动判断该剂量是否合适。
- 左卡尼汀说明书有源文件命中，但三元组语义噪声较重；报告中要求回看说明书原文确认适应证和不良反应。

## 病例评估集与质量评分
- 生成 `15_case_eval_set.json`，第一版包含患者A和 demo ESRD/房颤/高钾/贫血病例。
- 生成 `15_run_case_evaluation.py`，可批量运行 `14_agentic_graph_rag_with_pdf.py`，并根据 report/trace 自动评分。
- 评分维度：PubMed 实体召回、PDF 实体召回、关键报告概念、缺失信息、安全边界、来源分层；任务召回阈值作为健康检查，不计入总分。
- 生成 `15_agent_quality_score.md` 和 `15_case_evaluation_results.json`。
- 当前内容评分平均分 100.0；两个病例在实体召回、关键概念、缺失信息、来源分层和安全边界上均通过。
- 评估发现真实缺陷：原报告 agent 在 demo 病例中串入患者A硬编码值和用药，如 `HGB 100`、`Pi 1.81`、`低分子量肝素钠 2000 IU`。已修改 `12_agentic_graph_rag.py` 和 `14_agentic_graph_rag_with_pdf.py`，改为按病例动态生成解读和用药核查。
- 剩余健康检查：demo 的 PubMed-only 贫血任务召回 1 条，低于阈值 3 条；PDF 证据可补足，但 PubMed 图谱的 `Hb/hemoglobin/anemia` 归一化和贫血任务召回仍可加强。

## Clinical Decision Board
- 生成 `16_clinical_decision_board.py`，把 Agentic Graph RAG 的长报告转换为临床问题清单式展示：患者事实、Agent 判断、PubMed/PDF 来源、缺失信息和风险级别在同一行对齐。
- 第一版固定 6 个高频透析决策问题：容量/血压与透析处方、贫血与 ESA/铁代谢、钾钙磷与 CKD-MBD、血管通路/内瘘、抗凝与用药安全、糖尿病/合并症风险。
- 患者A Board 识别 PubMed 实体 20 个、PDF 实体 17 个；抗凝与用药安全被标为高风险，且没有自动判断低分子量肝素钠 2000 IU 剂量适宜性。
- Demo 病例 Board 未出现患者A硬编码串线；阿哌沙班抗凝问题显示证据不足，不再被 PDF 图谱中的肝素/抗生素相关噪声污染。
- Board 比普通报告更适合汇报展示和医生快速复核，因为每个问题都显式暴露证据来源、缺失数据和不能下结论的边界。
- 剩余问题：证据筛选仍偏“任务级”，部分宽泛 PDF 证据会进入容量/合并症等问题；下一步可做 issue-specific reranker 或证据白名单，将展示证据从“召回相关”提升到“直接支持该行判断”。

## 交互式 Clinical Decision Board
- 生成 `17_create_interactive_decision_board.py` 和 `17_interactive_clinical_decision_board.html`，将 Markdown Board 升级为可离线打开的交互式展板。
- 展板内嵌患者A和 demo 两个病例，支持病例切换、风险/来源筛选、关键词检索和左侧临床问题导航。
- 当前选中问题会同步展示患者事实、Agent 判断、证据来源、缺失信息、风险等级、证据片段和基于 top evidence 自动生成的三元组小图。
- 右侧固定展示病例信息、当前问题缺失信息、使用边界和所有问题的患者事实，适合汇报时说明“系统知道什么、缺什么、为什么不能直接下医嘱”。
- UI 第一版重点服务汇报演示和人工复核；证据图只使用 top evidence，不代表完整知识图谱邻域。
- Headless Chrome 截图确认首屏正常渲染；曾发现按钮默认 `white-space: nowrap` 导致横向溢出，已在问题卡、证据卡和缺失信息项上改为可换行。
- 下一步可增强：将证据三元组小图与完整 curated graph 邻域联动，增加证据强度排序、来源文件跳转和“说明书原文片段”展开。

## Streamlit 部署原型
- 用户反馈 `17_interactive_clinical_decision_board.html` 字体重叠、输入输出不清晰，不适合后续部署；因此阶段 18 改为 Streamlit 应用，而不是继续修静态 HTML。
- 生成 `18_streamlit_app.py`，页面按真实决策链路组织：病例输入、流程总览、Query 形成、多源融合、PubMed/PDF 图谱和最终输出。
- Streamlit app 明确区分输入与输出：输入是自然语言病例/透析前资料；输出是证据召回、风险提示、缺失信息、来源对齐和安全边界，不是医嘱。
- 为了让汇报时直观看到“病例如何形成 query”，Query 页展示结构化病例事实、PubMed 实体链接、PDF/说明书实体链接、6 个临床任务、焦点实体和允许关系。
- 多源融合页用 Sankey 图表达病例事实到 Query、PubMed 图谱、说明书/指南图谱、融合质控和 Board 输出的流向；同时把 PubMed 与 PDF top evidence 分栏展示。
- 图谱页同时展示 PubMed curated graph 和 PDF/说明书图谱：包括全库高连接实体概览、按临床问题召回的 PubMed/PDF 子图，以及 top evidence 三元组融合图。
- 最终输出页保留 Clinical Decision Board，但用表格和选中问题详情替代密集三栏布局，降低字体重叠风险。
- 为了部署和首屏速度，已生成患者A和 demo 两个预计算结果 JSON；粘贴新病例并点击运行时仍可实时跑完整 Agentic Graph RAG。
- Streamlit headless Chrome 截图只捕获加载骨架，不能可靠验证最终前端；本阶段验证改用 smoke test、HTTP health check 和本地服务。
- 剩余改进：如果后续要做正式线上展示，应增加来源文件/原文片段跳转、证据排序 reranker、以及完整图谱邻域展开控制，避免大图再次变成高密度节点图。

## Streamlit 叙事式重设计
- 用户继续反馈 Streamlit v1 仍“不好看”：按钮不清晰、表格太多、不够直观，并希望整体串起来，而不是分开点击 Query、多源融合和结果。
- 阶段 19 将 `18_streamlit_app.py` 从 tabs 导航改为单页连续故事线，按“输入病例 -> 形成 Query -> 双知识库检索 -> 多源融合 -> 图谱展示 -> 输出 Board”的顺序滚动展示。
- 主路径移除了 Streamlit tabs，避免用户自己分散寻找信息；测试确认 `tabs=0`。
- 主路径弱化表格，改用大卡片、流程动画、Sankey 证据流、双图谱并排、融合卡和最终决策卡。
- Query 展示从表格改为 6 个 Query 卡：每张卡包含临床任务、生成的问题和焦点实体，让“病例如何形成 query”更直观。
- 多源融合展示从单独 tab 改成中段核心叙事：先用 Sankey 展示证据流，再用每个临床问题的融合卡并排显示 PubMed 与 PDF/说明书代表证据。
- 图谱展示保留 PubMed curated graph 和 PDF/说明书图谱，但自动聚焦最高风险问题，减少用户手动选择和全图过密。
- 按钮样式加粗并提高对比度，只保留运行、恢复患者A和载入示例三个必要操作。

## 患者A召回展示修正
- 用户反馈患者A示例“召回很低”。排查后发现真实召回池并不低：患者A PubMed 原始任务召回 47 条，PDF/说明书原始任务召回 48 条。
- 低召回观感主要来自展示层：Board 每个问题只展示 2 条 PubMed + 2 条 PDF top evidence，且图谱默认聚焦“抗凝与用药安全”时 PubMed 直接证据为 0，容易让用户误以为整体召回差。
- `18_streamlit_app.py` 已增加召回池诊断：同时显示原始召回池、Board 精选数和代表证据数。
- 每个临床问题卡现在显示任务级原始召回数，例如患者A容量/血压问题 PubMed 12、PDF 8；血管通路问题 PubMed 12、PDF 8，即使 Board 精选后 PubMed 只保留 2 条。
- 图谱默认聚焦策略已从“最高风险问题”改为“双源证据都存在且召回较完整的问题”，让用户先看到 PubMed 和 PDF 两套图谱都在工作的样子。
- 抗凝问题仍保留 PubMed 0 的结果，这是有意义的安全边界：当前 PubMed curated graph 没有低分子量肝素钠透析抗凝剂量直接证据，应该依赖说明书/指南/本地规范人工复核，而不是硬凑证据。

## 病例事实驱动判断修正
- 用户指出容量/血压输出“相当于 agent 什么都没判断”。这个判断是准确的：旧版把“需要结合趋势和症状”作为主要结论，又把 `end-stage renal disease REQUIRES hemodialysis`、`慢性肾脏病 CAUSES 贫血` 这类背景三元组放进代表证据，导致病例事实、图谱证据和决策判断没有真正对齐。
- 根因不是单纯召回不足，而是决策层缺少“病例数值 -> 有限临床判断 -> 直接支持证据”的约束；任务级召回证据也没有经过 issue-specific 展示过滤。
- `16_clinical_decision_board.py` 已加入病例数值解析和问题级判断规则：容量/血压行会读取透前/透后 SBP、透前/透后体重、干体重和设置脱水量，先给出基于单次记录的有限判断，再说明仍需连续趋势和症状。
- 患者A容量/血压当前判断变为：透前 SBP 153 mmHg，低于当前指南片段提到的透前 SBP 160 mmHg 控制界值；透后 SBP 123 mmHg，单次记录未提示明显透后低血压；本次体重下降约 1.1 kg；透后体重较干体重 -0.1 kg，已接近干体重；设置脱水量 1200 ml，与本次体重变化大致一致。基于这一次记录，更像是本次处方达到干体重附近且未见明显低血压信号；是否调整仍需看连续血压、透析间期体重增长和症状。
- 缺失信息也需要病例事实感知。旧版在患者事实已有干体重 58.5 kg 的情况下仍把“干体重”列为缺失信息；已改为动态过滤，患者A容量/血压行现在只保留“透析间期体重增长；血压趋势；低血压症状”。
- 代表证据已收紧为问题直接相关三元组；容量/血压行不再展示 ESRD 需要透析、CKD 导致贫血/心衰等泛背景证据，目前只展示 `维持性血液透析 TREATS 高血压` 和 `血液透析 TREATS 高血压`。
- 这仍不是自动医嘱生成器，而是更接近“病例事实约束下的证据辅助判断”：能判断的地方给出有限结论，不能判断的地方明确缺失数据和证据边界。

## DeepSeek LLM 增强层
- 用户希望先用一个 LLM，但汇报时希望能说“用了三个”。推荐的严谨表述是“一个 DeepSeek 模型，通过三套 prompt 组织成三个逻辑 LLM agent”，而不是“三个不同大模型”。
- 已新增 `llm_client.py`，用 Python 标准库实现 OpenAI-compatible `/chat/completions` 调用，默认 `https://api.deepseek.com` 和 `deepseek-v4-flash`，可通过环境变量切换 `deepseek-v4-pro` 或 `deepseek-chat`。
- 已新增 `llm_agentic_enhancer.py`，包含三个逻辑 agent：病例复核 `Clinical Parser Agent`、图谱 Query 规划 `Graph Query Planner Agent`、证据融合与安全审查 `Evidence Fusion Critic Agent`。
- LLM 不替代图谱检索，不作为知识库来源；它只能基于输入病例事实和已召回的 PubMed/PDF 三元组做病例复核、query 表达增强、证据重排和解释。
- `Evidence Fusion Critic Agent` 被明确约束：不能输出医嘱，不能把 `ASSOCIATED_WITH` 写成因果，剂量/禁忌/处方调整没有直接证据时必须说证据不足。
- 未设置 `DEEPSEEK_API_KEY` 时，系统自动降级为确定性规则版本，并在 Board 和 Streamlit 中显示 LLM 未启用；这使得无 key 环境仍可稳定演示。
- Streamlit 现在会在设置 API key 后绕过预计算缓存，实时运行 LLM 增强结果；如果要关闭真实 API 调用，可以设置 `LLM_ENABLED=0`。
- 已新增 `22_deepseek_llm_setup.md`，记录 PowerShell 环境变量配置和建议汇报表述。

## DeepSeek `.env` 配置
- 用户希望不再每次手动设置 PowerShell 环境变量，并固定使用 `deepseek-v4-pro`。
- 已改为自动读取项目根目录 `.env`。优先级为：已有系统环境变量优先，`.env` 只补充未设置的变量，因此测试脚本可继续用 `LLM_ENABLED=0` 阻止真实 API 调用。
- `.env` 已创建但不包含真实 API key；用户只需填写 `DEEPSEEK_API_KEY=` 这一行。`.gitignore` 已忽略 `.env`，避免初始化 git 后误提交密钥。
- 默认模型已从 `deepseek-v4-flash` 改为 `deepseek-v4-pro`；Streamlit 侧边栏、缓存签名、配置文档和预计算 JSON 状态均已同步。

## Streamlit 工作台式 UI 修正
- 用户反馈新版 UI 仍然不好：整体都是卡片式布局，并且有很多黑色框框的代码块观感。
- 根因是阶段 19 为了减少表格而过度使用 `story-card/final-card/issue-card` 这类圆角白色模块；同时侧边栏和说明文字中的反引号会被 Streamlit 渲染成代码样式，视觉上像黑色或深色代码块。
- 阶段 24 将主路径从“卡片网格”改为“工作台式信息架构”：事实矩阵、Query 时间线、证据融合矩阵、单列决策行、分隔线和左侧风险色条。
- 可见文案中的反引号已移除；CSS 覆盖 `code/pre/stCodeBlock`，即使后续出现代码样式，也不会显示成黑底代码块。
- 当前仍保留少量 HTML class 名称如 `story-card/final-card`，但视觉样式已被改成行式分隔，不再是圆角白卡。后续若继续精修，可再重命名类名，但这不影响用户可见 UI。

## 嵌入式流程动画展示层（阶段 25）
- 18 的问题不是再调样式能解决：满屏 `<>` 来自手拼 HTML 的前导缩进被 Streamlit Markdown 当成缩进代码块（标签当字面文本显示）；"像 AI"来自一个 `css()` 函数 580 行 + 新旧两套渲染函数并存。补丁救不回来，因此新建 19 展示层，后端 agent/图谱/数据/LLM 全部复用不改。
- 用嵌入式自包含 HTML/JS 动画（`components.html` 注入），而不是纯 Streamlit：Streamlit 声明式整页刷新模型做不出流畅的逐帧动画 + 图谱节点生长。
- 动画把 agentic 真实六步可视化：病例拆解 → 实体链接 → Query 规划 → 双图谱检索 → 融合质控 → 决策输出；中央 SVG 放射图谱（root → 6 Query → 证据）随幕点亮、连线生长、信号流光；自动播放可暂停，`#scene=N` 直达。
- 同时导出可独立打开的 `19_flow_animation_demo.html`：既是离线汇报备份，又绕开"headless 截 Streamlit 只得加载骨架"的坑做视觉验证。
- 数据接口复用 `agent_output`（retrieval.by_task / pdf_result.by_task / tasks / linked_entities）与 `board`（board_rows 的 top_evidence / risk_level）；payload builder 不依赖 pandas，便于 smoke test 断言。
