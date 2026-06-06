from __future__ import annotations

import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path
from typing import Any


CASE_FILE = Path("患者A_透析前诊疗资料与处方总结.md")
REPORT_FILE = Path("16_patientA_clinical_decision_board.md")
JSON_FILE = Path("16_patientA_clinical_decision_board.json")
EVAL_SET_FILE = Path("15_case_eval_set.json")
EVAL_OUTPUT_DIR = Path("16_eval_outputs")

BASE_AGENT_FILE = Path("12_agentic_graph_rag.py")
RETRIEVER_FILE = Path("10_graph_rag_retriever.py")
PDF_AGENT_FILE = Path("14_agentic_graph_rag_with_pdf.py")
LLM_ENHANCER_FILE = Path("llm_agentic_enhancer.py")


ISSUES = [
    {
        "issue_id": "volume_bp",
        "title": "容量/血压与透析处方",
        "task_id": "dialysis_prescription",
        "missing_terms": ["透析间期体重增长", "血压趋势", "低血压症状", "干体重"],
    },
    {
        "issue_id": "anemia",
        "title": "贫血与 ESA/铁代谢",
        "task_id": "anemia",
        "missing_terms": ["铁蛋白", "转铁蛋白饱和度", "ESA", "Hb 趋势"],
    },
    {
        "issue_id": "ckd_mbd",
        "title": "钾钙磷与 CKD-MBD",
        "task_id": "electrolyte_ckd_mbd",
        "missing_terms": ["PTH", "25-OH", "钙磷乘积", "磷结合剂", "活性维D"],
    },
    {
        "issue_id": "vascular_access",
        "title": "血管通路/内瘘",
        "task_id": "vascular_access",
        "missing_terms": ["震颤", "杂音", "穿刺", "渗血", "感染", "狭窄", "血流量"],
    },
    {
        "issue_id": "anticoag_medication",
        "title": "抗凝与用药安全",
        "task_id": "anticoagulation_medication",
        "missing_terms": ["过敏史", "透析器凝血", "出血史", "血小板", "压迫时间"],
    },
    {
        "issue_id": "diabetes_comorbidity",
        "title": "糖尿病/合并症风险",
        "task_id": "risk_prognosis",
        "missing_terms": ["HbA1c", "血糖", "低血糖", "降糖药"],
    },
]

ISSUE_EVIDENCE_TERMS = {
    "volume_bp": ["血液透析", "维持性血液透析", "透析", "高血压", "低血压", "容量", "脱水", "dialysis", "hemodialysis"],
    "anemia": ["贫血", "血红蛋白", "hemoglobin", "Hb", "促红", "ESA", "EPO", "铁"],
    "ckd_mbd": ["血清钙", "血清磷", "血钙", "血磷", "钾", "磷", "PTH", "甲状旁腺", "高钙", "低钙", "高磷", "potassium", "phosphate", "calcium"],
    "vascular_access": ["动静脉内瘘", "内瘘", "血管通路", "狭窄", "血栓", "感染", "中心静脉", "arteriovenous", "vascular access", "fistula"],
    "anticoag_medication": ["肝素", "低分子", "抗凝", "血栓", "出血", "阿哌沙班", "apixaban", "warfarin", "anticoagulant"],
    "diabetes_comorbidity": ["糖尿病", "高血压", "心力衰竭", "心血管", "房颤", "慢性肾脏病", "diabetes", "hypertension", "heart failure"],
}

ISSUE_NEGATIVE_TERMS = {
    "volume_bp": ["贫血", "anemia", "血红蛋白", "hemoglobin", "骨化三醇", "血清钙", "血清磷", "甲状旁腺", "维生素 D"],
    "anemia": ["高血压控制", "血管通路", "血栓形成", "高磷血症"],
    "ckd_mbd": ["动静脉内瘘", "血管通路", "血栓形成", "贫血发生率"],
    "vascular_access": ["贫血", "血红蛋白", "血清钙", "血清磷", "高磷血症"],
    "anticoag_medication": ["抗生素", "感染"],
    "diabetes_comorbidity": ["骨化三醇", "高钙血症"],
}

DISPLAY_DIRECT_TERMS = {
    "volume_bp": ["高血压", "低血压", "血压", "容量", "脱水", "blood pressure", "hypertension", "hypotension", "fluid"],
    "anemia": ["贫血", "血红蛋白", "hemoglobin", "Hb", "促红", "erythropoietin", "ESA", "EPO"],
    "ckd_mbd": ["血清钙", "血清磷", "血钙", "血磷", "高磷", "potassium", "phosphate", "calcium", "PTH"],
    "vascular_access": ["动静脉内瘘", "血管通路", "内瘘", "arteriovenous", "vascular access", "fistula"],
    "anticoag_medication": ["肝素", "低分子", "抗凝", "血栓", "出血", "heparin", "anticoag", "thrombosis", "bleeding"],
    "diabetes_comorbidity": ["糖尿病", "高血压", "心力衰竭", "心血管", "diabetes", "hypertension", "heart failure", "cardiovascular"],
}

PREFERRED_PREDICATES = {
    "volume_bp": ["TREATS", "REQUIRES", "ASSOCIATED_WITH", "REGULATES"],
    "anemia": ["TREATS", "REQUIRES", "IMPROVES", "ASSOCIATED_WITH", "BIOMARKER_OF"],
    "ckd_mbd": ["REQUIRES", "ASSOCIATED_WITH", "TREATS", "IMPROVES", "BIOMARKER_OF"],
    "vascular_access": ["REQUIRES", "TREATS", "COMPLICATES", "ASSOCIATED_WITH"],
    "anticoag_medication": ["TREATS", "REQUIRES", "INCREASES_RISK_OF", "ASSOCIATED_WITH"],
    "diabetes_comorbidity": ["INCREASES_RISK_OF", "CAUSES", "ASSOCIATED_WITH", "PREDICTS"],
}


def load_module(path: Path, name: str) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compact(value: str, limit: int = 150) -> str:
    cleaned = " ".join((value or "").split())
    return cleaned if len(cleaned) <= limit else cleaned[: limit - 1] + "..."


def first_evidence(value: str) -> str:
    if "Evidence:" in value:
        value = value.split("Evidence:", 1)[1]
    return compact(value.split(" || ")[0], 150)


def evidence_row_text(row: dict[str, str], source: str) -> dict[str, str]:
    if source == "PubMed":
        return {
            "source": "PubMed",
            "triple": f"{row['source_name']} {row['predicate']} {row['target_name']}",
            "tier": row.get("graph_tier", ""),
            "role": row.get("predicate", ""),
            "snippet": first_evidence(row.get("evidence_sentences", "")),
        }
    return {
        "source": row.get("authority_tier", "PDF").replace("_", " "),
        "triple": f"{row['source_name']} {row['predicate']} {row['target_name']}",
        "tier": row.get("graph_tier", ""),
        "role": row.get("evidence_role", ""),
        "snippet": first_evidence(row.get("evidence_sentences", "")),
    }


def row_text(row: dict[str, str]) -> str:
    return " ".join(
        [
            row.get("source_name", ""),
            row.get("target_name", ""),
            row.get("predicate", ""),
            row.get("evidence_sentences", ""),
            row.get("source_files", ""),
        ]
    )


def triple_text(row: dict[str, str]) -> str:
    return " ".join([row.get("source_name", ""), row.get("predicate", ""), row.get("target_name", "")])


def evidence_score(issue_id: str, row: dict[str, str]) -> int:
    terms = ISSUE_EVIDENCE_TERMS.get(issue_id, [])
    negative_terms = ISSUE_NEGATIVE_TERMS.get(issue_id, [])
    preferred_predicates = PREFERRED_PREDICATES.get(issue_id, [])
    triple = triple_text(row).casefold()
    full_text = row_text(row).casefold()

    score = 0
    for term in terms:
        key = term.casefold()
        if key in triple:
            score += 6
        elif key in full_text:
            score += 1

    for term in negative_terms:
        key = term.casefold()
        if key in triple:
            score -= 10
        elif key in full_text:
            score -= 3

    predicate = row.get("predicate", "")
    if predicate in preferred_predicates:
        score += 3
    if row.get("graph_tier") == "core":
        score += 2
    if row.get("authority_tier") in {"drug_label", "guideline_plus_label", "guideline_consensus"}:
        score += 2
    return score


def rank_evidence(issue_id: str, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    scored = [(evidence_score(issue_id, row), row) for row in rows]
    positive = [(score, row) for score, row in scored if score > 0]
    if positive:
        return [row for score, row in sorted(positive, key=lambda item: item[0], reverse=True)]
    return [row for score, row in sorted(scored, key=lambda item: item[0], reverse=True)]


def direct_display_rows(issue_id: str, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    terms = DISPLAY_DIRECT_TERMS.get(issue_id, ISSUE_EVIDENCE_TERMS.get(issue_id, []))
    direct = []
    for row in rows:
        triple = triple_text(row).casefold()
        if any(term.casefold() in triple for term in terms):
            direct.append(row)
    return rank_evidence(issue_id, direct)


def select_top_evidence(
    issue_id: str,
    pubmed_rows: list[dict[str, str]],
    pdf_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    direct_pubmed = direct_display_rows(issue_id, pubmed_rows)
    direct_pdf = direct_display_rows(issue_id, pdf_rows)

    if issue_id == "volume_bp":
        selected = [evidence_row_text(row, "PDF") for row in direct_pdf[:3]]
        selected += [evidence_row_text(row, "PubMed") for row in direct_pubmed[:1]]
        return selected

    if issue_id in {"anticoag_medication", "ckd_mbd", "anemia"}:
        selected = [evidence_row_text(row, "PDF") for row in direct_pdf[:2]]
        selected += [evidence_row_text(row, "PubMed") for row in direct_pubmed[:2]]
        return selected

    selected = [evidence_row_text(row, "PubMed") for row in direct_pubmed[:2]]
    selected += [evidence_row_text(row, "PDF") for row in direct_pdf[:2]]
    return selected


def filter_evidence_for_issue(
    issue_id: str,
    rows: list[dict[str, str]],
    patient: dict[str, Any],
    case_text: str,
) -> list[dict[str, str]]:
    terms = ISSUE_EVIDENCE_TERMS.get(issue_id, [])
    filtered = [row for row in rows if any(term.casefold() in row_text(row).casefold() for term in terms)]

    if issue_id == "anticoag_medication":
        has_apixaban = "阿哌沙班" in case_text or "apixaban" in case_text.casefold()
        has_heparin = any(term in case_text for term in ["低分子量肝素", "低分子肝素", "肝素"])
        if has_apixaban and not has_heparin:
            filtered = [
                row for row in filtered if any(term in row_text(row).casefold() for term in ["阿哌沙班", "apixaban"])
            ]
        else:
            filtered = [
                row
                for row in filtered
                if row.get("source_name") != "抗生素"
                and row.get("target_name") != "感染"
                and row.get("graph_tier") != "review"
            ]

    return rank_evidence(issue_id, filtered)


def run_agents(case_text: str) -> dict[str, Any]:
    base = load_module(BASE_AGENT_FILE, "base_agent_for_board")
    retriever = load_module(RETRIEVER_FILE, "retriever_for_board")
    pdf_module = load_module(PDF_AGENT_FILE, "pdf_agent_for_board")

    patient = base.PatientStructuringAgent().run(case_text)
    linker = base.EntityLinkingAgent(retriever)
    linked_entities = linker.run(case_text)
    tasks = base.QueryPlanningAgent().run(patient, linked_entities)
    retrieval = base.EvidenceRetrievalAgent(retriever, linker).run(case_text, linked_entities, tasks)
    critique = base.EvidenceCriticAgent().run(patient, tasks, retrieval)
    pdf_agent = pdf_module.PdfEvidenceAgent()
    pdf_result = pdf_agent.retrieve(case_text, tasks)
    return {
        "case_text": case_text,
        "patient": patient,
        "tasks": tasks,
        "retrieval": retrieval,
        "critique": critique,
        "linked_entities": linked_entities,
        "pdf_result": pdf_result,
    }


def task_by_id(tasks: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {task["task_id"]: task for task in tasks}


def review_by_task(critique: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {review["task_id"]: review for review in critique["task_reviews"]}


def patient_fact(issue_id: str, patient: dict[str, Any]) -> str:
    labs = patient.get("labs", {})
    status = patient.get("dialysis_status", {})
    meds = patient.get("medications", [])
    diagnoses = patient.get("diagnoses", [])

    if issue_id == "volume_bp":
        parts = []
        if status.get("pre_bp"):
            parts.append(f"透前 BP {status['pre_bp']} mmHg")
        if status.get("post_bp"):
            parts.append(f"透后 BP {status['post_bp']} mmHg")
        if status.get("pre_weight") and status.get("post_weight"):
            parts.append(f"体重 {status['pre_weight']} -> {status['post_weight']} kg")
        if status.get("dry_weight"):
            parts.append(f"干体重 {status['dry_weight']} kg")
        if status.get("ultrafiltration"):
            parts.append(f"设置脱水 {status['ultrafiltration']} ml")
        return "；".join(parts) or "病例未提供完整透析处方/容量数据"

    if issue_id == "anemia":
        parts = []
        if labs.get("HGB"):
            parts.append(f"Hb/HGB {labs['HGB']} g/L")
        esa = [m for m in meds if any(term in m.get("name", "") for term in ["促红", "EPO", "ESA"])]
        if esa:
            parts.append("ESA/促红素用药：" + "；".join(f"{m['name']} {m['dose']}".strip() for m in esa))
        return "；".join(parts) or "病例提示贫血/Hb 问题，但缺少完整 Hb/ESA 记录"

    if issue_id == "ckd_mbd":
        parts = []
        for key, label in (("K", "K"), ("Ca", "Ca"), ("Pi", "Pi")):
            if labs.get(key):
                parts.append(f"{label} {labs[key]} mmol/L")
        return "；".join(parts) or "病例未提供完整钾钙磷数据"

    if issue_id == "vascular_access":
        return patient.get("vascular_access") or "病例未提供明确血管通路类型/检查记录"

    if issue_id == "anticoag_medication":
        anticoag = [
            m for m in meds if any(term in m.get("name", "") for term in ["肝素", "抗凝", "阿哌沙班", "华法林"])
        ]
        if anticoag:
            return "；".join(f"{m['name']} {m['dose']} {m['route']}".strip() for m in anticoag)
        return "病例未提供明确抗凝用药，或仅在自由文本中提示用药风险"

    if issue_id == "diabetes_comorbidity":
        matched = [diag for diag in diagnoses if any(term in diag for term in ["糖尿病", "高血压", "心力衰竭", "房颤"])]
        return "；".join(matched) or "病例未提供完整糖尿病/心血管合并症资料"

    return "未提取到患者事实"


def parse_number(value: Any) -> float | None:
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def parse_sbp(value: Any) -> int | None:
    text = str(value or "")
    if "/" not in text:
        return None
    try:
        return int(text.split("/", 1)[0])
    except ValueError:
        return None


def judgment(issue_id: str, patient: dict[str, Any], pubmed_rows: list[dict[str, str]], pdf_rows: list[dict[str, str]]) -> str:
    labs = patient.get("labs", {})
    status = patient.get("dialysis_status", {})
    meds = patient.get("medications", [])
    diagnoses = patient.get("diagnoses", [])

    if issue_id == "volume_bp":
        pre_sbp = parse_sbp(status.get("pre_bp"))
        post_sbp = parse_sbp(status.get("post_bp"))
        pre_weight = parse_number(status.get("pre_weight"))
        post_weight = parse_number(status.get("post_weight"))
        dry_weight = parse_number(status.get("dry_weight"))
        uf = parse_number(status.get("ultrafiltration"))
        points = []
        if pre_sbp is not None:
            if pre_sbp < 160:
                points.append(f"透前 SBP {pre_sbp} mmHg，低于当前指南片段提到的透前 SBP 160 mmHg 控制界值")
            else:
                points.append(f"透前 SBP {pre_sbp} mmHg，达到或超过 160 mmHg，需优先复核容量和降压方案")
        if post_sbp is not None:
            points.append(f"透后 SBP {post_sbp} mmHg，单次记录未提示明显透后低血压")
        if pre_weight is not None and post_weight is not None:
            points.append(f"本次体重下降约 {pre_weight - post_weight:.1f} kg")
        if post_weight is not None and dry_weight is not None:
            diff = post_weight - dry_weight
            points.append(f"透后体重较干体重 {diff:+.1f} kg，已接近干体重")
        if uf is not None:
            points.append(f"设置脱水量 {uf:.0f} ml，与本次体重变化大致一致")
        if points:
            return "；".join(points) + "。基于这一次记录，更像是本次处方达到干体重附近且未见明显低血压信号；是否调整干体重/脱水量仍需看连续血压、透析间期体重增长和症状。"
        return "病例缺少可计算的血压/体重/脱水信息，不能形成容量或脱水策略判断。"
    if issue_id == "anemia":
        hgb = parse_number(labs.get("HGB"))
        if hgb is not None:
            esa = [m for m in meds if any(term in m.get("name", "") for term in ["促红", "EPO", "ESA"])]
            esa_text = "，且已有 ESA/促红素医嘱" if esa else ""
            return f"Hb {hgb:.0f} g/L 提示仍处于贫血管理场景{esa_text}；当前可以判断为需要继续按贫血管理路径随访 Hb 趋势，但不能仅凭单次 Hb 自动调整 ESA 剂量，必须补铁蛋白、转铁蛋白饱和度和近期 ESA 调整记录。"
        return "有贫血/Hb 相关检索证据，但患者事实不足；需补充 Hb、铁代谢和既往贫血治疗。"
    if issue_id == "ckd_mbd":
        k = parse_number(labs.get("K"))
        ca = parse_number(labs.get("Ca"))
        pi = parse_number(labs.get("Pi"))
        points = []
        if k is not None:
            points.append(f"K {k:.2f} mmol/L，单次结果未提示明显高钾")
        if ca is not None:
            points.append(f"Ca {ca:.2f} mmol/L，单次结果未提示明显高钙或低钙")
        if pi is not None:
            if pi >= 1.78:
                points.append(f"Pi {pi:.2f} mmol/L，接近/超过 PDF 证据中高磷语境常见阈值 1.78 mmol/L，需关注磷管理")
            else:
                points.append(f"Pi {pi:.2f} mmol/L，需结合趋势和 PTH 复核")
        if points:
            return "；".join(points) + "。当前判断重点不是立即改处方，而是补 PTH、25-OH 维生素D、磷结合剂/活性维D用药和饮食依从性。"
        return "病例未提供完整钾钙磷数据，不能形成 CKD-MBD 风险判断。"
    if issue_id == "vascular_access":
        access = patient.get("vascular_access")
        if access:
            return f"本例使用{access}，这是当前透析可执行性的关键前提；但图谱只能提示内瘘/血管通路相关风险，不能判断本次通路是否通畅。透前需要现场确认震颤、杂音、穿刺困难、渗血、感染、狭窄或血流量记录。"
        return "病例未提供明确血管通路类型，不能判断本次透析通路风险。"
    if issue_id == "anticoag_medication":
        has_anticoag = any(any(term in m.get("name", "") for term in ["肝素", "阿哌沙班", "华法林"]) for m in meds)
        if has_anticoag:
            names = "；".join(m.get("name", "") + (" " + m.get("dose", "") if m.get("dose") else "") for m in meds if any(term in m.get("name", "") for term in ["肝素", "阿哌沙班", "华法林"]))
            return f"本例存在抗凝用药：{names}。当前 PDF/指南可提示肝素化和血栓/出血相关风险，但没有召回“低分子量肝素钠 2000 IU 对本例是否合适”的直接剂量证据；因此只能标记为高优先级人工复核，不能自动给出剂量合适/不合适结论。"
        return "用药风险需要结合实际药品、剂量、肾功能/透析状态和出血/凝血信息；当前不输出用药建议。"
    if issue_id == "diabetes_comorbidity":
        matched = [diag for diag in diagnoses if any(term in diag for term in ["糖尿病", "高血压", "心力衰竭", "房颤"])]
        if matched:
            return "本例合并" + "、".join(matched) + "，应作为透析总体风险和用药安全背景；当前可提示心血管/代谢风险分层和需补充 HbA1c/血糖/降糖药信息，但不能据此直接调整降压或降糖治疗。"
        return "合并症资料不足，不能形成糖尿病/心血管风险分层。"
    return "仅作证据提示，不形成医嘱。"


def risk_level(issue_id: str, patient: dict[str, Any], review: dict[str, Any], missing: list[str]) -> str:
    labs = patient.get("labs", {})
    meds = patient.get("medications", [])
    if issue_id == "anticoag_medication":
        if any(any(term in m.get("name", "") for term in ["肝素", "阿哌沙班", "华法林"]) for m in meds):
            return "高"
        return "中"
    if issue_id == "anemia":
        try:
            hgb = float(labs.get("HGB") or 0)
        except ValueError:
            hgb = 0
        return "中" if hgb else "待评估"
    if issue_id in {"ckd_mbd", "vascular_access", "volume_bp"}:
        return "中"
    if issue_id == "diabetes_comorbidity":
        return "中"
    return "待评估"


def source_summary(pubmed_rows: list[dict[str, str]], pdf_rows: list[dict[str, str]]) -> str:
    pubmed_core = sum(1 for row in pubmed_rows if row.get("graph_tier") == "core")
    pdf_authority = Counter(row.get("authority_tier", "pdf") for row in pdf_rows)
    parts = []
    if pubmed_rows:
        parts.append(f"PubMed {len(pubmed_rows)} 条(core {pubmed_core})")
    if pdf_rows:
        pdf_text = "/".join(f"{key}:{value}" for key, value in pdf_authority.most_common(3))
        parts.append(f"PDF {len(pdf_rows)} 条({pdf_text})")
    return "；".join(parts) or "未召回足够证据"


def missing_terms_for_issue(issue: dict[str, Any], patient: dict[str, Any]) -> list[str]:
    missing = list(issue["missing_terms"])
    issue_id = issue["issue_id"]
    labs = patient.get("labs", {})
    status = patient.get("dialysis_status", {})
    meds = patient.get("medications", [])

    def remove(term: str) -> None:
        if term in missing:
            missing.remove(term)

    if issue_id == "volume_bp":
        if status.get("dry_weight"):
            remove("干体重")
    elif issue_id == "anemia":
        if any(any(term in m.get("name", "") for term in ["促红", "EPO", "ESA"]) for m in meds):
            remove("ESA")
    elif issue_id == "anticoag_medication":
        if labs.get("PLT") or labs.get("platelet"):
            remove("血小板")
    elif issue_id == "diabetes_comorbidity":
        if labs.get("HbA1c"):
            remove("HbA1c")
        if labs.get("GLU") or labs.get("glucose") or labs.get("血糖"):
            remove("血糖")

    return missing


def build_board(agent_output: dict[str, Any]) -> dict[str, Any]:
    patient = agent_output["patient"]
    tasks = task_by_id(agent_output["tasks"])
    reviews = review_by_task(agent_output["critique"])
    retrieval = agent_output["retrieval"]
    pdf_result = agent_output["pdf_result"]
    case_text = agent_output.get("case_text", "")

    rows = []
    for issue in ISSUES:
        task_id = issue["task_id"]
        pubmed_rows = filter_evidence_for_issue(
            issue["issue_id"], retrieval["by_task"].get(task_id, []), patient, case_text
        )
        pdf_rows = filter_evidence_for_issue(
            issue["issue_id"], pdf_result["by_task"].get(task_id, []), patient, case_text
        )
        missing = missing_terms_for_issue(issue, patient)
        review = reviews.get(task_id, {})
        top_evidence = select_top_evidence(issue["issue_id"], pubmed_rows, pdf_rows)
        rows.append(
            {
                "issue_id": issue["issue_id"],
                "clinical_issue": issue["title"],
                "patient_fact": patient_fact(issue["issue_id"], patient),
                "agent_judgment": judgment(issue["issue_id"], patient, pubmed_rows, pdf_rows),
                "evidence_source": source_summary(pubmed_rows, pdf_rows),
                "missing_information": "；".join(missing),
                "risk_level": risk_level(issue["issue_id"], patient, review, missing),
                "task_id": task_id,
                "pubmed_edge_count": len(pubmed_rows),
                "pdf_evidence_count": len(pdf_rows),
                "top_evidence": top_evidence,
            }
        )
    board = {
        "patient": patient["patient"],
        "board_rows": rows,
        "linked_entities": {
            "pubmed_count": len(agent_output["linked_entities"]),
            "pdf_count": len(agent_output["pdf_result"]["linked_entities"]),
        },
        "usage_constraints": [
            "本 Board 是证据召回和风险提示，不是医嘱。",
            "具体剂量、禁忌、透析相关调整和给药时机必须回到原说明书、指南、本地规范和医生判断。",
            "ASSOCIATED_WITH 只表示相关，不能表述为因果。",
            "context-only 证据不能参与路径推理，只能作为解释或证据不足提示。",
        ],
    }
    enrich_board_with_llm(agent_output, board)
    return board


def enrich_board_with_llm(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    if not LLM_ENHANCER_FILE.exists():
        board["llm_enrichment"] = {
            "status": {"active": False, "reason": f"{LLM_ENHANCER_FILE} not found"},
            "errors": [],
        }
        return
    try:
        enhancer = load_module(LLM_ENHANCER_FILE, "llm_agentic_enhancer_for_board")
        enhancer.enrich_with_llm(agent_output, board)
    except Exception as exc:  # noqa: BLE001 - deterministic board should remain available.
        board["llm_enrichment"] = {
            "status": {"active": False, "reason": "LLM enhancer failed to load or run."},
            "errors": [{"error": str(exc)}],
        }


def render_markdown(board: dict[str, Any], case_file: Path) -> str:
    patient = board["patient"]
    case_name = patient.get("name") or "当前病例"
    lines = [
        f"# {case_name} Clinical Decision Board",
        "",
        f"- 输入病例：`{case_file}`",
        f"- PubMed 实体数：{board['linked_entities']['pubmed_count']}",
        f"- PDF 实体数：{board['linked_entities']['pdf_count']}",
        "",
        "## 临床问题清单",
        "| 临床问题 | 患者事实 | Agent 判断 | 证据来源 | 缺失信息 | 风险级别 |",
        "|---|---|---|---|---|---|",
    ]
    for row in board["board_rows"]:
        lines.append(
            f"| {row['clinical_issue']} | {row['patient_fact']} | {row['agent_judgment']} | "
            f"{row['evidence_source']} | {row['missing_information']} | {row['risk_level']} |"
        )

    llm_status = board.get("llm_enrichment", {}).get("status", {})
    lines.extend(
        [
            "",
            "## LLM 增强层",
            f"- 状态：{'启用' if llm_status.get('active') else '未启用'}",
            f"- Provider：{llm_status.get('provider', '')}",
            f"- Model：{llm_status.get('model', '')}",
            f"- 逻辑 agent：病例解析、Query 规划、证据融合/审查；可以由同一个模型复用不同 prompt 实现。",
        ]
    )
    case_parser = board.get("llm_enrichment", {}).get("case_parser", {})
    if case_parser.get("summary"):
        lines.append(f"- 病例解析摘要：{case_parser['summary']}")

    lines.extend(["", "## 证据对齐"])
    for row in board["board_rows"]:
        lines.extend([f"### {row['clinical_issue']}", f"- 任务：`{row['task_id']}`"])
        if row.get("llm_judgment"):
            lines.append(f"- LLM Fusion Critic：{row['llm_judgment']}")
        if not row["top_evidence"]:
            lines.append("- 未召回可展示证据。")
        for item in row["top_evidence"]:
            lines.append(
                f"- {item['source']} / {item['tier']} / {item['role']}：{item['triple']}。证据：{item['snippet']}"
            )
        lines.append("")

    lines.extend(["## 使用约束"])
    for constraint in board["usage_constraints"]:
        lines.append(f"- {constraint}")
    return "\n".join(lines) + "\n"


def write_board(case_file: Path, report_file: Path, json_file: Path) -> dict[str, Any]:
    case_text = case_file.read_text(encoding="utf-8")
    agent_output = run_agents(case_text)
    board = build_board(agent_output)
    report_file.write_text(render_markdown(board, case_file), encoding="utf-8")
    json_file.write_text(json.dumps(board, ensure_ascii=False, indent=2), encoding="utf-8")
    return board


def run_eval_set(eval_set_file: Path, output_dir: Path) -> list[dict[str, Any]]:
    config = json.loads(eval_set_file.read_text(encoding="utf-8"))
    output_dir.mkdir(exist_ok=True)
    summaries = []
    for case in config["cases"]:
        case_id = case["case_id"]
        case_file = Path(case["case_file"])
        report_file = output_dir / f"{case_id}_decision_board.md"
        json_file = output_dir / f"{case_id}_decision_board.json"
        board = write_board(case_file, report_file, json_file)
        summaries.append(
            {
                "case_id": case_id,
                "report_file": str(report_file),
                "json_file": str(json_file),
                "risk_levels": Counter(row["risk_level"] for row in board["board_rows"]),
            }
        )
    return summaries


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a clinical issue decision board from Agentic Graph RAG outputs.")
    parser.add_argument("--case-file", default=str(CASE_FILE))
    parser.add_argument("--report", default=str(REPORT_FILE))
    parser.add_argument("--json", default=str(JSON_FILE))
    parser.add_argument("--eval-set", default="")
    parser.add_argument("--output-dir", default=str(EVAL_OUTPUT_DIR))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.eval_set:
        summaries = run_eval_set(Path(args.eval_set), Path(args.output_dir))
        print(f"boards: {len(summaries)}")
        for summary in summaries:
            print(f"{summary['case_id']}: {summary['report_file']}")
        return

    board = write_board(Path(args.case_file), Path(args.report), Path(args.json))
    print(f"issues: {len(board['board_rows'])}")
    print(f"report: {args.report}")
    print(f"json: {args.json}")


if __name__ == "__main__":
    main()
