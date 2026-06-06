"""ESRD 透析前 · 证据辅助决策 —— 流程动画版展示层（阶段 25）。

相对 18_streamlit_app.py 的取舍：
- 后端 agent / 两套图谱 / 数据 / LLM 层完全复用，一行不改（复用 16_clinical_decision_board.py）。
- 展示层重做：主角是一个自包含 HTML/JS 流程动画（flow_animation.py + flow_animation_template.html），
  通过 components.html 嵌入；其余用 Streamlit 原生组件（st.dataframe / st.columns / st.metric），
  不再手拼带缩进的 HTML 字符串——根治 18 满屏 `<>` 的问题。
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

import flow_animation
from llm_client import load_llm_config


BASE_DIR = Path(__file__).resolve().parent
PATIENT_A_FILE = BASE_DIR / "患者A_透析前诊疗资料与处方总结.md"
DEMO_FILE = BASE_DIR / "10_demo_patient_case.txt"
BOARD_AGENT_FILE = BASE_DIR / "16_clinical_decision_board.py"
PRECOMPUTED_RESULT_FILES = {
    "patientA": BASE_DIR / "18_streamlit_patientA_result.json",
    "demo": BASE_DIR / "18_streamlit_demo_result.json",
}

MINIMAL_CSS = """
<style>
.stApp{background:#0b1017;}
header[data-testid="stHeader"]{background:transparent;}
#MainMenu, footer, [data-testid="stToolbar"]{visibility:hidden;}
.block-container{padding-top:1.2rem; padding-bottom:2rem; max-width:1500px;}
h1,h2,h3,h4,h5,p,label,span,li,td,th{color:#e7eef6 !important;}
.stRadio [role="radiogroup"]{gap:4px;}
.stButton>button{
  background:#16202d; color:#e7eef6; border:1px solid #2b5d82; border-radius:9px;
  font-weight:600; padding:.45rem 1rem;
}
.stButton>button:hover{border-color:#4ea3e0; color:#fff;}
div[data-testid="stMetric"]{background:#121a25; border:1px solid #1f2c3b; border-radius:12px; padding:12px 14px;}
.lead{color:#aab8c6 !important; font-size:14px; line-height:1.7;}
.lead b{color:#e7eef6 !important;}
</style>
"""


def load_module(path: Path, module_name: str) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@st.cache_resource(show_spinner=False)
def board_agent() -> Any:
    return load_module(BOARD_AGENT_FILE, "board_agent_stage19")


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


def board_dataframe(board: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for row in board.get("board_rows", []):
        rows.append(
            {
                "临床问题": row.get("clinical_issue", ""),
                "风险": row.get("risk_level", ""),
                "患者事实": row.get("patient_fact", ""),
                "Agent 判断": row.get("agent_judgment", ""),
                "PubMed": row.get("pubmed_edge_count", 0),
                "说明书/指南": row.get("pdf_evidence_count", 0),
                "缺失信息": row.get("missing_information", ""),
            }
        )
    return pd.DataFrame(rows)


def evidence_dataframe(row: dict[str, Any]) -> pd.DataFrame:
    items = row.get("top_evidence", [])
    if not items:
        return pd.DataFrame(columns=["来源", "层级", "关系", "三元组", "证据片段"])
    return pd.DataFrame(
        [
            {
                "来源": item.get("source", ""),
                "层级": item.get("tier", ""),
                "关系": item.get("role", ""),
                "三元组": item.get("triple", ""),
                "证据片段": item.get("snippet", ""),
            }
            for item in items
        ]
    )


def main() -> None:
    st.set_page_config(page_title="ESRD 透析前 · 证据辅助决策", page_icon="🩺", layout="wide")
    st.markdown(MINIMAL_CSS, unsafe_allow_html=True)

    if "case_id" not in st.session_state:
        st.session_state.case_id = "patientA"
    if "custom_text" not in st.session_state:
        st.session_state.custom_text = ""
    if "run_token" not in st.session_state:
        st.session_state.run_token = 0

    st.markdown("### ESRD 透析前 · Agentic Graph RAG 证据辅助决策")
    st.markdown(
        '<p class="lead">输入是<b>透析前自由文本病例</b>，输出是<b>证据辅助判断（不是医嘱）</b>：'
        "下方动画把病例拆解 → 实体链接 → Query 规划 → 双图谱检索 → 融合质控 → 决策输出六步连续演示，"
        "知识图谱节点随推理逐个点亮、连线生长。</p>",
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([3, 2])
    with col1:
        source = st.radio(
            "选择病例",
            options=["患者A（真实演示病例）", "合成 demo 病例", "自定义粘贴"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with col2:
        run_clicked = st.button("▶ 运行 / 重新生成动画", use_container_width=True)

    if source == "患者A（真实演示病例）":
        case_id = "patientA"
        case_text = read_text_file(str(PATIENT_A_FILE))
    elif source == "合成 demo 病例":
        case_id = "demo"
        case_text = read_text_file(str(DEMO_FILE))
    else:
        case_id = "custom"
        case_text = st.text_area(
            "粘贴透析前病例 / 诊疗资料",
            value=st.session_state.custom_text or read_text_file(str(DEMO_FILE)),
            height=160,
        )
        st.session_state.custom_text = case_text

    if run_clicked:
        st.session_state.run_token += 1

    force_dynamic = case_id == "custom"
    with st.spinner("准备证据与动画 …"):
        result = resolve_result(case_text, case_id, force_dynamic)
        payload = flow_animation.build_animation_payload(
            result["agent_output"], result["board"], case_text
        )
        html = flow_animation.render_animation_html(payload)

    components.html(html, height=760, scrolling=False)

    meta = payload["meta"]
    st.markdown("#### 召回诊断")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("PubMed 原始召回", meta["raw_pubmed"])
    m2.metric("说明书/指南原始召回", meta["raw_pdf"])
    m3.metric("高危临床问题", meta["high_risk_count"])
    m4.metric("LLM 增强层", "已启用" if meta["llm_active"] else "未启用")

    st.markdown("#### 临床决策板（6 个临床问题）")
    st.dataframe(board_dataframe(result["board"]), use_container_width=True, hide_index=True)

    rows = result["board"].get("board_rows", [])
    if rows:
        titles = [row.get("clinical_issue", "") for row in rows]
        chosen = st.selectbox("查看某个问题的代表证据", options=titles)
        row = next((r for r in rows if r.get("clinical_issue") == chosen), rows[0])
        left, right = st.columns([2, 3])
        with left:
            st.markdown(f"**风险级别**：{row.get('risk_level', '—')}")
            st.markdown(f"**患者事实**：{row.get('patient_fact', '')}")
            st.markdown(f"**Agent 判断**：{row.get('agent_judgment', '')}")
            if row.get("missing_information"):
                st.markdown(f"**缺失信息**：{row.get('missing_information')}")
        with right:
            st.dataframe(evidence_dataframe(row), use_container_width=True, hide_index=True)

    st.caption(
        "事实依据来自 PubMed 文献图谱与说明书/指南图谱；ASSOCIATED_WITH 只作相关不作因果；"
        "无直接证据处（如低分子量肝素钠透析抗凝剂量）显式标注证据不足，不自动给出剂量结论。"
    )


if __name__ == "__main__":
    main()
