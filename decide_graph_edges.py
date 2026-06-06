from __future__ import annotations

import csv
import math
from collections import Counter
from pathlib import Path


INPUT_FILE = Path("05_triple_qc_pass_esrd.csv")

OUTPUT_ALL = Path("06_graph_edge_decisions_esrd.csv")
OUTPUT_CORE = Path("06_graph_core_edges_esrd.csv")
OUTPUT_SUPPORTING = Path("06_graph_supporting_edges_esrd.csv")
OUTPUT_CONTEXT = Path("06_graph_context_only_edges_esrd.csv")
OUTPUT_REPORT = Path("06_graph_edge_decision_report.md")


CRITICAL_PREDICATES = {
    "TREATS",
    "PREVENTS",
    "CAUSES",
    "INCREASES_RISK_OF",
    "DECREASES_RISK_OF",
    "PREDICTS",
    "BIOMARKER_OF",
}

MODERATE_PREDICATES = {
    "IMPROVES",
    "REDUCES",
    "REQUIRES",
    "COMPLICATES",
    "CONTRIBUTES_TO",
    "REGULATES",
}

SOFT_PREDICATES = {
    "ASSOCIATED_WITH",
    "COMPARED_WITH",
}

INTERVENTION_TYPES = {"Drug_Chemical", "Procedure_Treatment", "RiskFactor_Exposure"}

ADVERSE_OUTCOME_TERMS = {
    "adverse event",
    "adverse events",
    "acute kidney injury",
    "aki",
    "all-cause mortality",
    "cardiovascular mortality",
    "complication",
    "complications",
    "death",
    "graft failure",
    "heart failure",
    "hospitalization",
    "hyperkalaemia",
    "hyperkalemia",
    "hypoglycemia",
    "infection",
    "kidney failure",
    "mortality",
    "myocardial infarction",
    "peritonitis",
    "rehospitalization",
    "renal failure",
    "stroke",
}

BENEFICIAL_OUTCOME_TERMS = {
    "graft survival",
    "kidney function",
    "quality of life",
    "renal function",
    "survival",
}


def to_int(value: str) -> int:
    return int(float(value))


def to_float(value: str) -> float:
    return float(value)


def graph_weight(row: dict[str, str], final_decision: str) -> float:
    pmid_count = to_int(row["pmid_count"])
    mention_count = to_int(row["mention_count"])
    mean_confidence = to_float(row["mean_confidence"])

    evidence_score = min(math.log1p(pmid_count) / math.log1p(10), 1.0)
    mention_score = min(math.log1p(mention_count) / math.log1p(15), 1.0)
    score = 0.45 * mean_confidence + 0.35 * evidence_score + 0.20 * mention_score

    if final_decision == "include_core":
        return round(max(0.70, min(score, 1.00)), 3)
    if final_decision == "include_supporting":
        return round(max(0.35, min(score, 0.69)), 3)
    return round(max(0.10, min(score, 0.34)), 3)


def normalized_name(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def contains_any_term(value: str, terms: set[str]) -> bool:
    normalized = normalized_name(value)
    return any(term in normalized for term in terms)


def low_evidence_semantic_risk(row: dict[str, str]) -> str | None:
    predicate = row["predicate"]
    subject_type = row["subject_type"]
    object_name = row["object_normalized"]

    if predicate in {"IMPROVES", "REDUCES"} and subject_type not in INTERVENTION_TYPES:
        return "low_evidence_change_relation_non_intervention_subject"

    if predicate == "IMPROVES" and contains_any_term(object_name, ADVERSE_OUTCOME_TERMS):
        return "improves_adverse_outcome_semantically_risky"

    if predicate == "REDUCES" and contains_any_term(object_name, BENEFICIAL_OUTCOME_TERMS):
        return "reduces_beneficial_outcome_semantically_risky"

    return None


def decide(row: dict[str, str]) -> tuple[str, str, list[str]]:
    action = row["recommended_action"]
    predicate = row["predicate"]
    pmid_count = to_int(row["pmid_count"])
    mention_count = to_int(row["mention_count"])
    mean_confidence = to_float(row["mean_confidence"])
    qc_score = to_int(row["qc_score"])
    reasons: list[str] = []

    if action == "keep":
        reasons.append("qc_keep")
        if mean_confidence < 0.80 or qc_score < 80:
            reasons.append("borderline_confidence_or_qc_score")
            return "include_supporting", "supporting", reasons
        if predicate in CRITICAL_PREDICATES and pmid_count < 2:
            reasons.append("critical_relation_needs_multi_pmid_for_core")
            return "include_supporting", "supporting", reasons
        if pmid_count >= 2 or mention_count >= 3:
            reasons.append("multi_evidence_or_repeated_mentions")
            return "include_core", "core", reasons
        reasons.append("kept_but_limited_evidence")
        return "include_supporting", "supporting", reasons

    if action == "keep_low_evidence":
        reasons.append("single_pmid_single_mention")
        semantic_risk = low_evidence_semantic_risk(row)
        if semantic_risk:
            reasons.append(semantic_risk)
            return "context_only", "context_only", reasons
        if predicate in CRITICAL_PREDICATES:
            reasons.append("critical_relation_context_only_until_verified")
            return "context_only", "context_only", reasons
        if predicate in MODERATE_PREDICATES and mean_confidence >= 0.90:
            reasons.append("moderate_relation_high_extraction_confidence")
            return "include_supporting", "supporting", reasons
        if predicate in SOFT_PREDICATES and mean_confidence >= 0.85:
            reasons.append("soft_relation_acceptable_as_weak_graph_edge")
            return "include_supporting", "supporting", reasons
        reasons.append("low_evidence_below_supporting_threshold")
        return "context_only", "context_only", reasons

    reasons.append(f"unexpected_action_{action}")
    return "context_only", "context_only", reasons


def read_rows() -> tuple[list[str], list[dict[str, str]]]:
    with INPUT_FILE.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def format_counter(counter: Counter[str], limit: int | None = None) -> str:
    return "\n".join(f"- {name}: {count}" for name, count in counter.most_common(limit))


def write_report(rows: list[dict[str, str]]) -> None:
    decision_counts = Counter(row["final_decision"] for row in rows)
    tier_counts = Counter(row["graph_tier"] for row in rows)
    action_decision_counts = Counter(
        f"{row['recommended_action']} -> {row['final_decision']}" for row in rows
    )
    predicate_decision_counts = Counter(
        f"{row['predicate']} -> {row['final_decision']}" for row in rows
    )

    included = [row for row in rows if row["graph_include"] == "true"]
    context = [row for row in rows if row["graph_include"] == "false"]

    report = f"""# Graph Edge 入图判定报告

## 输入
- 输入文件：`{INPUT_FILE.name}`
- 输入边数：{len(rows)}
- 入主图边数：{len(included)}
- context-only 边数：{len(context)}

## 最终判定
{format_counter(decision_counts)}

## 图谱层级
{format_counter(tier_counts)}

## 原 QC 动作到最终判定
{format_counter(action_decision_counts)}

## 关系到最终判定
{format_counter(predicate_decision_counts)}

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
"""
    OUTPUT_REPORT.write_text(report, encoding="utf-8")


def main() -> None:
    original_fields, rows = read_rows()
    enriched: list[dict[str, str]] = []

    for row in rows:
        final_decision, graph_tier, reasons = decide(row)
        enriched_row = {
            **row,
            "final_decision": final_decision,
            "graph_tier": graph_tier,
            "graph_include": "true" if final_decision in {"include_core", "include_supporting"} else "false",
            "graph_weight": f"{graph_weight(row, final_decision):.3f}",
            "decision_reasons": ";".join(reasons),
        }
        enriched.append(enriched_row)

    output_fields = [
        *original_fields,
        "final_decision",
        "graph_tier",
        "graph_include",
        "graph_weight",
        "decision_reasons",
    ]
    core = [row for row in enriched if row["final_decision"] == "include_core"]
    supporting = [row for row in enriched if row["final_decision"] == "include_supporting"]
    context = [row for row in enriched if row["final_decision"] == "context_only"]

    write_csv(OUTPUT_ALL, output_fields, enriched)
    write_csv(OUTPUT_CORE, output_fields, core)
    write_csv(OUTPUT_SUPPORTING, output_fields, supporting)
    write_csv(OUTPUT_CONTEXT, output_fields, context)
    write_report(enriched)

    print(f"input: {len(rows)}")
    print(f"include_core: {len(core)}")
    print(f"include_supporting: {len(supporting)}")
    print(f"context_only: {len(context)}")
    print(f"main_graph_edges: {len(core) + len(supporting)}")


if __name__ == "__main__":
    main()
