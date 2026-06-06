# 图谱合理性审计报告

## 结论
当前 07/08 图谱结构上合理，但不适合直接进入临床辅助推理。主要风险来自关系语义误抽、实体类型误标和同义词未合并。已生成 curated graph 作为后续推荐版本。

## 原图结构检查
- 原节点数：256
- 原主图边数：3690
- 缺失端点：0
- 自环：0
- 重复 directed SPO：0
- 当前主图内同谓词反向冲突：0
- 连通分量：1

## 审计修正
- 移出主图的可疑边：694
- 实体标准化候选：26
- 标准化后节点数：238
- 标准化后主图边数：2787
- 标准化后 context-only 证据池：2038

## 可疑边原因分布
- biomarker_used_as_intervention_or_cause: 463
- change_relation_non_intervention_subject: 337
- source_type_corrected:Drug_Chemical->Biomarker_LabIndicator: 332
- improves_adverse_outcome: 115
- outcome_used_as_causal_or_required_subject: 81
- outcome_requires_treatment: 81
- reduces_beneficial_outcome: 55
- drug_or_biomarker_causes_clinical_outcome_context_only: 32
- biomarker_used_as_therapy: 16
- target_type_corrected:Drug_Chemical->Biomarker_LabIndicator: 16
- treats_outcome: 9
- canonical_self_loop_after_alias_merge: 8
- causes_beneficial_outcome: 7

## 实体标准化类型
- alias_merge: 16
- type_correction: 10

## Curated 主图层级
- supporting: 1770
- core: 1017

## Curated 主图关系分布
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

## Curated 实体类型分布
- Disease: 52
- Drug_Chemical: 51
- Biomarker_LabIndicator: 38
- Procedure_Treatment: 32
- Outcome: 29
- Biological_Process: 22
- RiskFactor_Exposure: 14

## 使用建议
- 后续 Agentic Graph RAG 使用 `09_curated_pubmed_graph_edges_esrd.csv` 和 `09_curated_pubmed_graph_nodes_esrd.csv`。
- `09_curated_pubmed_context_evidence_pool_esrd.csv` 只作为证据检索池，不参与路径推理。
- `CAUSES` 仍需在生成回答时降级表述为“文献中提示风险/相关因果表述”，不要直接当作临床因果结论。
