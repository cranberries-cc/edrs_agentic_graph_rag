# Graph Edge 入图判定报告

## 输入
- 输入文件：`05_triple_qc_pass_esrd.csv`
- 输入边数：5034
- 入主图边数：3690
- context-only 边数：1344

## 最终判定
- include_supporting: 2261
- include_core: 1429
- context_only: 1344

## 图谱层级
- supporting: 2261
- core: 1429
- context_only: 1344

## 原 QC 动作到最终判定
- keep_low_evidence -> include_supporting: 1810
- keep -> include_core: 1429
- keep_low_evidence -> context_only: 1344
- keep -> include_supporting: 451

## 关系到最终判定
- ASSOCIATED_WITH -> include_supporting: 1012
- ASSOCIATED_WITH -> include_core: 431
- REDUCES -> include_supporting: 384
- IMPROVES -> context_only: 330
- REDUCES -> include_core: 253
- IMPROVES -> include_supporting: 251
- IMPROVES -> include_core: 223
- CAUSES -> context_only: 194
- REDUCES -> context_only: 168
- REQUIRES -> include_supporting: 163
- TREATS -> context_only: 156
- REQUIRES -> include_core: 141
- INCREASES_RISK_OF -> context_only: 132
- REGULATES -> include_supporting: 128
- CAUSES -> include_core: 114
- COMPARED_WITH -> include_supporting: 95
- INCREASES_RISK_OF -> include_core: 79
- PREDICTS -> context_only: 78
- TREATS -> include_core: 77
- CAUSES -> include_supporting: 73
- REGULATES -> context_only: 57
- INCREASES_RISK_OF -> include_supporting: 54
- REQUIRES -> context_only: 52
- PREVENTS -> context_only: 48
- COMPARED_WITH -> include_core: 46
- DECREASES_RISK_OF -> context_only: 46
- CONTRIBUTES_TO -> include_supporting: 33
- ASSOCIATED_WITH -> context_only: 33
- DECREASES_RISK_OF -> include_supporting: 23
- REGULATES -> include_core: 22
- BIOMARKER_OF -> context_only: 20
- PREDICTS -> include_core: 19
- CONTRIBUTES_TO -> context_only: 19
- TREATS -> include_supporting: 18
- COMPLICATES -> include_supporting: 15
- PREDICTS -> include_supporting: 10
- COMPLICATES -> context_only: 9
- DECREASES_RISK_OF -> include_core: 8
- COMPLICATES -> include_core: 5
- PREVENTS -> include_core: 4
- BIOMARKER_OF -> include_core: 4
- CONTRIBUTES_TO -> include_core: 3
- BIOMARKER_OF -> include_supporting: 2
- COMPARED_WITH -> context_only: 2

## 判定原则
- `keep` 不等于无条件核心事实；若置信度或 QC 分较低，则进入 supporting。
- `keep_low_evidence` 不进入 core。
- 低证据的 `TREATS`、`PREVENTS`、`CAUSES`、`INCREASES_RISK_OF`、`DECREASES_RISK_OF`、`PREDICTS`、`BIOMARKER_OF` 暂不进入主图推理，标为 context-only。
- 低证据但高置信的 `IMPROVES`、`REDUCES`、`REQUIRES`、`COMPLICATES`、`CONTRIBUTES_TO`、`REGULATES` 可作为低权重 supporting 边。
- 低证据但高置信的 `ASSOCIATED_WITH`、`COMPARED_WITH` 可作为弱图边，仅用于关联探索和展示。
- 低证据的 `IMPROVES` 若指向死亡、住院、并发症、高钾、肾衰等不良结局，或 `REDUCES` 指向生存、生活质量等获益结局，降为 context-only。
- 低证据的 `IMPROVES/REDUCES` 若主语不是药物、治疗或暴露因素，降为 context-only，避免把指标变化误当成干预效果。
- `graph_weight` 用于后续检索排序，不表示医学证据等级。

## 下一步使用
- 主图边：`06_graph_core_edges_esrd.csv` + `06_graph_supporting_edges_esrd.csv`
- 核心事实/高优先检索：`06_graph_core_edges_esrd.csv`
- 弱证据展示/扩展检索：`06_graph_supporting_edges_esrd.csv`
- 只进向量证据池，不进主图推理：`06_graph_context_only_edges_esrd.csv`
