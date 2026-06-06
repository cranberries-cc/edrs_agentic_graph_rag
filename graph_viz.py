"""学术版双图谱可视化（阶段 26）：整图点云 + 按临床问题高亮检索子图。

边界：
- 只服务 20_streamlit_app.py 展示层；本模块只读既有图谱产物，不碰后端 agent/数据。
- 图谱来自 09_curated_pubmed_graph_*（PubMed）与 13_pdf_graph_*（说明书/指南）。
- 依赖第三方 networkx（布局）与 plotly（渲染），必须用 D:\\Anaconda3\\python.exe。

核心思路：对每套完整图谱预算一次稳定布局（spring_layout，固定 seed），所有节点画成
淡灰点云；某个临床问题的召回边（retrieval.by_task / pdf_result.by_task）按
source_key/target_key 对齐到同一坐标系，高亮成彩色子图——一眼看出“从大图里检索出这一簇”。
"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Iterable

import networkx as nx
import plotly.graph_objects as go

BASE_DIR = Path(__file__).resolve().parent

PUBMED_NODES = BASE_DIR / "09_curated_pubmed_graph_nodes_esrd.csv"
PUBMED_EDGES = BASE_DIR / "09_curated_pubmed_graph_edges_esrd.csv"
PDF_NODES = BASE_DIR / "13_pdf_graph_nodes.csv"
PDF_EDGES = BASE_DIR / "13_pdf_graph_edges.csv"

PUBMED_COLOR = "#1769c0"   # PubMed 文献图谱
PDF_COLOR = "#0d9488"      # 说明书 / 指南图谱
DIM_NODE = "#dbe2ea"       # 背景点云
INK = "#1b2733"
SUB = "#5b6b7a"


def _files(which: str):
    return (PUBMED_NODES, PUBMED_EDGES) if which == "pubmed" else (PDF_NODES, PDF_EDGES)


def color_of(which: str) -> str:
    return PUBMED_COLOR if which == "pubmed" else PDF_COLOR


def _read_csv(path: Path) -> list[dict[str, str]]:
    # utf-8-sig 去掉 CSV 头部 BOM，列名才是干净的 entity_key/source_key 等。
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_graph(which: str):
    nodes_path, edges_path = _files(which)
    nodes = _read_csv(nodes_path)
    edges = _read_csv(edges_path)
    nodes_by_key: dict[str, dict[str, str]] = {}
    for n in nodes:
        key = (n.get("entity_key") or "").strip()
        if key:
            nodes_by_key[key] = n
    G = nx.Graph()
    G.add_nodes_from(nodes_by_key.keys())
    for e in edges:
        sk = (e.get("source_key") or "").strip()
        tk = (e.get("target_key") or "").strip()
        if sk in nodes_by_key and tk in nodes_by_key and sk != tk:
            G.add_edge(sk, tk)
    return nodes_by_key, G


def compute_layout(which: str, seed: int = 7):
    """返回 (nodes_by_key, pos)；pos: {entity_key: [x, y]}。纯函数，便于上层缓存。"""
    nodes_by_key, G = load_graph(which)
    raw = nx.spring_layout(G, seed=seed, iterations=60)
    pos = {k: [float(v[0]), float(v[1])] for k, v in raw.items()}
    return nodes_by_key, pos


def subgraph_keys(retrieval_rows: Iterable[dict[str, Any]]):
    """从一个临床问题的召回边，取高亮节点 key 集合与边 (a, b) 列表。"""
    node_keys: set[str] = set()
    edge_pairs: list[tuple[str, str]] = []
    for r in retrieval_rows or []:
        sk = str(r.get("source_key") or "").strip()
        tk = str(r.get("target_key") or "").strip()
        if sk:
            node_keys.add(sk)
        if tk:
            node_keys.add(tk)
        if sk and tk:
            edge_pairs.append((sk, tk))
    return node_keys, edge_pairs


def build_figure(which, nodes_by_key, pos, hi_nodes, hi_edges, focus_names=None, title=""):
    """整图点云 + 高亮检索子图，返回学术风格 plotly Figure。"""
    focus = {str(x).strip().lower() for x in (focus_names or [])}
    color = color_of(which)

    # 背景：完整图谱所有节点（不画背景边，避免毛线团）
    bg = go.Scatter(
        x=[p[0] for p in pos.values()],
        y=[p[1] for p in pos.values()],
        mode="markers",
        marker=dict(size=4, color=DIM_NODE),
        hoverinfo="skip", showlegend=False,
    )

    # 高亮子图的边
    ex: list = []
    ey: list = []
    for a, b in hi_edges:
        if a in pos and b in pos:
            ex += [pos[a][0], pos[b][0], None]
            ey += [pos[a][1], pos[b][1], None]
    edge_tr = go.Scatter(
        x=ex, y=ey, mode="lines",
        line=dict(width=1.5, color=color), opacity=0.6,
        hoverinfo="skip", showlegend=False,
    )

    # 高亮子图的节点（焦点实体更大并带标签，其余 hover 显示）
    hx: list = []
    hy: list = []
    text: list = []
    hover: list = []
    sizes: list = []
    for k in hi_nodes:
        if k not in pos:
            continue
        node = nodes_by_key.get(k, {})
        name = node.get("entity_name", k)
        x, y = pos[k]
        hx.append(x); hy.append(y)
        is_focus = name.strip().lower() in focus
        sizes.append(15 if is_focus else 9)
        text.append(name if is_focus else "")
        hover.append(f"{name}<br>{node.get('entity_type', '')}　degree {node.get('degree', '')}")
    node_tr = go.Scatter(
        x=hx, y=hy, mode="markers+text",
        text=text, textposition="top center",
        textfont=dict(size=10, color=INK),
        marker=dict(size=sizes, color=color, line=dict(width=1.3, color="white")),
        hovertext=hover, hoverinfo="text", showlegend=False,
    )

    fig = go.Figure([bg, edge_tr, node_tr])
    fig.update_layout(
        title=dict(text=title, font=dict(size=13, color=SUB), x=0.01, xanchor="left"),
        paper_bgcolor="white", plot_bgcolor="white",
        margin=dict(l=8, r=8, t=34, b=8),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False, scaleanchor="x", scaleratio=1),
        height=500, showlegend=False,
        hoverlabel=dict(bgcolor="white", font=dict(color=INK)),
        dragmode="pan",
    )
    return fig
