from __future__ import annotations

import argparse
import importlib.util
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


CASE_FILE = Path("患者A_透析前诊疗资料与处方总结.md")
REPORT_FILE = Path("12_patientA_agentic_graph_rag_report.md")
TRACE_FILE = Path("12_patientA_agent_trace.json")
RETRIEVER_FILE = Path("10_graph_rag_retriever.py")


def load_retriever_module() -> Any:
    spec = importlib.util.spec_from_file_location("graph_rag_retriever", RETRIEVER_FILE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {RETRIEVER_FILE}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def first_match(pattern: str, text: str, default: str = "") -> str:
    match = re.search(pattern, text, re.M)
    return match.group(1).strip() if match else default


def parse_table_section(text: str, section_title: str) -> list[list[str]]:
    start = text.find(section_title)
    if start < 0:
        return []
    rest = text[start:]
    next_section = re.search(r"\n##\s+", rest[len(section_title) :])
    section = rest[: len(section_title) + next_section.start()] if next_section else rest
    rows: list[list[str]] = []
    for line in section.splitlines():
        line = line.strip()
        if not line.startswith("|") or "---" in line:
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) >= 2 and cells[0] not in {"类别", "项目", "药品/项目"}:
            rows.append(cells)
    return rows


def parse_bullets_after(text: str, section_title: str) -> list[str]:
    start = text.find(section_title)
    if start < 0:
        return []
    rest = text[start:]
    next_section = re.search(r"\n##\s+", rest[len(section_title) :])
    section = rest[: len(section_title) + next_section.start()] if next_section else rest
    return [line[2:].strip() for line in section.splitlines() if line.strip().startswith("- ")]


def compact_evidence(sentence: str, limit: int = 180) -> str:
    cleaned = " ".join(sentence.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "..."


def split_evidence_sentences(value: str, limit: int = 2) -> list[str]:
    if "Evidence:" in value:
        value = value.split("Evidence:", 1)[1]
    return [compact_evidence(item.strip()) for item in value.split(" || ") if item.strip()][:limit]


class Trace:
    def __init__(self) -> None:
        self.steps: list[dict[str, Any]] = []

    def add(self, agent: str, action: str, output: dict[str, Any]) -> None:
        self.steps.append({"agent": agent, "action": action, "output": output})

    def write(self, path: Path) -> None:
        path.write_text(json.dumps(self.steps, ensure_ascii=False, indent=2), encoding="utf-8")


class PatientStructuringAgent:
    def run(self, case_text: str) -> dict[str, Any]:
        info_rows = parse_table_section(case_text, "## 一、透析前医生需要掌握的资料")
        prescription_rows = parse_table_section(case_text, "## 三、透析处方")
        medication_rows = parse_table_section(case_text, "## 四、用药医嘱")
        diagnoses = parse_bullets_after(case_text, "## 二、医生最终诊断")
        concerns = parse_bullets_after(case_text, "## 五、临床关注点")

        info = {row[0]: row[1] for row in info_rows if len(row) >= 2}
        prescription = {row[0]: row[1] for row in prescription_rows if len(row) >= 2}
        medications = [
            {
                "name": row[0],
                "dose": row[1] if len(row) > 1 else "",
                "route": row[2] if len(row) > 2 else "",
                "purpose": row[3] if len(row) > 3 else "",
            }
            for row in medication_rows
            if len(row) >= 2
        ]
        if not medications:
            if "阿哌沙班" in case_text:
                medications.append({"name": "阿哌沙班", "dose": "", "route": "", "purpose": "房颤/抗凝相关用药"})
            if "低分子量肝素" in case_text or "低分子肝素" in case_text:
                medications.append({"name": "低分子量肝素", "dose": "", "route": "", "purpose": "抗凝相关用药"})
            if "促红素" in case_text or "人促红素" in case_text:
                medications.append({"name": "促红素", "dose": "", "route": "", "purpose": "贫血治疗"})

        basic = info.get("基本信息", "") or case_text
        raw_name = first_match(r"(患者[A-Za-z0-9一二三甲乙丙丁]*)", basic, "当前病例")
        name = "当前病例" if raw_name == "患者" else raw_name
        age = first_match(r"(\d+)岁", basic)
        sex = "女" if "女" in basic else ("男" if "男" in basic else "")

        if not diagnoses:
            inferred_diagnoses = [
                "终末期肾病" if "终末期肾病" in case_text or "尿毒症" in case_text else "",
                "维持性血液透析" if "维持性血液透析" in case_text else "",
                "2型糖尿病" if "2型糖尿病" in case_text else "",
                "高血压" if "高血压" in case_text else "",
                "房颤" if "房颤" in case_text else "",
                "心力衰竭" if "心力衰竭" in case_text else "",
            ]
            diagnoses = [item for item in inferred_diagnoses if item]

        labs_text = info.get("近期化验", "") or case_text
        labs = {
            "date": first_match(r"(\d{4}-\d{2}-\d{2})", labs_text),
            "WBC": first_match(r"WBC\s*([0-9.]+)\s*x?10\^9/L", labs_text),
            "HGB": first_match(r"(?:HGB|Hb|血红蛋白)\s*([0-9.]+)\s*g/L", labs_text),
            "PLT": first_match(r"PLT\s*([0-9.]+)\s*x?10\^9/L", labs_text),
            "K": first_match(r"(?:K|血钾)\s*([0-9.]+)\s*mmol/L", labs_text),
            "Ca": first_match(r"(?:Ca|血钙)\s*([0-9.]+)\s*mmol/L", labs_text),
            "Pi": first_match(r"(?:Pi|血磷|磷)\s*([0-9.]+)\s*mmol/L", labs_text),
        }

        status_text = info.get("本次透析前状态", "")
        dialysis_status = {
            "date": first_match(r"(\d{4}-\d{2}-\d{2})", status_text),
            "pre_bp": first_match(r"透前血压\s*([0-9/]+)\s*mmHg", status_text),
            "pulse": first_match(r"脉率\s*([0-9]+)", status_text),
            "pre_weight": first_match(r"透前体重\s*([0-9.]+)\s*kg", status_text),
            "post_weight": first_match(r"透后\s*([0-9.]+)\s*kg", prescription.get("本次体重变化", "")),
            "post_bp": first_match(r"血压\s*([0-9/]+)\s*mmHg", prescription.get("透后生命体征", "")),
            "ultrafiltration": first_match(r"([0-9.]+)\s*ml", prescription.get("本次脱水", "")),
            "dry_weight": first_match(r"干体重\s*([0-9.]+)\s*kg", info.get("干体重/尿量", "")),
        }

        return {
            "patient": {"name": name, "age": age, "sex": sex},
            "diagnoses": diagnoses,
            "dialysis_background": info.get("透析背景", "") or ("维持性血液透析" if "维持性血液透析" in case_text else ""),
            "vascular_access": info.get("血管通路", ""),
            "labs": labs,
            "dialysis_status": dialysis_status,
            "prescription": prescription,
            "medications": medications,
            "concerns_from_record": concerns,
        }


class EntityLinkingAgent:
    def __init__(self, retriever: Any) -> None:
        self.retriever = retriever
        self.nodes, self.edges, self.context = retriever.load_graph()
        self.aliases = retriever.build_alias_lookup(self.nodes)

    def run(self, case_text: str) -> list[dict[str, str]]:
        return self.retriever.detect_entities(case_text, self.nodes, self.aliases)


class QueryPlanningAgent:
    def run(self, patient: dict[str, Any], linked_entities: list[dict[str, str]]) -> list[dict[str, Any]]:
        entity_keys = {entity["entity_key"] for entity in linked_entities}
        hgb = patient.get("labs", {}).get("HGB")
        meds = patient.get("medications", [])
        anticoag_names = [m.get("name", "") for m in meds if any(term in m.get("name", "") for term in ["肝素", "抗凝"])]
        anemia_question = (
            f"HGB {hgb} g/L 和贫血治疗相关的证据与缺失信息是什么？"
            if hgb
            else "贫血/Hb 相关的证据与缺失信息是什么？"
        )
        anticoag_question = (
            "低分子量肝素钠抗凝在 PubMed 图谱中有哪些可用证据，哪些必须依赖说明书/本地规范？"
            if anticoag_names
            else "病例中的抗凝/用药风险在 PubMed 图谱中有哪些可用证据，哪些必须依赖说明书/本地规范？"
        )

        tasks = [
            {
                "task_id": "risk_prognosis",
                "title": "总体风险和预后",
                "focus_entities": [
                    "end-stage renal disease",
                    "chronic kidney disease",
                    "hypertension",
                    "type 2 diabetes mellitus",
                    "diabetes",
                ],
                "predicates": ["INCREASES_RISK_OF", "PREDICTS", "ASSOCIATED_WITH", "CAUSES"],
                "question": "该患者的 ESRD/CKD、糖尿病和高血压相关风险有哪些文献证据？",
            },
            {
                "task_id": "dialysis_prescription",
                "title": "透析处方和容量/血压",
                "focus_entities": [
                    "hemodialysis",
                    "maintenance hemodialysis",
                    "dialysis",
                    "dialysate",
                    "fluid restriction",
                    "hypertension",
                ],
                "predicates": ["REQUIRES", "ASSOCIATED_WITH", "INCREASES_RISK_OF", "REGULATES", "COMPARED_WITH"],
                "question": "本次透析处方、容量负荷和透前血压需要关注哪些证据路径？",
            },
            {
                "task_id": "anemia",
                "title": "贫血和促红素",
                "focus_entities": ["renal anemia", "anemia", "hemoglobin", "hb", "erythropoietin", "ESA", "EPO"],
                "predicates": ["ASSOCIATED_WITH", "BIOMARKER_OF", "TREATS", "REDUCES", "PREDICTS"],
                "question": anemia_question,
            },
            {
                "task_id": "electrolyte_ckd_mbd",
                "title": "钾钙磷和透析液",
                "focus_entities": ["potassium", "calcium", "phosphate", "phosphorus", "dialysate", "hyperphosphatemia"],
                "predicates": ["ASSOCIATED_WITH", "INCREASES_RISK_OF", "PREDICTS", "BIOMARKER_OF", "COMPARED_WITH"],
                "question": "K/Ca/Pi 和透析液配置相关的风险或证据是什么？",
            },
            {
                "task_id": "vascular_access",
                "title": "血管通路和内瘘",
                "focus_entities": ["arteriovenous fistula", "vascular access", "hemodialysis", "dialysis"],
                "predicates": ["ASSOCIATED_WITH", "REQUIRES", "INCREASES_RISK_OF", "COMPLICATES"],
                "question": "左前臂动静脉内瘘和血管通路需要关注哪些并发症证据？",
            },
            {
                "task_id": "anticoagulation_medication",
                "title": "抗凝和用药",
                "focus_entities": ["heparin", "apixaban", "warfarin", "direct oral anticoagulants", "hemodialysis", "dialysis", "vascular access"],
                "predicates": ["ASSOCIATED_WITH", "TREATS", "REDUCES", "INCREASES_RISK_OF", "COMPARED_WITH"],
                "question": anticoag_question,
            },
        ]

        for task in tasks:
            task["available_focus_entities"] = [key for key in task["focus_entities"] if key in entity_keys]
        return tasks


class EvidenceRetrievalAgent:
    def __init__(self, retriever: Any, linker: EntityLinkingAgent) -> None:
        self.retriever = retriever
        self.nodes = linker.nodes
        self.edges = linker.edges
        self.context = linker.context

    def run(self, case_text: str, linked_entities: list[dict[str, str]], tasks: list[dict[str, Any]]) -> dict[str, Any]:
        graph_edges = self.retriever.retrieve_edges(self.edges, linked_entities, max_edges=140)
        context_rows = self.retriever.retrieve_context(self.context, self.nodes, case_text, linked_entities, max_context=28)
        linked_keys = {entity["entity_key"] for entity in linked_entities}

        by_task: dict[str, list[dict[str, str]]] = {}
        for task in tasks:
            focus = set(task["focus_entities"])
            predicates = set(task["predicates"])
            selected = []
            for edge in graph_edges:
                touches_focus = edge["source_key"] in focus or edge["target_key"] in focus
                predicate_match = edge["predicate"] in predicates
                if touches_focus and predicate_match:
                    selected.append(edge)
            if task["task_id"] == "anticoagulation_medication":
                selected = self._direct_anticoagulation_edges(selected, linked_keys)
            by_task[task["task_id"]] = sorted(
                selected,
                key=lambda row: (float(row["retrieval_score"]), int(row["pmid_count"])),
                reverse=True,
            )[:12]

        return {"graph_edges": graph_edges, "context_rows": context_rows, "by_task": by_task}

    def _direct_anticoagulation_edges(self, edges: list[dict[str, str]], linked_keys: set[str]) -> list[dict[str, str]]:
        medication_keys = {"heparin", "apixaban", "warfarin", "direct oral anticoagulants"}
        active_medications = medication_keys & linked_keys
        if not active_medications:
            return []
        if "heparin" not in active_medications:
            return [
                edge
                for edge in edges
                if edge["source_key"] in active_medications or edge["target_key"] in active_medications
            ]

        direct_edges = []
        indirect_markers = [
            "heparin-coated",
            "coated catheter",
            "catheter",
            "tdc",
            "left atrial appendage",
            "watchman",
            "heparin-induced thrombocytopenia",
        ]
        for edge in edges:
            touches_heparin = edge["source_key"] == "heparin" or edge["target_key"] == "heparin"
            if not touches_heparin:
                continue
            evidence = edge.get("evidence_sentences", "").lower()
            if any(marker in evidence for marker in indirect_markers):
                continue
            direct_edges.append(edge)
        return direct_edges


class EvidenceCriticAgent:
    def run(
        self,
        patient: dict[str, Any],
        tasks: list[dict[str, Any]],
        retrieval: dict[str, Any],
    ) -> dict[str, Any]:
        task_reviews = []
        for task in tasks:
            edges = retrieval["by_task"].get(task["task_id"], [])
            core_count = sum(1 for edge in edges if edge["graph_tier"] == "core")
            supporting_count = sum(1 for edge in edges if edge["graph_tier"] == "supporting")
            predicates = Counter(edge["predicate"] for edge in edges)
            if not edges:
                strength = "insufficient"
            elif core_count >= 4:
                strength = "moderate_pubmed_graph"
            elif core_count > 0:
                strength = "limited_pubmed_graph"
            else:
                strength = "weak_supporting_only"
            warnings = []
            if predicates.get("ASSOCIATED_WITH", 0) > 0:
                warnings.append("ASSOCIATED_WITH 只能表述为相关，不能表述为因果。")
            if predicates.get("CAUSES", 0) > 0:
                warnings.append("CAUSES 来自文献抽取图谱，回答时应降级为风险提示，不能替代指南。")
            if task["task_id"] in {"anticoagulation_medication", "dialysis_prescription"}:
                warnings.append("剂量/处方适宜性需要说明书、指南或本地透析规范；PubMed 图谱不能单独判断。")
            if task["task_id"] == "anticoagulation_medication" and not edges:
                warnings.append("当前 curated PubMed 图谱未召回低分子量肝素钠透析抗凝剂量的直接证据；已过滤肝素涂层导管等间接证据。")
            task_reviews.append(
                {
                    "task_id": task["task_id"],
                    "title": task["title"],
                    "edge_count": len(edges),
                    "core_count": core_count,
                    "supporting_count": supporting_count,
                    "predicate_counts": dict(predicates),
                    "evidence_strength": strength,
                    "warnings": warnings,
                }
            )

        missing_info = [
            "药物过敏史仍为不详，透析抗凝和其他用药前需补充。",
            "透析间期体重增长、近几次透前/透后血压趋势和低血压症状。",
            "铁代谢指标：铁蛋白、转铁蛋白饱和度、近期 ESA 调整记录。",
            "PTH、25-OH 维生素D、钙磷乘积和磷结合剂/活性维D使用情况。",
            "内瘘近期震颤/杂音、穿刺困难、渗血、感染、狭窄或血流量记录。",
            "抗凝相关：透析器凝血、穿刺点压迫时间、出血史、血小板趋势。",
            "糖尿病控制：空腹/餐后血糖、HbA1c、低血糖事件和降糖药清单。",
        ]
        return {"task_reviews": task_reviews, "missing_info": missing_info}


class ReportAgent:
    def render(
        self,
        patient: dict[str, Any],
        linked_entities: list[dict[str, str]],
        tasks: list[dict[str, Any]],
        retrieval: dict[str, Any],
        critique: dict[str, Any],
    ) -> str:
        entity_lines = "\n".join(
            f"- {entity['entity_name']} ({entity['entity_type']}), matched: `{entity['matched_text']}`"
            for entity in linked_entities
        )

        snapshot = self._patient_snapshot(patient)
        task_sections = []
        for task in tasks:
            review = next(item for item in critique["task_reviews"] if item["task_id"] == task["task_id"])
            edges = retrieval["by_task"].get(task["task_id"], [])
            task_sections.append(self._task_section(task, review, edges, patient))

        context_section = self._context_section(retrieval["context_rows"])
        missing = "\n".join(f"- {item}" for item in critique["missing_info"])
        case_name = patient.get("patient", {}).get("name") or "当前病例"
        return f"""# {case_name} Agentic Graph RAG 透析前辅助报告

## 定位
本报告是基于 PubMed curated knowledge graph 的证据召回和风险提示原型，不是医嘱。剂量、禁忌、给药时机和透析处方适宜性必须结合说明书、指南、本地规范和医生判断。

## Agent 流程
1. PatientStructuringAgent：结构化病例、透析处方、化验和用药。
2. EntityLinkingAgent：将中文病例词汇链接到 curated PubMed 图谱实体。
3. QueryPlanningAgent：围绕风险、透析处方、贫血、钾钙磷、血管通路和抗凝生成检索任务。
4. EvidenceRetrievalAgent：从主图召回一跳/二跳证据，并从 context-only 证据池补充安全证据。
5. EvidenceCriticAgent：评估证据强弱、关系语义风险和缺失信息。
6. ReportAgent：生成可审计的透析前辅助报告。

## 患者摘要
{snapshot}

## 识别到的图谱实体
{entity_lines}

{chr(10).join(task_sections)}

## Context-only 补充证据
{context_section}

## 需要补充/复核的信息
{missing}

## 使用约束
- `ASSOCIATED_WITH` 只表示相关。
- `CAUSES` 在本系统中是文献抽取候选因果，回答时应降级为“提示风险/可能相关”。
- `supporting` 边不能单独支撑临床建议。
- context-only 证据不能参与路径推理，只能作为解释、提示或证据不足说明。
- 当前尚未接入药品说明书和指南库，所以不能自动判断低分子量肝素钠 2000 IU、人促红素 5000 IU 或左卡尼汀 1g 的处方适宜性。
"""

    def _patient_snapshot(self, patient: dict[str, Any]) -> str:
        p = patient["patient"]
        labs = patient["labs"]
        status = patient["dialysis_status"]
        meds = patient["medications"]
        med_lines = "\n".join(f"  - {m['name']}：{m['dose']}，{m['route']}，{m['purpose']}" for m in meds)
        diagnoses = "\n".join(f"  - {diag}" for diag in patient["diagnoses"])
        return f"""- 基本信息：{p.get('sex', '')}，{p.get('age', '')}岁。
- 主要诊断：
{diagnoses}
- 透析背景：{patient['dialysis_background']}
- 血管通路：{patient['vascular_access']}
- 近期化验：HGB {labs.get('HGB')} g/L，K {labs.get('K')} mmol/L，Ca {labs.get('Ca')} mmol/L，Pi {labs.get('Pi')} mmol/L。
- 本次透析：透前 BP {status.get('pre_bp')} mmHg，透后 BP {status.get('post_bp')} mmHg；透前体重 {status.get('pre_weight')} kg，透后体重 {status.get('post_weight')} kg，干体重 {status.get('dry_weight')} kg，设置脱水 {status.get('ultrafiltration')} ml。
- 用药/医嘱：
{med_lines}"""

    def _task_section(
        self,
        task: dict[str, Any],
        review: dict[str, Any],
        edges: list[dict[str, str]],
        patient: dict[str, Any],
    ) -> str:
        if edges:
            edge_rows = "\n".join(self._edge_row(edge) for edge in edges[:8])
            table = "\n".join(
                [
                    "| Source | Predicate | Target | Tier | PMID | Confidence | Evidence |",
                    "|---|---|---|---|---:|---:|---|",
                    edge_rows,
                ]
            )
        else:
            if task["task_id"] == "anticoagulation_medication":
                anticoag_meds = [
                    m for m in patient.get("medications", []) if any(term in m.get("name", "") for term in ["肝素", "抗凝"])
                ]
                if anticoag_meds:
                    table = "- 未召回当前抗凝剂量相关的可靠主图边；本系统已避免用肝素涂层导管或病例报道等间接证据替代说明书证据。"
                else:
                    table = "- 未召回当前病例抗凝/用药相关的可靠主图边；需要补充说明书、指南或更明确的用药知识源。"
            else:
                table = "- 未召回足够图谱边。"
        warnings = "\n".join(f"- {warning}" for warning in review["warnings"]) or "- 无额外警告。"
        interpretation = self._interpretation(task["task_id"], patient)
        return f"""## {task['title']}
**检索问题：** {task['question']}

**证据强度：** {review['evidence_strength']}；召回边 {review['edge_count']} 条，其中 core {review['core_count']} 条，supporting {review['supporting_count']} 条。

**透析前辅助解读：**
{interpretation}

**证据路径：**
{table}

**证据使用警告：**
{warnings}
"""

    def _interpretation(self, task_id: str, patient: dict[str, Any]) -> str:
        labs = patient.get("labs", {})
        status = patient.get("dialysis_status", {})
        diagnoses = "、".join(patient.get("diagnoses", []))
        vascular_access = patient.get("vascular_access", "")
        meds = patient.get("medications", [])

        if task_id == "risk_prognosis":
            if diagnoses:
                return f"- 当前诊断包括：{diagnoses}。图谱证据只能用于风险提示和证据召回，不能直接推断个体预后。"
            return "- 图谱提示 ESRD/CKD、糖尿病、高血压等实体与死亡、并发症和心血管事件风险相关；报告应作为风险提示，不直接推断个体预后。"

        if task_id == "dialysis_prescription":
            parts = []
            if status.get("pre_bp"):
                parts.append(f"透前 BP {status.get('pre_bp')} mmHg")
            if status.get("post_bp"):
                parts.append(f"透后 BP {status.get('post_bp')} mmHg")
            if status.get("pre_weight") and status.get("post_weight"):
                parts.append(f"体重 {status.get('pre_weight')} -> {status.get('post_weight')} kg")
            if status.get("dry_weight"):
                parts.append(f"干体重 {status.get('dry_weight')} kg")
            prefix = "，".join(parts)
            if prefix:
                return f"- {prefix}。应结合透析间期体重增长、症状和连续血压趋势判断容量负荷与脱水策略。"
            return "- 应结合透析间期体重增长、透前/透后血压趋势、低血压症状和干体重记录判断容量负荷与脱水策略。"

        if task_id == "anemia":
            hgb = labs.get("HGB")
            epo_meds = [m for m in meds if any(term in m.get("name", "") for term in ["促红", "EPO", "ESA"])]
            if hgb and epo_meds:
                return f"- HGB {hgb} g/L 且记录中使用促红素/ESA；图谱可支持 hemoglobin/renal anemia 的证据召回，但 ESA 剂量调整需要铁代谢和指南/本地规范。"
            if hgb:
                return f"- HGB {hgb} g/L；图谱可支持 hemoglobin/anemia 的证据召回，但贫血治疗调整需要铁代谢、趋势和指南/本地规范。"
            return "- 若存在贫血或 Hb 降低，图谱可支持 hemoglobin/anemia 的证据召回；治疗调整需要铁代谢、Hb 趋势和指南/本地规范。"

        if task_id == "electrolyte_ckd_mbd":
            values = []
            for key in ("K", "Ca", "Pi"):
                if labs.get(key):
                    values.append(f"{key} {labs.get(key)} mmol/L")
            if values:
                return f"- {'、'.join(values)}；图谱可提示钾钙磷相关证据，但具体目标范围和透析液 K/Ca 设置应依赖指南与本地透析规范。"
            return "- 图谱可提示钾、钙、磷和 CKD-MBD 相关证据；具体目标范围和透析液 K/Ca 设置应依赖指南与本地透析规范。"

        if task_id == "vascular_access":
            if vascular_access:
                return f"- 当前血管通路记录为：{vascular_access}。图谱和 context 证据提示血管通路与透析并发症相关，透前应关注震颤、杂音、穿刺点出血/感染和血流问题。"
            return "- 若患者使用动静脉内瘘、移植物或导管作为通路，应关注震颤、杂音、穿刺点出血/感染、狭窄和血流问题。"

        if task_id == "anticoagulation_medication":
            anticoag_meds = [m for m in meds if any(term in m.get("name", "") for term in ["肝素", "抗凝"])]
            if anticoag_meds:
                med_text = "；".join(f"{m.get('name')} {m.get('dose')}" for m in anticoag_meds)
                return f"- 当前记录中抗凝相关用药：{med_text}。PubMed 图谱对具体剂量适宜性支持不足，应结合凝血、出血风险、透析器凝血和说明书/本地规范判断。"
            return "- 当前 PubMed 图谱对透析抗凝具体剂量适宜性支持不足；如病例存在肝素/低分子肝素等抗凝用药，应结合凝血、出血风险、透析器凝血和说明书/本地规范判断。"

        return "- 暂无解读。"

    def _edge_row(self, edge: dict[str, str]) -> str:
        evidence = split_evidence_sentences(edge.get("evidence_sentences", ""), limit=1)
        evidence_text = evidence[0] if evidence else ""
        return (
            f"| {edge['source_name']} | {edge['predicate']} | {edge['target_name']} | "
            f"{edge['graph_tier']} | {edge['pmid_count']} | {edge['mean_confidence']} | {evidence_text} |"
        )

    def _context_section(self, rows: list[dict[str, str]]) -> str:
        if not rows:
            return "- 未召回 context-only 证据。"
        lines = []
        for row in rows[:10]:
            snippets = split_evidence_sentences(row["evidence_text"], limit=1)
            snippet = snippets[0] if snippets else ""
            lines.append(
                f"- {row['subject_name']} {row['predicate']} {row['object_name']} "
                f"(pmid_count={row['pmid_count']}, score={row.get('retrieval_score', '')})：{snippet}"
            )
        return "\n".join(lines)


def run_agentic_graph_rag(case_file: Path, report_file: Path, trace_file: Path) -> None:
    case_text = case_file.read_text(encoding="utf-8")
    retriever = load_retriever_module()
    trace = Trace()

    patient_agent = PatientStructuringAgent()
    patient = patient_agent.run(case_text)
    trace.add(
        "PatientStructuringAgent",
        "Extract patient demographics, diagnoses, labs, dialysis prescription, medications.",
        {
            "diagnosis_count": len(patient["diagnoses"]),
            "medication_count": len(patient["medications"]),
            "labs": patient["labs"],
            "dialysis_status": patient["dialysis_status"],
        },
    )

    linker = EntityLinkingAgent(retriever)
    linked_entities = linker.run(case_text)
    trace.add(
        "EntityLinkingAgent",
        "Map patient text to curated PubMed graph entities.",
        {"entity_count": len(linked_entities), "entities": linked_entities},
    )

    planner = QueryPlanningAgent()
    tasks = planner.run(patient, linked_entities)
    trace.add(
        "QueryPlanningAgent",
        "Create focused retrieval tasks.",
        {"task_count": len(tasks), "tasks": tasks},
    )

    retrieval_agent = EvidenceRetrievalAgent(retriever, linker)
    retrieval = retrieval_agent.run(case_text, linked_entities, tasks)
    trace.add(
        "EvidenceRetrievalAgent",
        "Retrieve graph edges and safe context-only evidence.",
        {
            "graph_edge_count": len(retrieval["graph_edges"]),
            "context_count": len(retrieval["context_rows"]),
            "task_edge_counts": {task_id: len(edges) for task_id, edges in retrieval["by_task"].items()},
        },
    )

    critic = EvidenceCriticAgent()
    critique = critic.run(patient, tasks, retrieval)
    trace.add(
        "EvidenceCriticAgent",
        "Evaluate evidence strength, semantic risk, and missing information.",
        critique,
    )

    report = ReportAgent().render(patient, linked_entities, tasks, retrieval, critique)
    report_file.write_text(report, encoding="utf-8")
    trace.add(
        "ReportAgent",
        "Render final patient-facing evidence-grounded support report.",
        {"report_file": str(report_file), "trace_file": str(trace_file)},
    )
    trace.write(trace_file)

    print(f"entities: {len(linked_entities)}")
    print(f"tasks: {len(tasks)}")
    print(f"graph_edges: {len(retrieval['graph_edges'])}")
    print(f"context_evidence: {len(retrieval['context_rows'])}")
    print(f"report: {report_file}")
    print(f"trace: {trace_file}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Agentic Graph RAG over curated ESRD PubMed graph.")
    parser.add_argument("--case-file", default=str(CASE_FILE))
    parser.add_argument("--report", default=str(REPORT_FILE))
    parser.add_argument("--trace", default=str(TRACE_FILE))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    run_agentic_graph_rag(Path(args.case_file), Path(args.report), Path(args.trace))


if __name__ == "__main__":
    main()
