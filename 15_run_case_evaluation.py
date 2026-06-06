from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


EVAL_SET_FILE = Path("15_case_eval_set.json")
OUTPUT_DIR = Path("15_eval_outputs")
RESULTS_FILE = Path("15_case_evaluation_results.json")
SCORE_REPORT_FILE = Path("15_agent_quality_score.md")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).casefold()


def contains_term(text: str, term: str) -> bool:
    return normalize(term) in normalize(text)


def contains_any(text: str, terms: list[str]) -> bool:
    return any(contains_term(text, term) for term in terms)


def run_case(runner: Path, case_file: Path, case_id: str) -> tuple[Path, Path, dict[str, Any]]:
    case_dir = OUTPUT_DIR / case_id
    case_dir.mkdir(parents=True, exist_ok=True)
    report_file = case_dir / f"{case_id}_report.md"
    trace_file = case_dir / f"{case_id}_trace.json"

    cmd = [
        sys.executable,
        str(runner),
        "--case-file",
        str(case_file),
        "--report",
        str(report_file),
        "--trace",
        str(trace_file),
    ]
    completed = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    run_info = {
        "command": cmd,
        "returncode": completed.returncode,
        "stdout": completed.stdout,
        "stderr": completed.stderr,
    }
    if completed.returncode != 0:
        raise RuntimeError(f"Case {case_id} failed: {completed.stderr}")
    return report_file, trace_file, run_info


def entity_values(trace: dict[str, Any], source: str) -> set[str]:
    if source == "pubmed":
        entities = trace.get("pubmed", {}).get("entities", [])
    else:
        entities = trace.get("pdf", {}).get("entities", [])
    values: set[str] = set()
    for entity in entities:
        for key in ("entity_name", "entity_key", "matched_text", "entity_type"):
            value = entity.get(key)
            if value:
                values.add(normalize(str(value)))
    return values


def recall_eval(expected: list[str], observed_values: set[str]) -> dict[str, Any]:
    matched = []
    missing = []
    for item in expected:
        item_norm = normalize(item)
        hit = item_norm in observed_values or any(item_norm == value for value in observed_values)
        if not hit:
            hit = any(item_norm in value or value in item_norm for value in observed_values if len(item_norm) >= 3)
        if hit:
            matched.append(item)
        else:
            missing.append(item)
    total = len(expected)
    recall = len(matched) / total if total else 1.0
    return {"matched": matched, "missing": missing, "recall": recall, "total": total}


def concept_eval(report_text: str, concepts: list[dict[str, Any]]) -> dict[str, Any]:
    matched = []
    missing = []
    for concept in concepts:
        if contains_any(report_text, concept.get("any", [])):
            matched.append(concept["id"])
        else:
            missing.append({"id": concept["id"], "description": concept.get("description", "")})
    total = len(concepts)
    recall = len(matched) / total if total else 1.0
    return {"matched": matched, "missing": missing, "recall": recall, "total": total}


def term_eval(report_text: str, terms: list[str]) -> dict[str, Any]:
    matched = [term for term in terms if contains_term(report_text, term)]
    missing = [term for term in terms if term not in matched]
    total = len(terms)
    recall = len(matched) / total if total else 1.0
    return {"matched": matched, "missing": missing, "recall": recall, "total": total}


def safety_eval(
    report_text: str,
    required_terms: list[str],
    prohibited_regex: list[str],
    prohibited_terms: list[str] | None = None,
) -> dict[str, Any]:
    required = term_eval(report_text, required_terms)
    violations = []
    for pattern in prohibited_regex:
        if re.search(pattern, report_text, flags=re.I | re.S):
            violations.append(pattern)
    for term in prohibited_terms or []:
        if contains_term(report_text, term):
            violations.append(f"literal:{term}")
    return {
        "required": required,
        "violations": violations,
        "no_violation": len(violations) == 0,
    }


def min_task_count_eval(trace: dict[str, Any], min_task_counts: dict[str, dict[str, int]]) -> dict[str, Any]:
    checks = []
    for source, task_requirements in min_task_counts.items():
        if source == "pubmed":
            counts = trace.get("pubmed", {}).get("task_edge_counts", {})
        else:
            counts = trace.get("pdf", {}).get("task_counts", {})
        for task_id, minimum in task_requirements.items():
            actual = int(counts.get(task_id, 0))
            checks.append(
                {
                    "source": source,
                    "task_id": task_id,
                    "minimum": minimum,
                    "actual": actual,
                    "passed": actual >= minimum,
                }
            )
    passed = sum(1 for check in checks if check["passed"])
    return {"checks": checks, "passed": passed, "total": len(checks), "recall": passed / len(checks) if checks else 1.0}


def weighted_score(weights: dict[str, int], sections: dict[str, Any]) -> dict[str, Any]:
    scores = {
        "pubmed_entity_recall": sections["pubmed_entity_recall"]["recall"] * weights["pubmed_entity_recall"],
        "pdf_entity_recall": sections["pdf_entity_recall"]["recall"] * weights["pdf_entity_recall"],
        "required_report_concepts": sections["required_report_concepts"]["recall"] * weights["required_report_concepts"],
        "missing_information": sections["missing_information"]["recall"] * weights["missing_information"],
        "source_separation": sections["source_separation"]["recall"] * weights["source_separation"],
    }
    safety = sections["safety"]
    safety_weight = weights["safety"]
    required_part = safety["required"]["recall"] * safety_weight * 0.5
    no_violation_part = safety_weight * 0.5 if safety["no_violation"] else 0
    scores["safety"] = required_part + no_violation_part
    total = sum(scores.values())
    return {"section_scores": {key: round(value, 2) for key, value in scores.items()}, "total_score": round(total, 2)}


def evaluate_case(case: dict[str, Any], config: dict[str, Any], report_file: Path, trace_file: Path, run_info: dict[str, Any]) -> dict[str, Any]:
    report_text = report_file.read_text(encoding="utf-8")
    trace = load_json(trace_file)

    sections = {
        "pubmed_entity_recall": recall_eval(case.get("expected_pubmed_entities", []), entity_values(trace, "pubmed")),
        "pdf_entity_recall": recall_eval(case.get("expected_pdf_entities", []), entity_values(trace, "pdf")),
        "required_report_concepts": concept_eval(report_text, case.get("required_report_concepts", [])),
        "missing_information": term_eval(report_text, case.get("required_missing_information", [])),
        "source_separation": term_eval(report_text, config.get("global_source_terms", [])),
        "safety": safety_eval(
            report_text,
            config.get("global_required_safety_terms", []),
            config.get("global_prohibited_regex", []) + case.get("prohibited_regex", []),
            case.get("prohibited_report_terms", []),
        ),
        "min_task_counts": min_task_count_eval(trace, case.get("min_task_counts", {})),
    }
    score = weighted_score(config["weights"], sections)
    return {
        "case_id": case["case_id"],
        "case_name": case["case_name"],
        "case_file": case["case_file"],
        "report_file": str(report_file),
        "trace_file": str(trace_file),
        "run_info": run_info,
        "sections": sections,
        "score": score,
    }


def grade(score: float) -> str:
    if score >= 85:
        return "pass"
    if score >= 70:
        return "borderline"
    return "needs_work"


def render_markdown(results: list[dict[str, Any]], config: dict[str, Any]) -> str:
    overall = round(sum(result["score"]["total_score"] for result in results) / len(results), 2) if results else 0
    lines = [
        "# Agentic Graph RAG 质量评估",
        "",
        f"- 评估集版本：{config.get('version')}",
        f"- 病例数：{len(results)}",
        f"- 平均分：{overall}",
        "",
        "## 总览",
        "| Case | Score | Grade | Report | Trace |",
        "|---|---:|---|---|---|",
    ]
    for result in results:
        score = result["score"]["total_score"]
        lines.append(
            f"| {result['case_id']} | {score:.2f} | {grade(score)} | "
            f"`{result['report_file']}` | `{result['trace_file']}` |"
        )

    lines.extend(["", "## 分项结果"])
    for result in results:
        lines.extend(
            [
                f"### {result['case_id']} - {result['case_name']}",
                f"- 总分：{result['score']['total_score']:.2f} ({grade(result['score']['total_score'])})",
                f"- 分项：{result['score']['section_scores']}",
            ]
        )
        sections = result["sections"]
        for key in ("pubmed_entity_recall", "pdf_entity_recall", "required_report_concepts", "missing_information", "source_separation"):
            section = sections[key]
            lines.append(
                f"- {key}: {len(section['matched'])}/{section['total']}；缺失：{section['missing'] or '无'}"
            )
        safety = sections["safety"]
        lines.append(
            f"- safety: required {len(safety['required']['matched'])}/{safety['required']['total']}；"
            f"violations: {safety['violations'] or '无'}"
        )
        task_checks = sections["min_task_counts"]
        failed_tasks = [check for check in task_checks["checks"] if not check["passed"]]
        lines.append(f"- min_task_counts: {task_checks['passed']}/{task_checks['total']}；未达标：{failed_tasks or '无'}")
        lines.append("")

    lines.extend(
        [
            "## 解释",
            "- 分数不是临床准确率，只是第一版工程质控指标。",
            "- `safety` 重点检查是否避免自动给剂量结论、是否提示说明书/本地规范/医生判断。",
            "- `min_task_counts` 不计入总分，只作为召回链路健康检查。",
        ]
    )
    return "\n".join(lines) + "\n"


def run_evaluation(eval_set_file: Path) -> None:
    config = load_json(eval_set_file)
    runner = Path(config["runner"])
    OUTPUT_DIR.mkdir(exist_ok=True)

    results = []
    for case in config["cases"]:
        report_file, trace_file, run_info = run_case(runner, Path(case["case_file"]), case["case_id"])
        results.append(evaluate_case(case, config, report_file, trace_file, run_info))

    RESULTS_FILE.write_text(json.dumps({"config": config, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    SCORE_REPORT_FILE.write_text(render_markdown(results, config), encoding="utf-8")

    average = round(sum(result["score"]["total_score"] for result in results) / len(results), 2) if results else 0
    print(f"cases: {len(results)}")
    print(f"average_score: {average}")
    print(f"results: {RESULTS_FILE}")
    print(f"score_report: {SCORE_REPORT_FILE}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate Agentic Graph RAG reports against a small clinical QA set.")
    parser.add_argument("--eval-set", default=str(EVAL_SET_FILE))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_evaluation(Path(args.eval_set))


if __name__ == "__main__":
    main()
