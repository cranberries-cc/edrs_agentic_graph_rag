# 阶段 8 建图与可视化摘要

## 产物
- 交互式图谱浏览器：`08_pubmed_graph_explorer.html`
- GraphML：`08_pubmed_esrd.graphml`
- Neo4j 导入脚本：`08_neo4j_import.cypher`
- 本地前端依赖：`assets/cytoscape.min.js`、`assets/lucide.min.js`

## 规模
- 节点：256
- 主图边：3690
- context-only 证据池：1344

## 主图层级
- supporting: 2261
- core: 1429

## 主图关系分布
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

## 展示建议
- 汇报时优先打开 `08_pubmed_graph_explorer.html`，默认从 `end-stage renal disease` 邻域开始展示。
- 讲系统设计时展示 core/supporting 分层：core 是较强图谱事实，supporting 是弱证据辅助边。
- Neo4j 用 `08_neo4j_import.cypher` 导入后适合做路径查询和后端图检索。
- GraphML 可导入 Gephi 或 Cytoscape Desktop 做更艺术化的静态大图。
