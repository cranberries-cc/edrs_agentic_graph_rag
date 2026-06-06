"""把 agentic graph RAG 的后端结果转成"六幕流程动画"需要的数据，并注入自包含 HTML 模板。

设计边界：
- 只做展示数据整理 + HTML 注入，不碰后端 agent / 两套图谱 / 数据 / LLM 层。
- 输入是 `agent_output` 和 `board`（见 16_clinical_decision_board / 12 / 14 的产物结构），
  输出是一个纯 dict（payload），喂给 flow_animation_template.html 里的前端动画引擎。
- payload builder 不依赖 pandas/networkx，便于被 19_streamlit_smoke_test.py 直接断言。

六幕对应 agentic 的真实步骤：
1 病例拆解  2 实体链接  3 Query 规划  4 双图谱检索  5 融合质控  6 决策输出
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_FILE = BASE_DIR / "flow_animation_template.html"
PAYLOAD_PLACEHOLDER = "__FLOW_PAYLOAD__"

# 动画里每个 Query 最多展示的证据边数（保持画面干净；真实召回数另记在 *_recall 字段）。
MAX_EDGES_PER_TASK = 6
MAX_ENTITIES = 14
MAX_TOP_EVIDENCE = 4


def compact(text: Any, limit: int = 160) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "…"


def first_sentence(evidence_sentences: Any) -> str:
    # 召回行的 evidence_sentences 用 " || " 连接多句，取第一句即可。
    return str(evidence_sentences or "").split(" || ")[0]


def risk_key(value: Any) -> str:
    """把 board 里中英文混写的 risk_level 规范成 high/medium/low/info，前端据此上色。"""
    v = str(value or "").lower()
    if any(token in v for token in ["高", "high", "严重", "critical"]):
        return "high"
    if any(token in v for token in ["中", "medium", "moderate"]):
        return "medium"
    if any(token in v for token in ["低", "low"]):
        return "low"
    return "info"


def med_text(med: dict[str, Any]) -> str:
    return " ".join(str(med.get(key, "")) for key in ["name", "dose", "route"]).strip()


def _edge(row: dict[str, Any], source: str) -> dict[str, str]:
    """把一条召回行压成动画需要的最小三元组（带类型/层级/角色/证据片段）。"""
    return {
        "s": str(row.get("source_name", "")),
        "p": str(row.get("predicate", "")),
        "o": str(row.get("target_name", "")),
        "st": str(row.get("source_type", "")),
        "ot": str(row.get("target_type", "")),
        "tier": str(row.get("graph_tier", "")),
        "role": str(row.get("evidence_role", "") or row.get("predicate", "")),
        "source": source,
        "snippet": compact(first_sentence(row.get("evidence_sentences", "")), 150),
    }


def build_animation_payload(
    agent_output: dict[str, Any],
    board: dict[str, Any],
    case_text: str = "",
) -> dict[str, Any]:
    agent_output = agent_output or {}
    board = board or {}
    patient = agent_output.get("patient", {}) or {}
    labs = patient.get("labs", {}) or {}
    dialysis = patient.get("dialysis_status", {}) or {}
    diagnoses = patient.get("diagnoses", []) or []
    meds = patient.get("medications", []) or []

    retrieval = (agent_output.get("retrieval", {}) or {}).get("by_task", {}) or {}
    pdf_result = agent_output.get("pdf_result", {}) or {}
    pdf_by_task = pdf_result.get("by_task", {}) or {}

    board_rows = board.get("board_rows", []) or []
    board_by_task: dict[str, dict[str, Any]] = {}
    for row in board_rows:
        task_id = str(row.get("task_id", ""))
        if task_id and task_id not in board_by_task:
            board_by_task[task_id] = row

    # ---- Scene 1：结构化事实 ----
    facts = [
        {"group": "诊断", "items": [{"k": "", "v": str(d)} for d in diagnoses][:6]},
        {"group": "化验", "items": [{"k": str(k), "v": str(v)} for k, v in list(labs.items())[:8]]},
        {"group": "透析", "items": [{"k": str(k), "v": str(v)} for k, v in list(dialysis.items())[:6]]},
        {"group": "用药", "items": [{"k": "", "v": med_text(m)} for m in meds if med_text(m)][:6]},
    ]

    # ---- Scene 2：实体链接 ----
    pm_linked = agent_output.get("linked_entities", []) or []
    pdf_linked = pdf_result.get("linked_entities", []) or []
    pubmed_entities = [str(e.get("entity_name", "")) for e in pm_linked if e.get("entity_name")]
    pdf_entities = [str(e.get("entity_name", "")) for e in pdf_linked if e.get("entity_name")]
    # 按病例原文匹配词（matched_text）把两套图谱的节点对齐到同一个病例概念，避免跨概念错连。
    pm_by_term: dict[str, str] = {}
    for e in pm_linked:
        mt = str(e.get("matched_text", "")).strip()
        nm = str(e.get("entity_name", "")).strip()
        if mt and nm and mt not in pm_by_term:
            pm_by_term[mt] = nm
    pdf_by_term: dict[str, str] = {}
    for e in pdf_linked:
        mt = str(e.get("matched_text", "")).strip()
        nm = str(e.get("entity_name", "")).strip()
        if mt and nm and mt not in pdf_by_term:
            pdf_by_term[mt] = nm
    terms = list(dict.fromkeys(list(pm_by_term) + list(pdf_by_term)))
    entity_links = [
        {"case_term": t, "pubmed": pm_by_term.get(t), "pdf": pdf_by_term.get(t)}
        for t in terms
    ]
    # 两套图谱都链接到的概念排前面（先演对齐），其次单边概念。
    entity_links.sort(key=lambda link: 0 if (link["pubmed"] and link["pdf"]) else 1)

    # ---- Scene 3/4：Query 规划 + 双图谱检索 ----
    tasks_out: list[dict[str, Any]] = []
    for idx, task in enumerate(agent_output.get("tasks", []) or []):
        task_id = str(task.get("task_id", ""))
        brow = board_by_task.get(task_id) or (board_rows[idx] if idx < len(board_rows) else {})
        pubmed_rows = retrieval.get(task_id, []) or []
        pdf_rows = pdf_by_task.get(task_id, []) or []
        focus = task.get("available_focus_entities") or task.get("focus_entities", []) or []
        tasks_out.append(
            {
                "task_id": task_id,
                "title": str(task.get("title", task.get("task_id", ""))),
                "question": str(task.get("question", "")),
                "focus": [str(x) for x in focus][:6],
                "issue": str(brow.get("clinical_issue", "")),
                "risk": str(brow.get("risk_level", "")),
                "risk_key": risk_key(brow.get("risk_level", "")),
                "pubmed_edges": [_edge(r, "pubmed") for r in pubmed_rows[:MAX_EDGES_PER_TASK]],
                "pdf_edges": [_edge(r, "pdf") for r in pdf_rows[:MAX_EDGES_PER_TASK]],
                "pubmed_recall": len(pubmed_rows),
                "pdf_recall": len(pdf_rows),
                "llm_query": str(task.get("llm_query", "")),
            }
        )

    # 选 2-3 个代表性临床问题，让检索/融合幕聚焦演示（高危优先、双源都有证据、召回多）。
    rep_scored = sorted(
        tasks_out,
        key=lambda t: (
            2 if t["risk_key"] == "high" else 0,
            1 if t["pubmed_recall"] > 0 and t["pdf_recall"] > 0 else 0,
            t["pubmed_recall"] + t["pdf_recall"],
        ),
        reverse=True,
    )
    rep_ids = {t["task_id"] for t in rep_scored[:3]}
    for t in tasks_out:
        t["representative"] = t["task_id"] in rep_ids

    # ---- Scene 5/6：融合质控 + 决策输出 ----
    board_out: list[dict[str, Any]] = []
    for row in board_rows:
        top_evidence = [
            {
                "source": str(item.get("source", "")),
                "triple": str(item.get("triple", "")),
                "role": str(item.get("role", "")),
                "tier": str(item.get("tier", "")),
                "snippet": compact(item.get("snippet", ""), 150),
            }
            for item in (row.get("top_evidence", []) or [])[:MAX_TOP_EVIDENCE]
        ]
        board_out.append(
            {
                "task_id": str(row.get("task_id", "")),
                "issue": str(row.get("clinical_issue", "")),
                "fact": compact(row.get("patient_fact", ""), 220),
                "judgment": compact(row.get("agent_judgment", ""), 320),
                "risk": str(row.get("risk_level", "")),
                "risk_key": risk_key(row.get("risk_level", "")),
                "source": str(row.get("evidence_source", "")),
                "missing": compact(row.get("missing_information", ""), 200),
                "pubmed_count": int(row.get("pubmed_edge_count", 0) or 0),
                "pdf_count": int(row.get("pdf_evidence_count", 0) or 0),
                "top_evidence": top_evidence,
                "llm_judgment": compact(row.get("llm_judgment", ""), 320),
            }
        )

    # ---- meta ----
    linked = board.get("linked_entities", {}) or {}
    status = (board.get("llm_enrichment", {}) or {}).get("status", {}) or {}
    raw_pubmed = sum(len(v) for v in retrieval.values())
    raw_pdf = sum(len(v) for v in pdf_by_task.values())
    high_risk = sum(1 for row in board_rows if risk_key(row.get("risk_level", "")) == "high")

    excerpt = compact(case_text, 620) if case_text else ""
    if not excerpt:
        excerpt = "；".join(str(d) for d in diagnoses[:4])

    return {
        "meta": {
            "case_excerpt": excerpt,
            "pubmed_entity_count": int(linked.get("pubmed_count", len(pubmed_entities))),
            "pdf_entity_count": int(linked.get("pdf_count", len(pdf_entities))),
            "high_risk_count": high_risk,
            "task_count": len(tasks_out),
            "raw_pubmed": raw_pubmed,
            "raw_pdf": raw_pdf,
            "llm_active": bool(status.get("active")),
            "model": str(status.get("model", "")) or "deepseek-v4-pro",
        },
        "facts": facts,
        "entities": {"links": entity_links[:9], "pubmed": pubmed_entities[:MAX_ENTITIES], "pdf": pdf_entities[:MAX_ENTITIES]},
        "tasks": tasks_out,
        "board": board_out,
    }


def render_animation_html(payload: dict[str, Any]) -> str:
    """读模板并把 payload 注入到 <script type="application/json"> 占位符。"""
    template = TEMPLATE_FILE.read_text(encoding="utf-8")
    data = json.dumps(payload, ensure_ascii=False)
    # 防止 payload 文本里出现 </script> 提前闭合脚本标签。
    data = data.replace("<", "\\u003c")
    return template.replace(PAYLOAD_PLACEHOLDER, data)


def _load_patient_a_payload() -> dict[str, Any]:
    """独立导出用：优先读预计算结果，附带患者A病例原文。"""
    result_file = BASE_DIR / "18_streamlit_patientA_result.json"
    case_file = BASE_DIR / "患者A_透析前诊疗资料与处方总结.md"
    result = json.loads(result_file.read_text(encoding="utf-8"))
    case_text = case_file.read_text(encoding="utf-8") if case_file.exists() else ""
    return build_animation_payload(result["agent_output"], result["board"], case_text)


def main() -> None:
    payload = _load_patient_a_payload()
    html = render_animation_html(payload)
    out_file = BASE_DIR / "19_flow_animation_demo.html"
    out_file.write_text(html, encoding="utf-8")
    print(f"wrote {out_file.name}")
    print(f"tasks={len(payload['tasks'])} board={len(payload['board'])}")
    print(f"raw_pubmed={payload['meta']['raw_pubmed']} raw_pdf={payload['meta']['raw_pdf']}")


if __name__ == "__main__":
    main()
