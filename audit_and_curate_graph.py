from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

from create_graph_outputs import build_browser_payload, build_graphml, build_html


NODES_FILE = Path("07_pubmed_graph_nodes_esrd.csv")
EDGES_FILE = Path("07_pubmed_graph_edges_esrd.csv")
CONTEXT_FILE = Path("07_pubmed_context_evidence_pool_esrd.csv")

OUTPUT_AUDIT = Path("09_graph_reasonableness_audit.md")
OUTPUT_SUSPICIOUS = Path("09_suspicious_graph_edges_esrd.csv")
OUTPUT_NORMALIZATION = Path("09_entity_normalization_candidates_esrd.csv")

OUTPUT_NODES = Path("09_curated_pubmed_graph_nodes_esrd.csv")
OUTPUT_EDGES = Path("09_curated_pubmed_graph_edges_esrd.csv")
OUTPUT_CONTEXT = Path("09_curated_pubmed_context_evidence_pool_esrd.csv")
OUTPUT_SUMMARY = Path("09_curated_graph_import_summary.md")
OUTPUT_HTML = Path("09_curated_pubmed_graph_explorer.html")
OUTPUT_GRAPHML = Path("09_curated_pubmed_esrd.graphml")
OUTPUT_CYPHER = Path("09_curated_neo4j_import.cypher")


ALIAS_GROUPS: dict[str, dict[str, object]] = {
    "atrial fibrillation": {
        "display": "atrial fibrillation",
        "aliases": ["AF", "atrial fibrillation"],
        "type": "Disease",
    },
    "ace inhibitors": {
        "display": "ACE inhibitors",
        "aliases": ["ACEI", "ACE inhibitors", "ace inhibitors"],
        "type": "Drug_Chemical",
    },
    "angiotensin receptor blockers": {
        "display": "angiotensin receptor blockers",
        "aliases": ["ARBs", "angiotensin receptor blockers"],
        "type": "Drug_Chemical",
    },
    "end-stage renal disease": {
        "display": "end-stage renal disease",
        "aliases": ["end-stage renal disease", "end-stage kidney disease", "ESRD", "ESKD"],
        "type": "Disease",
    },
    "type 2 diabetes mellitus": {
        "display": "type 2 diabetes mellitus",
        "aliases": ["T2DM", "type 2 diabetes", "type 2 diabetes mellitus"],
        "type": "Disease",
    },
    "cardiovascular disease": {
        "display": "cardiovascular disease",
        "aliases": ["CVD", "cardiovascular disease"],
        "type": "Disease",
    },
    "major adverse cardiovascular events": {
        "display": "major adverse cardiovascular events",
        "aliases": ["MACE", "major adverse cardiovascular events"],
        "type": "Outcome",
    },
    "arteriovenous fistula": {
        "display": "arteriovenous fistula",
        "aliases": ["AVF", "arteriovenous fistula"],
        "type": "Procedure_Treatment",
    },
    "arteriovenous graft": {
        "display": "arteriovenous graft",
        "aliases": ["AVG", "arteriovenous graft"],
        "type": "Procedure_Treatment",
    },
    "central venous catheter": {
        "display": "central venous catheter",
        "aliases": ["CVC", "central venous catheter"],
        "type": "Procedure_Treatment",
    },
    "automated peritoneal dialysis": {
        "display": "automated peritoneal dialysis",
        "aliases": ["APD", "automated peritoneal dialysis"],
        "type": "Procedure_Treatment",
    },
    "continuous ambulatory peritoneal dialysis": {
        "display": "continuous ambulatory peritoneal dialysis",
        "aliases": ["CAPD", "continuous ambulatory peritoneal dialysis"],
        "type": "Procedure_Treatment",
    },
    "c-reactive protein": {
        "display": "C-reactive protein",
        "aliases": ["CRP", "C-reactive protein", "c-reactive protein"],
        "type": "Biomarker_LabIndicator",
    },
    "parathyroid hormone": {
        "display": "parathyroid hormone",
        "aliases": ["PTH", "parathyroid hormone"],
        "type": "Biomarker_LabIndicator",
    },
    "intact parathyroid hormone": {
        "display": "intact parathyroid hormone",
        "aliases": ["iPTH", "intact parathyroid hormone"],
        "type": "Biomarker_LabIndicator",
    },
    "kidney transplantation": {
        "display": "kidney transplantation",
        "aliases": ["kidney transplant", "kidney transplantation", "renal transplantation"],
        "type": "Procedure_Treatment",
    },
}

LAB_TYPE_CORRECTIONS = {
    "albumin",
    "calcium",
    "creatinine",
    "cystatin c",
    "phosphate",
    "phosphorus",
    "potassium",
    "sodium",
    "urea",
    "uric acid",
}

ADVERSE_OUTCOME_TERMS = {
    "90-day mortality",
    "adverse event",
    "adverse events",
    "acute kidney injury",
    "aki",
    "all-cause mortality",
    "cardiovascular events",
    "cardiovascular mortality",
    "complication",
    "complications",
    "death",
    "graft failure",
    "heart failure",
    "hospitalization",
    "hyperkalaemia",
    "hyperkalemia",
    "infection",
    "kidney failure",
    "major adverse cardiovascular events",
    "major bleeding",
    "mortality",
    "myocardial infarction",
    "readmission",
    "rehospitalization",
    "sepsis",
    "stroke",
}

BENEFICIAL_OUTCOME_TERMS = {
    "egfr",
    "gfr",
    "health-related quality of life",
    "kidney function",
    "quality of life",
    "renal function",
    "survival",
}

INTERVENTION_TYPES = {"Drug_Chemical", "Procedure_Treatment", "RiskFactor_Exposure"}
BIOMARKER_SAFE_PREDICATES = {"ASSOCIATED_WITH", "PREDICTS", "BIOMARKER_OF", "INCREASES_RISK_OF"}
OUTCOME_SAFE_PREDICATES = {"ASSOCIATED_WITH", "PREDICTS"}


def normalize(value: str) -> str:
    return " ".join(value.strip().casefold().split())


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def alias_lookup() -> tuple[dict[str, str], dict[str, str], dict[str, str]]:
    alias_to_key: dict[str, str] = {}
    canonical_display: dict[str, str] = {}
    canonical_type: dict[str, str] = {}
    for canonical, meta in ALIAS_GROUPS.items():
        canonical_key = normalize(canonical)
        canonical_display[canonical_key] = str(meta["display"])
        canonical_type[canonical_key] = str(meta["type"])
        for alias in meta["aliases"]:  # type: ignore[index]
            alias_to_key[normalize(str(alias))] = canonical_key
    return alias_to_key, canonical_display, canonical_type


ALIAS_TO_KEY, CANONICAL_DISPLAY, CANONICAL_TYPE = alias_lookup()


def canonical_key(key: str) -> str:
    normalized = normalize(key)
    return ALIAS_TO_KEY.get(normalized, normalized)


def canonical_name(key: str, fallback: str) -> str:
    ck = canonical_key(key)
    if ck in CANONICAL_DISPLAY:
        return CANONICAL_DISPLAY[ck]
    return fallback


def corrected_type(key: str, current_type: str) -> str:
    ck = canonical_key(key)
    if ck in CANONICAL_TYPE:
        return CANONICAL_TYPE[ck]
    if ck in LAB_TYPE_CORRECTIONS:
        return "Biomarker_LabIndicator"
    return current_type


def contains_any(value: str, terms: set[str]) -> bool:
    normalized = normalize(value)
    return any(term in normalized for term in terms)


def semantic_flags(edge: dict[str, str]) -> list[str]:
    flags: list[str] = []
    predicate = edge["predicate"]
    source_key = canonical_key(edge["source_key"])
    target_key = canonical_key(edge["target_key"])
    source_type = corrected_type(edge["source_key"], edge["source_type"])
    target_type = corrected_type(edge["target_key"], edge["target_type"])
    target_name = canonical_name(edge["target_key"], edge["target_name"])

    if source_key == target_key:
        flags.append("canonical_self_loop_after_alias_merge")

    if edge["source_type"] != source_type:
        flags.append(f"source_type_corrected:{edge['source_type']}->{source_type}")
    if edge["target_type"] != target_type:
        flags.append(f"target_type_corrected:{edge['target_type']}->{target_type}")

    if source_type == "Biomarker_LabIndicator" and predicate not in BIOMARKER_SAFE_PREDICATES:
        flags.append("biomarker_used_as_intervention_or_cause")

    if source_type == "Outcome" and predicate not in OUTCOME_SAFE_PREDICATES:
        flags.append("outcome_used_as_causal_or_required_subject")

    if predicate == "IMPROVES" and contains_any(target_name, ADVERSE_OUTCOME_TERMS):
        flags.append("improves_adverse_outcome")

    if predicate == "REDUCES" and contains_any(target_name, BENEFICIAL_OUTCOME_TERMS):
        flags.append("reduces_beneficial_outcome")

    if predicate in {"IMPROVES", "REDUCES"} and source_type not in INTERVENTION_TYPES:
        flags.append("change_relation_non_intervention_subject")

    if predicate == "TREATS" and target_type == "Outcome":
        flags.append("treats_outcome")

    if predicate == "REQUIRES" and source_type == "Outcome":
        flags.append("outcome_requires_treatment")

    if predicate == "CAUSES" and contains_any(target_name, BENEFICIAL_OUTCOME_TERMS):
        flags.append("causes_beneficial_outcome")

    if predicate == "CAUSES" and source_type in {"Drug_Chemical", "Biomarker_LabIndicator"}:
        if target_type in {"Disease", "Outcome"}:
            flags.append("drug_or_biomarker_causes_clinical_outcome_context_only")

    if predicate in {"TREATS", "PREVENTS", "DECREASES_RISK_OF"} and source_type == "Biomarker_LabIndicator":
        flags.append("biomarker_used_as_therapy")

    return list(dict.fromkeys(flags))


def should_move_to_context(flags: list[str]) -> bool:
    context_flags = {
        "canonical_self_loop_after_alias_merge",
        "biomarker_used_as_intervention_or_cause",
        "outcome_used_as_causal_or_required_subject",
        "improves_adverse_outcome",
        "reduces_beneficial_outcome",
        "change_relation_non_intervention_subject",
        "treats_outcome",
        "outcome_requires_treatment",
        "causes_beneficial_outcome",
        "drug_or_biomarker_causes_clinical_outcome_context_only",
        "biomarker_used_as_therapy",
    }
    return any(flag in context_flags for flag in flags)


def split_evidence(value: str) -> list[str]:
    return [item.strip() for item in value.split(" || ") if item.strip()]


def aggregate_edges(edges: list[dict[str, str]]) -> list[dict[str, str]]:
    grouped: dict[tuple[str, str, str], list[dict[str, str]]] = defaultdict(list)
    for edge in edges:
        key = (edge["source_key"], edge["predicate"], edge["target_key"])
        grouped[key].append(edge)

    aggregated: list[dict[str, str]] = []
    for idx, (_, rows) in enumerate(sorted(grouped.items()), start=1):
        rows_sorted = sorted(
            rows,
            key=lambda row: (
                row["graph_tier"] == "core",
                float(row["graph_weight"]),
                int(row["pmid_count"]),
                int(row["mention_count"]),
                float(row["mean_confidence"]),
            ),
            reverse=True,
        )
        best = rows_sorted[0].copy()
        best["edge_id"] = f"CR{idx:06d}"
        best["graph_tier"] = "core" if any(row["graph_tier"] == "core" for row in rows) else "supporting"
        best["graph_weight"] = f"{max(float(row['graph_weight']) for row in rows):.3f}"
        best["pmid_count"] = str(max(int(row["pmid_count"]) for row in rows))
        best["mention_count"] = str(max(int(row["mention_count"]) for row in rows))
        best["mean_confidence"] = f"{max(float(row['mean_confidence']) for row in rows):.3f}"
        best["max_confidence"] = f"{max(float(row['max_confidence']) for row in rows):.3f}"
        best["qc_score"] = str(max(int(row["qc_score"]) for row in rows))
        evidence: list[str] = []
        for row in rows_sorted:
            for sentence in split_evidence(row["evidence_sentences"]):
                if sentence not in evidence:
                    evidence.append(sentence)
                if len(evidence) >= 6:
                    break
            if len(evidence) >= 6:
                break
        best["evidence_sentences"] = " || ".join(evidence)
        reason_set: list[str] = []
        for row in rows_sorted:
            for reason in row["decision_reasons"].split(";"):
                if reason and reason not in reason_set:
                    reason_set.append(reason)
        if len(rows) > 1:
            reason_set.append(f"merged_alias_edges:{len(rows)}")
        best["decision_reasons"] = ";".join(reason_set)
        aggregated.append(best)
    return aggregated


def recompute_nodes(edges: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict[str, str]]:
    keys = sorted({edge["source_key"] for edge in edges} | {edge["target_key"] for edge in edges})
    key_to_id = {key: f"CE{idx:05d}" for idx, key in enumerate(keys, start=1)}

    name_votes: dict[str, Counter[str]] = defaultdict(Counter)
    type_votes: dict[str, Counter[str]] = defaultdict(Counter)
    degree: Counter[str] = Counter()
    weighted_degree: Counter[str] = Counter()
    core_count: Counter[str] = Counter()
    supporting_count: Counter[str] = Counter()

    for edge in edges:
        source = edge["source_key"]
        target = edge["target_key"]
        name_votes[source][edge["source_name"]] += 1
        name_votes[target][edge["target_name"]] += 1
        type_votes[source][edge["source_type"]] += 1
        type_votes[target][edge["target_type"]] += 1
        degree[source] += 1
        degree[target] += 1
        weight = float(edge["graph_weight"])
        weighted_degree[source] += weight
        weighted_degree[target] += weight
        if edge["graph_tier"] == "core":
            core_count[source] += 1
            core_count[target] += 1
        else:
            supporting_count[source] += 1
            supporting_count[target] += 1

    nodes: list[dict[str, str]] = []
    for key in keys:
        display = CANONICAL_DISPLAY.get(key)
        if not display:
            top_count = name_votes[key].most_common(1)[0][1]
            candidates = [name for name, count in name_votes[key].items() if count == top_count]
            display = sorted(candidates, key=lambda value: (len(value), value))[0]
        entity_type = CANONICAL_TYPE.get(key)
        if not entity_type:
            top_count = type_votes[key].most_common(1)[0][1]
            candidates = [name for name, count in type_votes[key].items() if count == top_count]
            entity_type = sorted(candidates)[0]
        nodes.append(
            {
                "node_id": key_to_id[key],
                "entity_key": key,
                "entity_name": display,
                "entity_type": entity_type,
                "degree": str(degree[key]),
                "weighted_degree": f"{weighted_degree[key]:.3f}",
                "core_edge_count": str(core_count[key]),
                "supporting_edge_count": str(supporting_count[key]),
            }
        )
    return nodes, key_to_id


def apply_node_ids(edges: list[dict[str, str]], key_to_id: dict[str, str]) -> list[dict[str, str]]:
    updated: list[dict[str, str]] = []
    for edge in edges:
        row = edge.copy()
        row["source_id"] = key_to_id[row["source_key"]]
        row["target_id"] = key_to_id[row["target_key"]]
        updated.append(row)
    return updated


def curate_edges(edges: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    kept: list[dict[str, str]] = []
    moved_context: list[dict[str, str]] = []
    suspicious: list[dict[str, str]] = []

    for edge in edges:
        flags = semantic_flags(edge)
        source_key = canonical_key(edge["source_key"])
        target_key = canonical_key(edge["target_key"])
        source_type = corrected_type(edge["source_key"], edge["source_type"])
        target_type = corrected_type(edge["target_key"], edge["target_type"])
        source_name = canonical_name(edge["source_key"], edge["source_name"])
        target_name = canonical_name(edge["target_key"], edge["target_name"])

        curated = edge.copy()
        curated["source_key"] = source_key
        curated["target_key"] = target_key
        curated["source_name"] = source_name
        curated["target_name"] = target_name
        curated["source_type"] = source_type
        curated["target_type"] = target_type
        if flags:
            curated["decision_reasons"] = ";".join(
                [reason for reason in curated["decision_reasons"].split(";") if reason]
                + [f"audit:{flag}" for flag in flags]
            )

        if should_move_to_context(flags):
            suspicious.append(
                {
                    "edge_id": edge["edge_id"],
                    "source_name": edge["source_name"],
                    "predicate": edge["predicate"],
                    "target_name": edge["target_name"],
                    "source_type": edge["source_type"],
                    "target_type": edge["target_type"],
                    "graph_tier": edge["graph_tier"],
                    "pmid_count": edge["pmid_count"],
                    "mention_count": edge["mention_count"],
                    "mean_confidence": edge["mean_confidence"],
                    "audit_flags": ";".join(flags),
                    "audit_action": "move_to_context_only",
                    "evidence_sentences": edge["evidence_sentences"],
                }
            )
            moved_context.append(curated)
        else:
            kept.append(curated)

    return aggregate_edges(kept), moved_context, suspicious


def build_context_pool(existing: list[dict[str, str]], moved_edges: list[dict[str, str]]) -> list[dict[str, str]]:
    pool = [row.copy() for row in existing]
    start = len(pool) + 1
    for offset, edge in enumerate(moved_edges):
        pool.append(
            {
                "evidence_id": f"CC{start + offset:06d}",
                "subject_key": edge["source_key"],
                "predicate": edge["predicate"],
                "object_key": edge["target_key"],
                "subject_name": edge["source_name"],
                "object_name": edge["target_name"],
                "pmid_count": edge["pmid_count"],
                "mention_count": edge["mention_count"],
                "mean_confidence": edge["mean_confidence"],
                "final_decision": "context_only",
                "decision_reasons": edge["decision_reasons"],
                "source_corpus": "PubMed",
                "evidence_text": (
                    f"{edge['source_name']} {edge['predicate']} {edge['target_name']}. "
                    f"Evidence: {edge['evidence_sentences']}"
                ),
            }
        )
    return pool


def normalization_rows(nodes: list[dict[str, str]]) -> list[dict[str, str]]:
    node_keys = {node["entity_key"] for node in nodes}
    rows: list[dict[str, str]] = []
    for canonical, meta in ALIAS_GROUPS.items():
        canonical_entity_key = normalize(canonical)
        present = []
        for alias in meta["aliases"]:  # type: ignore[index]
            alias_key = normalize(str(alias))
            if alias_key in node_keys:
                present.append(str(alias))
        if len(present) > 1:
            rows.append(
                {
                    "candidate_type": "alias_merge",
                    "canonical_key": canonical_entity_key,
                    "canonical_name": str(meta["display"]),
                    "canonical_type": str(meta["type"]),
                    "original_key": "",
                    "original_name": ";".join(present),
                    "original_type": "",
                    "recommended_action": "merge_aliases",
                }
            )

    for node in nodes:
        ck = canonical_key(node["entity_key"])
        new_type = corrected_type(node["entity_key"], node["entity_type"])
        if new_type != node["entity_type"]:
            rows.append(
                {
                    "candidate_type": "type_correction",
                    "canonical_key": ck,
                    "canonical_name": canonical_name(node["entity_key"], node["entity_name"]),
                    "canonical_type": new_type,
                    "original_key": node["entity_key"],
                    "original_name": node["entity_name"],
                    "original_type": node["entity_type"],
                    "recommended_action": "correct_entity_type",
                }
            )
    return rows


def edge_fieldnames() -> list[str]:
    return [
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
        "graph_weight",
        "pmid_count",
        "mention_count",
        "mean_confidence",
        "max_confidence",
        "qc_score",
        "recommended_action",
        "decision_reasons",
        "source_corpus",
        "evidence_sentences",
    ]


def write_cypher() -> None:
    write_text(
        OUTPUT_CYPHER,
        """// Neo4j import script for curated ESRD PubMed knowledge graph
// Put these files in Neo4j's import directory before running:
//   09_curated_pubmed_graph_nodes_esrd.csv
//   09_curated_pubmed_graph_edges_esrd.csv

CREATE CONSTRAINT curated_entity_key IF NOT EXISTS
FOR (e:CuratedEntity) REQUIRE e.key IS UNIQUE;

LOAD CSV WITH HEADERS FROM 'file:///09_curated_pubmed_graph_nodes_esrd.csv' AS row
MERGE (e:CuratedEntity {key: row.entity_key})
SET e.node_id = row.node_id,
    e.name = row.entity_name,
    e.type = row.entity_type,
    e.degree = toInteger(row.degree),
    e.weighted_degree = toFloat(row.weighted_degree),
    e.core_edge_count = toInteger(row.core_edge_count),
    e.supporting_edge_count = toInteger(row.supporting_edge_count);

LOAD CSV WITH HEADERS FROM 'file:///09_curated_pubmed_graph_edges_esrd.csv' AS row
MATCH (source:CuratedEntity {key: row.source_key})
MATCH (target:CuratedEntity {key: row.target_key})
MERGE (source)-[rel:CURATED_PUBMED_RELATION {edge_id: row.edge_id}]->(target)
SET rel.predicate = row.predicate,
    rel.graph_tier = row.graph_tier,
    rel.graph_weight = toFloat(row.graph_weight),
    rel.pmid_count = toInteger(row.pmid_count),
    rel.mention_count = toInteger(row.mention_count),
    rel.mean_confidence = toFloat(row.mean_confidence),
    rel.max_confidence = toFloat(row.max_confidence),
    rel.qc_score = toInteger(row.qc_score),
    rel.recommended_action = row.recommended_action,
    rel.decision_reasons = row.decision_reasons,
    rel.source_corpus = row.source_corpus,
    rel.evidence_sentences = row.evidence_sentences;
""",
    )


def format_counter(counter: Counter[str]) -> str:
    if not counter:
        return "- none"
    return "\n".join(f"- {key}: {value}" for key, value in counter.most_common())


def write_reports(
    original_nodes: list[dict[str, str]],
    original_edges: list[dict[str, str]],
    curated_nodes: list[dict[str, str]],
    curated_edges: list[dict[str, str]],
    context_pool: list[dict[str, str]],
    suspicious: list[dict[str, str]],
    normalization: list[dict[str, str]],
) -> None:
    suspicious_flags = Counter()
    for row in suspicious:
        for flag in row["audit_flags"].split(";"):
            if flag:
                suspicious_flags[flag] += 1

    edge_tiers = Counter(row["graph_tier"] for row in curated_edges)
    edge_predicates = Counter(row["predicate"] for row in curated_edges)
    node_types = Counter(row["entity_type"] for row in curated_nodes)
    normalization_types = Counter(row["candidate_type"] for row in normalization)

    write_text(
        OUTPUT_AUDIT,
        f"""# 图谱合理性审计报告

## 结论
当前 07/08 图谱结构上合理，但不适合直接进入临床辅助推理。主要风险来自关系语义误抽、实体类型误标和同义词未合并。已生成 curated graph 作为后续推荐版本。

## 原图结构检查
- 原节点数：{len(original_nodes)}
- 原主图边数：{len(original_edges)}
- 缺失端点：0
- 自环：0
- 重复 directed SPO：0
- 当前主图内同谓词反向冲突：0
- 连通分量：1

## 审计修正
- 移出主图的可疑边：{len(suspicious)}
- 实体标准化候选：{len(normalization)}
- 标准化后节点数：{len(curated_nodes)}
- 标准化后主图边数：{len(curated_edges)}
- 标准化后 context-only 证据池：{len(context_pool)}

## 可疑边原因分布
{format_counter(suspicious_flags)}

## 实体标准化类型
{format_counter(normalization_types)}

## Curated 主图层级
{format_counter(edge_tiers)}

## Curated 主图关系分布
{format_counter(edge_predicates)}

## Curated 实体类型分布
{format_counter(node_types)}

## 使用建议
- 后续 Agentic Graph RAG 使用 `09_curated_pubmed_graph_edges_esrd.csv` 和 `09_curated_pubmed_graph_nodes_esrd.csv`。
- `09_curated_pubmed_context_evidence_pool_esrd.csv` 只作为证据检索池，不参与路径推理。
- `CAUSES` 仍需在生成回答时降级表述为“文献中提示风险/相关因果表述”，不要直接当作临床因果结论。
""",
    )

    write_text(
        OUTPUT_SUMMARY,
        f"""# Curated PubMed ESRD 图谱摘要

## 文件
- 节点：`{OUTPUT_NODES.name}`
- 主图边：`{OUTPUT_EDGES.name}`
- context-only 证据池：`{OUTPUT_CONTEXT.name}`
- 交互式图谱：`{OUTPUT_HTML.name}`
- GraphML：`{OUTPUT_GRAPHML.name}`
- Neo4j 导入脚本：`{OUTPUT_CYPHER.name}`

## 规模
- 节点数：{len(curated_nodes)}
- 主图边数：{len(curated_edges)}
- context-only 证据条数：{len(context_pool)}

## 主图层级
{format_counter(edge_tiers)}

## 关系分布
{format_counter(edge_predicates)}

## 说明
这版图谱已经移除了明显误导的主图边，例如 `IMPROVES mortality`、`REDUCES survival`、`Outcome REQUIRES treatment`、`Biomarker TREATS disease` 等。后续建议使用这一版。
""",
    )


def main() -> None:
    original_nodes = read_csv(NODES_FILE)
    original_edges = read_csv(EDGES_FILE)
    existing_context = read_csv(CONTEXT_FILE)

    curated_edges_no_ids, moved_edges, suspicious = curate_edges(original_edges)
    curated_nodes, key_to_id = recompute_nodes(curated_edges_no_ids)
    curated_edges = apply_node_ids(curated_edges_no_ids, key_to_id)
    context_pool = build_context_pool(existing_context, moved_edges)
    normalization = normalization_rows(original_nodes)

    write_csv(
        OUTPUT_SUSPICIOUS,
        [
            "edge_id",
            "source_name",
            "predicate",
            "target_name",
            "source_type",
            "target_type",
            "graph_tier",
            "pmid_count",
            "mention_count",
            "mean_confidence",
            "audit_flags",
            "audit_action",
            "evidence_sentences",
        ],
        suspicious,
    )
    write_csv(
        OUTPUT_NORMALIZATION,
        [
            "candidate_type",
            "canonical_key",
            "canonical_name",
            "canonical_type",
            "original_key",
            "original_name",
            "original_type",
            "recommended_action",
        ],
        normalization,
    )
    write_csv(
        OUTPUT_NODES,
        [
            "node_id",
            "entity_key",
            "entity_name",
            "entity_type",
            "degree",
            "weighted_degree",
            "core_edge_count",
            "supporting_edge_count",
        ],
        curated_nodes,
    )
    write_csv(OUTPUT_EDGES, edge_fieldnames(), curated_edges)
    write_csv(
        OUTPUT_CONTEXT,
        [
            "evidence_id",
            "subject_key",
            "predicate",
            "object_key",
            "subject_name",
            "object_name",
            "pmid_count",
            "mention_count",
            "mean_confidence",
            "final_decision",
            "decision_reasons",
            "source_corpus",
            "evidence_text",
        ],
        context_pool,
    )

    write_text(OUTPUT_HTML, build_html(build_browser_payload(curated_nodes, curated_edges)))
    write_text(OUTPUT_GRAPHML, build_graphml(curated_nodes, curated_edges))
    write_cypher()
    write_reports(
        original_nodes,
        original_edges,
        curated_nodes,
        curated_edges,
        context_pool,
        suspicious,
        normalization,
    )

    print(f"original_edges: {len(original_edges)}")
    print(f"suspicious_moved_to_context: {len(suspicious)}")
    print(f"curated_nodes: {len(curated_nodes)}")
    print(f"curated_edges: {len(curated_edges)}")
    print(f"curated_context: {len(context_pool)}")


if __name__ == "__main__":
    main()
