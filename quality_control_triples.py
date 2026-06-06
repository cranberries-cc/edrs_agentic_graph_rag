from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable


INPUT_FILE = Path("04_clean_triple_summary_esrd.csv")

OUTPUT_FLAGGED = Path("05_triple_qc_flagged_esrd.csv")
OUTPUT_PASS = Path("05_triple_qc_pass_esrd.csv")
OUTPUT_REVIEW = Path("05_triple_qc_review_esrd.csv")
OUTPUT_DROP = Path("05_triple_qc_drop_candidates_esrd.csv")
OUTPUT_CONFLICTS = Path("05_reverse_conflict_pairs_esrd.csv")
OUTPUT_REPORT = Path("05_triple_qc_report.md")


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

STRONG_DIRECTIONAL_PREDICATES = {
    "TREATS",
    "INCREASES_RISK_OF",
    "DECREASES_RISK_OF",
    "PREDICTS",
    "BIOMARKER_OF",
    "CAUSES",
    "PREVENTS",
    "REQUIRES",
}

EXACT_UNIT_ENTITIES = {
    "mg",
    "g",
    "kg",
    "ml",
    "l",
    "dl",
    "mm",
    "mmhg",
    "mmol",
    "umol",
    "μmol",
    "m2",
}

VALID_SHORT_ENTITIES = {
    "AF",
    "BMI",
    "CVD",
    "eGFR",
    "Hb",
    "PM10",
    "T2DM",
    "Zn",
    "Cu",
    "Mg",
}

EXPECTED_TYPE_RULES = {
    "TREATS": (
        {"Drug_Chemical", "Procedure_Treatment"},
        {"Disease", "Outcome", "Biological_Process", "Biomarker_LabIndicator"},
    ),
    "PREVENTS": (
        {"Drug_Chemical", "Procedure_Treatment", "RiskFactor_Exposure"},
        {"Disease", "Outcome", "Biological_Process"},
    ),
    "BIOMARKER_OF": (
        {"Biomarker_LabIndicator"},
        {"Disease", "Outcome", "Biological_Process"},
    ),
    "REQUIRES": (
        {"Disease", "Outcome", "Procedure_Treatment", "Biological_Process"},
        {"Procedure_Treatment", "Drug_Chemical", "Biomarker_LabIndicator"},
    ),
}


def normalize_entity(value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip())
    return value.casefold()


def evidence_sentence_count(value: str) -> int:
    return len([x for x in value.split(" || ") if x.strip()])


def to_int(value: str) -> int:
    return int(float(value))


def to_float(value: str) -> float:
    return float(value)


def edge_key(row: dict[str, str], symmetric: bool = True) -> tuple[str, str, str]:
    subject = normalize_entity(row["subject_normalized"])
    obj = normalize_entity(row["object_normalized"])
    predicate = row["predicate"]
    if symmetric and predicate in SYMMETRIC_PREDICATES:
        left, right = sorted([subject, obj])
        return predicate, left, right
    return predicate, subject, obj


def directed_key(row: dict[str, str]) -> tuple[str, str, str]:
    return (
        row["predicate"],
        normalize_entity(row["subject_normalized"]),
        normalize_entity(row["object_normalized"]),
    )


def reverse_directed_key(row: dict[str, str]) -> tuple[str, str, str]:
    return (
        row["predicate"],
        normalize_entity(row["object_normalized"]),
        normalize_entity(row["subject_normalized"]),
    )


def best_row_index(rows: list[dict[str, str]], indexes: Iterable[int]) -> int:
    def rank(idx: int) -> tuple[float, float, float, float, int]:
        row = rows[idx]
        return (
            to_int(row["pmid_count"]),
            to_int(row["mention_count"]),
            to_float(row["mean_confidence"]),
            to_float(row["max_confidence"]),
            evidence_sentence_count(row["evidence_sentences"]),
        )

    return max(indexes, key=rank)


def choose_display_names(rows: list[dict[str, str]]) -> dict[str, str]:
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        counts[normalize_entity(row["subject_normalized"])][row["subject_normalized"].strip()] += 1
        counts[normalize_entity(row["object_normalized"])][row["object_normalized"].strip()] += 1

    display: dict[str, str] = {}
    for key, counter in counts.items():
        variants = counter.most_common()
        max_count = variants[0][1]
        tied = [name for name, count in variants if count == max_count]
        lowercase_tied = [name for name in tied if name == name.casefold()]
        display[key] = sorted(lowercase_tied or tied, key=lambda x: (len(x), x))[0]
    return display


def entity_flags(name: str) -> list[str]:
    flags: list[str] = []
    stripped = name.strip()
    normalized = normalize_entity(stripped)

    if stripped == normalized and normalized in EXACT_UNIT_ENTITIES:
        flags.append("unit_like_entity")

    if re.fullmatch(r"\d+(\.\d+)?", stripped):
        flags.append("numeric_entity")

    if len(stripped) <= 2 and stripped not in VALID_SHORT_ENTITIES:
        flags.append("ambiguous_short_entity")

    return flags


def type_flags(row: dict[str, str]) -> list[str]:
    predicate = row["predicate"]
    if predicate not in EXPECTED_TYPE_RULES:
        return []

    allowed_subjects, allowed_objects = EXPECTED_TYPE_RULES[predicate]
    if row["subject_type"] not in allowed_subjects or row["object_type"] not in allowed_objects:
        return [f"type_unusual_for_{predicate.lower()}"]
    return []


def score_from_flags(row: dict[str, str], flags: list[str]) -> int:
    score = 100
    mean_confidence = to_float(row["mean_confidence"])
    pmid_count = to_int(row["pmid_count"])
    mention_count = to_int(row["mention_count"])

    if pmid_count == 1 and mention_count == 1:
        score -= 20
    elif pmid_count == 1:
        score -= 12

    if mean_confidence < 0.75:
        score -= 30
    elif mean_confidence < 0.80:
        score -= 18

    penalties = {
        "reverse_conflict_same_predicate": 22,
        "reverse_conflict_weaker_evidence": 10,
        "duplicate_nonpreferred": 35,
        "symmetric_reverse_or_duplicate": 25,
        "unit_like_entity": 45,
        "numeric_entity": 45,
        "ambiguous_short_entity": 15,
    }
    for flag in flags:
        if flag.startswith("type_unusual_for_"):
            score -= 20
        else:
            score -= penalties.get(flag, 0)

    return max(score, 0)


def recommended_action(flags: list[str], row: dict[str, str]) -> str:
    flag_set = set(flags)
    mean_confidence = to_float(row["mean_confidence"])
    pmid_count = to_int(row["pmid_count"])
    mention_count = to_int(row["mention_count"])
    predicate = row["predicate"]

    if "duplicate_nonpreferred" in flag_set or "symmetric_reverse_or_duplicate" in flag_set:
        return "drop_candidate"
    if "unit_like_entity" in flag_set or "numeric_entity" in flag_set:
        return "drop_candidate"

    review_flags = {
        "reverse_conflict_same_predicate",
        "reverse_conflict_weaker_evidence",
        "ambiguous_short_entity",
    }
    if flag_set & review_flags:
        return "review"
    if any(flag.startswith("type_unusual_for_") for flag in flags):
        return "review"
    if mean_confidence < 0.75:
        return "review"
    if (
        predicate in STRONG_DIRECTIONAL_PREDICATES
        and pmid_count == 1
        and mention_count == 1
        and mean_confidence < 0.80
    ):
        return "review"
    if pmid_count == 1 and mention_count == 1:
        return "keep_low_evidence"
    return "keep"


def read_rows() -> tuple[list[str], list[dict[str, str]]]:
    with INPUT_FILE.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def build_conflict_rows(rows: list[dict[str, str]], enriched: list[dict[str, str]]) -> list[dict[str, str]]:
    by_key: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for idx, row in enumerate(rows):
        by_key[directed_key(row)].append(idx)

    conflict_rows: list[dict[str, str]] = []
    seen: set[tuple[str, tuple[str, str]]] = set()
    for idx, row in enumerate(rows):
        predicate = row["predicate"]
        if predicate not in DIRECTED_PREDICATES:
            continue

        subject = normalize_entity(row["subject_normalized"])
        obj = normalize_entity(row["object_normalized"])
        if subject == obj:
            continue

        reverse = reverse_directed_key(row)
        if reverse not in by_key:
            continue

        pair_key = (predicate, tuple(sorted([subject, obj])))
        if pair_key in seen:
            continue
        seen.add(pair_key)

        reverse_idx = best_row_index(rows, by_key[reverse])
        conflict_rows.append(
            {
                "predicate": predicate,
                "subject_a": row["subject_normalized"],
                "object_a": row["object_normalized"],
                "pmid_count_a": row["pmid_count"],
                "mention_count_a": row["mention_count"],
                "mean_confidence_a": row["mean_confidence"],
                "action_a": enriched[idx]["recommended_action"],
                "flags_a": enriched[idx]["qc_flags"],
                "subject_b": rows[reverse_idx]["subject_normalized"],
                "object_b": rows[reverse_idx]["object_normalized"],
                "pmid_count_b": rows[reverse_idx]["pmid_count"],
                "mention_count_b": rows[reverse_idx]["mention_count"],
                "mean_confidence_b": rows[reverse_idx]["mean_confidence"],
                "action_b": enriched[reverse_idx]["recommended_action"],
                "flags_b": enriched[reverse_idx]["qc_flags"],
            }
        )
    return conflict_rows


def format_counter(counter: Counter[str], limit: int | None = None) -> str:
    items = counter.most_common(limit)
    return "\n".join(f"- {name}: {count}" for name, count in items)


def write_report(rows: list[dict[str, str]], enriched: list[dict[str, str]], conflicts: list[dict[str, str]]) -> None:
    action_counts = Counter(row["recommended_action"] for row in enriched)
    predicate_counts = Counter(row["predicate"] for row in rows)
    flag_counts: Counter[str] = Counter()
    for row in enriched:
        for flag in row["qc_flags"].split(";"):
            if flag:
                flag_counts[flag] += 1

    pass_rows = [row for row in enriched if row["recommended_action"] in {"keep", "keep_low_evidence"}]
    review_rows = [row for row in enriched if row["recommended_action"] == "review"]
    drop_rows = [row for row in enriched if row["recommended_action"] == "drop_candidate"]

    conflict_by_predicate = Counter(row["predicate"] for row in conflicts)

    report = f"""# ESRD PubMed 三元组质量控制报告

## 输入
- 原始文件：`{INPUT_FILE.name}`
- 原始三元组数：{len(rows)}
- 唯一规范实体数：{len(set([row["subject_key"] for row in enriched] + [row["object_key"] for row in enriched]))}

## 推荐动作统计
{format_counter(action_counts)}

## 输出文件
- `{OUTPUT_FLAGGED.name}`：全部三元组 + QC 标注。
- `{OUTPUT_PASS.name}`：可进入第一版图谱的三元组，包含 `keep` 和 `keep_low_evidence`。
- `{OUTPUT_REVIEW.name}`：建议人工或 LLM 复核的三元组。
- `{OUTPUT_DROP.name}`：建议暂不进入图谱的三元组，主要是重复非首选边和明显噪声实体。
- `{OUTPUT_CONFLICTS.name}`：同谓词反向冲突边列表。

## 关系分布
{format_counter(predicate_counts)}

## QC flag 分布
{format_counter(flag_counts)}

## 反向冲突
- 有方向关系同谓词反向冲突对数：{len(conflicts)}

{format_counter(conflict_by_predicate)}

## 质量控制规则摘要
- 对 `ASSOCIATED_WITH`、`COMPARED_WITH` 按对称关系处理，反向重复只保留一个规范方向。
- 对有方向关系检查同谓词反向边；不自动判定真假，默认进入 `review`。
- 对大小写变体生成统一实体 key，显示名采用最常见写法。
- 对 `pmid_count=1 且 mention_count=1` 的边降权为 `keep_low_evidence`，除非同时存在低置信、反向冲突或实体噪声。
- 对 `mg` 等明显单位实体标记为 `drop_candidate`。
- 对 `SE/se` 等短实体标记为 `review`，但保留 `AF`、`T2DM`、`Hb`、`PM10` 等常见医学缩写。
- 当前 QC 不修改原始 CSV，也不做最终医学事实判定。

## 建图建议
- 第一版 PubMed-only Graph RAG 建议使用 `{OUTPUT_PASS.name}`。
- `keep_low_evidence` 边可以入图，但查询时降低权重。
- `review` 边暂不进入自动推理主图，可放入候选证据池。
- `drop_candidate` 边不进入主图，除非人工确认。
"""
    OUTPUT_REPORT.write_text(report, encoding="utf-8")


def main() -> None:
    original_fields, rows = read_rows()
    display_names = choose_display_names(rows)

    by_edge: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    by_directed: dict[tuple[str, str, str], list[int]] = defaultdict(list)
    for idx, row in enumerate(rows):
        by_edge[edge_key(row)].append(idx)
        by_directed[directed_key(row)].append(idx)

    preferred_indexes = {best_row_index(rows, indexes) for indexes in by_edge.values()}

    enriched: list[dict[str, str]] = []
    for idx, row in enumerate(rows):
        subject_key = normalize_entity(row["subject_normalized"])
        object_key = normalize_entity(row["object_normalized"])
        predicate = row["predicate"]
        flags: list[str] = []

        flags.extend(entity_flags(row["subject_normalized"]))
        flags.extend(entity_flags(row["object_normalized"]))
        flags.extend(type_flags(row))

        current_edge_key = edge_key(row)
        same_edge_indexes = by_edge[current_edge_key]
        if idx not in preferred_indexes:
            if predicate in SYMMETRIC_PREDICATES:
                flags.append("symmetric_reverse_or_duplicate")
            else:
                flags.append("duplicate_nonpreferred")

        if predicate in DIRECTED_PREDICATES:
            reverse_key = reverse_directed_key(row)
            if subject_key != object_key and reverse_key in by_directed:
                flags.append("reverse_conflict_same_predicate")
                reverse_best = best_row_index(rows, by_directed[reverse_key])
                reverse_row = rows[reverse_best]
                own_strength = to_int(row["pmid_count"]) + to_int(row["mention_count"])
                reverse_strength = to_int(reverse_row["pmid_count"]) + to_int(reverse_row["mention_count"])
                if reverse_strength >= max(3, own_strength * 2):
                    flags.append("reverse_conflict_weaker_evidence")

        if to_int(row["pmid_count"]) == 1 and to_int(row["mention_count"]) == 1:
            flags.append("single_pmid_single_mention")

        if to_float(row["mean_confidence"]) < 0.75:
            flags.append("low_confidence_lt_0_75")
        elif to_float(row["mean_confidence"]) < 0.80:
            flags.append("borderline_confidence_lt_0_80")

        deduped_flags = list(dict.fromkeys(flags))
        score = score_from_flags(row, deduped_flags)
        action = recommended_action(deduped_flags, row)

        enriched.append(
            {
                "row_id": str(idx + 1),
                **row,
                "subject_key": subject_key,
                "object_key": object_key,
                "subject_display": display_names[subject_key],
                "object_display": display_names[object_key],
                "canonical_edge_key": "|".join(current_edge_key),
                "is_canonical_edge": "true" if idx in preferred_indexes else "false",
                "evidence_sentence_count": str(evidence_sentence_count(row["evidence_sentences"])),
                "qc_score": str(score),
                "qc_flags": ";".join(deduped_flags),
                "recommended_action": action,
            }
        )

    output_fields = [
        "row_id",
        *original_fields,
        "subject_key",
        "object_key",
        "subject_display",
        "object_display",
        "canonical_edge_key",
        "is_canonical_edge",
        "evidence_sentence_count",
        "qc_score",
        "qc_flags",
        "recommended_action",
    ]

    pass_rows = [
        row
        for row in enriched
        if row["recommended_action"] in {"keep", "keep_low_evidence"} and row["is_canonical_edge"] == "true"
    ]
    review_rows = [row for row in enriched if row["recommended_action"] == "review"]
    drop_rows = [row for row in enriched if row["recommended_action"] == "drop_candidate"]
    conflict_rows = build_conflict_rows(rows, enriched)

    write_csv(OUTPUT_FLAGGED, output_fields, enriched)
    write_csv(OUTPUT_PASS, output_fields, pass_rows)
    write_csv(OUTPUT_REVIEW, output_fields, review_rows)
    write_csv(OUTPUT_DROP, output_fields, drop_rows)
    write_csv(
        OUTPUT_CONFLICTS,
        [
            "predicate",
            "subject_a",
            "object_a",
            "pmid_count_a",
            "mention_count_a",
            "mean_confidence_a",
            "action_a",
            "flags_a",
            "subject_b",
            "object_b",
            "pmid_count_b",
            "mention_count_b",
            "mean_confidence_b",
            "action_b",
            "flags_b",
        ],
        conflict_rows,
    )
    write_report(rows, enriched, conflict_rows)

    print(f"rows: {len(rows)}")
    print(f"pass: {len(pass_rows)}")
    print(f"review: {len(review_rows)}")
    print(f"drop_candidate: {len(drop_rows)}")
    print(f"reverse_conflict_pairs: {len(conflict_rows)}")


if __name__ == "__main__":
    main()
