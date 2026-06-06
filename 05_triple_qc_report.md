# ESRD PubMed 三元组质量控制报告

## 输入
- 原始文件：`04_clean_triple_summary_esrd.csv`
- 原始三元组数：9967
- 唯一规范实体数：272

## 推荐动作统计
- keep_low_evidence: 3154
- drop_candidate: 2744
- review: 2189
- keep: 1880

## 输出文件
- `05_triple_qc_flagged_esrd.csv`：全部三元组 + QC 标注。
- `05_triple_qc_pass_esrd.csv`：可进入第一版图谱的三元组，包含 `keep` 和 `keep_low_evidence`。
- `05_triple_qc_review_esrd.csv`：建议人工或 LLM 复核的三元组。
- `05_triple_qc_drop_candidates_esrd.csv`：建议暂不进入图谱的三元组，主要是重复非首选边和明显噪声实体。
- `05_reverse_conflict_pairs_esrd.csv`：同谓词反向冲突边列表。

## 关系分布
- ASSOCIATED_WITH: 3250
- CAUSES: 1398
- IMPROVES: 1085
- REDUCES: 1008
- INCREASES_RISK_OF: 652
- COMPARED_WITH: 470
- REQUIRES: 415
- TREATS: 327
- PREDICTS: 317
- CONTRIBUTES_TO: 291
- REGULATES: 279
- COMPLICATES: 265
- DECREASES_RISK_OF: 103
- PREVENTS: 75
- BIOMARKER_OF: 32

## QC flag 分布
- single_pmid_single_mention: 6486
- symmetric_reverse_or_duplicate: 2009
- reverse_conflict_same_predicate: 1940
- low_confidence_lt_0_75: 1068
- borderline_confidence_lt_0_80: 797
- duplicate_nonpreferred: 615
- ambiguous_short_entity: 218
- unit_like_entity: 169
- reverse_conflict_weaker_evidence: 154

## 反向冲突
- 有方向关系同谓词反向冲突对数：838

- CAUSES: 338
- INCREASES_RISK_OF: 129
- CONTRIBUTES_TO: 106
- COMPLICATES: 97
- IMPROVES: 67
- PREDICTS: 66
- REGULATES: 26
- REDUCES: 9

## 质量控制规则摘要
- 对 `ASSOCIATED_WITH`、`COMPARED_WITH` 按对称关系处理，反向重复只保留一个规范方向。
- 对有方向关系检查同谓词反向边；不自动判定真假，默认进入 `review`。
- 对大小写变体生成统一实体 key，显示名采用最常见写法。
- 对 `pmid_count=1 且 mention_count=1` 的边降权为 `keep_low_evidence`，除非同时存在低置信、反向冲突或实体噪声。
- 对 `mg` 等明显单位实体标记为 `drop_candidate`。
- 对 `SE/se` 等短实体标记为 `review`，但保留 `AF`、`T2DM`、`Hb`、`PM10` 等常见医学缩写。
- 当前 QC 不修改原始 CSV，也不做最终医学事实判定。

## 建图建议
- 第一版 PubMed-only Graph RAG 建议使用 `05_triple_qc_pass_esrd.csv`。
- `keep_low_evidence` 边可以入图，但查询时降低权重。
- `review` 边暂不进入自动推理主图，可放入候选证据池。
- `drop_candidate` 边不进入主图，除非人工确认。
