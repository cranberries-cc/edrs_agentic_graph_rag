"""ESRD 透析前 · 证据辅助决策 —— 学术版展示层（阶段 26）。

相对 19（嵌入式流程动画）的取舍：
- 放弃自动/分步动画；改为静态、可缩放的学术式呈现，主角是双知识图谱可视化。
- 后端 agent / 两套图谱 / 数据 / LLM 层完全复用（load 16_clinical_decision_board.py），一行不改。
- 信息架构按“全局 vs 按问题”组织：
  · 病例解析 + 实体链接：对整份病例只做一次，前置展示（解析出具体事实、对齐到两套图谱）。
  · 每个临床问题：Query 规划 → 证据检索（双图子图）→ 证据融合 → 决策，配套成一条链；
    工作流每步用 expander 点开看真实输入/输出，召回三元组用表格而非与统计数混排。
- 视觉走学术报告排版（章节分隔线 + 留白 + 表格），不堆圆角卡片；少量单行内联 HTML，避免多行缩进。
"""
from __future__ import annotations

import html
import importlib.util
import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

import graph_viz
from llm_client import load_llm_config

BASE_DIR = Path(__file__).resolve().parent
PATIENT_A_FILE = BASE_DIR / "患者A_透析前诊疗资料与处方总结.md"
DEMO_FILE = BASE_DIR / "10_demo_patient_case.txt"
BOARD_AGENT_FILE = BASE_DIR / "16_clinical_decision_board.py"
PRECOMPUTED_RESULT_FILES = {
    "patientA": BASE_DIR / "18_streamlit_patientA_result.json",
    "demo": BASE_DIR / "18_streamlit_demo_result.json",
}

ACADEMIC_CSS = """
<style>
.stApp{background:#f7f9fb;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu, footer, [data-testid="stToolbar"]{visibility:hidden;}
.block-container{max-width:1460px;padding-top:1.6rem;padding-bottom:3rem;}
h2{color:#16202b !important;font-weight:720;font-size:1.5rem;letter-spacing:.2px;}
h3{color:#16202b !important;font-weight:700;font-size:1.2rem;margin:1rem 0 .6rem;padding-bottom:.35rem;border-bottom:2px solid #d9e1ea;}
p,span,li,label,td,th{color:#2c3a47;}
[data-testid="stCaptionContainer"]{color:#7a8896 !important;}
div[data-testid="stMetric"]{background:transparent;border:0;border-left:3px solid #1769c0;border-radius:0;padding:1px 0 1px 14px;box-shadow:none;}
.stButton>button{background:#1769c0;color:#fff;border:0;border-radius:7px;font-weight:600;padding:.5rem 1.1rem;}
.stButton>button:hover{background:#13558f;}
hr{margin:.5rem 0;border-color:#e1e8ef;}
.ahead{display:flex;align-items:center;gap:9px;margin:.7rem 0 .5rem;}
.ahead .nm{font-weight:700;font-size:15px;color:#16202b;}
.ahead .en{color:#9aa7b4;font-size:12px;font-weight:400;}
.facts .fg{font-size:12px;font-weight:700;color:#1769c0;letter-spacing:.6px;margin-bottom:5px;}
.facts .fl{font-size:13px;line-height:1.95;}
.facts .k{color:#7a8896;margin-right:7px;}
.facts .v{font-weight:600;color:#1b2733;}
[data-testid="stDataFrame"]{border:1px solid #e1e8ef;border-radius:6px;}
</style>
"""

ROBOT_SVG = "<svg width='26' height='26' viewBox='0 0 24 24' fill='none' stroke='#1769c0' stroke-width='1.7' stroke-linecap='round' stroke-linejoin='round'><rect x='4' y='8' width='16' height='11' rx='2.5'/><circle cx='9' cy='13' r='1.3' fill='#1769c0' stroke='none'/><circle cx='15' cy='13' r='1.3' fill='#1769c0' stroke='none'/><path d='M12 8V4'/><circle cx='12' cy='3.2' r='1.1'/><path d='M9 19v2M15 19v2'/></svg>"


def agent_head(zh: str, en: str = "") -> None:
    en_html = f"<span class='en'>{html.escape(en)}</span>" if en else ""
    st.markdown(
        f"<div class='ahead'>{ROBOT_SVG}<span class='nm'>{html.escape(zh)}</span>{en_html}</div>",
        unsafe_allow_html=True,
    )


def load_module(path: Path, module_name: str) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@st.cache_resource(show_spinner=False)
def board_agent() -> Any:
    return load_module(BOARD_AGENT_FILE, "board_agent_stage20")


@st.cache_data(show_spinner=False)
def read_text_file(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


@st.cache_data(show_spinner=False)
def load_precomputed(case_id: str) -> dict[str, Any] | None:
    path = PRECOMPUTED_RESULT_FILES.get(case_id)
    if not path or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner="正在运行 Agentic Graph RAG …")
def run_pipeline(case_text: str, signature: str) -> dict[str, Any]:
    agent = board_agent()
    agent_output = agent.run_agents(case_text)
    board = agent.build_board(agent_output)
    return {"agent_output": agent_output, "board": board}


def resolve_result(case_text: str, case_id: str, force_dynamic: bool) -> dict[str, Any]:
    config = load_llm_config()
    if not force_dynamic and not config.can_call:
        cached = load_precomputed(case_id)
        if cached is not None:
            return cached
    signature = f"{config.provider}|{config.model}|{config.can_call}"
    return run_pipeline(case_text, signature)


@st.cache_data(show_spinner=False)
def get_layout(which: str):
    return graph_viz.compute_layout(which)


def raw_counts(ao: dict[str, Any]) -> tuple[int, int]:
    retr = (ao.get("retrieval", {}) or {}).get("by_task", {}) or {}
    pdf_by = (ao.get("pdf_result", {}) or {}).get("by_task", {}) or {}
    return sum(len(v) for v in retr.values()), sum(len(v) for v in pdf_by.values())


def is_high(risk: Any) -> bool:
    v = str(risk or "").lower()
    return "高" in v or "high" in v or "严重" in v


def focus_for(ao: dict[str, Any], task_id: str) -> list[str]:
    for t in ao.get("tasks", []) or []:
        if str(t.get("task_id", "")) == task_id:
            return t.get("available_focus_entities") or t.get("focus_entities") or []
    return []


def task_for(ao: dict[str, Any], task_id: str) -> dict[str, Any]:
    for t in ao.get("tasks", []) or []:
        if str(t.get("task_id", "")) == task_id:
            return t
    return {}


def rows_for(ao: dict[str, Any], key: str, task_id: str) -> list[dict[str, Any]]:
    return ((ao.get(key, {}) or {}).get("by_task", {}) or {}).get(task_id, []) or []


def case_fact_groups(patient: dict[str, Any]) -> list[tuple[str, list[tuple[str, str]]]]:
    """把结构化病例拆成 诊断/化验/透析参数/用药 四组具体键值。"""
    labs = patient.get("labs", {}) or {}
    dia = patient.get("dialysis_status", {}) or {}
    dx = patient.get("diagnoses", []) or []
    meds = patient.get("medications", []) or []

    def med_text(m: dict[str, Any]) -> str:
        return " ".join(str(m.get(k, "")) for k in ("name", "dose", "route") if m.get(k)).strip()

    return [
        ("诊断", [("", str(d)) for d in dx]),
        ("化验", [(str(k), str(v)) for k, v in labs.items()]),
        ("透析参数", [(str(k), str(v)) for k, v in dia.items()]),
        ("用药", [("", med_text(m)) for m in meds if med_text(m)]),
    ]


def render_case_facts(patient: dict[str, Any]) -> None:
    cols = st.columns(4)
    for col, (name, items) in zip(cols, case_fact_groups(patient)):
        with col:
            lines = "<br>".join(
                (f"<span class='k'>{html.escape(k)}</span><span class='v'>{html.escape(v)}</span>"
                 if k else f"<span class='v'>{html.escape(v)}</span>")
                for k, v in items
            ) or "<span class='v' style='color:#9aa7b4'>—</span>"
            st.markdown(
                f"<div class='facts'><div class='fg'>{html.escape(name)}</div><div class='fl'>{lines}</div></div>",
                unsafe_allow_html=True,
            )


def entity_align_dataframe(linked: list[dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame([{
        "病例词": e.get("matched_text", ""),
        "图谱实体": e.get("entity_name", ""),
        "类型": e.get("entity_type", ""),
    } for e in (linked or [])])


def triples_df(rows: list[dict[str, Any]]) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame(columns=["主体", "关系", "客体", "层级"])
    return pd.DataFrame([{
        "主体": r.get("source_name", ""),
        "关系": r.get("predicate", ""),
        "客体": r.get("target_name", ""),
        "层级": r.get("graph_tier", ""),
    } for r in rows])


def board_dataframe(board: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for row in board.get("board_rows", []):
        rows.append({
            "临床问题": row.get("clinical_issue", ""),
            "风险": row.get("risk_level", ""),
            "患者事实": row.get("patient_fact", ""),
            "Agent 判断": row.get("agent_judgment", ""),
            "PubMed": row.get("pubmed_edge_count", 0),
            "说明书/指南": row.get("pdf_evidence_count", 0),
            "缺失信息": row.get("missing_information", ""),
        })
    return pd.DataFrame(rows)


def evidence_dataframe(row: dict[str, Any]) -> pd.DataFrame:
    items = row.get("top_evidence", []) or []
    if not items:
        return pd.DataFrame(columns=["来源", "层级", "关系", "三元组", "证据片段"])
    return pd.DataFrame([{
        "来源": it.get("source", ""),
        "层级": it.get("tier", ""),
        "关系": it.get("role", ""),
        "三元组": it.get("triple", ""),
        "证据片段": it.get("snippet", ""),
    } for it in items])


def render_graph(which: str, ao: dict[str, Any], task_id: str, label: str) -> None:
    nodes_by_key, pos = get_layout(which)
    rows = rows_for(ao, "retrieval" if which == "pubmed" else "pdf_result", task_id)
    hi_nodes, hi_edges = graph_viz.subgraph_keys(rows)
    focus = focus_for(ao, task_id)
    fig = graph_viz.build_figure(which, nodes_by_key, pos, hi_nodes, hi_edges, focus, f"{label} · 召回 {len(rows)} 条")
    st.plotly_chart(fig, use_container_width=True, config={"scrollZoom": True, "displaylogo": False})
    if not rows:
        st.caption("该问题在本图谱未召回直接证据：灰点是完整图谱，没有彩色子图，说明检索不到直接证据，属安全边界。")
    else:
        st.caption(f"灰点是完整图谱（{len(pos)} 个节点）；彩色是这个问题检索出的子图（{len(hi_nodes)} 节点 / {len(hi_edges)} 边），放大的节点是焦点实体。")


def main() -> None:
    st.set_page_config(page_title="ESRD 透析前 · 证据辅助决策", page_icon="🩺", layout="wide")
    st.markdown(ACADEMIC_CSS, unsafe_allow_html=True)

    st.markdown("## ESRD 透析前 · Agentic Graph RAG 证据辅助决策")
    st.caption("输入透析前自由文本病例，输出双知识图谱检索加多 agent 推理得到的证据辅助判断（非医嘱）。")

    source = st.radio("选择病例", ["患者A（真实演示病例）", "合成 demo 病例"],
                      horizontal=True, label_visibility="collapsed")
    if source == "患者A（真实演示病例）":
        case_id = "patientA"
        case_text = read_text_file(str(PATIENT_A_FILE))
    else:
        case_id = "demo"
        case_text = read_text_file(str(DEMO_FILE))

    with st.spinner("准备证据 …"):
        result = resolve_result(case_text, case_id, False)
    ao = result["agent_output"]
    board = result["board"]
    patient = ao.get("patient", {}) or {}
    pm_linked = ao.get("linked_entities", []) or []
    pdf_linked = (ao.get("pdf_result", {}) or {}).get("linked_entities", []) or []

    # ---- 一、病例解析（全局，对整份病例做一次）----
    st.markdown("### 一、病例解析")
    agent_head("病例解析", "Clinical Parser")
    render_case_facts(patient)
    with st.expander("查看透析前病例原文"):
        st.text(case_text)

    agent_head("实体链接", "Entity Linker")
    st.caption("把上面的病例概念对齐到 PubMed 和说明书/指南两套图谱里的节点。")
    e1, e2 = st.columns(2)
    with e1:
        st.markdown(f"PubMed 文献图谱命中 **{len(pm_linked)}** 个实体")
        with st.expander("查看 病例词 → PubMed 实体 对齐"):
            st.dataframe(entity_align_dataframe(pm_linked), use_container_width=True, hide_index=True)
    with e2:
        st.markdown(f"说明书 / 指南图谱命中 **{len(pdf_linked)}** 个实体")
        with st.expander("查看 病例词 → 说明书/指南 实体 对齐"):
            st.dataframe(entity_align_dataframe(pdf_linked), use_container_width=True, hide_index=True)

    raw_pm, raw_pdf = raw_counts(ao)
    n_high = sum(1 for r in board.get("board_rows", []) if is_high(r.get("risk_level")))
    llm_active = bool((board.get("llm_enrichment", {}) or {}).get("status", {}).get("active"))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("PubMed 原始召回", raw_pm)
    m2.metric("说明书/指南原始召回", raw_pdf)
    m3.metric("高危临床问题", n_high)
    m4.metric("LLM 增强层", "已启用" if llm_active else "未启用")

    # ---- 二、逐个临床问题（配套：工作流 + 检索 + 决策）----
    st.markdown("### 二、逐个临床问题")
    st.caption("选择一个临床问题，依次看它的 Query 规划、双图谱检索和决策。")
    rows = board.get("board_rows", []) or []
    options = {f"{i + 1}. {r.get('clinical_issue', '')}": r for i, r in enumerate(rows)}
    chosen_label = st.selectbox("临床问题", list(options.keys()), label_visibility="collapsed")
    chosen = options[chosen_label]
    task_id = str(chosen.get("task_id", ""))
    task = task_for(ao, task_id)
    pm_rows = rows_for(ao, "retrieval", task_id)
    pdf_rows = rows_for(ao, "pdf_result", task_id)
    focus = task.get("available_focus_entities") or task.get("focus_entities") or []
    preds = task.get("predicates", []) or []
    question = str(task.get("question", "")) or str(chosen.get("clinical_issue", ""))
    top = chosen.get("top_evidence", []) or []

    agent_head("Agent 工作流", "点开每一步看输入与输出")
    with st.expander("③ Query 规划"):
        st.markdown("**输入**：实体链接得到的病例实体")
        st.markdown(f"**检索问题**：{question}")
        st.markdown(f"**焦点实体**（这个问题用作检索起点的核心实体）：{'、'.join(focus) if focus else '—'}")
        st.markdown(f"**限定的关系类型**：{'、'.join(preds) if preds else '—'}")
    with st.expander(f"④ 证据检索（PubMed {len(pm_rows)} 条 · 说明书/指南 {len(pdf_rows)} 条）"):
        st.markdown("**输入**：上一步的检索问题与焦点实体")
        st.markdown("**做法**：以焦点实体为起点，在 PubMed 和说明书两套图谱里，分别检索与它直接相连的证据边。")
        st.markdown(f"**PubMed 召回的证据边：{len(pm_rows)} 条**")
        st.dataframe(triples_df(pm_rows), use_container_width=True, hide_index=True)
        st.markdown(f"**说明书 / 指南召回的证据边：{len(pdf_rows)} 条**")
        st.dataframe(triples_df(pdf_rows), use_container_width=True, hide_index=True)
    with st.expander(f"⑤ 证据融合（代表证据 {len(top)} 条）"):
        st.markdown("**输入**：两套图谱各自召回的证据")
        st.markdown("**做法**：把两路证据按这个问题对齐、合并，挑出最能支持判断的代表证据（见下方决策）。")

    st.markdown("**双图谱检索**：彩色子图是从灰色完整图谱里检索出来的部分。")
    g1, g2 = st.columns(2)
    with g1:
        render_graph("pubmed", ao, task_id, "PubMed 文献图谱")
    with g2:
        render_graph("pdf", ao, task_id, "说明书 / 指南图谱")

    agent_head("决策")
    d1, d2 = st.columns([2, 3])
    with d1:
        st.markdown(f"**风险级别**：{chosen.get('risk_level', '—')}")
        st.markdown(f"**患者事实**：{chosen.get('patient_fact', '')}")
        st.markdown(f"**规则判断**：{chosen.get('agent_judgment', '')}")
        llm_j = chosen.get("llm_judgment", "")
        if llm_j:
            conf = chosen.get("llm_confidence", "")
            head = f":blue[**LLM 增强判断**]（置信度 {conf}）" if conf else ":blue[**LLM 增强判断**]"
            st.markdown(f"{head}：{llm_j}")
            steps = chosen.get("llm_evidence_logic_steps", []) or []
            if steps:
                with st.expander("LLM 推理步骤"):
                    st.markdown("\n".join(f"{i + 1}. {s}" for i, s in enumerate(steps)))
            flags = chosen.get("llm_safety_flags", []) or []
            if flags:
                st.markdown(f":red[**安全标记**]：{'；'.join(str(x) for x in flags)}")
        if chosen.get("missing_information"):
            st.markdown(f"**缺失信息**：{chosen.get('missing_information')}")
    with d2:
        st.markdown("**两路代表证据**")
        st.dataframe(evidence_dataframe(chosen), use_container_width=True, hide_index=True)

    # ---- 三、临床决策板 ----
    st.markdown("### 三、临床决策板")
    st.dataframe(board_dataframe(board), use_container_width=True, hide_index=True)
    st.caption("事实依据来自 PubMed 文献图谱与说明书/指南图谱；ASSOCIATED_WITH 只作相关不作因果；"
               "无直接证据处（如低分子量肝素钠透析抗凝剂量）显式标注证据不足，不自动给出剂量结论。")


if __name__ == "__main__":
    main()
