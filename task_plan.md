# 三元组质量控制计划

## 目标
对 `04_clean_triple_summary_esrd.csv` 做第一版自动质量控制，生成可用于 PubMed-only Agentic Graph RAG 原型的标注数据和质量报告。原始文件不修改。

## 阶段
| 阶段 | 状态 | 内容 |
|---|---|---|
| 1. 数据体检 | complete | 检查字段、关系分布、置信度、计数、空值、重复和异常样例 |
| 2. 规则设计 | complete | 定义保留、降权、复核、疑似剔除规则 |
| 3. 自动标注 | complete | 为每条边生成 QC flags、质量分、推荐动作 |
| 4. 输出产物 | complete | 生成 flagged/pass/review/drop/conflict/report 文件 |
| 5. 抽样复核 | complete | 查看关键问题样例，确认规则不过度过滤 |
| 6. 入图判定 | complete | 二次判断 `keep` 与 `keep_low_evidence`，生成主图/弱证据/候选证据分层 |
| 7. 建图输入生成 | complete | 生成 PubMed 图谱节点、主图边和 context-only 证据池 |
| 8. 可视化建图 | complete | 生成交互式图谱浏览器、GraphML 和 Neo4j 导入脚本 |
| 9. 图谱合理性审计 | complete | 检查当前图谱的结构完整性、实体类型、同义词、关系语义和可疑边 |
| 10. Graph RAG 检索原型 | complete | 基于 curated graph 生成病例/查询到图谱证据包的检索脚本 |
| 11. 患者A证据召回 | complete | 读取患者A透析前资料，补充中文别名，生成患者A evidence pack |
| 12. Agentic Graph RAG | complete | 构建多阶段 agent 原型，基于患者A evidence pack 生成透析前辅助报告 |
| 13. PDF三元组QC与建图 | complete | 处理 `ckd_pdf_triple_summary.csv`，按药品说明书/指南共识分层生成 PDF 证据图 |
| 14. 接入PDF证据Agent | complete | 在患者A Agentic Graph RAG 中加入说明书/指南 PDF 证据补充 |
| 15. 病例评估集与质量评分 | complete | 构建病例评估集，自动评估 Agentic Graph RAG 的召回、证据、缺失信息和安全边界 |
| 16. Clinical Decision Board | complete | 生成临床问题清单式报告，将患者事实、证据来源、缺失信息和风险级别对齐展示 |
| 17. 交互式展板 | complete | 生成可离线打开的交互式 Clinical Decision Board 展示页 |
| 18. Streamlit部署原型 | complete | 构建清晰展示输入、Query形成、Agentic Graph RAG、多源融合和输出的 Streamlit 应用 |
| 19. Streamlit叙事式重设计 | complete | 将 Streamlit 从分散 tabs/table 改为单页连续故事线，突出输入、证据流、双图谱和输出 |
| 20. 患者A召回展示修正 | complete | 区分原始召回池与精选证据，修正患者A示例看起来召回偏低的问题 |
| 21. 病例事实驱动判断 | complete | 强化 Board 的病例数值判断，并收紧代表证据，避免泛证据冒充决策依据 |
| 22. DeepSeek LLM增强层 | complete | 用一个 DeepSeek 模型实现病例解析、Query规划、证据融合/审查三个逻辑 LLM agent |
| 23. DeepSeek .env配置 | complete | 自动读取项目根目录 `.env`，固定默认模型为 `deepseek-v4-pro`，避免手动设置环境变量 |
| 24. Streamlit工作台式UI | complete | 去除过度卡片化和黑色代码块观感，改为连续工作台、流程线和决策行布局 |

## 预期产物
- `05_triple_qc_flagged_esrd.csv`
- `05_triple_qc_pass_esrd.csv`
- `05_triple_qc_review_esrd.csv`
- `05_triple_qc_drop_candidates_esrd.csv`
- `05_reverse_conflict_pairs_esrd.csv`
- `05_triple_qc_report.md`
- `quality_control_triples.py`

## 规则原则
- 不直接删除原始三元组，只输出推荐动作。
- 有方向关系优先检查反向冲突。
- `ASSOCIATED_WITH` 和 `COMPARED_WITH` 作为弱方向关系，不按因果边处理。
- 保留证据句，后续 Graph RAG 仍需回到原文。

## 错误记录
| 错误 | 处理 |
|---|---|
| PowerShell here-string 缺少终止符，导致 4 个并行体检命令未执行 | 改用 `@'...'@ | python -` 形式执行内联 Python |
| PowerShell 管道内联 Python 时，脚本中的中文检索词被转成问号 | 改用 Unicode escape 字符串进行关键词精确检查 |
| 使用 Bash 风格 `python - <<'PY'` 检查 Playwright，PowerShell 不支持 | 改用 PowerShell here-string 管道到 Python |
| 临时检查脚本按固定标题切分 `10_demo_evidence_pack.md` 时出现 IndexError | 改用逐行定位 context-only 段检查 |
| 逐行检查中按中文“建议补充”标题定位出现 StopIteration | 改用下一个 Markdown 二级标题 `## ` 作为 context-only 段落结束 |
| 精确查询 PDF 关键边时漏写 PowerShell here-string 终止符 | 补齐 `'@ | python -` 后重新执行 |
| 并行运行 `py_compile` 和 smoke test 时同时写 `__pycache__`，出现 WinError 5 | 清理 `__pycache__` 后顺序运行编译和 smoke test |
| Chrome headless 截 Streamlit 页面只捕获加载骨架 | 不保留误导截图；改用 Streamlit health check、smoke test 和本地服务验证 |

## 完成结果
- 已生成第一版自动 QC 脚本：`quality_control_triples.py`。
- 已生成全部预期 QC 产物。
- 建议第一版 PubMed-only Graph RAG 主图使用 `05_triple_qc_pass_esrd.csv`，并将 `05_triple_qc_review_esrd.csv` 作为方向复核与候选证据池。

## 新增阶段 6 产物
- `06_graph_edge_decisions_esrd.csv`
- `06_graph_core_edges_esrd.csv`
- `06_graph_supporting_edges_esrd.csv`
- `06_graph_context_only_edges_esrd.csv`
- `06_graph_edge_decision_report.md`
- `decide_graph_edges.py`

## 阶段 7 产物
- `07_pubmed_graph_nodes_esrd.csv`
- `07_pubmed_graph_edges_esrd.csv`
- `07_pubmed_context_evidence_pool_esrd.csv`
- `07_pubmed_graph_import_summary.md`
- `build_pubmed_graph_files.py`

## 阶段 8 产物
- `08_pubmed_graph_explorer.html`
- `08_pubmed_esrd.graphml`
- `08_neo4j_import.cypher`
- `08_graph_build_summary.md`
- `create_graph_outputs.py`
- `assets/cytoscape.min.js`
- `assets/lucide.min.js`

## 阶段 8 验证
- `08_pubmed_esrd.graphml` 已通过 XML 解析。
- `08_pubmed_graph_explorer.html` 内联 JavaScript 已通过 Node 语法解析。
- `08_pubmed_graph_explorer.html` 已改为本地依赖脚本，不依赖外部 CDN。
- 本机未安装 Playwright/Puppeteer，未做自动截图验证。

## 阶段 9 产物
- `09_graph_reasonableness_audit.md`
- `09_suspicious_graph_edges_esrd.csv`
- `09_entity_normalization_candidates_esrd.csv`
- `audit_and_curate_graph.py`

## 阶段 10 产物
- `10_graph_rag_retriever.py`
- `10_demo_patient_case.txt`
- `10_demo_evidence_pack.md`

## 阶段 11 产物
- `11_patientA_evidence_pack.md`
- `11_patientA_evidence_pack_pre_alias.md`

## 阶段 12 产物
- `12_agentic_graph_rag.py`
- `12_patientA_agentic_graph_rag_report.md`
- `12_patientA_agent_trace.json`

## 阶段 12 验证
- `12_agentic_graph_rag.py` 已成功处理 `患者A_透析前诊疗资料与处方总结.md`。
- 患者A识别实体 20 个，生成 6 个检索任务，候选主图边 140 条，context-only 证据 28 条。
- 抗凝/用药任务未找到低分子量肝素钠透析抗凝剂量的直接图谱证据，报告中已降级为 `insufficient`。
- `python -m py_compile 12_agentic_graph_rag.py 10_graph_rag_retriever.py` 已通过。

## 阶段 13 预期产物
- `13_process_pdf_triples.py`
- `13_pdf_triple_qc_flagged.csv`
- `13_pdf_graph_nodes.csv`
- `13_pdf_graph_edges.csv`
- `13_pdf_context_evidence_pool.csv`
- `13_pdf_triple_qc_report.md`

## 阶段 13 验证
- 输入 `ckd_pdf_triple_summary.csv` 共 1169 条。
- PDF 图谱节点 118 个，主图边 487 条，context/review 证据 682 条。
- 主图边无缺失端点、自环和重复 directed SPO。
- 促红细胞生成素治疗贫血/肾性贫血进入 core；冲突的 `促红细胞生成素 CAUSES 贫血` 保留在 review。
- `高钙血症 REQUIRES 骨化三醇`、`超敏反应 REQUIRES 左卡尼汀` 等说明书副作用语境误抽已降级。

## 阶段 14 产物
- `14_agentic_graph_rag_with_pdf.py`
- `14_patientA_agentic_graph_rag_with_pdf_report.md`
- `14_patientA_agentic_graph_rag_with_pdf_trace.json`

## 阶段 14 验证
- PubMed 图谱识别患者A实体 20 个；PDF 图谱识别患者A实体 17 个。
- 6 个任务均生成 PDF 证据补充。
- PDF 证据补足促红细胞生成素/贫血、钙磷监测、血管通路和肝素相关证据。
- 未检出低分子量肝素钠 2000 IU 的直接说明书剂量证据；抗凝剂量判断仍不能自动给出。
- `python -m py_compile 14_agentic_graph_rag_with_pdf.py 13_process_pdf_triples.py 12_agentic_graph_rag.py 10_graph_rag_retriever.py` 已通过。

## 阶段 15 预期产物
- `15_case_eval_set.json`
- `15_run_case_evaluation.py`
- `15_case_evaluation_results.json`
- `15_agent_quality_score.md`
- `15_eval_outputs/`

## 阶段 15 验证
- 评估集包含 2 个病例：患者A和 demo ESRD/房颤/高钾/贫血病例。
- 自动生成每个病例的综合 report 和 trace。
- 内容评分平均分 100.0；两个病例均通过实体召回、关键概念、缺失信息、来源分层和安全边界检查。
- 评估发现并修复了多病例报告中的患者A硬编码串线：`HGB 100`、`Pi 1.81`、`低分子量肝素钠 2000 IU` 等不再出现在 demo 病例报告中。
- 健康检查仍提示 demo 的 PubMed-only 贫血任务召回 1 条，低于阈值 3 条；PDF 证据可补足，但 PubMed 图谱的 Hb/贫血别名和证据召回还可加强。
- `python -m py_compile 15_run_case_evaluation.py 14_agentic_graph_rag_with_pdf.py 12_agentic_graph_rag.py` 已通过。

## 阶段 16 预期产物
- `16_clinical_decision_board.py`
- `16_patientA_clinical_decision_board.md`
- `16_patientA_clinical_decision_board.json`
- `16_eval_outputs/`

## 阶段 16 验证
- `16_clinical_decision_board.py` 已生成患者A Clinical Decision Board，并支持 `--eval-set 15_case_eval_set.json` 批量生成病例 Board。
- 患者A Board 包含 6 个临床问题：容量/血压与透析处方、贫血与 ESA/铁代谢、钾钙磷与 CKD-MBD、血管通路/内瘘、抗凝与用药安全、糖尿病/合并症风险。
- 患者A Board 识别 PubMed 实体 20 个、PDF 实体 17 个；输出 Markdown 和 JSON 两种格式。
- 批量评估生成 2 个病例 Board：`patientA` 与 `demo_esrd_af_hyperkalemia`。
- Demo Board 未检出患者A硬编码串线；阿哌沙班抗凝行显示“未召回足够证据/未召回可展示证据”，不强行给出剂量判断。
- `python -m py_compile 16_clinical_decision_board.py 14_agentic_graph_rag_with_pdf.py 12_agentic_graph_rag.py` 已通过。
- 剩余改进：Board 的证据展示排序仍可继续加强，部分 PDF 泛化证据会进入容量/风险等宽问题；PubMed-only 贫血召回仍偏弱。

## 阶段 17 预期产物
- `17_create_interactive_decision_board.py`
- `17_interactive_clinical_decision_board.html`
- `17_interactive_board_screenshot.png`

## 阶段 17 验证
- `17_create_interactive_decision_board.py` 已读取患者A和 `16_eval_outputs` 中的病例 Board JSON，生成单页离线 HTML。
- 交互式展板支持病例切换、关键词检索、风险筛选、来源筛选、问题点击切换、当前问题摘要复制、缺失信息勾选和证据三元组小图。
- HTML 内嵌 2 个病例：`patientA` 和 `demo_esrd_af_hyperkalemia`，每个病例各 6 个临床问题。
- `python -m py_compile 17_create_interactive_decision_board.py` 已通过。
- 已用 Node `--check` 验证内联 JavaScript 语法。
- 已用 Chrome headless 打开本地 HTML 并生成 `17_interactive_board_screenshot.png`；截图确认首屏正常渲染，横向溢出已修正。

## 阶段 18 预期产物
- `18_streamlit_app.py`
- `18_streamlit_smoke_test.py`
- `18_streamlit_patientA_result.json`
- `18_streamlit_demo_result.json`
- `18_streamlit_run.log`
- `requirements.txt`

## 阶段 18 验证
- `18_streamlit_app.py` 已实现 Streamlit 部署原型，主流程包括病例输入、Query 形成、多源融合、PubMed/PDF 图谱和最终输出。
- 应用默认读取患者A和 demo 的预计算结果，避免首屏加载时长；用户粘贴新病例并点击运行时会实时执行完整 Agentic Graph RAG。
- 已生成 `18_streamlit_patientA_result.json` 和 `18_streamlit_demo_result.json`，两个病例均包含 6 个临床问题。
- `python -m py_compile 18_streamlit_app.py 18_streamlit_smoke_test.py` 已通过。
- `python 18_streamlit_smoke_test.py` 已通过：demo 病例生成 6 个 Board 行、6 个 Query 任务、PubMed 实体 14 个、PDF 实体 9 个，并能生成 Sankey 和图谱 figure。
- Streamlit 本地服务已启动在 `http://localhost:8502`，`/_stcore/health` 返回 `ok`。
- Chrome headless 截图对 Streamlit 前端等待不可靠，只捕获加载骨架；未保留该截图作为验证产物。

## 阶段 19 产物
- 更新 `18_streamlit_app.py`

## 阶段 19 验证
- `18_streamlit_app.py` 已从 tabs/table 分散浏览改为单页连续故事线：病例输入、流程总览、病例到 Query、双知识库检索融合、PubMed/PDF 图谱、最终 Clinical Decision Board 依次展示。
- 主路径不再使用 Streamlit tabs；Streamlit 测试确认 `tabs=0`。
- 主路径不再把大表格作为主要视觉，改为事实卡、Query 卡、证据融合卡、Sankey 图、双图谱和最终决策卡。
- 按钮样式已加粗并提高对比度，只保留必要按钮：运行 Agentic Graph RAG、恢复患者A、载入示例。
- `python -m py_compile 18_streamlit_app.py 18_streamlit_smoke_test.py` 已通过。
- `python 18_streamlit_smoke_test.py` 已通过。
- Streamlit 本地服务已重启，`http://localhost:8502/_stcore/health` 返回 `ok`。

## 阶段 20 产物
- 更新 `18_streamlit_app.py`

## 阶段 20 验证
- 患者A真实原始召回池：PubMed 47 条、PDF/说明书 48 条。
- 患者A Board 精选后：PubMed 32 条、PDF/说明书 47 条，最终代表证据 22 条；此前界面只强调精选/代表证据，容易被误读为召回低。
- 已在 Streamlit 中新增“召回诊断”，同时展示原始召回池、Board 精选和代表证据数量。
- 每个临床问题卡从只显示 Board 精选数，改为显示任务级原始召回数，并保留精选数作为安全过滤结果。
- 图谱默认聚焦策略从“最高风险问题”改为“PubMed 与 PDF 两侧都有证据且召回较完整的问题”；患者A默认聚焦到“容量/血压与透析处方”，召回池为 PubMed 12、PDF 8。
- `python -m py_compile 18_streamlit_app.py 18_streamlit_smoke_test.py` 已通过。
- `python 18_streamlit_smoke_test.py` 已通过。
- Streamlit 本地服务已重启，`http://localhost:8502/_stcore/health` 返回 `ok`。

## 阶段 21 产物
- 更新 `16_clinical_decision_board.py`
- 更新 `16_patientA_clinical_decision_board.md`
- 更新 `16_patientA_clinical_decision_board.json`
- 更新 `18_streamlit_patientA_result.json`
- 更新 `18_streamlit_demo_result.json`
- 更新 `18_streamlit_app.py`

## 阶段 21 验证
- 容量/血压问题的 Agent 判断已从泛泛“需要结合”改为基于病例事实的有限判断：透前 SBP 153、透后 SBP 123、本次体重下降 1.1 kg、透后体重较干体重 -0.1 kg、设置脱水 1200 ml。
- 新判断明确说明：本次记录更像达到干体重附近且未见明显低血压信号；是否调整仍需连续血压、透析间期体重增长和症状。
- 缺失信息已改为病例事实感知式过滤；患者A容量/血压行已有干体重 58.5 kg，因此缺失信息不再错误显示“干体重”。
- 代表证据已收紧为问题直接相关三元组；容量/血压问题不再展示 `end-stage renal disease REQUIRES hemodialysis` 或 `慢性肾脏病 CAUSES 贫血/心力衰竭` 作为代表证据。
- 容量/血压当前代表证据为：`维持性血液透析 TREATS 高血压`、`血液透析 TREATS 高血压`。
- `python -m py_compile 16_clinical_decision_board.py 18_streamlit_app.py 18_streamlit_smoke_test.py` 已通过。
- `python 18_streamlit_smoke_test.py` 已通过。
- Streamlit 本地服务已重启，`http://localhost:8502/_stcore/health` 返回 `ok`。

## 阶段 22 产物
- `llm_client.py`
- `llm_agentic_enhancer.py`
- `22_deepseek_llm_setup.md`
- 更新 `16_clinical_decision_board.py`
- 更新 `18_streamlit_app.py`
- 更新 `18_streamlit_smoke_test.py`
- 更新 `16_patientA_clinical_decision_board.md`
- 更新 `16_patientA_clinical_decision_board.json`
- 更新 `18_streamlit_patientA_result.json`
- 更新 `18_streamlit_demo_result.json`

## 阶段 22 验证
- 已实现 OpenAI-compatible DeepSeek 调用层，默认 `DEEPSEEK_BASE_URL=https://api.deepseek.com`，默认 `DEEPSEEK_MODEL=deepseek-v4-flash`。
- 已实现一个模型复用为三个逻辑 LLM agent：`Clinical Parser Agent`、`Graph Query Planner Agent`、`Evidence Fusion Critic Agent`。
- LLM 只增强病例复核、Query 表达、证据重排和安全审查；PubMed 图谱与说明书/指南图谱仍是事实来源。
- 未设置 API key 时，系统自动降级为确定性 Graph RAG，并在 Board/Streamlit 中显示 LLM 未启用状态。
- Streamlit 设置了 API key 时会绕过预计算缓存，实时运行 LLM 增强结果；`18_streamlit_smoke_test.py` 显式设置 `LLM_ENABLED=0`，避免测试产生真实 API 调用。
- `python -m py_compile llm_client.py llm_agentic_enhancer.py 16_clinical_decision_board.py 18_streamlit_app.py 18_streamlit_smoke_test.py` 已通过。
- `python 18_streamlit_smoke_test.py` 已通过。
- Streamlit 本地服务已重启，`http://localhost:8502/_stcore/health` 返回 `ok`。

## 阶段 23 产物
- `.env`
- `.env.example`
- `.gitignore`
- 更新 `llm_client.py`
- 更新 `18_streamlit_app.py`
- 更新 `22_deepseek_llm_setup.md`
- 更新 `16_patientA_clinical_decision_board.md`
- 更新 `16_patientA_clinical_decision_board.json`
- 更新 `18_streamlit_patientA_result.json`
- 更新 `18_streamlit_demo_result.json`

## 阶段 23 验证
- `llm_client.py` 已支持自动读取项目根目录 `.env`，且默认不覆盖已有系统环境变量。
- `.env` 当前只包含空 `DEEPSEEK_API_KEY` 和固定配置：`DEEPSEEK_BASE_URL=https://api.deepseek.com`、`DEEPSEEK_MODEL=deepseek-v4-pro`、`LLM_ENABLED=1`。
- `.gitignore` 已忽略 `.env`、`__pycache__/`、Python 缓存和 Streamlit 运行日志。
- Streamlit 的 LLM 缓存签名和侧边栏文案已同步改为 `.env` 配置，默认模型固定为 `deepseek-v4-pro`。
- 重新生成患者A和 demo 预计算 JSON；无 API key 时 `llm_active=False`，模型状态显示 `deepseek-v4-pro`。
- `python -m py_compile llm_client.py llm_agentic_enhancer.py 16_clinical_decision_board.py 18_streamlit_app.py 18_streamlit_smoke_test.py` 已通过。
- `python 18_streamlit_smoke_test.py` 已通过。
- Streamlit 本地服务已重启，`http://localhost:8502/_stcore/health` 返回 `ok`。

## 阶段 24 产物
- 更新 `18_streamlit_app.py`

## 阶段 24 验证
- 主页面从密集圆角卡片改为工作台式布局：标题区、输入输出说明、流程线、事实矩阵、Query 时间线、证据融合矩阵和单列决策行。
- CSS 已弱化 `story-card`、`final-card`、`issue-card` 等旧类的卡片视觉：去掉白色卡片边框/圆角/阴影，改为分隔线和左侧色条。
- 页面可见文案中的反引号已移除，避免 Streamlit 渲染成黑色或深色代码块观感。
- CSS 已覆盖 `code/pre/stCodeBlock`，即使未来出现代码样式，也会显示为普通文本而不是黑色代码块。
- 静态检查未发现 `st.code`、反引号或“卡片”可见文案。
- `python -m py_compile 18_streamlit_app.py 18_streamlit_smoke_test.py` 已通过。
- `python 18_streamlit_smoke_test.py` 已通过。
- Streamlit 本地服务已启动，`http://localhost:8502/_stcore/health` 返回 `ok`。

## 阶段 25：嵌入式流程动画 + 展示层重做
- 目标：新建 `19_streamlit_app.py` 替换 18 的展示层（18 保留对照），后端 agent/两套图谱/数据/LLM 层不动；用自包含 HTML/JS 动画演示 agentic graph RAG 六步（病例拆解 → 实体链接 → Query 规划 → 双图谱检索 → 融合质控 → 决策输出），配合双知识图谱节点逐个点亮、连线生长；自动播放可暂停。
- 根因诊断：18 满屏 `<>` = 手拼 HTML 带前导缩进，被 Streamlit Markdown 当成缩进代码块，标签被当字面文本显示；"像 AI / 不好看" = `css()` 一个函数 580 行（532-1113）+ 新旧两套渲染函数并存（旧 tab 版 1233-1426 + 叙事版 1518-1819）。
- 技术路线：嵌入式网页动画（手写 SVG + requestAnimationFrame，确定性布局，无外部库依赖，避开 iframe 加载本地 JS 的坑）；同时产出可独立打开的 `19_flow_animation_demo.html`（离线汇报 + headless 截图验证）。
- 计划产物：`flow_animation.py`（build_animation_payload + render_animation_html）、`19_streamlit_app.py`、`19_flow_animation_demo.html`、`19_streamlit_smoke_test.py`。
- 验证：py_compile → smoke test（payload 结构 + board 6 行）→ 独立 HTML headless 截图查首屏 → streamlit health check。
- 安全口径不变：证据辅助判断非医嘱；ASSOCIATED_WITH 非因果；无直接证据不下剂量结论（抗凝行仍显示证据不足）。

## 阶段 25 验证（2026-06-05 完成）
- 产物：`flow_animation.py`、`flow_animation_template.html`、`19_streamlit_app.py`、`19_streamlit_smoke_test.py`、导出的 `19_flow_animation_demo.html`。
- 暗色仪表盘 + SVG 放射图谱：六幕（病例拆解 / 实体链接 / Query 规划 / 双图谱检索 / 融合质控 / 决策输出）自动播放可暂停，节点点亮、连线生长、信号流光；支持 `#scene=N&autoplay=0` 直达某一幕。
- `python -m py_compile` 通过；`D:\Anaconda3\python.exe 19_streamlit_smoke_test.py` 通过（smoke_ok / tasks=6 / board=6 / raw_pubmed=47 / raw_pdf=48 / html_len≈95k）。
- headless 截独立 HTML 验证 scene1/4/6 视觉正常（中文正常、无 `<>`）。Streamlit 8503 `/_stcore/health` 返回 ok。
- 踩坑1：`render_animation_html` 用 `str.replace` 全局替换，把引擎 JS 里当哨兵用的 `__FLOW_PAYLOAD__` 字面量也换成了整段 JSON，撑坏脚本导致页面全空 → 改哨兵为"能 JSON.parse 出 tasks 即用，否则用内置 demo"。
- 踩坑2：PATH 的 `python` 是 Python 3.10 没装 streamlit，需用 `D:\Anaconda3\python.exe`。
- 踩坑3：headless `--virtual-time-budget` 不推进 `performance.now()`，截不到自动播放的后续幕 → 加 `#scene=N` 直达参数用于截图验证。
