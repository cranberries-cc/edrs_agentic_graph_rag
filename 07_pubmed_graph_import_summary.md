# PubMed ESRD 图谱导入摘要

## 文件
- 节点：`07_pubmed_graph_nodes_esrd.csv`
- 主图边：`07_pubmed_graph_edges_esrd.csv`
- context-only 证据池：`07_pubmed_context_evidence_pool_esrd.csv`

## 规模
- 节点数：256
- 主图边数：3690
- context-only 证据条数：1344

## 边层级
- supporting: 2261
- core: 1429

## 关系分布
- ASSOCIATED_WITH: 1443
- REDUCES: 637
- IMPROVES: 474
- REQUIRES: 304
- CAUSES: 187
- REGULATES: 150
- COMPARED_WITH: 141
- INCREASES_RISK_OF: 133
- TREATS: 95
- CONTRIBUTES_TO: 36
- DECREASES_RISK_OF: 31
- PREDICTS: 29
- COMPLICATES: 20
- BIOMARKER_OF: 6
- PREVENTS: 4

## 实体类型分布
- Drug_Chemical: 63
- Disease: 57
- Procedure_Treatment: 39
- Biomarker_LabIndicator: 31
- Outcome: 30
- Biological_Process: 22
- RiskFactor_Exposure: 14

## Top 节点
- chronic kidney disease (Disease): degree=296, weighted_degree=206.288
- mortality (Outcome): degree=279, weighted_degree=194.784
- dialysis (Procedure_Treatment): degree=255, weighted_degree=174.921
- hemodialysis (Procedure_Treatment): degree=235, weighted_degree=160.713
- end-stage renal disease (Disease): degree=191, weighted_degree=130.015
- all-cause mortality (Outcome): degree=153, weighted_degree=103.869
- death (Outcome): degree=148, weighted_degree=99.457
- eGFR (Biomarker_LabIndicator): degree=142, weighted_degree=96.855
- heart failure (Disease): degree=129, weighted_degree=86.176
- complications (Outcome): degree=125, weighted_degree=85.094
- end-stage kidney disease (Disease): degree=123, weighted_degree=83.192
- survival (Outcome): degree=123, weighted_degree=83.021
- diabetes (Disease): degree=118, weighted_degree=78.364
- peritoneal dialysis (Procedure_Treatment): degree=113, weighted_degree=76.518
- albumin (Drug_Chemical): degree=111, weighted_degree=71.928
- sodium (Drug_Chemical): degree=109, weighted_degree=70.540
- creatinine (Drug_Chemical): degree=106, weighted_degree=70.179
- acute kidney injury (Disease): degree=104, weighted_degree=70.166
- hypertension (Disease): degree=101, weighted_degree=64.948
- kidney failure (Disease): degree=89, weighted_degree=60.574

## 建图建议
- Neo4j 中建议用 `Entity` 节点，关系类型可统一为 `RELATED_TO` 并把 `predicate` 存为属性；也可以按 `predicate` 建不同关系类型。
- Agentic Graph RAG 检索时优先查 `graph_tier=core`，不足时扩展到 `supporting`。
- `context-only` 不进入主图路径推理，但应进入向量证据库，用于回答时补充原文证据或提示证据不足。
