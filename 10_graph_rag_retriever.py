from __future__ import annotations

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from audit_and_curate_graph import ALIAS_GROUPS, normalize, semantic_flags, should_move_to_context


NODES_FILE = Path("09_curated_pubmed_graph_nodes_esrd.csv")
EDGES_FILE = Path("09_curated_pubmed_graph_edges_esrd.csv")
CONTEXT_FILE = Path("09_curated_pubmed_context_evidence_pool_esrd.csv")

DEFAULT_CASE_FILE = Path("10_demo_patient_case.txt")
DEFAULT_OUTPUT = Path("10_demo_evidence_pack.md")


CHINESE_ALIASES = {
    "慢性肾功能不全": "chronic kidney disease",
    "慢性肾脏病": "chronic kidney disease",
    "慢性肾衰竭": "chronic kidney failure",
    "终末期肾病": "end-stage renal disease",
    "终末期肾脏病": "end-stage renal disease",
    "尿毒症": "end-stage renal disease",
    "尿毒症期": "end-stage renal disease",
    "血液透析": "hemodialysis",
    "维持性血液透析": "maintenance hemodialysis",
    "透析": "dialysis",
    "透析液": "dialysate",
    "腹膜透析": "peritoneal dialysis",
    "糖尿病": "diabetes",
    "2型糖尿病": "type 2 diabetes mellitus",
    "二型糖尿病": "type 2 diabetes mellitus",
    "高血压": "hypertension",
    "肾性高血压": "hypertension",
    "房颤": "atrial fibrillation",
    "心房颤动": "atrial fibrillation",
    "心力衰竭": "heart failure",
    "心衰": "heart failure",
    "高钾": "hyperkalemia",
    "高钾血症": "hyperkalemia",
    "血钾": "potassium",
    "血钙": "calcium",
    "血磷": "phosphate",
    "钙": "calcium",
    "磷": "phosphate",
    "磷酸盐": "phosphate",
    "白蛋白": "albumin",
    "肌酐": "creatinine",
    "血红蛋白": "hemoglobin",
    "hgb": "hemoglobin",
    "贫血": "anemia",
    "肾性贫血": "renal anemia",
    "慢性肾脏病贫血": "renal anemia",
    "内瘘": "arteriovenous fistula",
    "自体内瘘": "arteriovenous fistula",
    "动静脉内瘘": "arteriovenous fistula",
    "左前臂动静脉内瘘": "arteriovenous fistula",
    "血管通路": "vascular access",
    "低分子量肝素钠": "Heparin",
    "低分子肝素": "Heparin",
    "肝素": "Heparin",
    "人促红素": "erythropoietin",
    "促红素": "erythropoietin",
    "红细胞生成素": "erythropoietin",
    "促红细胞生成素": "erythropoietin",
    "阿哌沙班": "apixaban",
    "华法林": "warfarin",
    "达格列净": "dapagliflozin",
    "恩格列净": "empagliflozin",
    "容量负荷": "fluid restriction",
}

PREDICATE_PRIORITY = {
    "INCREASES_RISK_OF": 1.00,
    "DECREASES_RISK_OF": 0.95,
    "PREDICTS": 0.92,
    "TREATS": 0.90,
    "PREVENTS": 0.88,
    "REQUIRES": 0.86,
    "REDUCES": 0.82,
    "IMPROVES": 0.78,
    "BIOMARKER_OF": 0.75,
    "COMPLICATES": 0.72,
    "CAUSES": 0.70,
    "CONTRIBUTES_TO": 0.68,
    "REGULATES": 0.62,
    "ASSOCIATED_WITH": 0.55,
    "COMPARED_WITH": 0.45,
}

RISK_PREDICATES = {"INCREASES_RISK_OF", "PREDICTS", "COMPLICATES", "CAUSES", "CONTRIBUTES_TO"}
THERAPY_PREDICATES = {"TREATS", "PREVENTS", "REQUIRES", "REDUCES", "DECREASES_RISK_OF", "IMPROVES"}
LAB_PREDICATES = {"BIOMARKER_OF", "PREDICTS", "ASSOCIATED_WITH", "INCREASES_RISK_OF"}
SAFE_CONTEXT_PREDICATES = {"ASSOCIATED_WITH", "PREDICTS", "BIOMARKER_OF", "INCREASES_RISK_OF", "COMPARED_WITH"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_graph() -> tuple[dict[str, dict[str, str]], list[dict[str, str]], list[dict[str, str]]]:
    nodes = {row["entity_key"]: row for row in read_csv(NODES_FILE)}
    edges = read_csv(EDGES_FILE)
    context = read_csv(CONTEXT_FILE)
    return nodes, edges, context


def build_alias_lookup(nodes: dict[str, dict[str, str]]) -> dict[str, str]:
    lookup: dict[str, str] = {}
    for key, row in nodes.items():
        lookup[normalize(row["entity_name"])] = key
        lookup[normalize(key)] = key

    for canonical, meta in ALIAS_GROUPS.items():
        canonical_key = normalize(canonical)
        if canonical_key not in nodes:
            continue
        for alias in meta["aliases"]:  # type: ignore[index]
            lookup[normalize(str(alias))] = canonical_key

    for alias, canonical in CHINESE_ALIASES.items():
        canonical_key = normalize(canonical)
        if canonical_key in nodes:
            lookup[alias.casefold()] = canonical_key
    return lookup


def tokenize(text: str) -> list[str]:
    return [token for token in re.split(r"[^0-9A-Za-z\u4e00-\u9fff]+", text.casefold()) if len(token) >= 2]


def detect_entities(text: str, nodes: dict[str, dict[str, str]], alias_lookup: dict[str, str]) -> list[dict[str, str]]:
    normalized_text = normalize(text)
    lowered_text = text.casefold()
    matches: dict[str, dict[str, str]] = {}

    for alias, key in alias_lookup.items():
        if not alias:
            continue
        haystack = lowered_text if re.search(r"[\u4e00-\u9fff]", alias) else normalized_text
        if alias in haystack and key in nodes:
            row = nodes[key]
            matches[key] = {
                "entity_key": key,
                "entity_name": row["entity_name"],
                "entity_type": row["entity_type"],
                "matched_text": alias,
            }

    return sorted(matches.values(), key=lambda row: (row["entity_type"], row["entity_name"]))


def score_edge(edge: dict[str, str], matched_keys: set[str], second_hop: bool = False) -> float:
    base = float(edge["graph_weight"])
    tier_boost = 0.20 if edge["graph_tier"] == "core" else 0.06
    predicate_boost = PREDICATE_PRIORITY.get(edge["predicate"], 0.40)
    endpoint_boost = 0.35 if edge["source_key"] in matched_keys or edge["target_key"] in matched_keys else 0.12
    hop_penalty = -0.18 if second_hop else 0.0
    return round(base + tier_boost + predicate_boost + endpoint_boost + hop_penalty, 4)


def edge_category(edge: dict[str, str]) -> str:
    predicate = edge["predicate"]
    if predicate in RISK_PREDICATES:
        return "risk"
    if predicate in THERAPY_PREDICATES:
        return "therapy"
    if (
        edge["source_type"] == "Biomarker_LabIndicator"
        or edge["target_type"] == "Biomarker_LabIndicator"
        or predicate in {"BIOMARKER_OF"}
    ):
        return "lab"
    return "association"


def diversify_edges(ranked: list[dict[str, str]], max_edges: int) -> list[dict[str, str]]:
    quotas = {
        "risk": max(10, int(max_edges * 0.30)),
        "therapy": max(10, int(max_edges * 0.28)),
        "lab": max(8, int(max_edges * 0.24)),
        "association": max(6, int(max_edges * 0.18)),
    }
    selected: list[dict[str, str]] = []
    selected_ids: set[str] = set()
    by_category: dict[str, list[dict[str, str]]] = defaultdict(list)
    for edge in ranked:
        by_category[edge_category(edge)].append(edge)

    for category, quota in quotas.items():
        for edge in by_category[category][:quota]:
            if edge["edge_id"] in selected_ids:
                continue
            selected.append(edge)
            selected_ids.add(edge["edge_id"])
            if len(selected) >= max_edges:
                return sorted(selected, key=lambda row: float(row["retrieval_score"]), reverse=True)

    for edge in ranked:
        if edge["edge_id"] in selected_ids:
            continue
        selected.append(edge)
        selected_ids.add(edge["edge_id"])
        if len(selected) >= max_edges:
            break

    return sorted(selected, key=lambda row: float(row["retrieval_score"]), reverse=True)


def retrieve_edges(
    edges: list[dict[str, str]],
    matched_entities: list[dict[str, str]],
    max_edges: int,
) -> list[dict[str, str]]:
    matched_keys = {row["entity_key"] for row in matched_entities}
    first_hop: list[dict[str, str]] = []
    neighbors: set[str] = set(matched_keys)

    for edge in edges:
        if edge["source_key"] in matched_keys or edge["target_key"] in matched_keys:
            row = edge.copy()
            row["retrieval_hop"] = "1"
            row["retrieval_score"] = f"{score_edge(edge, matched_keys):.4f}"
            first_hop.append(row)
            neighbors.add(edge["source_key"])
            neighbors.add(edge["target_key"])

    second_hop: list[dict[str, str]] = []
    for edge in edges:
        if edge["source_key"] in matched_keys or edge["target_key"] in matched_keys:
            continue
        if edge["source_key"] in neighbors and edge["target_key"] in neighbors:
            row = edge.copy()
            row["retrieval_hop"] = "2"
            row["retrieval_score"] = f"{score_edge(edge, matched_keys, second_hop=True):.4f}"
            second_hop.append(row)

    ranked = sorted(
        first_hop + second_hop,
        key=lambda row: (
            float(row["retrieval_score"]),
            int(row["pmid_count"]),
            int(row["mention_count"]),
        ),
        reverse=True,
    )
    return diversify_edges(ranked, max_edges)


def context_score(row: dict[str, str], text: str, matched_keys: set[str], query_tokens: set[str]) -> float:
    score = 0.0
    if row["subject_key"] in matched_keys:
        score += 1.0
    if row["object_key"] in matched_keys:
        score += 1.0
    evidence = row["evidence_text"].casefold()
    overlap = sum(1 for token in query_tokens if token in evidence)
    score += min(overlap * 0.12, 0.8)
    score += float(row["mean_confidence"]) * 0.25
    score += min(int(row["pmid_count"]) / 10, 0.4)
    return round(score, 4)


def retrieve_context(
    context: list[dict[str, str]],
    nodes: dict[str, dict[str, str]],
    text: str,
    matched_entities: list[dict[str, str]],
    max_context: int,
) -> list[dict[str, str]]:
    matched_keys = {row["entity_key"] for row in matched_entities}
    tokens = set(tokenize(text))
    scored = []
    for row in context:
        if row["predicate"] not in SAFE_CONTEXT_PREDICATES:
            continue
        if "audit:" in row.get("decision_reasons", ""):
            continue
        source = nodes.get(row["subject_key"], {})
        target = nodes.get(row["object_key"], {})
        pseudo_edge = {
            "source_key": row["subject_key"],
            "target_key": row["object_key"],
            "source_name": row["subject_name"],
            "target_name": row["object_name"],
            "source_type": source.get("entity_type", ""),
            "target_type": target.get("entity_type", ""),
            "predicate": row["predicate"],
        }
        if should_move_to_context(semantic_flags(pseudo_edge)):
            continue
        score = context_score(row, text, matched_keys, tokens)
        if score <= 0.25:
            continue
        item = row.copy()
        item["retrieval_score"] = f"{score:.4f}"
        scored.append(item)
    return sorted(scored, key=lambda row: float(row["retrieval_score"]), reverse=True)[:max_context]


def split_evidence(text: str, limit: int = 3) -> list[str]:
    evidence = text
    if "Evidence:" in evidence:
        evidence = evidence.split("Evidence:", 1)[1]
    return [item.strip() for item in evidence.split(" || ") if item.strip()][:limit]


def edge_line(edge: dict[str, str]) -> str:
    return (
        f"| {edge['source_name']} | {edge['predicate']} | {edge['target_name']} | "
        f"{edge['graph_tier']} | {edge['graph_weight']} | {edge['pmid_count']} | "
        f"{edge['mean_confidence']} | {edge['retrieval_hop']} |"
    )


def grouped_edges(edges: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    groups = {
        "risk": [],
        "therapy": [],
        "lab": [],
        "association": [],
    }
    for edge in edges:
        groups[edge_category(edge)].append(edge)
    return groups


def render_markdown(
    case_text: str,
    matched_entities: list[dict[str, str]],
    graph_edges: list[dict[str, str]],
    context_rows: list[dict[str, str]],
) -> str:
    groups = grouped_edges(graph_edges)
    entity_lines = "\n".join(
        f"- {row['entity_name']} ({row['entity_type']}), matched: `{row['matched_text']}`"
        for row in matched_entities
    ) or "- 未识别到图谱实体"

    sections = []
    for title, key in [
        ("风险/预后相关图谱边", "risk"),
        ("治疗/干预相关图谱边", "therapy"),
        ("指标/实验室相关图谱边", "lab"),
        ("其他关联图谱边", "association"),
    ]:
        rows = groups[key][:18]
        if not rows:
            continue
        table = "\n".join(
            [
                "| Source | Predicate | Target | Tier | Weight | PMID | Confidence | Hop |",
                "|---|---|---|---|---:|---:|---:|---:|",
                *[edge_line(row) for row in rows],
            ]
        )
        sections.append(f"## {title}\n{table}")

    context_lines = []
    for row in context_rows[:12]:
        snippets = split_evidence(row["evidence_text"], limit=2)
        snippet_text = " / ".join(snippets)
        context_lines.append(
            f"- {row['subject_name']} {row['predicate']} {row['object_name']} "
            f"(score={row['retrieval_score']}, pmid_count={row['pmid_count']}): {snippet_text}"
        )

    missing_info = [
        "近期血钾、钙磷、PTH、白蛋白、Hb、eGFR/肌酐趋势",
        "透析处方：频率、时长、超滤量、透析液钾/钙浓度",
        "完整用药清单、剂量、给药时间与透析日安排",
        "抗凝适应证、出血史、血栓史、血管通路类型和近期通路问题",
        "近期感染、住院、心衰加重、低血压或高钾事件",
    ]

    return f"""# Graph RAG Evidence Pack

## 输入病例/查询
{case_text.strip()}

## 识别到的图谱实体
{entity_lines}

## 检索策略
- 使用 curated PubMed 主图：`09_curated_pubmed_graph_edges_esrd.csv`
- 先召回病例实体的一跳边，再补充病例实体邻域内部的两跳边。
- `core` 优先于 `supporting`，同时按 predicate 临床价值、graph weight、PMID 数排序。
- `context-only` 只作为证据池，不参与路径推理。

{chr(10).join(sections)}

## Context-only 证据池补充
{chr(10).join(context_lines) if context_lines else "- 未召回 context-only 证据。"}

## 建议补充的信息
{chr(10).join(f"- {item}" for item in missing_info)}

## 给后续 LLM Agent 的安全约束
- 不把 `ASSOCIATED_WITH` 表述为因果。
- `CAUSES` 在 PubMed 抽取图中只作为文献因果表述候选，回答时优先表述为“提示风险/可能相关”，除非有说明书或指南支持。
- `supporting` 边只能作为弱证据，不能单独支撑临床建议。
- context-only 证据只能用于解释或提示证据不足，不能参与主图路径推理。
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Retrieve evidence from curated ESRD PubMed graph.")
    parser.add_argument("--query", help="Patient case or clinical question text.")
    parser.add_argument("--case-file", default=str(DEFAULT_CASE_FILE), help="Text file containing patient case.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="Markdown output path.")
    parser.add_argument("--max-edges", type=int, default=80, help="Maximum graph edges to retrieve.")
    parser.add_argument("--max-context", type=int, default=16, help="Maximum context-only evidence rows.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.query:
        case_text = args.query
    else:
        case_text = Path(args.case_file).read_text(encoding="utf-8")

    nodes, edges, context = load_graph()
    aliases = build_alias_lookup(nodes)
    matched = detect_entities(case_text, nodes, aliases)
    graph_edges = retrieve_edges(edges, matched, args.max_edges)
    context_rows = retrieve_context(context, nodes, case_text, matched, args.max_context)
    markdown = render_markdown(case_text, matched, graph_edges, context_rows)
    Path(args.output).write_text(markdown, encoding="utf-8")

    print(f"matched_entities: {len(matched)}")
    print(f"graph_edges: {len(graph_edges)}")
    print(f"context_evidence: {len(context_rows)}")
    print(f"output: {args.output}")


if __name__ == "__main__":
    main()
