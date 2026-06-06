from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any


CASE_FILE = Path("患者A_透析前诊疗资料与处方总结.md")
REPORT_FILE = Path("14_patientA_agentic_graph_rag_with_pdf_report.md")
TRACE_FILE = Path("14_patientA_agentic_graph_rag_with_pdf_trace.json")
BASE_AGENT_FILE = Path("12_agentic_graph_rag.py")
RETRIEVER_FILE = Path("10_graph_rag_retriever.py")
PDF_NODES_FILE = Path("13_pdf_graph_nodes.csv")
PDF_EDGES_FILE = Path("13_pdf_graph_edges.csv")
PDF_CONTEXT_FILE = Path("13_pdf_context_evidence_pool.csv")


PDF_TASK_TERMS = {
    "risk_prognosis": ["慢性肾脏病", "尿毒症", "高血压", "糖尿病", "心力衰竭", "心血管事件", "死亡"],
    "dialysis_prescription": ["血液透析", "维持性血液透析", "透析", "容量负荷", "低血压", "高血压", "透析液"],
    "anemia": ["贫血", "肾性贫血", "血红蛋白", "促红细胞生成素", "ESA", "EPO", "罗沙司他", "铁"],
    "electrolyte_ckd_mbd": ["血清钙", "血清磷", "血钙", "血磷", "高钙血症", "低钙血症", "高磷血症", "甲状旁腺激素", "骨化三醇", "帕立骨化醇", "司维拉姆"],
    "vascular_access": ["血管通路", "动静脉内瘘", "内瘘", "血管通路狭窄", "血栓形成", "感染", "经皮腔内血管成形术", "中心静脉导管"],
    "anticoagulation_medication": ["肝素", "低分子", "抗凝", "血栓形成", "出血", "左卡尼汀", "超敏反应", "心律失常", "透析中肌痉挛"],
}

PDF_ALIASES = {
    "促红细胞生成素": ["人促红素", "促红素", "红细胞生成素", "促红细胞生成素", "EPO", "ESA"],
    "肝素": ["低分子量肝素钠", "低分子肝素", "肝素", "LMWH"],
    "左卡尼汀": ["左卡尼汀", "左卡尼汀注射液", "卡尼汀"],
    "血红蛋白": ["HGB", "Hb", "血红蛋白"],
    "血清钙": ["Ca", "血钙", "血清钙"],
    "血清磷": ["Pi", "血磷", "血清磷", "磷酸盐"],
    "血液透析": ["HD", "血液透析", "透析"],
    "维持性血液透析": ["MHD", "维持性血液透析"],
    "动静脉内瘘": ["左前臂动静脉内瘘", "自体内瘘", "内瘘", "动静脉内瘘", "AVF"],
    "血管通路狭窄": ["血管通路狭窄", "血管通路"],
    "贫血": ["贫血", "肾性贫血", "慢性肾脏病贫血"],
    "肾性贫血": ["肾性贫血", "慢性肾脏病贫血"],
    "慢性肾脏病": ["慢性肾脏病", "慢性肾功能不全", "慢性肾衰竭", "CKD"],
    "高血压": ["高血压", "肾性高血压"],
    "糖尿病": ["糖尿病", "2型糖尿病"],
}


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def norm(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).casefold()


def compact(value: str, limit: int = 180) -> str:
    cleaned = " ".join((value or "").split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "..."


def first_evidence(value: str) -> str:
    return compact((value or "").split(" || ")[0], 180)


class PdfEvidenceAgent:
    def __init__(self) -> None:
        self.nodes = read_csv(PDF_NODES_FILE)
        self.graph_rows = self._load_graph_rows()
        self.context_rows = self._load_context_rows()
        self.all_rows = self.graph_rows + self.context_rows
        self.alias_lookup = self._build_alias_lookup()

    def _load_graph_rows(self) -> list[dict[str, str]]:
        rows = []
        for row in read_csv(PDF_EDGES_FILE):
            row = dict(row)
            row["evidence_kind"] = "pdf_graph"
            row["graph_action"] = "include_" + row["graph_tier"]
            rows.append(row)
        return rows

    def _load_context_rows(self) -> list[dict[str, str]]:
        rows = []
        for row in read_csv(PDF_CONTEXT_FILE):
            rows.append(
                {
                    "edge_id": row["context_id"],
                    "source_key": norm(row["subject_name"]),
                    "target_key": norm(row["object_name"]),
                    "source_name": row["subject_name"],
                    "target_name": row["object_name"],
                    "source_type": row["subject_type"],
                    "target_type": row["object_type"],
                    "predicate": row["predicate"],
                    "graph_tier": row["graph_tier"],
                    "evidence_role": row["evidence_role"],
                    "authority_tier": row["authority_tier"],
                    "qc_score": row["qc_score"],
                    "mention_count": row["mention_count"],
                    "source_doc_count": row["source_doc_count"],
                    "mean_confidence": row["mean_confidence"],
                    "qc_flags": row["qc_flags"],
                    "source_files": row["source_files"],
                    "source_categories": row["source_categories"],
                    "evidence_sentences": row["evidence_sentences"],
                    "graph_action": row["graph_action"],
                    "evidence_kind": "pdf_context_or_review",
                }
            )
        return rows

    def _build_alias_lookup(self) -> dict[str, dict[str, str]]:
        by_name = {node["entity_name"]: node for node in self.nodes}
        lookup: dict[str, dict[str, str]] = {}
        for node in self.nodes:
            names = {node["entity_name"]}
            for alias in PDF_ALIASES.get(node["entity_name"], []):
                names.add(alias)
            for alias in names:
                lookup[norm(alias)] = {
                    "entity_key": node["entity_key"],
                    "entity_name": node["entity_name"],
                    "entity_type": node["entity_type"],
                    "matched_text": alias,
                }

        for canonical, aliases in PDF_ALIASES.items():
            if canonical in by_name:
                continue
            for alias in aliases:
                lookup[norm(alias)] = {
                    "entity_key": norm(canonical),
                    "entity_name": canonical,
                    "entity_type": "Unknown",
                    "matched_text": alias,
                }
        return lookup

    def detect_entities(self, case_text: str) -> list[dict[str, str]]:
        text_norm = norm(case_text)
        detected: dict[str, dict[str, str]] = {}
        for alias_key, entity in sorted(self.alias_lookup.items(), key=lambda item: len(item[0]), reverse=True):
            if alias_key and alias_key in text_norm:
                detected.setdefault(entity["entity_key"], entity)
        return sorted(detected.values(), key=lambda row: (row["entity_type"], row["entity_name"]))

    def retrieve(self, case_text: str, tasks: list[dict[str, Any]], max_per_task: int = 8) -> dict[str, Any]:
        linked = self.detect_entities(case_text)
        linked_keys = {row["entity_key"] for row in linked}
        by_task: dict[str, list[dict[str, str]]] = {}
        for task in tasks:
            terms = PDF_TASK_TERMS.get(task["task_id"], [])
            scored = []
            for row in self.all_rows:
                score = self._score_row(row, terms, linked_keys, task["task_id"])
                if score > 0:
                    enriched = dict(row)
                    enriched["retrieval_score"] = f"{score:.3f}"
                    scored.append(enriched)
            by_task[task["task_id"]] = self._dedupe(
                sorted(scored, key=lambda row: float(row["retrieval_score"]), reverse=True)
            )[:max_per_task]
        return {"linked_entities": linked, "by_task": by_task}

    def _score_row(self, row: dict[str, str], terms: list[str], linked_keys: set[str], task_id: str) -> float:
        core_text = " ".join(
            [
                row.get("source_name", ""),
                row.get("target_name", ""),
                row.get("evidence_sentences", ""),
            ]
        )
        text = " ".join(
            [
                row.get("source_name", ""),
                row.get("target_name", ""),
                row.get("evidence_sentences", ""),
                row.get("source_files", ""),
            ]
        )
        if task_id == "anticoagulation_medication" and not any(
            term in core_text for term in ["肝素", "低分子", "左卡尼汀", "卡尼汀", "抗凝"]
        ):
            return 0.0
        source_key = row.get("source_key", "")
        target_key = row.get("target_key", "")
        score = 0.0
        if source_key in linked_keys or target_key in linked_keys:
            score += 22
        matched_terms = [term for term in terms if term and term in text]
        score += min(len(matched_terms), 5) * 7
        if "药品说明书" in row.get("source_categories", ""):
            score += 8
        if "指南共识" in row.get("source_categories", ""):
            score += 6
        if row.get("graph_tier") == "core":
            score += 8
        elif row.get("graph_tier") == "supporting":
            score += 4
        if row.get("graph_tier") == "review":
            score -= 25
        if row.get("graph_tier") == "context_only":
            score -= 8
        flags = row.get("qc_flags", "")
        if "active_outcome_subject" in flags:
            score -= 15
        if "treats_or_requires_outcome" in flags or "semantic_risk" in flags:
            score -= 10
        if task_id == "anticoagulation_medication" and any(term in text for term in ["肝素", "低分子", "左卡尼汀"]):
            score += 18
        if task_id == "anemia" and any(term in text for term in ["促红细胞生成素", "血红蛋白", "贫血"]):
            score += 16
        if task_id == "electrolyte_ckd_mbd" and any(term in text for term in ["血清钙", "血清磷", "高钙血症", "高磷血症"]):
            score += 14
        try:
            score += float(row.get("qc_score", "0")) * 0.08
        except ValueError:
            pass
        if not matched_terms and source_key not in linked_keys and target_key not in linked_keys:
            return 0.0
        return score

    def _dedupe(self, rows: list[dict[str, str]]) -> list[dict[str, str]]:
        seen = set()
        output = []
        for row in rows:
            key = (row["source_name"], row["predicate"], row["target_name"], row["source_files"])
            if key in seen:
                continue
            seen.add(key)
            output.append(row)
        return output


class PdfReportAgent:
    def render(self, pdf_result: dict[str, Any], tasks: list[dict[str, Any]], case_text: str) -> str:
        linked_lines = "\n".join(
            f"- {row['entity_name']} ({row['entity_type']}), matched: `{row['matched_text']}`"
            for row in pdf_result["linked_entities"]
        ) or "- 未识别到 PDF 图谱实体。"
        task_sections = []
        for task in tasks:
            rows = pdf_result["by_task"].get(task["task_id"], [])
            task_sections.append(self._task_section(task, rows, case_text))
        direct_summary = self._direct_medication_summary(pdf_result, case_text)
        return f"""## PDF/说明书/指南证据补充
该部分来自 `ckd_pdf_triple_summary.csv` 的 QC 后图谱。它与 PubMed 图谱分开展示：说明书/指南证据优先用于剂量、禁忌、监测、不良反应和本地流程提示；PubMed 图谱优先用于疾病风险和文献背景。

### 识别到的 PDF 图谱实体
{linked_lines}

### 患者A用药直接核查
{direct_summary}

### 任务级 PDF 证据
{chr(10).join(task_sections)}
"""

    def _task_section(self, task: dict[str, Any], rows: list[dict[str, str]], case_text: str) -> str:
        role_counts = Counter(row["evidence_role"] for row in rows)
        source_counts = Counter(row["authority_tier"] for row in rows)
        graph_rows = [row for row in rows if row["evidence_kind"] == "pdf_graph"]
        review_rows = [row for row in rows if row["graph_tier"] == "review"]
        interpretation = self._interpretation(task["task_id"], rows, case_text)
        table = self._row_table(rows[:6])
        return f"""#### {task['title']}
- PDF 证据：{len(rows)} 条；主图 {len(graph_rows)} 条，review {len(review_rows)} 条。
- 来源层：{self._counter_text(source_counts)}
- 证据角色：{self._counter_text(role_counts)}

{interpretation}

{table}
"""

    def _interpretation(self, task_id: str, rows: list[dict[str, str]], case_text: str) -> str:
        if task_id == "anemia":
            return "- PDF/指南证据补足了 PubMed 图谱缺口：促红细胞生成素改善血红蛋白、治疗贫血/肾性贫血可作为贫血任务的本地证据；但 5000 IU 具体剂量仍需结合 Hb 趋势、铁代谢、血压和本地流程。"
        if task_id == "anticoagulation_medication":
            has_heparin_label = any("肝素" in row["source_name"] + row["target_name"] and "药品说明书" in row["source_categories"] for row in rows)
            case_has_heparin = any(term in case_text for term in ["低分子量肝素", "低分子肝素", "肝素"])
            case_has_apixaban = "阿哌沙班" in case_text or "apixaban" in case_text.casefold()
            if case_has_heparin and has_heparin_label:
                return "- PDF 证据检出肝素相关说明书/指南边，但仍需回看原说明书确认低分子量肝素钠剂量。"
            if case_has_heparin:
                return "- PDF 任务表主要保留肝素/血栓形成相关边；左卡尼汀说明书有源文件命中，但抽取边语义噪声较重，需回看原文确认适应证和不良反应。未检出当前肝素剂量的直接说明书剂量证据。"
            if case_has_apixaban:
                return "- 病例包含阿哌沙班；当前 PDF/说明书图谱尚未提供足够的阿哌沙班说明书证据，应补充对应药品说明书和透析/肾功能用药规则。"
            return "- PDF 任务表未检出当前病例用药的直接说明书剂量证据；抗凝/用药判断仍需原说明书、指南和本地规范。"
        if task_id == "electrolyte_ckd_mbd":
            return "- PDF 证据可支持钙磷/PTH 监测和活性维生素D、磷结合剂相关风险提示；具体解释需要结合本例钙磷/PTH 数值、本地 CKD-MBD 目标范围和用药清单。"
        if task_id == "vascular_access":
            return "- PDF 指南共识对动静脉内瘘、血管通路狭窄、感染和血栓形成有较多证据，可用于透前内瘘检查和通路风险提示。"
        if task_id == "dialysis_prescription":
            return "- PDF 证据补充了血液透析、容量/并发症和通路监测语境，但透析液 K/Ca、脱水量和干体重仍需本地透析规范和连续记录。"
        if task_id == "risk_prognosis":
            return "- PDF 指南共识补充 CKD 相关心血管、贫血、CKD-MBD 和通路并发症证据；仍只能作为风险提示，不输出个体预后。"
        return "- 暂无额外解读。"

    def _row_table(self, rows: list[dict[str, str]]) -> str:
        if not rows:
            return "- 未召回 PDF 证据。"
        lines = [
            "| Source | Predicate | Target | Tier | Role | Source Type | Evidence |",
            "|---|---|---|---|---|---|---|",
        ]
        for row in rows:
            source_type = row["authority_tier"].replace("_", " ")
            lines.append(
                f"| {row['source_name']} | {row['predicate']} | {row['target_name']} | "
                f"{row['graph_tier']} | {row['evidence_role']} | {source_type} | {first_evidence(row['evidence_sentences'])} |"
            )
        return "\n".join(lines)

    def _counter_text(self, counter: Counter[str]) -> str:
        if not counter:
            return "无"
        return "；".join(f"{key}={value}" for key, value in counter.most_common())

    def _direct_medication_summary(self, pdf_result: dict[str, Any], case_text: str) -> str:
        all_rows = [row for rows in pdf_result["by_task"].values() for row in rows]

        def count_hits(*terms: str) -> tuple[int, int]:
            hits = [
                row
                for row in all_rows
                if any(
                    term in row["source_name"] + row["target_name"] + row["evidence_sentences"] + row["source_files"]
                    for term in terms
                )
            ]
            label_hits = [row for row in hits if "药品说明书" in row["source_categories"]]
            return len(hits), len(label_hits)

        heparin_total, heparin_label = count_hits("肝素", "低分子")
        epo_total, epo_label = count_hits("促红细胞生成素", "EPO", "ESA")
        carnitine_total, carnitine_label = count_hits("左卡尼汀", "卡尼汀")
        lines = []
        if any(term in case_text for term in ["低分子量肝素", "低分子肝素", "肝素"]):
            lines.append(
                f"- 低分子量肝素钠/肝素：召回肝素相关 PDF 证据 {heparin_total} 条，其中说明书来源 {heparin_label} 条；未形成具体剂量充分性判断。"
            )
        else:
            lines.append("- 低分子量肝素钠/肝素：病例文本未直接出现该药；不做剂量核查。")

        if any(term in case_text for term in ["人促红素", "促红素", "促红细胞生成素", "EPO", "ESA"]):
            lines.append(
                f"- 人促红素/ESA：召回促红细胞生成素/ESA 相关 PDF 证据 {epo_total} 条，其中含说明书来源 {epo_label} 条；可支持贫血任务，但剂量调整还缺铁代谢和趋势数据。"
            )
        else:
            lines.append("- 人促红素/ESA：病例文本未直接出现该药；如仅有 Hb 降低，仍需补充贫血治疗史。")

        if any(term in case_text for term in ["左卡尼汀", "卡尼汀"]):
            lines.append(
                f"- 左卡尼汀：召回左卡尼汀相关 PDF 证据 {carnitine_total} 条，其中说明书来源 {carnitine_label} 条；三元组语义误抽较多，应回看说明书原文确认适应证和不良反应。"
            )
        else:
            lines.append("- 左卡尼汀：病例文本未直接出现该药；不做用药核查。")

        if "阿哌沙班" in case_text or "apixaban" in case_text.casefold():
            lines.append("- 阿哌沙班：PubMed 图谱可识别该用药，但当前 PDF/说明书图谱尚未提供足够的阿哌沙班说明书证据。")

        return "\n".join(lines)


def insert_pdf_section(base_report: str, pdf_section: str) -> str:
    report = re.sub(
        r"^# (.+?) Agentic Graph RAG 透析前辅助报告",
        r"# \1 PubMed + PDF Agentic Graph RAG 透析前辅助报告",
        base_report,
        count=1,
        flags=re.M,
    )
    report = report.replace(
        "本报告是基于 PubMed curated knowledge graph 的证据召回和风险提示原型，不是医嘱。",
        "本报告整合 PubMed curated knowledge graph 与 PDF/说明书/指南三元组证据，用于证据召回和风险提示原型，不是医嘱。",
        1,
    )
    report = report.replace(
        "- 当前尚未接入药品说明书和指南库，所以不能自动判断低分子量肝素钠 2000 IU、人促红素 5000 IU 或左卡尼汀 1g 的处方适宜性。",
        "- 当前已接入 PDF/说明书/指南三元组证据，但这些仍是抽取候选边；具体药物剂量、禁忌、透析相关调整和给药时机必须回到原说明书、指南、本地规范和医生判断。",
        1,
    )
    marker = "\n## 使用约束\n"
    if marker in report:
        return report.replace(marker, "\n" + pdf_section + marker, 1)
    return report + "\n" + pdf_section


def run(case_file: Path, report_file: Path, trace_file: Path) -> None:
    case_text = case_file.read_text(encoding="utf-8")
    base = load_module(BASE_AGENT_FILE, "base_agentic_graph_rag")
    retriever = load_module(RETRIEVER_FILE, "graph_rag_retriever")

    patient_agent = base.PatientStructuringAgent()
    patient = patient_agent.run(case_text)

    linker = base.EntityLinkingAgent(retriever)
    linked_entities = linker.run(case_text)

    planner = base.QueryPlanningAgent()
    tasks = planner.run(patient, linked_entities)

    retrieval_agent = base.EvidenceRetrievalAgent(retriever, linker)
    retrieval = retrieval_agent.run(case_text, linked_entities, tasks)

    critic = base.EvidenceCriticAgent()
    critique = critic.run(patient, tasks, retrieval)

    base_report = base.ReportAgent().render(patient, linked_entities, tasks, retrieval, critique)

    pdf_agent = PdfEvidenceAgent()
    pdf_result = pdf_agent.retrieve(case_text, tasks)
    pdf_section = PdfReportAgent().render(pdf_result, tasks, case_text)
    final_report = insert_pdf_section(base_report, pdf_section)

    report_file.write_text(final_report, encoding="utf-8")
    trace = {
        "case_file": str(case_file),
        "pubmed": {
            "entity_count": len(linked_entities),
            "task_count": len(tasks),
            "graph_edge_count": len(retrieval["graph_edges"]),
            "context_count": len(retrieval["context_rows"]),
            "task_edge_counts": {task_id: len(edges) for task_id, edges in retrieval["by_task"].items()},
            "entities": linked_entities,
        },
        "pdf": {
            "entity_count": len(pdf_result["linked_entities"]),
            "task_counts": {task_id: len(rows) for task_id, rows in pdf_result["by_task"].items()},
            "entities": pdf_result["linked_entities"],
        },
        "report_file": str(report_file),
    }
    trace_file.write_text(json.dumps(trace, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"pubmed_entities: {len(linked_entities)}")
    print(f"pdf_entities: {len(pdf_result['linked_entities'])}")
    print(f"tasks: {len(tasks)}")
    print(f"report: {report_file}")
    print(f"trace: {trace_file}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Agentic Graph RAG with PubMed graph plus PDF label/guideline triples.")
    parser.add_argument("--case-file", default=str(CASE_FILE))
    parser.add_argument("--report", default=str(REPORT_FILE))
    parser.add_argument("--trace", default=str(TRACE_FILE))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run(Path(args.case_file), Path(args.report), Path(args.trace))


if __name__ == "__main__":
    main()
