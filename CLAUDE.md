# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目是什么

医学 Graph RAG 临床决策辅助原型，面向 ESRD / 维持性血液透析（终末期肾病）透析前评估。从 PubMed 文献三元组和药品说明书/指南 PDF 三元组构建两套知识图谱，对单个病例做确定性证据召回 + agentic 推理，输出"临床问题清单式"决策板（Clinical Decision Board）。最终交付物是 Streamlit 演示应用 `18_streamlit_app.py`。

设计/汇报口径（硬约束）：输出是"病例事实约束下的证据辅助判断"，不是医嘱；能判断处给有限结论，不能判断处显式标注缺失数据和证据边界。

## 组织原则：文件名编号 = 流水线阶段号

第 N 阶段脚本读取上一阶段产物、写出本阶段产物，文件名前缀的数字标明阶段。`task_plan.md`（阶段清单 + 踩坑记录）、`progress.md`（时间线）、`findings.md`（数据/图谱统计与决策）是项目的"记忆"——改动前先读这三个。

数据流：

```
PubMed 支线:
04_clean_triple_summary_esrd.csv (9967 条, 输入)
  → quality_control_triples.py    → 05_triple_qc_pass_esrd.csv (+ flagged/review/drop/conflicts)
  → decide_graph_edges.py         → 06_graph_{core,supporting,context_only}_edges_esrd.csv
  → build_pubmed_graph_files.py   → 07_pubmed_graph_{nodes,edges}_esrd.csv + context 池
  → create_graph_outputs.py       → 08_*（交互 HTML / GraphML / Neo4j cypher）
  → audit_and_curate_graph.py     → 09_curated_*   ← 下游真正使用的 PubMed 图

PDF/说明书支线:
ckd_pdf_triple_summary.csv (1169 条, 输入)
  → 13_process_pdf_triples.py     → 13_pdf_graph_{nodes,edges}.csv + context 池

检索 / agentic 主线:
10_graph_rag_retriever.py         确定性检索器，跑在 09_curated_* 上
12_agentic_graph_rag.py           PubMed-only agentic RAG（病例 → 6 个 agent → 报告 + trace）
14_agentic_graph_rag_with_pdf.py  在 12 之上叠加 PDF 证据 agent
16_clinical_decision_board.py     把 agentic 输出转成 6 行临床问题 Board，并调用 LLM 增强层
15_run_case_evaluation.py         对 15_case_eval_set.json 批量评估（subprocess 调 14）

可选 LLM 增强层（默认关闭，无 key 时降级为纯规则）:
llm_client.py             OpenAI-compatible DeepSeek 客户端（标准库 urllib，读 .env）
llm_agentic_enhancer.py   一个 DeepSeek 模型 + 三套 prompt = 三个逻辑 agent（病例解析 / Query 规划 / 证据融合审查）

展示:
17_create_interactive_decision_board.py   离线 HTML 展板
18_streamlit_app.py                       旧版展示应用（白底分栏），保留对照；18_streamlit_smoke_test.py 是其测试
19_streamlit_app.py                       主演示应用：嵌入式流程动画版（六幕 agentic 演示 + 双图谱节点点亮/连线生长）
flow_animation.py + flow_animation_template.html   动画 payload 构建 + 自包含 HTML/JS 引擎；可导出 19_flow_animation_demo.html 离线打开；19_streamlit_smoke_test.py 是其测试

病例输入: 患者A_透析前诊疗资料与处方总结.md（真实演示病例）, 10_demo_patient_case.txt（合成 demo）
```

## 关键架构约定

- **核心流水线（04→16）只用 Python 标准库**（csv/json/re/argparse/urllib/collections/pathlib），无 pandas/numpy。只有 `18_streamlit_app.py` 需要第三方包（requirements.txt：streamlit/pandas/plotly/networkx）。LLM 调用也是手写 urllib，不依赖 openai 包。
- **编号脚本不能被正常 import**（模块名不能以数字开头）。下游脚本用 `importlib.util.spec_from_file_location` 加载 `10_/12_/13_/14_` 等；非编号模块（`audit_and_curate_graph`、`create_graph_outputs`、`llm_client`、`llm_agentic_enhancer`）则用普通 `import`。
- **两套证据图谱全程分开**：PubMed curated 图（`09_curated_*`）与 PDF 说明书/指南图（`13_pdf_*`）。`ASSOCIATED_WITH`/`COMPARED_WITH` 当弱/对称关系，绝不写成因果；无直接证据时不下剂量/禁忌结论（如低分子量肝素钠 2000 IU 抗凝剂量被有意保留为"证据不足"）。
- **LLM 是 opt-in 增强，不是知识来源**：`.env` 没有 `DEEPSEEK_API_KEY` 时全链路降级为确定性规则，Board/Streamlit 显示"LLM 未启用"；事实依据始终来自两套图谱。

## 常用命令

所有脚本都用相对路径，**必须在项目根目录运行**。解释器用 Anaconda `D:\Anaconda3\python.exe`（Python 3.13）。**坑：PATH 里的 `python` 是另一套 Python 3.10，没装 streamlit/pandas/plotly**——凡需第三方包的脚本（18/19 app 及其 smoke test、启动 streamlit）必须用 `D:\Anaconda3\python.exe`；纯标准库的核心流水线用哪个都行。

```powershell
# 安装 Streamlit 应用依赖（核心流水线不需要）
pip install -r requirements.txt

# 重建 PubMed 图谱（必须按顺序）
python quality_control_triples.py
python decide_graph_edges.py
python build_pubmed_graph_files.py
python create_graph_outputs.py
python audit_and_curate_graph.py

# 重建 PDF/说明书图谱
python 13_process_pdf_triples.py

# 跑患者A的 agentic RAG / 生成 Board
python 12_agentic_graph_rag.py
python 14_agentic_graph_rag_with_pdf.py
python 16_clinical_decision_board.py                                   # 患者A
python 16_clinical_decision_board.py --eval-set 15_case_eval_set.json  # 批量

# 病例评估集
python 15_run_case_evaluation.py

# 启动主演示应用（流程动画版），然后访问 http://localhost:8503/_stcore/health 应返回 ok
& 'D:\Anaconda3\python.exe' -m streamlit run 19_streamlit_app.py --server.port 8503
# 旧版对照：streamlit run 18_streamlit_app.py --server.port 8502
```

多数脚本支持 `--case-file/--report/--trace/--json` 等参数覆盖默认输入输出（见各脚本 `parse_args()`），默认值已指向对应阶段文件，通常无参直接运行即可。

## 验证（本项目既有约定）

改动后依次执行（**不要并行**）：

```powershell
python -m py_compile <改动的文件>     # 语法检查
python 18_streamlit_smoke_test.py     # 期望 smoke_ok / board_rows=6 / tasks=6；脚本内部强制 LLM_ENABLED=0，不发真实 API
```

改 Streamlit 后重启服务并查 `/_stcore/health` 返回 `ok`。

- **不要并行跑 py_compile 和 smoke test**：Windows 下 `__pycache__` 写入竞争会报 WinError 5。
- **不要用 Chrome headless 截 Streamlit 页面做验证**：只会截到加载骨架（已知坑）。用 smoke test + health check。
- **PowerShell 管道里别传中文路径**（如患者A的 md 文件名）：会被编码成 `?` 导致 OSError。依赖脚本内置的 `CASE_FILE`/`PATIENT_A_FILE` 常量，不要把中文路径当 CLI 参数传。

## LLM 配置

配置写在项目根 `.env`（已被 .gitignore 忽略；模板见 `.env.example`）。固定模型 `deepseek-v4-pro`，base URL `https://api.deepseek.com`，临时关闭设 `LLM_ENABLED=0`。汇报口径：一个 DeepSeek 模型通过三套 prompt 组织成三个逻辑 agent，不是三个不同大模型。
