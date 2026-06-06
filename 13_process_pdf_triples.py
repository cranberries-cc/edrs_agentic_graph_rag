from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


INPUT_FILE = Path("ckd_pdf_triple_summary.csv")
FLAGGED_FILE = Path("13_pdf_triple_qc_flagged.csv")
NODES_FILE = Path("13_pdf_graph_nodes.csv")
EDGES_FILE = Path("13_pdf_graph_edges.csv")
CONTEXT_FILE = Path("13_pdf_context_evidence_pool.csv")
REPORT_FILE = Path("13_pdf_triple_qc_report.md")


SYMMETRIC_PREDICATES = {"ASSOCIATED_WITH", "COMPARED_WITH"}
DIRECTED_PREDICATES = {
    "TREATS",
    "IMPROVES",
    "REDUCES",
    "INCREASES_RISK_OF",
    "DECREASES_RISK_OF",
    "PREDICTS",
    "BIOMARKER_OF",
    "CAUSES",
    "CONTRIBUTES_TO",
    "REGULATES",
    "COMPLICATES",
    "PREVENTS",
    "REQUIRES",
}
BENEFICIAL_PREDICATES = {"TREATS", "IMPROVES", "PREVENTS", "REDUCES", "DECREASES_RISK_OF"}
HARMFUL_PREDICATES = {"CAUSES", "INCREASES_RISK_OF", "COMPLICATES", "CONTRIBUTES_TO"}

ADVERSE_OR_BAD_TARGET_WORDS = {
    "死亡",
    "死亡率",
    "住院率",
    "并发症",
    "心血管事件",
    "心力衰竭",
    "心律失常",
    "高钙血症",
    "低钙血症",
    "高磷血症",
    "感染",
    "出血",
    "血栓形成",
    "超敏反应",
    "癫痫",
    "肾结石",
    "骨折",
    "血管通路狭窄",
    "中心静脉疾病",
    "坏死",
}
BENEFIT_TARGET_WORDS = {"生活质量", "生存", "长期生存", "血红蛋白", "贫血达标率", "通路血流量"}


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).casefold()


def to_int(value: str) -> int:
    return int(float(value or 0))


def to_float(value: str) -> float:
    return float(value or 0)


def authority_tier(row: dict[str, str]) -> str:
    categories = row["source_categories"]
    has_label = "药品说明书" in categories
    has_guideline = "指南共识" in categories
    if has_label and has_guideline:
        return "guideline_plus_label"
    if has_label:
        return "drug_label"
    if has_guideline:
        return "guideline_consensus"
    return "pdf_unknown"


def touches_word(value: str, words: set[str]) -> bool:
    return any(word in value for word in words)


def evidence_role(row: dict[str, str]) -> str:
    subj_type = row["subject_type"]
    obj_type = row["object_type"]
    pred = row["predicate"]
    subj = row["subject_normalized"]
    obj = row["object_normalized"]

    if pred == "TREATS" and subj_type in {"Drug_Chemical", "Procedure_Treatment"} and obj_type == "Disease":
        return "treatment_or_indication"
    if pred == "IMPROVES" and subj_type in {"Drug_Chemical", "Procedure_Treatment"} and obj_type == "Biomarker_LabIndicator":
        return "lab_effect"
    if pred == "REDUCES" and subj_type in {"Drug_Chemical", "Procedure_Treatment"} and obj_type in {
        "Biomarker_LabIndicator",
        "Disease",
        "Outcome",
    }:
        return "dose_or_effect_adjustment"
    if pred in {"CAUSES", "COMPLICATES", "INCREASES_RISK_OF"} and subj_type == "Drug_Chemical":
        return "drug_safety_or_adverse_event"
    if pred in {"CAUSES", "COMPLICATES", "INCREASES_RISK_OF", "CONTRIBUTES_TO"}:
        return "risk_or_complication"
    if pred == "REQUIRES" and obj_type == "Biomarker_LabIndicator":
        return "monitoring_requirement"
    if pred == "REQUIRES" and obj_type in {"Drug_Chemical", "Procedure_Treatment"}:
        return "treatment_requirement"
    if pred == "BIOMARKER_OF":
        return "biomarker"
    if pred == "REGULATES" and subj_type == "Drug_Chemical":
        return "mechanism_or_metabolism"
    if pred == "PREVENTS":
        return "prevention"
    if pred == "ASSOCIATED_WITH":
        if subj_type == "Drug_Chemical" or obj_type == "Drug_Chemical":
            return "drug_association"
        return "association"
    if pred == "COMPARED_WITH":
        return "comparison_context"
    if touches_word(subj + obj, ADVERSE_OR_BAD_TARGET_WORDS):
        return "risk_or_complication"
    return "other"


def build_conflict_sets(
    rows: list[dict[str, str]],
) -> tuple[set[tuple[str, str, str]], set[tuple[str, str, str]], dict[tuple[str, str], set[str]]]:
    by_pair: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in rows:
        by_pair[(norm(row["subject_normalized"]), norm(row["object_normalized"]))].add(row["predicate"])

    predicate_conflicts: set[tuple[str, str, str]] = set()
    for (subj, obj), predicates in by_pair.items():
        if predicates & BENEFICIAL_PREDICATES and predicates & HARMFUL_PREDICATES:
            for pred in predicates:
                predicate_conflicts.add((subj, pred, obj))

    key_set = {
        (norm(row["subject_normalized"]), row["predicate"], norm(row["object_normalized"]))
        for row in rows
    }
    reverse_conflicts: set[tuple[str, str, str]] = set()
    for subj, pred, obj in key_set:
        if pred in DIRECTED_PREDICATES and pred not in SYMMETRIC_PREDICATES and (obj, pred, subj) in key_set:
            reverse_conflicts.add((subj, pred, obj))
    return predicate_conflicts, reverse_conflicts, by_pair


def plausible_adverse_condition_requirement(subject: str, obj: str) -> bool:
    if "低钙血症" in subject and any(term in obj for term in ["钙剂", "骨化三醇", "维生素D", "帕立骨化醇"]):
        return True
    if "感染" in subject and "抗生素" in obj:
        return True
    if "血栓" in subject and any(term in obj for term in ["肝素", "尿激酶"]):
        return True
    if "贫血" in subject and any(term in obj for term in ["促红细胞生成素", "HIF-PHI", "罗沙司他", "铁"]):
        return True
    if "高磷" in subject and any(term in obj for term in ["司维拉姆", "磷结合剂"]):
        return True
    return False


def score_row(row: dict[str, str], flags: list[str], role: str, authority: str) -> float:
    mention = to_int(row["mention_count"])
    doc_count = to_int(row["source_doc_count"])
    mean_conf = to_float(row["mean_confidence"])
    score = mean_conf * 60 + min(mention, 8) * 4 + min(doc_count, 4) * 8
    if authority == "guideline_plus_label":
        score += 12
    elif authority == "drug_label":
        score += 8
    elif authority == "guideline_consensus":
        score += 6
    if role in {
        "treatment_or_indication",
        "lab_effect",
        "drug_safety_or_adverse_event",
        "monitoring_requirement",
        "treatment_requirement",
        "biomarker",
    }:
        score += 8
    if "single_source_single_mention" in flags:
        score -= 6
    if "low_confidence" in flags:
        score -= 10
    if "semantic_risk" in flags:
        score -= 12
    if "predicate_conflict" in flags:
        score -= 25
    if "conflicting_extraction_present" in flags:
        score -= 6
    if "reverse_same_predicate_conflict" in flags:
        score -= 18
    return round(score, 3)


def classify_action(row: dict[str, str], flags: list[str], role: str, score: float) -> tuple[str, str]:
    mention = to_int(row["mention_count"])
    doc_count = to_int(row["source_doc_count"])
    mean_conf = to_float(row["mean_confidence"])

    if "predicate_conflict" in flags or "reverse_same_predicate_conflict" in flags:
        return "review", "review"
    if "active_outcome_subject" in flags or "treats_or_requires_outcome" in flags:
        return "review", "review"
    if "adverse_condition_requires_drug_extraction_risk" in flags:
        return "review", "review"
    if "semantic_risk" in flags and role not in {"drug_safety_or_adverse_event", "risk_or_complication"}:
        return "context_only", "context_only"
    if mean_conf < 0.75:
        return "context_only", "context_only"
    if role == "comparison_context":
        return "context_only", "context_only"

    main_roles = {
        "treatment_or_indication",
        "lab_effect",
        "drug_safety_or_adverse_event",
        "monitoring_requirement",
        "treatment_requirement",
        "biomarker",
        "risk_or_complication",
        "prevention",
        "mechanism_or_metabolism",
    }
    if role in main_roles and mean_conf >= 0.80:
        if doc_count >= 2 or mention >= 3 or score >= 80:
            return "include_core", "core"
        if mention >= 1:
            return "include_supporting", "supporting"

    if role in {"association", "drug_association", "dose_or_effect_adjustment"} and mean_conf >= 0.80:
        if doc_count >= 2 or mention >= 2:
            return "include_supporting", "supporting"
        return "context_only", "context_only"

    return "context_only", "context_only"


def annotate_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    predicate_conflicts, reverse_conflicts, by_pair = build_conflict_sets(rows)
    annotated = []
    for idx, row in enumerate(rows, start=1):
        row = dict(row)
        subj_key = norm(row["subject_normalized"])
        obj_key = norm(row["object_normalized"])
        pred = row["predicate"]
        role = evidence_role(row)
        authority = authority_tier(row)
        flags: list[str] = []

        if to_int(row["source_doc_count"]) == 1 and to_int(row["mention_count"]) == 1:
            flags.append("single_source_single_mention")
        if to_float(row["mean_confidence"]) < 0.80:
            flags.append("low_confidence")
        if row["subject_type"] == "Outcome" and pred not in SYMMETRIC_PREDICATES:
            flags.append("active_outcome_subject")
        if row["object_type"] == "Outcome" and pred in {"TREATS", "REQUIRES", "PREVENTS"}:
            flags.append("treats_or_requires_outcome")
        if (subj_key, pred, obj_key) in predicate_conflicts:
            same_pair_predicates = by_pair[(subj_key, obj_key)]
            high_quality_beneficial = (
                pred in BENEFICIAL_PREDICATES
                and role in {"treatment_or_indication", "lab_effect"}
                and to_float(row["mean_confidence"]) >= 0.85
                and (to_int(row["mention_count"]) >= 2 or to_int(row["source_doc_count"]) >= 2)
            )
            if high_quality_beneficial and same_pair_predicates & HARMFUL_PREDICATES:
                flags.append("conflicting_extraction_present")
            else:
                flags.append("predicate_conflict")
        if (subj_key, pred, obj_key) in reverse_conflicts:
            flags.append("reverse_same_predicate_conflict")
        if pred == "IMPROVES" and touches_word(row["object_normalized"], ADVERSE_OR_BAD_TARGET_WORDS):
            flags.append("semantic_risk")
        if pred == "REDUCES" and touches_word(row["object_normalized"], BENEFIT_TARGET_WORDS):
            flags.append("semantic_risk")
        if pred == "TREATS" and touches_word(row["object_normalized"], {"超敏反应", "并发症", "死亡", "死亡率", "住院率"}):
            flags.append("semantic_risk")
        if pred == "TREATS" and "感染" in row["object_normalized"] and "抗生素" not in row["subject_normalized"]:
            flags.append("semantic_risk")
        if (
            pred == "REQUIRES"
            and row["object_type"] in {"Drug_Chemical", "Procedure_Treatment"}
            and touches_word(row["subject_normalized"], ADVERSE_OR_BAD_TARGET_WORDS)
            and not plausible_adverse_condition_requirement(row["subject_normalized"], row["object_normalized"])
        ):
            flags.append("adverse_condition_requires_drug_extraction_risk")
        if pred == "CAUSES" and row["subject_type"] == "Drug_Chemical":
            flags.append("drug_adverse_event_candidate")
        if role == "monitoring_requirement":
            flags.append("requires_lab_means_monitoring")

        score = score_row(row, flags, role, authority)
        action, tier = classify_action(row, flags, role, score)
        row.update(
            {
                "row_id": str(idx),
                "canonical_key": f"{pred}|{subj_key}|{obj_key}",
                "authority_tier": authority,
                "evidence_role": role,
                "qc_flags": ";".join(flags),
                "qc_score": f"{score:.3f}",
                "graph_action": action,
                "graph_tier": tier,
            }
        )
        annotated.append(row)
    return annotated


def write_csv(path: Path, rows: list[dict[str, str]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def build_graph(annotated: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    edge_rows = [row for row in annotated if row["graph_action"] in {"include_core", "include_supporting"}]
    context_rows = [row for row in annotated if row["graph_action"] in {"context_only", "review"}]

    node_index: dict[tuple[str, str], dict[str, str]] = {}
    edge_degree: Counter[tuple[str, str]] = Counter()
    core_degree: Counter[tuple[str, str]] = Counter()

    for row in edge_rows:
        for side in ("subject", "object"):
            name = row[f"{side}_normalized"]
            typ = row[f"{side}_type"]
            key = (norm(name), typ)
            if key not in node_index:
                node_index[key] = {
                    "node_id": f"PDFE{len(node_index) + 1:05d}",
                    "entity_key": norm(name),
                    "entity_name": name,
                    "entity_type": typ,
                    "degree": "0",
                    "core_degree": "0",
                    "supporting_degree": "0",
                }
            edge_degree[key] += 1
            if row["graph_tier"] == "core":
                core_degree[key] += 1

    for key, node in node_index.items():
        degree = edge_degree[key]
        core = core_degree[key]
        node["degree"] = str(degree)
        node["core_degree"] = str(core)
        node["supporting_degree"] = str(degree - core)

    graph_edges = []
    for idx, row in enumerate(edge_rows, start=1):
        source_key = (norm(row["subject_normalized"]), row["subject_type"])
        target_key = (norm(row["object_normalized"]), row["object_type"])
        graph_edges.append(
            {
                "edge_id": f"PDFR{idx:05d}",
                "source_id": node_index[source_key]["node_id"],
                "target_id": node_index[target_key]["node_id"],
                "source_key": norm(row["subject_normalized"]),
                "target_key": norm(row["object_normalized"]),
                "source_name": row["subject_normalized"],
                "target_name": row["object_normalized"],
                "source_type": row["subject_type"],
                "target_type": row["object_type"],
                "predicate": row["predicate"],
                "graph_tier": row["graph_tier"],
                "evidence_role": row["evidence_role"],
                "authority_tier": row["authority_tier"],
                "qc_score": row["qc_score"],
                "mention_count": row["mention_count"],
                "source_doc_count": row["source_doc_count"],
                "max_confidence": row["max_confidence"],
                "mean_confidence": row["mean_confidence"],
                "qc_flags": row["qc_flags"],
                "source_files": row["source_files"],
                "source_categories": row["source_categories"],
                "evidence_sentences": row["evidence_sentences"],
            }
        )

    context = []
    for idx, row in enumerate(context_rows, start=1):
        context.append(
            {
                "context_id": f"PDFC{idx:05d}",
                "subject_name": row["subject_normalized"],
                "predicate": row["predicate"],
                "object_name": row["object_normalized"],
                "subject_type": row["subject_type"],
                "object_type": row["object_type"],
                "evidence_role": row["evidence_role"],
                "authority_tier": row["authority_tier"],
                "graph_action": row["graph_action"],
                "graph_tier": row["graph_tier"],
                "qc_score": row["qc_score"],
                "mention_count": row["mention_count"],
                "source_doc_count": row["source_doc_count"],
                "mean_confidence": row["mean_confidence"],
                "qc_flags": row["qc_flags"],
                "source_files": row["source_files"],
                "source_categories": row["source_categories"],
                "evidence_sentences": row["evidence_sentences"],
            }
        )
    return list(node_index.values()), graph_edges, context


def compact(value: str, limit: int = 220) -> str:
    value = " ".join(value.split())
    return value if len(value) <= limit else value[: limit - 1] + "..."


def write_report(rows: list[dict[str, str]], nodes: list[dict[str, str]], edges: list[dict[str, str]], context: list[dict[str, str]]) -> None:
    action_counts = Counter(row["graph_action"] for row in rows)
    tier_counts = Counter(row["graph_tier"] for row in rows)
    role_counts = Counter(row["evidence_role"] for row in rows)
    authority_counts = Counter(row["authority_tier"] for row in rows)
    predicate_counts = Counter(row["predicate"] for row in rows)
    flag_counts = Counter(flag for row in rows for flag in row["qc_flags"].split(";") if flag)
    source_file_counts = Counter()
    for row in rows:
        for source_file in row["source_files"].split(" || "):
            source_file_counts[source_file] += 1

    review_examples = [row for row in rows if row["graph_action"] == "review"][:8]
    label_examples = [
        row
        for row in rows
        if row["graph_action"] in {"include_core", "include_supporting"} and "药品说明书" in row["source_categories"]
    ][:8]

    def counter_block(counter: Counter[str], n: int = 20) -> str:
        return "\n".join(f"- {key}: {value}" for key, value in counter.most_common(n)) or "- 无"

    review_block = "\n".join(
        f"- {row['subject_normalized']} {row['predicate']} {row['object_normalized']} "
        f"({row['qc_flags']})：{compact(row['evidence_sentences'])}"
        for row in review_examples
    ) or "- 无"
    label_block = "\n".join(
        f"- {row['subject_normalized']} {row['predicate']} {row['object_normalized']} "
        f"({row['evidence_role']}, {row['graph_tier']})：{compact(row['evidence_sentences'])}"
        for row in label_examples
    ) or "- 无"

    REPORT_FILE.write_text(
        f"""# PDF/说明书三元组 QC 与建图报告

## 输入
- 文件：`{INPUT_FILE}`
- 行数：{len(rows)}
- 字段：`subject_normalized`, `subject_type`, `predicate`, `object_normalized`, `object_type`, `mention_count`, `source_doc_count`, `max_confidence`, `mean_confidence`, `evidence_sentences`, `source_files`, `source_categories`

## 重要发现
- 该文件并非纯药品说明书：包含 `指南共识`、`药品说明书` 以及二者混合来源。
- `source_doc_count=1` 且 `mention_count=1` 的边较多，不能因为来源是 PDF 就直接作为高确定性事实。
- `REQUIRES + Biomarker_LabIndicator` 在本数据中多表示“需要监测某指标”，后续报告应解释为监测需求，而不是治疗因果。
- `Drug_Chemical CAUSES Disease/Outcome` 在说明书语境中可作为不良反应候选，但若与同一药物的治疗关系冲突，则进入 review。

## 图谱分层
- 节点：{len(nodes)}
- 主图边：{len(edges)}
- Context/review 证据：{len(context)}

## Graph Action
{counter_block(action_counts)}

## Graph Tier
{counter_block(tier_counts)}

## 来源权威层
{counter_block(authority_counts)}

## 证据角色
{counter_block(role_counts)}

## 关系分布
{counter_block(predicate_counts)}

## QC Flags
{counter_block(flag_counts)}

## 高频来源文件
{counter_block(source_file_counts, 15)}

## 可入图说明书样例
{label_block}

## Review 样例
{review_block}

## 输出文件
- `{FLAGGED_FILE}`
- `{NODES_FILE}`
- `{EDGES_FILE}`
- `{CONTEXT_FILE}`
""",
        encoding="utf-8",
    )


def main() -> None:
    rows = read_rows(INPUT_FILE)
    annotated = annotate_rows(rows)

    flagged_fields = [
        "row_id",
        "subject_normalized",
        "subject_type",
        "predicate",
        "object_normalized",
        "object_type",
        "mention_count",
        "source_doc_count",
        "max_confidence",
        "mean_confidence",
        "evidence_sentences",
        "source_files",
        "source_categories",
        "canonical_key",
        "authority_tier",
        "evidence_role",
        "qc_flags",
        "qc_score",
        "graph_action",
        "graph_tier",
    ]
    write_csv(FLAGGED_FILE, annotated, flagged_fields)

    nodes, edges, context = build_graph(annotated)
    write_csv(
        NODES_FILE,
        nodes,
        ["node_id", "entity_key", "entity_name", "entity_type", "degree", "core_degree", "supporting_degree"],
    )
    write_csv(
        EDGES_FILE,
        edges,
        [
            "edge_id",
            "source_id",
            "target_id",
            "source_key",
            "target_key",
            "source_name",
            "target_name",
            "source_type",
            "target_type",
            "predicate",
            "graph_tier",
            "evidence_role",
            "authority_tier",
            "qc_score",
            "mention_count",
            "source_doc_count",
            "max_confidence",
            "mean_confidence",
            "qc_flags",
            "source_files",
            "source_categories",
            "evidence_sentences",
        ],
    )
    write_csv(
        CONTEXT_FILE,
        context,
        [
            "context_id",
            "subject_name",
            "predicate",
            "object_name",
            "subject_type",
            "object_type",
            "evidence_role",
            "authority_tier",
            "graph_action",
            "graph_tier",
            "qc_score",
            "mention_count",
            "source_doc_count",
            "mean_confidence",
            "qc_flags",
            "source_files",
            "source_categories",
            "evidence_sentences",
        ],
    )
    write_report(annotated, nodes, edges, context)

    print(f"rows: {len(annotated)}")
    print(f"nodes: {len(nodes)}")
    print(f"graph_edges: {len(edges)}")
    print(f"context_or_review: {len(context)}")
    print(f"report: {REPORT_FILE}")


if __name__ == "__main__":
    main()
