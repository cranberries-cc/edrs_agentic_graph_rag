from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path


CORE_FILE = Path("06_graph_core_edges_esrd.csv")
SUPPORTING_FILE = Path("06_graph_supporting_edges_esrd.csv")
CONTEXT_FILE = Path("06_graph_context_only_edges_esrd.csv")

OUTPUT_NODES = Path("07_pubmed_graph_nodes_esrd.csv")
OUTPUT_EDGES = Path("07_pubmed_graph_edges_esrd.csv")
OUTPUT_CONTEXT_EVIDENCE = Path("07_pubmed_context_evidence_pool_esrd.csv")
OUTPUT_REPORT = Path("07_pubmed_graph_import_summary.md")


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def entity_type_votes(edges: list[dict[str, str]]) -> dict[str, Counter[str]]:
    votes: dict[str, Counter[str]] = defaultdict(Counter)
    for edge in edges:
        votes[edge["subject_key"]][edge["subject_type"]] += 1
        votes[edge["object_key"]][edge["object_type"]] += 1
    return votes


def display_name_votes(edges: list[dict[str, str]]) -> dict[str, Counter[str]]:
    votes: dict[str, Counter[str]] = defaultdict(Counter)
    for edge in edges:
        votes[edge["subject_key"]][edge["subject_display"]] += 1
        votes[edge["object_key"]][edge["object_display"]] += 1
    return votes


def choose_vote(counter: Counter[str]) -> str:
    top_count = counter.most_common(1)[0][1]
    candidates = [name for name, count in counter.items() if count == top_count]
    return sorted(candidates, key=lambda value: (len(value), value))[0]


def build_nodes(edges: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict[str, str]]:
    type_votes = entity_type_votes(edges)
    name_votes = display_name_votes(edges)

    degree: Counter[str] = Counter()
    weighted_degree: Counter[str] = Counter()
    core_edges: Counter[str] = Counter()
    supporting_edges: Counter[str] = Counter()

    for edge in edges:
        source = edge["subject_key"]
        target = edge["object_key"]
        weight = float(edge["graph_weight"])
        degree[source] += 1
        degree[target] += 1
        weighted_degree[source] += weight
        weighted_degree[target] += weight
        if edge["graph_tier"] == "core":
            core_edges[source] += 1
            core_edges[target] += 1
        else:
            supporting_edges[source] += 1
            supporting_edges[target] += 1

    keys = sorted(type_votes)
    key_to_id = {key: f"E{idx:05d}" for idx, key in enumerate(keys, start=1)}
    nodes: list[dict[str, str]] = []
    for key in keys:
        nodes.append(
            {
                "node_id": key_to_id[key],
                "entity_key": key,
                "entity_name": choose_vote(name_votes[key]),
                "entity_type": choose_vote(type_votes[key]),
                "degree": str(degree[key]),
                "weighted_degree": f"{weighted_degree[key]:.3f}",
                "core_edge_count": str(core_edges[key]),
                "supporting_edge_count": str(supporting_edges[key]),
            }
        )
    return nodes, key_to_id


def build_edges(edges: list[dict[str, str]], key_to_id: dict[str, str]) -> list[dict[str, str]]:
    graph_edges: list[dict[str, str]] = []
    for idx, edge in enumerate(edges, start=1):
        graph_edges.append(
            {
                "edge_id": f"R{idx:06d}",
                "source_id": key_to_id[edge["subject_key"]],
                "target_id": key_to_id[edge["object_key"]],
                "source_key": edge["subject_key"],
                "target_key": edge["object_key"],
                "source_name": edge["subject_display"],
                "target_name": edge["object_display"],
                "source_type": edge["subject_type"],
                "target_type": edge["object_type"],
                "predicate": edge["predicate"],
                "graph_tier": edge["graph_tier"],
                "graph_weight": edge["graph_weight"],
                "pmid_count": edge["pmid_count"],
                "mention_count": edge["mention_count"],
                "mean_confidence": edge["mean_confidence"],
                "max_confidence": edge["max_confidence"],
                "qc_score": edge["qc_score"],
                "recommended_action": edge["recommended_action"],
                "decision_reasons": edge["decision_reasons"],
                "source_corpus": "PubMed",
                "evidence_sentences": edge["evidence_sentences"],
            }
        )
    return graph_edges


def build_context_pool(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    pool: list[dict[str, str]] = []
    for idx, row in enumerate(rows, start=1):
        pool.append(
            {
                "evidence_id": f"C{idx:06d}",
                "subject_key": row["subject_key"],
                "predicate": row["predicate"],
                "object_key": row["object_key"],
                "subject_name": row["subject_display"],
                "object_name": row["object_display"],
                "pmid_count": row["pmid_count"],
                "mention_count": row["mention_count"],
                "mean_confidence": row["mean_confidence"],
                "final_decision": row["final_decision"],
                "decision_reasons": row["decision_reasons"],
                "source_corpus": "PubMed",
                "evidence_text": (
                    f"{row['subject_display']} {row['predicate']} {row['object_display']}. "
                    f"Evidence: {row['evidence_sentences']}"
                ),
            }
        )
    return pool


def format_counter(counter: Counter[str], limit: int | None = None) -> str:
    return "\n".join(f"- {name}: {count}" for name, count in counter.most_common(limit))


def write_report(nodes: list[dict[str, str]], edges: list[dict[str, str]], context: list[dict[str, str]]) -> None:
    predicate_counts = Counter(edge["predicate"] for edge in edges)
    tier_counts = Counter(edge["graph_tier"] for edge in edges)
    type_counts = Counter(node["entity_type"] for node in nodes)
    top_nodes = sorted(nodes, key=lambda row: float(row["weighted_degree"]), reverse=True)[:20]
    top_node_lines = "\n".join(
        f"- {row['entity_name']} ({row['entity_type']}): degree={row['degree']}, weighted_degree={row['weighted_degree']}"
        for row in top_nodes
    )

    report = f"""# PubMed ESRD 图谱导入摘要

## 文件
- 节点：`{OUTPUT_NODES.name}`
- 主图边：`{OUTPUT_EDGES.name}`
- context-only 证据池：`{OUTPUT_CONTEXT_EVIDENCE.name}`

## 规模
- 节点数：{len(nodes)}
- 主图边数：{len(edges)}
- context-only 证据条数：{len(context)}

## 边层级
{format_counter(tier_counts)}

## 关系分布
{format_counter(predicate_counts)}

## 实体类型分布
{format_counter(type_counts)}

## Top 节点
{top_node_lines}

## 建图建议
- Neo4j 中建议用 `Entity` 节点，关系类型可统一为 `RELATED_TO` 并把 `predicate` 存为属性；也可以按 `predicate` 建不同关系类型。
- Agentic Graph RAG 检索时优先查 `graph_tier=core`，不足时扩展到 `supporting`。
- `context-only` 不进入主图路径推理，但应进入向量证据库，用于回答时补充原文证据或提示证据不足。
"""
    OUTPUT_REPORT.write_text(report, encoding="utf-8")


def main() -> None:
    core = read_csv(CORE_FILE)
    supporting = read_csv(SUPPORTING_FILE)
    context = read_csv(CONTEXT_FILE)
    main_edges = core + supporting

    nodes, key_to_id = build_nodes(main_edges)
    graph_edges = build_edges(main_edges, key_to_id)
    context_pool = build_context_pool(context)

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
        nodes,
    )
    write_csv(
        OUTPUT_EDGES,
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
        ],
        graph_edges,
    )
    write_csv(
        OUTPUT_CONTEXT_EVIDENCE,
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
    write_report(nodes, graph_edges, context_pool)

    print(f"nodes: {len(nodes)}")
    print(f"graph_edges: {len(graph_edges)}")
    print(f"context_evidence: {len(context_pool)}")


if __name__ == "__main__":
    main()
