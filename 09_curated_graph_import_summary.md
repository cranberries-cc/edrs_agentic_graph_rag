# Curated PubMed ESRD 图谱摘要

## 文件
- 节点：`09_curated_pubmed_graph_nodes_esrd.csv`
- 主图边：`09_curated_pubmed_graph_edges_esrd.csv`
- context-only 证据池：`09_curated_pubmed_context_evidence_pool_esrd.csv`
- 交互式图谱：`09_curated_pubmed_graph_explorer.html`
- GraphML：`09_curated_pubmed_esrd.graphml`
- Neo4j 导入脚本：`09_curated_neo4j_import.cypher`

## 规模
- 节点数：238
- 主图边数：2787
- context-only 证据条数：2038

## 主图层级
- supporting: 1770
- core: 1017

## 关系分布
- ASSOCIATED_WITH: 1354
- REDUCES: 413
- IMPROVES: 206
- REQUIRES: 192
- CAUSES: 131
- INCREASES_RISK_OF: 126
- COMPARED_WITH: 104
- REGULATES: 89
- TREATS: 65
- PREDICTS: 28
- CONTRIBUTES_TO: 28
- DECREASES_RISK_OF: 23
- COMPLICATES: 20
- BIOMARKER_OF: 5
- PREVENTS: 3

## 说明
这版图谱已经移除了明显误导的主图边，例如 `IMPROVES mortality`、`REDUCES survival`、`Outcome REQUIRES treatment`、`Biomarker TREATS disease` 等。后续建议使用这一版。
