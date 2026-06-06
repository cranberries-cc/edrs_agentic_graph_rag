from __future__ import annotations

import importlib.util
import json
import os
import re
from collections import Counter
from html import escape
from pathlib import Path
from typing import Any

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from llm_client import load_dotenv_file


BASE_DIR = Path(__file__).resolve().parent
PATIENT_A_FILE = BASE_DIR / "患者A_透析前诊疗资料与处方总结.md"
DEMO_FILE = BASE_DIR / "10_demo_patient_case.txt"
BOARD_AGENT_FILE = BASE_DIR / "16_clinical_decision_board.py"
PRECOMPUTED_RESULT_FILES = {
    "patientA": BASE_DIR / "18_streamlit_patientA_result.json",
    "demo": BASE_DIR / "18_streamlit_demo_result.json",
}
PUBMED_NODES_FILE = BASE_DIR / "09_curated_pubmed_graph_nodes_esrd.csv"
PUBMED_EDGES_FILE = BASE_DIR / "09_curated_pubmed_graph_edges_esrd.csv"
PDF_NODES_FILE = BASE_DIR / "13_pdf_graph_nodes.csv"
PDF_EDGES_FILE = BASE_DIR / "13_pdf_graph_edges.csv"

TASK_TITLES = {
    "risk_prognosis": "总体风险和预后",
    "dialysis_prescription": "透析处方和容量/血压",
    "anemia": "贫血和 ESA/铁代谢",
    "electrolyte_ckd_mbd": "钾钙磷和 CKD-MBD",
    "vascular_access": "血管通路和内瘘",
    "anticoagulation_medication": "抗凝和用药安全",
}

PREDICATES = [
    "INCREASES_RISK_OF",
    "DECREASES_RISK_OF",
    "ASSOCIATED_WITH",
    "CONTRIBUTES_TO",
    "COMPARED_WITH",
    "BIOMARKER_OF",
    "COMPLICATES",
    "REGULATES",
    "PREDICTS",
    "REQUIRES",
    "PREVENTS",
    "IMPROVES",
    "REDUCES",
    "TREATS",
    "CAUSES",
]


def load_module(path: Path, module_name: str) -> Any:
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@st.cache_resource(show_spinner=False)
def load_board_agent() -> Any:
    return load_module(BOARD_AGENT_FILE, "streamlit_board_agent")


@st.cache_data(show_spinner=False)
def load_text_file(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


@st.cache_data(show_spinner=False)
def load_graph_tables() -> dict[str, pd.DataFrame]:
    return {
        "pubmed_nodes": pd.read_csv(PUBMED_NODES_FILE),
        "pubmed_edges": pd.read_csv(PUBMED_EDGES_FILE),
        "pdf_nodes": pd.read_csv(PDF_NODES_FILE),
        "pdf_edges": pd.read_csv(PDF_EDGES_FILE),
    }


@st.cache_data(show_spinner=True)
def run_agentic_graph_rag(case_text: str, llm_signature: str = "") -> dict[str, Any]:
    agent = load_board_agent()
    agent_output = agent.run_agents(case_text)
    board = agent.build_board(agent_output)
    return {"agent_output": agent_output, "board": board}


@st.cache_data(show_spinner=False)
def load_precomputed_result(case_id: str) -> dict[str, Any] | None:
    path = PRECOMPUTED_RESULT_FILES.get(case_id)
    if not path or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def llm_env_requested() -> bool:
    load_dotenv_file()
    api_key = os.environ.get("DEEPSEEK_API_KEY") or os.environ.get("LLM_API_KEY") or ""
    if not api_key.strip():
        return False
    flag = os.environ.get("LLM_ENABLED", os.environ.get("DEEPSEEK_ENABLED", "auto")).strip().lower()
    return flag not in {"0", "false", "no", "off"}


def llm_cache_signature() -> str:
    load_dotenv_file()
    provider = os.environ.get("LLM_PROVIDER", "deepseek")
    model = os.environ.get("DEEPSEEK_MODEL") or os.environ.get("LLM_MODEL") or "deepseek-v4-pro"
    base = os.environ.get("DEEPSEEK_BASE_URL") or os.environ.get("LLM_BASE_URL") or "https://api.deepseek.com"
    enabled = "1" if llm_env_requested() else "0"
    return f"{provider}|{base}|{model}|{enabled}"


def resolve_result(case_text: str, case_id: str, force_dynamic: bool) -> tuple[dict[str, Any], str]:
    if not force_dynamic and not llm_env_requested():
        cached = load_precomputed_result(case_id)
        if cached is not None:
            return cached, "precomputed"
    return run_agentic_graph_rag(case_text, llm_cache_signature()), "dynamic"


def compact(text: Any, limit: int = 160) -> str:
    value = " ".join(str(text or "").split())
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "..."


def count_high_risk(board: dict[str, Any]) -> int:
    return sum(1 for row in board.get("board_rows", []) if row.get("risk_level") == "高")


def llm_status(board: dict[str, Any]) -> dict[str, Any]:
    return board.get("llm_enrichment", {}).get("status", {})


def llm_is_active(board: dict[str, Any]) -> bool:
    return bool(llm_status(board).get("active"))


def task_map(agent_output: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {task["task_id"]: task for task in agent_output.get("tasks", [])}


def review_map(agent_output: dict[str, Any]) -> dict[str, dict[str, Any]]:
    reviews = agent_output.get("critique", {}).get("task_reviews", [])
    return {review["task_id"]: review for review in reviews}


def issue_options(board: dict[str, Any]) -> list[str]:
    return [row["clinical_issue"] for row in board.get("board_rows", [])]


def issue_by_title(board: dict[str, Any], title: str) -> dict[str, Any]:
    for row in board.get("board_rows", []):
        if row.get("clinical_issue") == title:
            return row
    return board.get("board_rows", [{}])[0]


def parse_triple(triple: str) -> tuple[str, str, str]:
    text = str(triple or "")
    for predicate in PREDICATES:
        token = f" {predicate} "
        if token in text:
            source, target = text.split(token, 1)
            return source.strip(), predicate, target.strip()
    return text, "RELATES_TO", ""


def graph_rows_for_task(agent_output: dict[str, Any], task_id: str, source: str, limit: int = 36) -> list[dict[str, Any]]:
    if source == "PubMed":
        rows = agent_output.get("retrieval", {}).get("by_task", {}).get(task_id, [])
    else:
        rows = agent_output.get("pdf_result", {}).get("by_task", {}).get(task_id, [])
    return rows[:limit]


def raw_recall_counts(agent_output: dict[str, Any], task_id: str) -> tuple[int, int]:
    pubmed_count = len(agent_output.get("retrieval", {}).get("by_task", {}).get(task_id, []))
    pdf_count = len(agent_output.get("pdf_result", {}).get("by_task", {}).get(task_id, []))
    return pubmed_count, pdf_count


def total_raw_recall_counts(agent_output: dict[str, Any]) -> tuple[int, int]:
    pubmed_total = sum(len(rows) for rows in agent_output.get("retrieval", {}).get("by_task", {}).values())
    pdf_total = sum(len(rows) for rows in agent_output.get("pdf_result", {}).get("by_task", {}).values())
    return pubmed_total, pdf_total


def recall_summary(agent_output: dict[str, Any], board: dict[str, Any]) -> dict[str, int]:
    raw_pubmed, raw_pdf = total_raw_recall_counts(agent_output)
    selected_pubmed = sum(int(row.get("pubmed_edge_count", 0)) for row in board.get("board_rows", []))
    selected_pdf = sum(int(row.get("pdf_evidence_count", 0)) for row in board.get("board_rows", []))
    top_evidence = sum(len(row.get("top_evidence", [])) for row in board.get("board_rows", []))
    return {
        "raw_pubmed": raw_pubmed,
        "raw_pdf": raw_pdf,
        "selected_pubmed": selected_pubmed,
        "selected_pdf": selected_pdf,
        "top_evidence": top_evidence,
    }


def raw_row_to_evidence(row: dict[str, Any], source: str) -> dict[str, str]:
    if source == "PubMed":
        return {
            "source": "PubMed",
            "triple": f"{row.get('source_name', '')} {row.get('predicate', '')} {row.get('target_name', '')}",
            "tier": row.get("graph_tier", ""),
            "role": row.get("predicate", ""),
            "snippet": compact(str(row.get("evidence_sentences", "")).split(" || ")[0], 190),
        }
    return {
        "source": str(row.get("authority_tier", "PDF")).replace("_", " "),
        "triple": f"{row.get('source_name', '')} {row.get('predicate', '')} {row.get('target_name', '')}",
        "tier": row.get("graph_tier", ""),
        "role": row.get("evidence_role", ""),
        "snippet": compact(str(row.get("evidence_sentences", "")).split(" || ")[0], 190),
    }


def expanded_evidence_for_issue(
    agent_output: dict[str, Any],
    row: dict[str, Any],
    per_source: int = 4,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    task_id = row.get("task_id", "")
    pubmed_rows = graph_rows_for_task(agent_output, task_id, "PubMed", limit=per_source)
    pdf_rows = graph_rows_for_task(agent_output, task_id, "PDF", limit=per_source)
    return (
        [raw_row_to_evidence(item, "PubMed") for item in pubmed_rows],
        [raw_row_to_evidence(item, "PDF") for item in pdf_rows],
    )


def focus_row_for_graph(agent_output: dict[str, Any], board: dict[str, Any]) -> dict[str, Any]:
    rows = board.get("board_rows", [])
    if not rows:
        return {}
    scored = []
    for row in rows:
        raw_pubmed, raw_pdf = raw_recall_counts(agent_output, row.get("task_id", ""))
        has_both_bonus = 30 if raw_pubmed > 0 and raw_pdf > 0 else 0
        clinical_bonus = 8 if row.get("issue_id") in {"anemia", "ckd_mbd", "volume_bp"} else 0
        score = has_both_bonus + raw_pubmed + raw_pdf + clinical_bonus
        scored.append((score, row))
    return max(scored, key=lambda item: item[0])[1]


def top_evidence_dataframe(row: dict[str, Any]) -> pd.DataFrame:
    items = row.get("top_evidence", [])
    if not items:
        return pd.DataFrame(columns=["来源", "层级", "角色/关系", "三元组", "证据片段"])
    return pd.DataFrame(
        [
            {
                "来源": item.get("source", ""),
                "层级": item.get("tier", ""),
                "角色/关系": item.get("role", ""),
                "三元组": item.get("triple", ""),
                "证据片段": item.get("snippet", ""),
            }
            for item in items
        ]
    )


def board_dataframe(board: dict[str, Any]) -> pd.DataFrame:
    rows = []
    for row in board.get("board_rows", []):
        rows.append(
            {
                "临床问题": row.get("clinical_issue", ""),
                "患者事实": row.get("patient_fact", ""),
                "风险": row.get("risk_level", ""),
                "PubMed": row.get("pubmed_edge_count", 0),
                "PDF/说明书": row.get("pdf_evidence_count", 0),
                "缺失信息": row.get("missing_information", ""),
                "Agent判断": row.get("agent_judgment", ""),
            }
        )
    return pd.DataFrame(rows)


def source_color(source: str) -> str:
    value = str(source).lower()
    if "pubmed" in value:
        return "#2f6fb0"
    if "drug" in value:
        return "#b9791b"
    if "guideline" in value:
        return "#2d7d74"
    if "label" in value or "pdf" in value:
        return "#3c8d55"
    return "#65717d"


def rows_to_network_figure(
    rows: list[dict[str, Any]],
    title: str,
    source_name: str,
    height: int = 430,
    limit: int = 34,
) -> go.Figure:
    graph = nx.DiGraph()
    for row in rows[:limit]:
        source = str(row.get("source_name") or row.get("source_key") or "")
        target = str(row.get("target_name") or row.get("target_key") or "")
        predicate = str(row.get("predicate") or row.get("role") or "")
        if not source or not target:
            continue
        graph.add_node(source, label=compact(source, 34), node_type=str(row.get("source_type", "")))
        graph.add_node(target, label=compact(target, 34), node_type=str(row.get("target_type", "")))
        graph.add_edge(source, target, label=predicate, tier=str(row.get("graph_tier", "")), source=source_name)

    if graph.number_of_nodes() == 0:
        fig = go.Figure()
        fig.add_annotation(text="当前任务未召回可展示图谱边", x=0.5, y=0.5, showarrow=False, font_size=15)
        fig.update_layout(height=height, title=title, margin=dict(l=10, r=10, t=42, b=10), paper_bgcolor="#ffffff")
        return fig

    seed = 11 if source_name == "PubMed" else 17
    pos = nx.spring_layout(graph, seed=seed, k=0.9)
    edge_x: list[float] = []
    edge_y: list[float] = []
    label_x: list[float] = []
    label_y: list[float] = []
    label_text: list[str] = []
    for idx, (src, dst, data) in enumerate(graph.edges(data=True)):
        x0, y0 = pos[src]
        x1, y1 = pos[dst]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]
        if idx < 12:
            label_x.append((x0 + x1) / 2)
            label_y.append((y0 + y1) / 2)
            label_text.append(data.get("label", ""))

    degrees = dict(graph.degree())
    node_x = []
    node_y = []
    node_text = []
    node_hover = []
    node_size = []
    for node, data in graph.nodes(data=True):
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        node_text.append(data.get("label", node))
        node_hover.append(f"{node}<br>degree={degrees.get(node, 0)}<br>{data.get('node_type', '')}")
        node_size.append(18 + min(degrees.get(node, 1), 8) * 3)

    color = "#2f6fb0" if source_name == "PubMed" else "#2d7d74"
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            line=dict(width=1.4, color="#a6b0b9"),
            hoverinfo="none",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=label_x,
            y=label_y,
            mode="text",
            text=label_text,
            textfont=dict(size=9, color="#56616b"),
            hoverinfo="none",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            marker=dict(size=node_size, color="#ffffff", line=dict(width=2.2, color=color)),
            text=node_text,
            textposition="bottom center",
            textfont=dict(size=11, color="#17202a"),
            hovertext=node_hover,
            hoverinfo="text",
            showlegend=False,
        )
    )
    fig.update_layout(
        title=title,
        height=height,
        margin=dict(l=10, r=10, t=42, b=12),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
    )
    return fig


def triples_to_network_figure(row: dict[str, Any], height: int = 420) -> go.Figure:
    graph = nx.DiGraph()
    for item in row.get("top_evidence", []):
        src, pred, dst = parse_triple(item.get("triple", ""))
        if not src or not dst:
            continue
        graph.add_node(src, source=item.get("source", ""))
        graph.add_node(dst, source=item.get("source", ""))
        graph.add_edge(src, dst, label=pred, evidence_source=item.get("source", ""))
    if graph.number_of_nodes() == 0:
        fig = go.Figure()
        fig.add_annotation(text="无可展示 top evidence 三元组", x=0.5, y=0.5, showarrow=False, font_size=15)
        fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="#ffffff")
        return fig
    pos = nx.spring_layout(graph, seed=23, k=1.05)
    edge_x: list[float] = []
    edge_y: list[float] = []
    label_x: list[float] = []
    label_y: list[float] = []
    label_text: list[str] = []
    for src, dst, data in graph.edges(data=True):
        x0, y0 = pos[src]
        x1, y1 = pos[dst]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]
        label_x.append((x0 + x1) / 2)
        label_y.append((y0 + y1) / 2)
        label_text.append(data.get("label", ""))
    node_x = []
    node_y = []
    node_text = []
    node_colors = []
    for node, data in graph.nodes(data=True):
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        node_text.append(compact(node, 32))
        node_colors.append(source_color(data.get("source", "")))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=edge_x, y=edge_y, mode="lines", line=dict(width=1.5, color="#9aa6ae"), hoverinfo="none"))
    fig.add_trace(go.Scatter(x=label_x, y=label_y, mode="text", text=label_text, textfont=dict(size=9, color="#505b65"), hoverinfo="none"))
    fig.add_trace(
        go.Scatter(
            x=node_x,
            y=node_y,
            mode="markers+text",
            marker=dict(size=24, color="#ffffff", line=dict(width=2.4, color=node_colors)),
            text=node_text,
            textposition="bottom center",
            textfont=dict(size=11, color="#17202a"),
            hoverinfo="text",
            hovertext=[str(node) for node in graph.nodes()],
        )
    )
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        showlegend=False,
    )
    return fig


def global_subgraph_figure(nodes: pd.DataFrame, edges: pd.DataFrame, source_name: str, height: int = 420) -> go.Figure:
    degree_col = "degree" if "degree" in nodes.columns else nodes.columns[-1]
    top_nodes = set(nodes.sort_values(degree_col, ascending=False).head(24)["entity_name"].astype(str))
    subset = edges[
        edges["source_name"].astype(str).isin(top_nodes) | edges["target_name"].astype(str).isin(top_nodes)
    ].head(44)
    return rows_to_network_figure(subset.to_dict("records"), f"{source_name} 图谱概览：高连接实体邻域", source_name, height=height, limit=44)


def make_sankey(agent_output: dict[str, Any], board: dict[str, Any]) -> go.Figure:
    rows = board.get("board_rows", [])
    raw_pubmed, raw_pdf = total_raw_recall_counts(agent_output)
    pubmed_total = max(1, raw_pubmed)
    pdf_total = max(1, raw_pdf)
    task_count = max(1, len(agent_output.get("tasks", [])))
    if llm_is_active(board):
        labels = ["病例输入", "结构化事实", "Query规划", "PubMed图谱", "说明书/指南图谱", "规则融合", "DeepSeek LLM Agents", "决策输出"]
        source = [0, 1, 2, 2, 3, 4, 5, 6]
        target = [1, 2, 3, 4, 5, 5, 6, 7]
        value = [1, task_count, pubmed_total, pdf_total, pubmed_total, pdf_total, len(rows), len(rows)]
        colors = ["#dfe8e6", "#dfe8e6", "#e7eef8", "#2f6fb0", "#2d7d74", "#f4e7cf", "#7464a8", "#dfe8e6"]
        link_colors = ["#cfdad7", "#cfdad7", "#b8d0ec", "#b8dbc8", "#9dc2df", "#a8d2b6", "#d6cceb", "#dec99f"]
    else:
        labels = ["病例输入", "结构化事实", "Query规划", "PubMed图谱", "说明书/指南图谱", "融合与质控", "决策输出"]
        source = [0, 1, 2, 2, 3, 4, 5]
        target = [1, 2, 3, 4, 5, 5, 6]
        value = [1, task_count, pubmed_total, pdf_total, pubmed_total, pdf_total, len(rows)]
        colors = ["#dfe8e6", "#dfe8e6", "#e7eef8", "#2f6fb0", "#2d7d74", "#f4e7cf", "#dfe8e6"]
        link_colors = ["#cfdad7", "#cfdad7", "#b8d0ec", "#b8dbc8", "#9dc2df", "#a8d2b6", "#dec99f"]
    fig = go.Figure(
        data=[
            go.Sankey(
                arrangement="fixed",
                node=dict(
                    label=labels,
                    pad=18,
                    thickness=18,
                    color=colors,
                ),
                link=dict(
                    source=source,
                    target=target,
                    value=value,
                    color=link_colors,
                ),
            )
        ]
    )
    fig.update_layout(height=330, margin=dict(l=4, r=4, t=8, b=8), paper_bgcolor="#ffffff")
    return fig


def css() -> str:
    return """
    <style>
      :root {
        --ink: #18212a;
        --muted: #596875;
        --line: #d7dfdb;
        --surface: #ffffff;
        --soft: #f5f7f4;
        --blue: #245f9f;
        --teal: #26756f;
        --green: #3f7d4c;
        --amber: #ad711c;
        --red: #b84d48;
        --violet: #7464a8;
      }
      .stApp {
        background: #f4f6f3;
        color: var(--ink);
      }
      .main .block-container {
        max-width: 1420px;
        padding-top: 1.25rem;
        padding-bottom: 3rem;
      }
      h1, h2, h3 { letter-spacing: 0; color: var(--ink); }
      div[data-testid="stButton"] button {
        min-height: 42px;
        border-radius: 8px;
        border: 1px solid #b7c4bf;
        color: #18212a;
        background: #ffffff;
        font-weight: 700;
      }
      div[data-testid="stButton"] button[kind="primary"] {
        background: #1f3b4d;
        color: #ffffff;
        border-color: #1f3b4d;
      }
      div[data-testid="stButton"] button:hover {
        border-color: var(--teal);
        color: #10242f;
      }
      div[data-testid="stButton"] button[kind="primary"]:hover {
        background: #152b39;
        color: #ffffff;
      }
      textarea {
        font-size: 15px !important;
        line-height: 1.55 !important;
      }
      .app-title {
        border: 1px solid var(--line);
        background: linear-gradient(135deg, #ffffff 0%, #f3f8f6 58%, #f8f3e9 100%);
        border-radius: 8px;
        padding: 24px 26px;
        margin-bottom: 16px;
      }
      .app-title h1 {
        font-size: 30px;
        line-height: 1.25;
        margin: 0 0 8px 0;
      }
      .app-title p {
        font-size: 16px;
        line-height: 1.65;
        color: var(--muted);
        margin: 0;
      }
      .stage {
        border: 1px solid var(--line);
        background: #ffffff;
        border-radius: 8px;
        padding: 18px 20px;
        margin: 18px 0;
      }
      .stage-head {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: 16px;
        margin-bottom: 14px;
      }
      .stage-kicker {
        display: inline-flex;
        align-items: center;
        border: 1px solid #c7d9d4;
        color: var(--teal);
        background: #eef7f5;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 12px;
        font-weight: 760;
        margin-bottom: 8px;
      }
      .stage-title {
        font-size: 23px;
        line-height: 1.25;
        margin: 0;
        font-weight: 780;
      }
      .stage-desc {
        margin: 8px 0 0 0;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.65;
        max-width: 900px;
      }
      .io-strip {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 12px;
        margin: 12px 0 16px 0;
      }
      .io-box {
        border: 1px solid var(--line);
        background: #fff;
        border-radius: 8px;
        padding: 16px 18px;
        min-height: 92px;
      }
      .io-box strong {
        display: block;
        font-size: 16px;
        margin-bottom: 6px;
      }
      .io-box span {
        display: block;
        color: var(--muted);
        font-size: 14px;
        line-height: 1.65;
      }
      .flow-wrap {
        font-family: Inter, "Segoe UI", "Microsoft YaHei", sans-serif;
        background: #fff;
        border: 1px solid #d9e0dd;
        border-radius: 8px;
        padding: 16px;
      }
      .flow-grid {
        display: grid;
        grid-template-columns: repeat(6, minmax(120px, 1fr));
        gap: 10px;
        align-items: stretch;
      }
      .flow-step {
        position: relative;
        min-height: 118px;
        border: 1px solid #d9e0dd;
        border-radius: 8px;
        padding: 14px;
        background: #fbfcfc;
        overflow: hidden;
      }
      .flow-step:after {
        content: "";
        position: absolute;
        top: 0;
        left: -60%;
        height: 100%;
        width: 54%;
        background: linear-gradient(90deg, transparent, rgba(45,125,116,0.12), transparent);
        animation: sweep 3.8s infinite;
      }
      .flow-step b {
        display: block;
        font-size: 14px;
        margin-bottom: 6px;
        color: #17202a;
      }
      .flow-step span {
        display: block;
        font-size: 13px;
        line-height: 1.55;
        color: #5f6d78;
      }
      @keyframes sweep {
        0% { left: -60%; }
        55% { left: 105%; }
        100% { left: 105%; }
      }
      .pill-row {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        margin: 4px 0 8px 0;
      }
      .pill {
        display: inline-flex;
        align-items: center;
        border: 1px solid var(--line);
        border-radius: 999px;
        padding: 5px 10px;
        font-size: 13px;
        background: #fff;
        color: var(--muted);
        line-height: 1.2;
        white-space: normal;
      }
      .pill-blue { color: var(--blue); background: #eef5fc; border-color: #c8dcec; }
      .pill-green { color: var(--green); background: #eef8f1; border-color: #c9e5d0; }
      .pill-amber { color: var(--amber); background: #fff7e8; border-color: #ead1a2; }
      .pill-red { color: var(--red); background: #fff0ef; border-color: #efc4c1; }
      .pill-violet { color: var(--violet); background: #f3f0fb; border-color: #d8d0ef; }
      .issue-card {
        border: 1px solid var(--line);
        border-radius: 8px;
        background: #fff;
        padding: 16px 17px;
        margin-bottom: 12px;
      }
      .issue-card h3 {
        font-size: 18px;
        line-height: 1.3;
        margin: 0 0 10px 0;
      }
      .issue-card p {
        margin: 6px 0;
        line-height: 1.65;
        font-size: 14px;
      }
      .muted { color: var(--muted); }
      .story-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 12px;
      }
      .story-grid.two {
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }
      .story-card {
        border: 1px solid var(--line);
        border-radius: 8px;
        background: #fff;
        padding: 15px 16px;
        min-height: 120px;
      }
      .story-card h4 {
        margin: 0 0 8px 0;
        font-size: 15px;
        line-height: 1.35;
      }
      .story-card p {
        margin: 0;
        color: var(--muted);
        font-size: 13px;
        line-height: 1.55;
      }
      .query-card {
        border-left: 4px solid var(--teal);
      }
      .evidence-card {
        min-height: 150px;
      }
      .source-rail {
        display: grid;
        grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
        gap: 14px;
      }
      .source-panel {
        border: 1px solid var(--line);
        border-radius: 8px;
        background: #fff;
        padding: 16px;
      }
      .source-panel.pubmed { border-top: 5px solid var(--blue); }
      .source-panel.pdf { border-top: 5px solid var(--green); }
      .source-panel h3 {
        font-size: 20px;
        margin: 0 0 8px 0;
      }
      .source-panel p {
        color: var(--muted);
        font-size: 14px;
        line-height: 1.6;
        margin: 0 0 10px 0;
      }
      .final-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 12px;
      }
      .final-card {
        border: 1px solid var(--line);
        border-radius: 8px;
        background: #fff;
        padding: 16px;
      }
      .final-card.high {
        border-color: #efc4c1;
        box-shadow: inset 4px 0 0 var(--red);
      }
      .final-card.mid {
        border-color: #ead1a2;
        box-shadow: inset 4px 0 0 var(--amber);
      }
      .final-card h3 {
        font-size: 18px;
        margin: 0 0 8px 0;
      }
      .final-card p {
        margin: 6px 0;
        font-size: 14px;
        line-height: 1.6;
      }
      .warning-box {
        border: 1px solid #ead1a2;
        background: #fffaf0;
        border-radius: 8px;
        padding: 14px 16px;
        color: #5b4321;
        line-height: 1.65;
        font-size: 14px;
      }
      code, pre, kbd, samp {
        background: transparent !important;
        color: inherit !important;
        border: 0 !important;
        box-shadow: none !important;
        font-family: "Segoe UI", "Microsoft YaHei", sans-serif !important;
        padding: 0 !important;
      }
      div[data-testid="stCodeBlock"], div[data-testid="stCodeBlock"] pre {
        background: transparent !important;
        border: 0 !important;
        box-shadow: none !important;
      }
      .app-title {
        border: 0;
        border-left: 5px solid var(--teal);
        background: transparent;
        border-radius: 0;
        padding: 6px 0 6px 18px;
      }
      .io-strip {
        border-top: 1px solid var(--line);
        border-bottom: 1px solid var(--line);
        padding: 10px 0;
      }
      .io-box {
        border: 0;
        border-left: 3px solid #d7dfdb;
        background: transparent;
        border-radius: 0;
        padding: 6px 14px;
        min-height: 0;
      }
      .stage {
        border: 0;
        border-top: 1px solid var(--line);
        background: transparent;
        border-radius: 0;
        padding: 24px 0 8px 0;
        margin: 26px 0 8px 0;
      }
      .stage-kicker {
        border: 0;
        background: transparent;
        border-radius: 0;
        padding: 0;
        color: var(--teal);
      }
      .flow-wrap {
        border: 0;
        border-top: 1px solid #d9e0dd;
        border-bottom: 1px solid #d9e0dd;
        border-radius: 0;
        background: transparent;
        padding: 14px 0;
      }
      .flow-step {
        border: 0;
        border-left: 3px solid #cfdad7;
        border-radius: 0;
        background: transparent;
        padding: 8px 10px 8px 13px;
        min-height: 104px;
      }
      .flow-step:after {
        display: none;
      }
      .issue-card,
      .story-card,
      .source-panel,
      .final-card {
        border: 0;
        border-radius: 0;
        background: transparent;
        box-shadow: none;
      }
      .issue-card {
        border-left: 4px solid var(--red);
        border-bottom: 1px solid var(--line);
        padding: 12px 0 14px 16px;
      }
      .story-card {
        border-bottom: 1px solid var(--line);
        padding: 12px 0;
        min-height: 0;
      }
      .query-card {
        border-left: 3px solid var(--teal);
        padding-left: 13px;
      }
      .source-panel {
        border-top: 3px solid var(--line);
        padding: 12px 0;
      }
      .source-panel.pubmed { border-top-color: var(--blue); }
      .source-panel.pdf { border-top-color: var(--green); }
      .final-grid {
        grid-template-columns: 1fr;
        gap: 0;
        border-top: 1px solid var(--line);
      }
      .final-card {
        border-bottom: 1px solid var(--line);
        padding: 14px 0 16px 0;
      }
      .final-card.high,
      .final-card.mid {
        border-color: var(--line);
        box-shadow: none;
      }
      .final-card.high h3 {
        border-left: 4px solid var(--red);
        padding-left: 12px;
      }
      .final-card.mid h3 {
        border-left: 4px solid var(--amber);
        padding-left: 12px;
      }
      .fact-matrix {
        border-top: 1px solid var(--line);
        border-bottom: 1px solid var(--line);
        margin: 8px 0 16px 0;
      }
      .fact-row {
        display: grid;
        grid-template-columns: 160px minmax(0, 1fr);
        gap: 18px;
        padding: 10px 0;
        border-bottom: 1px solid #e7ece9;
      }
      .fact-row:last-child {
        border-bottom: 0;
      }
      .fact-label {
        color: var(--muted);
        font-size: 13px;
        font-weight: 760;
      }
      .fact-value {
        color: var(--ink);
        font-size: 14px;
        line-height: 1.65;
      }
      .llm-parser-band {
        border-left: 4px solid var(--violet);
        padding: 10px 0 10px 14px;
      }
      .llm-parser-band h4 {
        margin: 0 0 6px 0;
      }
      .llm-parser-band p {
        margin: 5px 0;
        line-height: 1.6;
      }
      .query-timeline {
        border-top: 1px solid var(--line);
      }
      .query-row {
        display: grid;
        grid-template-columns: 42px minmax(0, 1.1fr) minmax(260px, 0.9fr);
        gap: 16px;
        align-items: start;
        padding: 14px 0;
        border-bottom: 1px solid var(--line);
      }
      .query-index {
        width: 30px;
        height: 30px;
        border-radius: 50%;
        border: 2px solid var(--teal);
        color: var(--teal);
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 780;
        font-size: 13px;
      }
      .query-main h4 {
        margin: 0 0 5px 0;
        font-size: 15px;
      }
      .query-main p,
      .query-llm p {
        margin: 0 0 6px 0;
        line-height: 1.55;
        color: var(--muted);
        font-size: 13px;
      }
      .query-llm {
        border-left: 3px solid #d8d0ef;
        padding-left: 12px;
      }
      .evidence-summary {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 18px;
        border-top: 1px solid var(--line);
        border-bottom: 1px solid var(--line);
        padding: 12px 0;
        margin-top: 12px;
      }
      .evidence-summary-item h4 {
        margin: 0 0 6px 0;
        font-size: 16px;
      }
      .evidence-summary-item p {
        margin: 0;
        line-height: 1.55;
        color: var(--muted);
        font-size: 13px;
      }
      .fusion-matrix {
        border-top: 1px solid var(--line);
      }
      .fusion-row {
        display: grid;
        grid-template-columns: minmax(220px, 0.95fr) minmax(220px, 1fr) minmax(220px, 1fr) minmax(190px, 0.9fr);
        gap: 16px;
        padding: 14px 0;
        border-bottom: 1px solid var(--line);
        align-items: start;
      }
      .fusion-issue h4 {
        margin: 6px 0 5px 0;
        font-size: 15px;
      }
      .fusion-issue p,
      .fusion-source span,
      .fusion-critic {
        display: block;
        color: var(--muted);
        line-height: 1.55;
        font-size: 13px;
      }
      .fusion-source {
        border-left: 3px solid #d7dfdb;
        padding-left: 12px;
      }
      .fusion-source.pubmed { border-left-color: #b8d0ec; }
      .fusion-source.pdf { border-left-color: #b8dbc8; }
      .fusion-source b {
        display: block;
        margin-bottom: 5px;
        color: var(--ink);
      }
      .fusion-note {
        border-left: 3px solid #d8d0ef;
        padding-left: 10px;
      }
      .warning-box {
        border: 0;
        border-left: 4px solid var(--amber);
        background: #fffaf0;
        border-radius: 0;
      }
      .pill {
        border-radius: 3px;
        padding: 4px 7px;
      }
      @media (max-width: 980px) {
        .io-strip, .flow-grid, .story-grid, .story-grid.two, .source-rail, .final-grid,
        .fact-row, .query-row, .evidence-summary, .fusion-row { grid-template-columns: 1fr; }
      }
    </style>
    """


def render_flow_animation(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    rows = board.get("board_rows", [])
    pubmed_count, pdf_count = total_raw_recall_counts(agent_output)
    query_count = len(agent_output.get("tasks", []))
    entity_count = len(agent_output.get("linked_entities", []))
    status = llm_status(board)
    llm_step = (
        f"DeepSeek {status.get('model', '')} 复用为 3 个逻辑 LLM agent。"
        if status.get("active")
        else "当前未启用 LLM，使用确定性规则 agent。"
    )
    html = f"""
    <div class="flow-wrap">
      <div class="flow-grid">
        <div class="flow-step"><b>1. 病例输入</b><span>自然语言病历、透析处方、化验和用药。</span></div>
        <div class="flow-step"><b>2. 事实结构化</b><span>抽取诊断、生命体征、透析参数、实验室指标。</span></div>
        <div class="flow-step"><b>3. 实体链接</b><span>链接到 PubMed 英文实体和 PDF 中文实体。当前 PubMed {entity_count} 个。</span></div>
        <div class="flow-step"><b>4. Query 规划</b><span>生成 {query_count} 个临床任务，而不是一个宽泛问题。</span></div>
        <div class="flow-step"><b>5. 双知识库检索</b><span>原始召回池：PubMed {pubmed_count} 条；说明书/指南 {pdf_count} 条。</span></div>
        <div class="flow-step"><b>6. LLM 融合审查</b><span>{safe_html(llm_step)}</span></div>
      </div>
    </div>
    """
    components.html(html, height=150, scrolling=False)


def render_header() -> None:
    st.markdown(
        """
        <div class="app-title">
          <h1>血液透析 Agentic Graph RAG 决策辅助原型</h1>
          <p>目标是展示病例如何形成 Query、如何在 PubMed 图谱与说明书/指南图谱中检索证据、以及两类异构知识如何融合成可复核的临床问题清单。</p>
        </div>
        <div class="io-strip">
          <div class="io-box">
            <strong>输入是什么</strong>
            <span>医生输入一段病例摘要或透析前资料。系统抽取诊断、透析参数、化验、血管通路、用药和临床关注点。</span>
          </div>
          <div class="io-box">
            <strong>输出是什么</strong>
            <span>输出不是医嘱，而是证据召回、风险提示、缺失信息、PubMed/PDF 来源对齐和不能下结论的边界。</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_metric_row(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    rows = board.get("board_rows", [])
    pubmed_edges, pdf_edges = total_raw_recall_counts(agent_output)
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("临床问题", len(rows))
    col2.metric("高风险问题", count_high_risk(board))
    col3.metric("Query 任务", len(agent_output.get("tasks", [])))
    col4.metric("PubMed 召回池", pubmed_edges)
    col5.metric("PDF/说明书召回池", pdf_edges)
    status = llm_status(board)
    col6.metric("LLM Agent", "启用" if status.get("active") else "未启用")


def render_input_panel(default_patient: str, default_demo: str) -> tuple[str, str, bool]:
    with st.sidebar:
        st.header("病例输入")
        preset = st.selectbox("选择示例", ["患者A：透析前评估", "Demo：ESRD + 房颤 + 高钾 + 贫血"], index=0)
        if st.button("载入示例", width="stretch"):
            if preset.startswith("患者A"):
                st.session_state.case_input = default_patient
                st.session_state.active_case_text = default_patient
                st.session_state.active_case_id = "patientA"
            else:
                st.session_state.case_input = default_demo
                st.session_state.active_case_text = default_demo
                st.session_state.active_case_id = "demo"
            st.session_state.force_dynamic_run = False
        st.caption("也可以直接粘贴新的病例文本，然后点击运行。")
        st.divider()
        st.markdown("**DeepSeek LLM 设置**")
        st.caption(
            "在项目根目录 .env 中填写 DEEPSEEK_API_KEY 后重启应用即可启用。"
            "默认 DEEPSEEK_BASE_URL=https://api.deepseek.com，模型固定为 deepseek-v4-pro。"
        )
        st.caption("不要把 API key 写进脚本；.gitignore 已忽略 .env。")
        st.divider()
        st.markdown("**部署说明**")
        st.caption("Streamlit Cloud 主文件选择 18_streamlit_app.py。数据 CSV 和 agent 脚本需要和 app 放在同一目录。")

    if "case_input" not in st.session_state:
        st.session_state.case_input = default_patient
    if "active_case_text" not in st.session_state:
        st.session_state.active_case_text = st.session_state.case_input
    if "active_case_id" not in st.session_state:
        st.session_state.active_case_id = "patientA"
    if "force_dynamic_run" not in st.session_state:
        st.session_state.force_dynamic_run = False

    st.subheader("1. 输入病例")
    st.text_area("病例文本", key="case_input", height=260, label_visibility="collapsed")
    run_col, reset_col, note_col = st.columns([0.18, 0.18, 0.64])
    with run_col:
        if st.button("运行 Agentic Graph RAG", type="primary", width="stretch"):
            st.session_state.active_case_text = st.session_state.case_input
            st.session_state.active_case_id = "custom"
            st.session_state.force_dynamic_run = True
    with reset_col:
        if st.button("恢复患者A", width="stretch"):
            st.session_state.case_input = default_patient
            st.session_state.active_case_text = default_patient
            st.session_state.active_case_id = "patientA"
            st.session_state.force_dynamic_run = False
            st.rerun()
    with note_col:
        st.caption("运行后会重新结构化病例、生成 Query、召回 PubMed/PDF 证据并融合输出。")
    return (
        st.session_state.active_case_text,
        st.session_state.active_case_id,
        st.session_state.force_dynamic_run,
    )


def render_query_tab(agent_output: dict[str, Any]) -> None:
    patient = agent_output.get("patient", {})
    labs = patient.get("labs", {})
    dialysis = patient.get("dialysis_status", {})
    meds = patient.get("medications", [])
    diagnoses = patient.get("diagnoses", [])
    entities = agent_output.get("linked_entities", [])
    pdf_entities = agent_output.get("pdf_result", {}).get("linked_entities", [])

    st.subheader("病例如何形成 Query")
    left, right = st.columns([0.45, 0.55])
    with left:
        st.markdown("**结构化病例事实**")
        st.dataframe(
            pd.DataFrame(
                [
                    {"类别": "诊断", "内容": "；".join(diagnoses) or "未提取"},
                    {"类别": "实验室", "内容": "；".join(f"{k}: {v}" for k, v in labs.items()) or "未提取"},
                    {"类别": "透析状态", "内容": "；".join(f"{k}: {v}" for k, v in dialysis.items()) or "未提取"},
                    {
                        "类别": "用药",
                        "内容": "；".join(
                            " ".join(str(m.get(k, "")) for k in ["name", "dose", "route"]).strip() for m in meds
                        )
                        or "未提取",
                    },
                ]
            ),
            width="stretch",
            hide_index=True,
        )
    with right:
        st.markdown("**实体链接结果**")
        e1, e2 = st.tabs(["PubMed 实体", "PDF/说明书实体"])
        with e1:
            st.dataframe(pd.DataFrame(entities), width="stretch", hide_index=True, height=260)
        with e2:
            st.dataframe(pd.DataFrame(pdf_entities), width="stretch", hide_index=True, height=260)

    st.markdown("**Query 规划：由一个病例拆成多个可检索临床任务**")
    tasks = []
    for task in agent_output.get("tasks", []):
        tasks.append(
            {
                "任务": task.get("title", task.get("task_id", "")),
                "Query": task.get("question", ""),
                "焦点实体": "；".join(task.get("available_focus_entities") or task.get("focus_entities", [])),
                "允许关系": "；".join(task.get("predicates", [])),
            }
        )
    st.dataframe(pd.DataFrame(tasks), width="stretch", hide_index=True, height=300)


def render_fusion_tab(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    st.subheader("两种多源异构知识库如何融合")
    col1, col2 = st.columns([0.56, 0.44])
    with col1:
        st.plotly_chart(make_sankey(agent_output, board), width="stretch")
    with col2:
        st.markdown(
            """
            <div class="warning-box">
              <b>融合逻辑</b><br>
              PubMed 图谱主要给出人群层面的风险、预后、相关性和治疗关系。说明书/指南图谱主要补充用药安全、监测要求、适应证、禁忌和本地规范入口。
              两路证据不会被混成一个“自动医嘱”：Evidence Critic 会保留来源差异，并把剂量、禁忌、透析处方调整这类问题降级为需要人工复核。
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        review_rows = []
        reviews = review_map(agent_output)
        for row in board.get("board_rows", []):
            review = reviews.get(row.get("task_id", ""), {})
            review_rows.append(
                {
                    "问题": row.get("clinical_issue", ""),
                    "PubMed": row.get("pubmed_edge_count", 0),
                    "PDF/说明书": row.get("pdf_evidence_count", 0),
                    "证据强度": review.get("evidence_strength", "pdf_augmented"),
                    "风险": row.get("risk_level", ""),
                }
            )
        st.dataframe(pd.DataFrame(review_rows), width="stretch", hide_index=True)

    selected = st.selectbox("选择一个问题查看融合证据", issue_options(board), key="fusion_issue")
    row = issue_by_title(board, selected)
    pubmed_items = [item for item in row.get("top_evidence", []) if "PubMed" in str(item.get("source", ""))]
    pdf_items = [item for item in row.get("top_evidence", []) if item not in pubmed_items]
    left, right = st.columns(2)
    with left:
        st.markdown("**PubMed 图谱证据**")
        if pubmed_items:
            for item in pubmed_items:
                st.markdown(f"- **{item.get('triple','')}**  \n  <span class='muted'>{compact(item.get('snippet',''), 220)}</span>", unsafe_allow_html=True)
        else:
            st.caption("该问题没有 PubMed 直接可展示证据。")
    with right:
        st.markdown("**说明书/指南图谱证据**")
        if pdf_items:
            for item in pdf_items:
                st.markdown(f"- **{item.get('triple','')}**  \n  <span class='muted'>{compact(item.get('snippet',''), 220)}</span>", unsafe_allow_html=True)
        else:
            st.caption("该问题没有 PDF/说明书直接可展示证据。")


def render_graph_tab(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    st.subheader("PubMed 图谱与说明书/指南图谱")
    graph_tables = load_graph_tables()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("PubMed 节点", len(graph_tables["pubmed_nodes"]))
    m2.metric("PubMed 主图边", len(graph_tables["pubmed_edges"]))
    m3.metric("PDF 节点", len(graph_tables["pdf_nodes"]))
    m4.metric("PDF 主图边", len(graph_tables["pdf_edges"]))

    overview, issue_view = st.tabs(["全库概览", "按临床问题查看"])
    with overview:
        left, right = st.columns(2)
        with left:
            st.plotly_chart(
                global_subgraph_figure(graph_tables["pubmed_nodes"], graph_tables["pubmed_edges"], "PubMed"),
                width="stretch",
            )
        with right:
            st.plotly_chart(
                global_subgraph_figure(graph_tables["pdf_nodes"], graph_tables["pdf_edges"], "PDF/说明书"),
                width="stretch",
            )
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**PubMed 高频实体**")
            st.dataframe(
                graph_tables["pubmed_nodes"]
                .sort_values("degree", ascending=False)
                .head(12)[["entity_name", "entity_type", "degree", "core_edge_count", "supporting_edge_count"]],
                width="stretch",
                hide_index=True,
            )
        with c2:
            st.markdown("**PDF/说明书高频实体**")
            st.dataframe(
                graph_tables["pdf_nodes"]
                .sort_values("degree", ascending=False)
                .head(12)[["entity_name", "entity_type", "degree", "core_degree", "supporting_degree"]],
                width="stretch",
                hide_index=True,
            )

    with issue_view:
        selected = st.selectbox("选择临床问题", issue_options(board), key="graph_issue")
        row = issue_by_title(board, selected)
        task_id = row.get("task_id", "")
        pubmed_rows = graph_rows_for_task(agent_output, task_id, "PubMed")
        pdf_rows = graph_rows_for_task(agent_output, task_id, "PDF")
        left, right = st.columns(2)
        with left:
            st.plotly_chart(rows_to_network_figure(pubmed_rows, f"PubMed 子图：{selected}", "PubMed"), width="stretch")
        with right:
            st.plotly_chart(rows_to_network_figure(pdf_rows, f"PDF/说明书子图：{selected}", "PDF"), width="stretch")
        st.markdown("**Top evidence 三元组融合图**")
        st.plotly_chart(triples_to_network_figure(row), width="stretch")


def render_decision_tab(board: dict[str, Any]) -> None:
    st.subheader("最终输出：Clinical Decision Board")
    st.dataframe(board_dataframe(board), width="stretch", hide_index=True, height=360)

    selected = st.selectbox("查看问题详情", issue_options(board), key="decision_issue")
    row = issue_by_title(board, selected)
    risk_class = "pill-red" if row.get("risk_level") == "高" else "pill-amber"
    st.markdown(
        f"""
        <div class="issue-card">
          <div class="pill-row">
            <span class="pill {risk_class}">风险 {row.get('risk_level', '')}</span>
            <span class="pill pill-blue">PubMed {row.get('pubmed_edge_count', 0)}</span>
            <span class="pill pill-green">PDF/说明书 {row.get('pdf_evidence_count', 0)}</span>
          </div>
          <h3>{row.get('clinical_issue', '')}</h3>
          <p><b>患者事实：</b>{row.get('patient_fact', '')}</p>
          <p><b>Agent 判断：</b>{row.get('agent_judgment', '')}</p>
          <p><b>缺失信息：</b>{row.get('missing_information', '')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.dataframe(top_evidence_dataframe(row), width="stretch", hide_index=True, height=280)
    st.plotly_chart(triples_to_network_figure(row, height=360), width="stretch")

    st.markdown("**使用边界**")
    for item in board.get("usage_constraints", []):
        st.markdown(f"- {item}")


def render_overview(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    st.subheader("2. Agentic Graph RAG 流程总览")
    render_flow_animation(agent_output, board)
    render_metric_row(agent_output, board)
    summary = recall_summary(agent_output, board)
    status = llm_status(board)
    agent_names = "；".join(item.get("name", "") for item in status.get("logical_agents", []))
    llm_box = (
        f"<b>LLM 增强：</b>已启用 {safe_html(status.get('provider', ''))} / "
        f"{safe_html(status.get('model', ''))}。一个模型被复用为三个逻辑 agent：{safe_html(agent_names)}。"
        if status.get("active")
        else "<b>LLM 增强：</b>当前未启用，页面展示确定性规则 agent + Graph RAG 结果。"
    )
    st.markdown(
        f"""
        <div class="warning-box">
          <b>召回诊断：</b>当前病例原始召回池为 PubMed {summary["raw_pubmed"]} 条、PDF/说明书 {summary["raw_pdf"]} 条。
          Board 进一步精选为 PubMed {summary["selected_pubmed"]} 条、PDF/说明书 {summary["selected_pdf"]} 条，并在决策行中展示代表证据。
          因此界面现在同时展示“召回池”和“精选证据”，避免把精选后的少量 top evidence 误读为低召回。
          <br>{llm_box}
        </div>
        """,
        unsafe_allow_html=True,
    )

    high_rows = [row for row in board.get("board_rows", []) if row.get("risk_level") == "高"]
    if high_rows:
        st.markdown("**当前需要优先复核的问题**")
        for row in high_rows:
            st.markdown(
                f"""
                <div class="issue-card">
                  <div class="pill-row">
                    <span class="pill pill-red">高风险</span>
                    <span class="pill pill-blue">PubMed {row.get('pubmed_edge_count', 0)}</span>
                    <span class="pill pill-green">PDF/说明书 {row.get('pdf_evidence_count', 0)}</span>
                  </div>
                  <h3>{row.get('clinical_issue', '')}</h3>
                  <p><b>患者事实：</b>{row.get('patient_fact', '')}</p>
                  <p><b>判断边界：</b>{row.get('agent_judgment', '')}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("当前 Board 未标记高风险问题。")


def safe_html(value: Any) -> str:
    return escape(str(value or ""), quote=True)


def render_stage(kicker: str, title: str, desc: str) -> None:
    st.markdown(
        f"""
        <div class="stage-head">
          <div>
            <span class="stage-kicker">{safe_html(kicker)}</span>
            <h2 class="stage-title">{safe_html(title)}</h2>
            <p class="stage-desc">{safe_html(desc)}</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def html_pills(items: list[str], css_class: str = "") -> str:
    return "".join(f'<span class="pill {css_class}">{safe_html(item)}</span>' for item in items if item)


def patient_fact_cards(agent_output: dict[str, Any]) -> list[dict[str, str]]:
    patient = agent_output.get("patient", {})
    labs = patient.get("labs", {})
    dialysis = patient.get("dialysis_status", {})
    diagnoses = patient.get("diagnoses", [])
    meds = patient.get("medications", [])
    return [
        {"title": "诊断背景", "body": "；".join(diagnoses) or "未提取诊断"},
        {"title": "关键化验", "body": "；".join(f"{k} {v}" for k, v in labs.items()) or "未提取化验"},
        {"title": "透析状态", "body": "；".join(f"{k} {v}" for k, v in dialysis.items()) or "未提取透析参数"},
        {
            "title": "用药/处方",
            "body": "；".join(
                " ".join(str(m.get(k, "")) for k in ["name", "dose", "route"]).strip() for m in meds
            )
            or "未提取用药",
        },
    ]


def render_case_to_query_story(agent_output: dict[str, Any]) -> None:
    render_stage(
        "STEP 1-2",
        "病例先被结构化，再变成可检索的临床问题",
        "系统先抽取事实、链接实体，再按血液透析场景拆成 6 个可追踪 Query；启用 LLM 时，DeepSeek 只增强病例复核和 Query 表达。",
    )
    cards = patient_fact_cards(agent_output)
    st.markdown(
        '<div class="fact-matrix">'
        + "".join(
            f"""
            <div class="fact-row">
              <div class="fact-label">{safe_html(card["title"])}</div>
              <div class="fact-value">{safe_html(card["body"])}</div>
            </div>
            """
            for card in cards
        )
        + "</div>",
        unsafe_allow_html=True,
    )

    case_parser = agent_output.get("llm_enrichment", {}).get("case_parser", {})
    if case_parser.get("summary"):
        facts = case_parser.get("key_facts", [])
        uncertain = case_parser.get("missing_or_uncertain", [])
        st.markdown(
            f"""
            <div class="fact-matrix llm-parser-band">
              <div class="pill-row"><span class="pill pill-violet">LLM Clinical Parser</span></div>
              <h4>DeepSeek 病例复核摘要</h4>
              <p>{safe_html(case_parser.get("summary", ""))}</p>
              <p class="muted"><b>关键事实：</b>{safe_html("；".join(str(x) for x in facts[:6]))}</p>
              <p class="muted"><b>不确定/缺失：</b>{safe_html("；".join(str(x) for x in uncertain[:6]))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    pubmed_entities = agent_output.get("linked_entities", [])[:14]
    pdf_entities = agent_output.get("pdf_result", {}).get("linked_entities", [])[:14]
    left, right = st.columns(2)
    with left:
        st.markdown(
            f"""
            <div class="source-panel pubmed">
              <h3>PubMed 实体链接</h3>
              <p>英文文献图谱侧重疾病、风险、预后、治疗和实验室指标之间的人群级关系。</p>
              <div class="pill-row">{html_pills([e.get("entity_name", "") for e in pubmed_entities], "pill-blue")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            f"""
            <div class="source-panel pdf">
              <h3>说明书/指南实体链接</h3>
              <p>中文 PDF 图谱侧重药品说明书、指南共识、监测要求、适应证和用药安全。</p>
              <div class="pill-row">{html_pills([e.get("entity_name", "") for e in pdf_entities], "pill-green")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    task_cards = []
    for idx, task in enumerate(agent_output.get("tasks", []), start=1):
        focus = task.get("available_focus_entities") or task.get("focus_entities", [])
        llm_query = task.get("llm_query", "")
        llm_terms = task.get("llm_query_terms", [])
        llm_block = (
            f"<p><b>LLM Query：</b>{safe_html(llm_query)}</p>"
            f"<div class=\"pill-row\">{html_pills([compact(str(x), 24) for x in llm_terms[:6]], 'pill-violet')}</div>"
            if llm_query
            else ""
        )
        task_cards.append(
            f"""
            <div class="query-row">
              <div class="query-index">{idx}</div>
              <div class="query-main">
                <h4>{safe_html(task.get("title", task.get("task_id", "")))}</h4>
                <p><b>规则 Query：</b>{safe_html(task.get("question", ""))}</p>
                <div class="pill-row">{html_pills([compact(x, 26) for x in focus[:6]], "pill-blue")}</div>
              </div>
              <div class="query-llm">{llm_block}</div>
            </div>
            """
        )
    st.markdown(
        "<h3 style='margin-top:18px'>生成的 Query 任务</h3>"
        + '<div class="query-timeline">'
        + "".join(task_cards)
        + "</div>",
        unsafe_allow_html=True,
    )


def render_evidence_story(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    render_stage(
        "STEP 3-4",
        "两套知识库并行检索，再被融合成一条证据流",
        "PubMed 和说明书/指南先分路召回，再由规则 Critic 和可选 LLM Fusion Critic 合并、降级和标注安全边界。",
    )
    st.plotly_chart(make_sankey(agent_output, board), width="stretch")

    rows = board.get("board_rows", [])
    summary = recall_summary(agent_output, board)
    high_risk = count_high_risk(board)
    critic_title = "LLM Fusion Critic" if llm_is_active(board) else "规则 Critic"
    critic_desc = (
        "DeepSeek 对代表证据做重排和解释，但不能新增证据或直接生成医嘱。"
        if llm_is_active(board)
        else "当前使用确定性证据过滤和安全规则，未调用外部 LLM。"
    )
    st.markdown(
        f"""
        <div class="evidence-summary">
          <div class="evidence-summary-item">
            <div class="pill-row"><span class="pill pill-blue">PubMed</span></div>
            <h4>{summary["raw_pubmed"]} 条原始召回边</h4>
            <p>Board 精选保留 {summary["selected_pubmed"]} 条用于展示和判断，避免把宽泛相关证据当作强结论。</p>
          </div>
          <div class="evidence-summary-item">
            <div class="pill-row"><span class="pill pill-green">说明书/指南</span></div>
            <h4>{summary["raw_pdf"]} 条原始召回证据</h4>
            <p>Board 精选保留 {summary["selected_pdf"]} 条，重点补充用药安全、监测需求和指南/说明书依据。</p>
          </div>
          <div class="evidence-summary-item">
            <div class="pill-row"><span class="pill pill-red">Critic</span></div>
            <h4>{safe_html(critic_title)}：{high_risk} 个优先复核问题</h4>
            <p>{safe_html(critic_desc)}最终决策区展示 {summary["top_evidence"]} 条代表证据；更多证据进入下方图谱和问题级召回池。</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def evidence_pair_for_row(row: dict[str, Any]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    pubmed_item = None
    pdf_item = None
    for item in row.get("top_evidence", []):
        if "PubMed" in str(item.get("source", "")) and pubmed_item is None:
            pubmed_item = item
        elif pdf_item is None:
            pdf_item = item
    return pubmed_item, pdf_item


def render_fusion_cards(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    st.markdown("<h3>每个临床问题如何融合两路证据</h3>", unsafe_allow_html=True)
    rows_html = []
    for row in board.get("board_rows", []):
        raw_pubmed_count, raw_pdf_count = raw_recall_counts(agent_output, row.get("task_id", ""))
        pubmed_item, pdf_item = evidence_pair_for_row(row)
        risk_class = "pill-red" if row.get("risk_level") == "高" else "pill-amber"
        pubmed_text = pubmed_item.get("triple", "未召回直接 PubMed 证据") if pubmed_item else "未召回直接 PubMed 证据"
        pdf_text = pdf_item.get("triple", "未召回直接 PDF/说明书证据") if pdf_item else "未召回直接 PDF/说明书证据"
        llm_line = ""
        if row.get("llm_judgment"):
            llm_line = f"<div class=\"fusion-note\"><b>LLM：</b>{safe_html(compact(row.get('llm_judgment', ''), 150))}</div>"
        rows_html.append(
            f"""
            <div class="fusion-row">
              <div class="fusion-issue">
                <span class="pill {risk_class}">风险 {safe_html(row.get("risk_level", ""))}</span>
                <h4>{safe_html(row.get("clinical_issue", ""))}</h4>
                <p>{safe_html(row.get("patient_fact", ""))}</p>
              </div>
              <div class="fusion-source pubmed">
                <b>PubMed {safe_html(raw_pubmed_count)}</b>
                <span>{safe_html(compact(pubmed_text, 130))}</span>
              </div>
              <div class="fusion-source pdf">
                <b>说明书/指南 {safe_html(raw_pdf_count)}</b>
                <span>{safe_html(compact(pdf_text, 130))}</span>
              </div>
              <div class="fusion-critic">{llm_line or "规则 Critic：保留来源边界与缺失信息"}</div>
            </div>
            """
        )
    st.markdown('<div class="fusion-matrix">' + "".join(rows_html) + "</div>", unsafe_allow_html=True)


def render_graph_story(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    render_stage(
        "STEP 5",
        "把 PubMed 图谱和说明书图谱同时摆出来",
        "先看两套知识库的整体结构，再自动聚焦到当前最高风险问题，避免让全图直接变成密集节点团。",
    )
    graph_tables = load_graph_tables()
    g1, g2, g3, g4 = st.columns(4)
    g1.metric("PubMed 节点", len(graph_tables["pubmed_nodes"]))
    g2.metric("PubMed 边", len(graph_tables["pubmed_edges"]))
    g3.metric("PDF 节点", len(graph_tables["pdf_nodes"]))
    g4.metric("PDF 边", len(graph_tables["pdf_edges"]))

    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            global_subgraph_figure(graph_tables["pubmed_nodes"], graph_tables["pubmed_edges"], "PubMed", height=390),
            width="stretch",
        )
    with right:
        st.plotly_chart(
            global_subgraph_figure(graph_tables["pdf_nodes"], graph_tables["pdf_edges"], "PDF/说明书", height=390),
            width="stretch",
        )

    focus_row = focus_row_for_graph(agent_output, board)
    st.markdown(
        f"""
        <div class="warning-box">
          当前自动聚焦：<b>{safe_html(focus_row.get("clinical_issue", ""))}</b>。
          这里优先选择 PubMed 与说明书/指南两边都有证据的问题，先展示系统的双源召回能力；高风险但 PubMed 证据不足的问题会在最终输出中单独标出。
        </div>
        """,
        unsafe_allow_html=True,
    )
    pubmed_rows = graph_rows_for_task(agent_output, focus_row.get("task_id", ""), "PubMed", limit=18)
    pdf_rows = graph_rows_for_task(agent_output, focus_row.get("task_id", ""), "PDF", limit=18)
    left, right = st.columns(2)
    with left:
        st.plotly_chart(
            rows_to_network_figure(pubmed_rows, f"PubMed 子图：{focus_row.get('clinical_issue', '')}", "PubMed", height=390, limit=18),
            width="stretch",
        )
    with right:
        st.plotly_chart(
            rows_to_network_figure(pdf_rows, f"PDF/说明书子图：{focus_row.get('clinical_issue', '')}", "PDF", height=390, limit=18),
            width="stretch",
        )


def render_final_story(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    render_stage(
        "OUTPUT",
        "最终输出是可复核的临床问题清单",
        "每一行都保留患者事实、风险级别、两类来源数量、缺失信息和不能直接下医嘱的判断边界。",
    )
    cards = []
    for row in board.get("board_rows", []):
        raw_pubmed_count, raw_pdf_count = raw_recall_counts(agent_output, row.get("task_id", ""))
        expanded_items = row.get("top_evidence", [])
        risk_class = "high" if row.get("risk_level") == "高" else "mid"
        risk_pill = "pill-red" if row.get("risk_level") == "高" else "pill-amber"
        evidence_text = "；".join(compact(item.get("triple", ""), 80) for item in expanded_items[:4]) or "未召回可展示证据"
        llm_judgment = row.get("llm_judgment", "")
        llm_logic = row.get("llm_evidence_logic_steps", [])
        llm_html = ""
        if llm_judgment:
            llm_html = (
                f"<p><b>LLM增强判断：</b>{safe_html(llm_judgment)}</p>"
                f"<p class=\"muted\"><b>LLM证据审查：</b>{safe_html('；'.join(str(x) for x in llm_logic[:3]))}</p>"
            )
        cards.append(
            f"""
            <div class="final-card {risk_class}">
              <div class="pill-row">
                <span class="pill {risk_pill}">风险 {safe_html(row.get("risk_level", ""))}</span>
                <span class="pill pill-blue">PubMed召回 {safe_html(raw_pubmed_count)}</span>
                <span class="pill pill-green">PDF召回 {safe_html(raw_pdf_count)}</span>
                <span class="pill pill-violet">精选 {safe_html(row.get("pubmed_edge_count", 0))}+{safe_html(row.get("pdf_evidence_count", 0))}</span>
              </div>
              <h3>{safe_html(row.get("clinical_issue", ""))}</h3>
              <p><b>患者事实：</b>{safe_html(row.get("patient_fact", ""))}</p>
              <p><b>规则Agent判断：</b>{safe_html(row.get("agent_judgment", ""))}</p>
              {llm_html}
              <p><b>缺失信息：</b>{safe_html(row.get("missing_information", ""))}</p>
              <p class="muted"><b>代表证据：</b>{safe_html(evidence_text)}</p>
            </div>
            """
        )
    st.markdown('<div class="final-grid">' + "".join(cards) + "</div>", unsafe_allow_html=True)
    st.markdown("<h3 style='margin-top:18px'>使用边界</h3>", unsafe_allow_html=True)
    st.markdown(
        '<div class="warning-box">'
        + "<br>".join(f"· {safe_html(item)}" for item in board.get("usage_constraints", []))
        + "</div>",
        unsafe_allow_html=True,
    )


def render_single_page_story(agent_output: dict[str, Any], board: dict[str, Any]) -> None:
    render_overview(agent_output, board)
    st.markdown('<div class="stage">', unsafe_allow_html=True)
    render_case_to_query_story(agent_output)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown('<div class="stage">', unsafe_allow_html=True)
    render_evidence_story(agent_output, board)
    render_fusion_cards(agent_output, board)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown('<div class="stage">', unsafe_allow_html=True)
    render_graph_story(agent_output, board)
    st.markdown("</div>", unsafe_allow_html=True)
    st.markdown('<div class="stage">', unsafe_allow_html=True)
    render_final_story(agent_output, board)
    st.markdown("</div>", unsafe_allow_html=True)


def main() -> None:
    st.set_page_config(
        page_title="Agentic Graph RAG for Hemodialysis",
        page_icon="AG",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(css(), unsafe_allow_html=True)
    render_header()

    default_patient = load_text_file(str(PATIENT_A_FILE))
    default_demo = load_text_file(str(DEMO_FILE))
    active_text, active_case_id, force_dynamic = render_input_panel(default_patient, default_demo)

    with st.spinner("正在运行 Agentic Graph RAG：病例结构化、Query 规划、双图谱检索、证据融合..."):
        result, result_mode = resolve_result(active_text, active_case_id, force_dynamic)
    agent_output = result["agent_output"]
    board = result["board"]
    if result_mode == "precomputed":
        st.caption("当前展示预计算结果，页面加载更快；粘贴新病例并点击运行会实时执行完整 Agentic Graph RAG。")
    else:
        st.caption("当前结果由输入病例实时运行生成。")

    render_single_page_story(agent_output, board)


if __name__ == "__main__":
    main()

