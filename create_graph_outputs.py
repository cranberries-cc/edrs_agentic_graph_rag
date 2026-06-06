from __future__ import annotations

import csv
import html
import json
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET


NODES_FILE = Path("07_pubmed_graph_nodes_esrd.csv")
EDGES_FILE = Path("07_pubmed_graph_edges_esrd.csv")
CONTEXT_FILE = Path("07_pubmed_context_evidence_pool_esrd.csv")

OUTPUT_HTML = Path("08_pubmed_graph_explorer.html")
OUTPUT_GRAPHML = Path("08_pubmed_esrd.graphml")
OUTPUT_CYPHER = Path("08_neo4j_import.cypher")
OUTPUT_REPORT = Path("08_graph_build_summary.md")


TYPE_COLORS = {
    "Disease": "#d15a48",
    "Drug_Chemical": "#188f83",
    "Procedure_Treatment": "#3c73c2",
    "Biomarker_LabIndicator": "#8a61b5",
    "Outcome": "#5f6f7f",
    "RiskFactor_Exposure": "#c77b2b",
    "Biological_Process": "#718b3f",
}

PREDICATE_COLORS = {
    "TREATS": "#1f9d55",
    "IMPROVES": "#41a36d",
    "REDUCES": "#178f96",
    "INCREASES_RISK_OF": "#c3423f",
    "DECREASES_RISK_OF": "#237a5a",
    "ASSOCIATED_WITH": "#8a8f98",
    "PREDICTS": "#7a5ab4",
    "BIOMARKER_OF": "#9c5aa6",
    "CAUSES": "#d46a36",
    "CONTRIBUTES_TO": "#ba7a2f",
    "REGULATES": "#6d8f3f",
    "COMPLICATES": "#b94747",
    "PREVENTS": "#277c5b",
    "REQUIRES": "#326fc1",
    "COMPARED_WITH": "#6f7782",
}

SOFT_PREDICATES = {"ASSOCIATED_WITH", "COMPARED_WITH"}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")


def as_float(value: str) -> float:
    return float(value)


def as_int(value: str) -> int:
    return int(float(value))


def visible_label(name: str, limit: int = 38) -> str:
    cleaned = " ".join(name.strip().split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "..."


def build_browser_payload(nodes: list[dict[str, str]], edges: list[dict[str, str]]) -> dict[str, object]:
    node_payload = []
    for row in nodes:
        degree = as_int(row["degree"])
        weighted_degree = as_float(row["weighted_degree"])
        node_payload.append(
            {
                "id": row["node_id"],
                "key": row["entity_key"],
                "label": visible_label(row["entity_name"]),
                "fullLabel": row["entity_name"],
                "type": row["entity_type"],
                "degree": degree,
                "weightedDegree": weighted_degree,
                "coreEdgeCount": as_int(row["core_edge_count"]),
                "supportingEdgeCount": as_int(row["supporting_edge_count"]),
                "color": TYPE_COLORS.get(row["entity_type"], "#6f7782"),
                "size": round(18 + min(28, weighted_degree ** 0.5 * 2.3), 2),
            }
        )

    edge_payload = []
    for row in edges:
        predicate = row["predicate"]
        tier = row["graph_tier"]
        weight = as_float(row["graph_weight"])
        edge_payload.append(
            {
                "id": row["edge_id"],
                "source": row["source_id"],
                "target": row["target_id"],
                "sourceName": row["source_name"],
                "targetName": row["target_name"],
                "predicate": predicate,
                "tier": tier,
                "weight": weight,
                "pmidCount": as_int(row["pmid_count"]),
                "mentionCount": as_int(row["mention_count"]),
                "meanConfidence": as_float(row["mean_confidence"]),
                "qcScore": as_int(row["qc_score"]),
                "color": PREDICATE_COLORS.get(predicate, "#8a8f98"),
                "arrow": "none" if predicate in SOFT_PREDICATES else "triangle",
                "evidence": row["evidence_sentences"],
                "decisionReasons": row["decision_reasons"],
            }
        )

    predicate_counts = Counter(edge["predicate"] for edge in edge_payload)
    type_counts = Counter(node["type"] for node in node_payload)
    top_nodes = sorted(node_payload, key=lambda row: row["weightedDegree"], reverse=True)[:60]

    default_center = next(
        (
            node["id"]
            for node in node_payload
            if node["key"] == "end-stage renal disease"
        ),
        top_nodes[0]["id"],
    )

    return {
        "nodes": node_payload,
        "edges": edge_payload,
        "predicateCounts": dict(predicate_counts),
        "typeCounts": dict(type_counts),
        "topNodes": top_nodes,
        "defaultCenter": default_center,
        "typeColors": TYPE_COLORS,
        "predicateColors": PREDICATE_COLORS,
        "softPredicates": sorted(SOFT_PREDICATES),
    }


def json_for_script(data: object) -> str:
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def build_html(payload: dict[str, object]) -> str:
    graph_json = json_for_script(payload)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>ESRD PubMed Knowledge Graph</title>
  <script src="assets/cytoscape.min.js"></script>
  <script src="assets/lucide.min.js"></script>
  <style>
    :root {{
      --bg: #f5f7f8;
      --panel: #ffffff;
      --ink: #17202a;
      --muted: #65717d;
      --line: #d8dee4;
      --soft: #edf1f4;
      --accent: #326fc1;
      --danger: #b94747;
      --shadow: 0 12px 34px rgba(21, 32, 43, 0.10);
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      width: 100%;
      height: 100%;
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif;
      letter-spacing: 0;
    }}
    body {{ overflow: hidden; }}
    .app {{
      height: 100vh;
      display: grid;
      grid-template-columns: 310px minmax(0, 1fr) 360px;
      grid-template-rows: 56px minmax(0, 1fr);
    }}
    header {{
      grid-column: 1 / -1;
      display: flex;
      align-items: center;
      gap: 18px;
      padding: 0 18px;
      border-bottom: 1px solid var(--line);
      background: #fbfcfd;
    }}
    .brand {{
      display: flex;
      flex-direction: column;
      min-width: 260px;
      line-height: 1.15;
    }}
    .brand strong {{ font-size: 15px; font-weight: 700; }}
    .brand span {{ font-size: 12px; color: var(--muted); margin-top: 3px; }}
    .topbar {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex: 1;
      min-width: 0;
    }}
    .search {{
      position: relative;
      flex: 1;
      min-width: 220px;
    }}
    .search input {{
      width: 100%;
      height: 36px;
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #fff;
      padding: 0 12px 0 34px;
      color: var(--ink);
      font-size: 13px;
    }}
    .search svg {{
      position: absolute;
      left: 10px;
      top: 9px;
      width: 17px;
      height: 17px;
      color: var(--muted);
    }}
    button, select, input {{
      font: inherit;
    }}
    button {{
      height: 36px;
      border: 1px solid var(--line);
      background: #fff;
      color: var(--ink);
      border-radius: 6px;
      padding: 0 10px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 7px;
      cursor: pointer;
      white-space: nowrap;
    }}
    button:hover {{ border-color: #aeb8c2; background: #f9fafb; }}
    button.primary {{ background: #233447; color: #fff; border-color: #233447; }}
    button svg {{ width: 16px; height: 16px; }}
    aside {{
      min-height: 0;
      background: var(--panel);
      border-right: 1px solid var(--line);
      overflow: auto;
    }}
    aside.right {{
      border-right: 0;
      border-left: 1px solid var(--line);
    }}
    main {{
      min-width: 0;
      min-height: 0;
      position: relative;
      background: #f3f6f8;
    }}
    #cy {{
      position: absolute;
      inset: 0;
    }}
    .panel-section {{
      padding: 16px;
      border-bottom: 1px solid var(--line);
    }}
    .section-title {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 10px;
      font-size: 12px;
      color: #303b45;
      font-weight: 700;
      text-transform: uppercase;
    }}
    .field {{
      display: grid;
      gap: 6px;
      margin-bottom: 13px;
    }}
    label {{
      color: var(--muted);
      font-size: 12px;
    }}
    select, .field input[type="range"] {{
      width: 100%;
    }}
    select {{
      height: 34px;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 0 9px;
      background: #fff;
      color: var(--ink);
      font-size: 13px;
    }}
    .segmented {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 6px;
    }}
    .segmented button {{
      height: 32px;
      font-size: 12px;
    }}
    .segmented button.active {{
      background: #233447;
      border-color: #233447;
      color: #fff;
    }}
    .check-list {{
      display: grid;
      gap: 7px;
    }}
    .check-row {{
      min-height: 28px;
      display: grid;
      grid-template-columns: 18px 14px minmax(0, 1fr) auto;
      align-items: center;
      gap: 7px;
      font-size: 12px;
    }}
    .check-row input {{ margin: 0; }}
    .swatch {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      border: 1px solid rgba(0,0,0,0.12);
    }}
    .count {{ color: var(--muted); font-variant-numeric: tabular-nums; }}
    .stats {{
      position: absolute;
      top: 14px;
      left: 14px;
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      max-width: calc(100% - 28px);
      pointer-events: none;
    }}
    .stat {{
      background: rgba(255,255,255,0.92);
      border: 1px solid var(--line);
      border-radius: 6px;
      box-shadow: var(--shadow);
      padding: 7px 10px;
      font-size: 12px;
      color: var(--muted);
    }}
    .stat strong {{
      color: var(--ink);
      font-size: 13px;
      margin-right: 4px;
    }}
    .details-empty {{
      color: var(--muted);
      font-size: 13px;
      line-height: 1.55;
    }}
    .detail-title {{
      font-size: 18px;
      font-weight: 750;
      line-height: 1.25;
      margin-bottom: 8px;
    }}
    .chips {{
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
      margin: 8px 0 12px;
    }}
    .chip {{
      display: inline-flex;
      align-items: center;
      min-height: 24px;
      border-radius: 5px;
      padding: 3px 7px;
      background: var(--soft);
      color: #33414f;
      font-size: 12px;
      border: 1px solid var(--line);
    }}
    .metric-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-top: 12px;
    }}
    .metric {{
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 9px;
      background: #fbfcfd;
    }}
    .metric span {{
      display: block;
      color: var(--muted);
      font-size: 11px;
      margin-bottom: 4px;
    }}
    .metric strong {{
      font-size: 15px;
      font-variant-numeric: tabular-nums;
    }}
    .evidence-list {{
      display: grid;
      gap: 8px;
      margin-top: 10px;
    }}
    .evidence {{
      border-left: 3px solid #b8c2cc;
      background: #fbfcfd;
      padding: 8px 10px;
      font-size: 12px;
      line-height: 1.45;
      color: #27323d;
    }}
    .node-list {{
      display: grid;
      gap: 7px;
    }}
    .node-row {{
      border: 1px solid var(--line);
      border-radius: 6px;
      background: #fff;
      padding: 8px;
      display: grid;
      gap: 4px;
      cursor: pointer;
    }}
    .node-row:hover {{ border-color: #aeb8c2; }}
    .node-row strong {{ font-size: 12px; }}
    .node-row span {{ color: var(--muted); font-size: 11px; }}
    @media (max-width: 1120px) {{
      .app {{ grid-template-columns: 280px minmax(0, 1fr); }}
      aside.right {{ display: none; }}
    }}
    @media (max-width: 760px) {{
      body {{ overflow: auto; }}
      .app {{
        min-height: 100vh;
        height: auto;
        grid-template-columns: 1fr;
        grid-template-rows: auto auto 70vh;
      }}
      header {{ min-height: 112px; flex-wrap: wrap; align-items: flex-start; padding: 12px; }}
      .brand {{ min-width: 100%; }}
      aside {{ max-height: 52vh; border-right: 0; }}
      main {{ min-height: 70vh; }}
    }}
  </style>
</head>
<body>
  <div class="app">
    <header>
      <div class="brand">
        <strong>ESRD PubMed Knowledge Graph</strong>
        <span>Core + supporting graph with context evidence pool</span>
      </div>
      <div class="topbar">
        <div class="search">
          <i data-lucide="search"></i>
          <input id="searchInput" type="search" placeholder="搜索实体：hemodialysis / diabetes / mortality">
        </div>
        <button id="fitBtn" title="适配视图"><i data-lucide="maximize-2"></i><span>适配</span></button>
        <button id="resetBtn" title="重置筛选"><i data-lucide="rotate-ccw"></i><span>重置</span></button>
        <button id="exportBtn" class="primary" title="导出当前视图"><i data-lucide="download"></i><span>导出</span></button>
      </div>
    </header>

    <aside>
      <div class="panel-section">
        <div class="section-title">视图</div>
        <div class="field">
          <label for="centerSelect">中心实体</label>
          <select id="centerSelect"></select>
        </div>
        <div class="segmented">
          <button id="egoModeBtn" class="active">邻域</button>
          <button id="topModeBtn">全局 Top</button>
        </div>
      </div>

      <div class="panel-section">
        <div class="section-title">层级</div>
        <div class="check-list" id="tierChecks"></div>
      </div>

      <div class="panel-section">
        <div class="section-title">关系</div>
        <div class="check-list" id="predicateChecks"></div>
      </div>

      <div class="panel-section">
        <div class="section-title">数量</div>
        <div class="field">
          <label for="maxEdges">最大边数：<span id="maxEdgesValue">260</span></label>
          <input id="maxEdges" type="range" min="60" max="900" step="20" value="260">
        </div>
      </div>
    </aside>

    <main>
      <div id="cy"></div>
      <div class="stats">
        <div class="stat"><strong id="visibleNodeCount">0</strong>节点</div>
        <div class="stat"><strong id="visibleEdgeCount">0</strong>边</div>
        <div class="stat"><strong id="coreEdgeCount">0</strong>core</div>
        <div class="stat"><strong id="supportingEdgeCount">0</strong>supporting</div>
      </div>
    </main>

    <aside class="right">
      <div class="panel-section" id="detailPanel">
        <div class="details-empty">选择节点或边查看详细信息。</div>
      </div>
      <div class="panel-section">
        <div class="section-title">高连接实体</div>
        <div class="node-list" id="topNodeList"></div>
      </div>
    </aside>
  </div>

  <script>
    const graphData = {graph_json};
    const nodes = graphData.nodes;
    const edges = graphData.edges;
    const nodeById = new Map(nodes.map((node) => [node.id, node]));
    const edgeById = new Map(edges.map((edge) => [edge.id, edge]));
    const predicates = Object.keys(graphData.predicateCounts).sort((a, b) => graphData.predicateCounts[b] - graphData.predicateCounts[a]);
    const state = {{
      mode: "ego",
      centerId: graphData.defaultCenter,
      tiers: new Set(["core", "supporting"]),
      predicates: new Set(predicates),
      maxEdges: 260,
      query: ""
    }};

    const cy = cytoscape({{
      container: document.getElementById("cy"),
      elements: [],
      minZoom: 0.12,
      maxZoom: 4,
      wheelSensitivity: 0.18,
      style: [
        {{
          selector: "node",
          style: {{
            "background-color": "data(color)",
            "width": "data(size)",
            "height": "data(size)",
            "border-width": 1.5,
            "border-color": "#ffffff",
            "label": "data(label)",
            "font-size": 9,
            "font-weight": 600,
            "color": "#26323f",
            "text-background-color": "#ffffff",
            "text-background-opacity": 0.82,
            "text-background-padding": 2,
            "text-wrap": "wrap",
            "text-max-width": 90,
            "overlay-padding": 4
          }}
        }},
        {{
          selector: "edge",
          style: {{
            "curve-style": "bezier",
            "width": "mapData(weight, 0.35, 1, 1, 5)",
            "line-color": "data(color)",
            "target-arrow-color": "data(color)",
            "target-arrow-shape": "data(arrow)",
            "opacity": "data(opacity)",
            "overlay-padding": 3
          }}
        }},
        {{
          selector: "edge[tier = 'supporting']",
          style: {{
            "line-style": "dashed",
            "opacity": 0.56
          }}
        }},
        {{
          selector: ":selected",
          style: {{
            "border-width": 3,
            "border-color": "#111827",
            "line-color": "#111827",
            "target-arrow-color": "#111827",
            "opacity": 1
          }}
        }},
        {{
          selector: ".faded",
          style: {{
            "opacity": 0.14
          }}
        }},
        {{
          selector: ".highlighted",
          style: {{
            "opacity": 1,
            "z-index": 999
          }}
        }}
      ]
    }});

    function sortedEdges(candidateEdges) {{
      return candidateEdges.slice().sort((a, b) => {{
        const tierA = a.tier === "core" ? 1 : 0;
        const tierB = b.tier === "core" ? 1 : 0;
        return (tierB - tierA) || (b.weight - a.weight) || (b.pmidCount - a.pmidCount) || (b.mentionCount - a.mentionCount);
      }});
    }}

    function passesFilter(edge) {{
      return state.tiers.has(edge.tier) && state.predicates.has(edge.predicate);
    }}

    function queryNodeIds() {{
      const q = state.query.trim().toLowerCase();
      if (!q) return [];
      return nodes
        .filter((node) => node.fullLabel.toLowerCase().includes(q) || node.key.toLowerCase().includes(q))
        .sort((a, b) => b.weightedDegree - a.weightedDegree)
        .slice(0, 24)
        .map((node) => node.id);
    }}

    function visibleEdges() {{
      const filtered = edges.filter(passesFilter);
      const qIds = queryNodeIds();
      if (qIds.length) {{
        const qSet = new Set(qIds);
        const incident = filtered.filter((edge) => qSet.has(edge.source) || qSet.has(edge.target));
        return sortedEdges(incident).slice(0, state.maxEdges);
      }}
      if (state.mode === "top") {{
        return sortedEdges(filtered).slice(0, state.maxEdges);
      }}
      const center = state.centerId;
      const firstHop = filtered.filter((edge) => edge.source === center || edge.target === center);
      const neighborIds = new Set([center]);
      firstHop.forEach((edge) => {{
        neighborIds.add(edge.source);
        neighborIds.add(edge.target);
      }});
      const secondHop = filtered.filter((edge) => neighborIds.has(edge.source) && neighborIds.has(edge.target));
      const merged = new Map();
      sortedEdges(firstHop.concat(secondHop)).forEach((edge) => merged.set(edge.id, edge));
      return Array.from(merged.values()).slice(0, state.maxEdges);
    }}

    function rebuildGraph() {{
      const chosenEdges = visibleEdges();
      const nodeIds = new Set();
      chosenEdges.forEach((edge) => {{
        nodeIds.add(edge.source);
        nodeIds.add(edge.target);
      }});
      if (state.mode === "ego" && state.centerId) nodeIds.add(state.centerId);
      queryNodeIds().forEach((id) => nodeIds.add(id));

      const elements = [];
      Array.from(nodeIds).forEach((id) => {{
        const node = nodeById.get(id);
        if (!node) return;
        elements.push({{
          group: "nodes",
          data: {{
            id: node.id,
            label: node.label,
            fullLabel: node.fullLabel,
            type: node.type,
            degree: node.degree,
            weightedDegree: node.weightedDegree,
            coreEdgeCount: node.coreEdgeCount,
            supportingEdgeCount: node.supportingEdgeCount,
            color: node.color,
            size: node.size
          }}
        }});
      }});
      chosenEdges.forEach((edge) => {{
        elements.push({{
          group: "edges",
          data: {{
            id: edge.id,
            source: edge.source,
            target: edge.target,
            predicate: edge.predicate,
            tier: edge.tier,
            weight: edge.weight,
            color: edge.color,
            arrow: edge.arrow,
            opacity: edge.tier === "core" ? 0.82 : 0.48
          }}
        }});
      }});

      cy.elements().remove();
      cy.add(elements);
      cy.layout({{
        name: "cose",
        animate: false,
        randomize: true,
        fit: true,
        padding: 38,
        nodeRepulsion: 9000,
        idealEdgeLength: 90,
        edgeElasticity: 85,
        nestingFactor: 1.15,
        gravity: 0.28,
        numIter: 1200
      }}).run();
      updateStats(chosenEdges, nodeIds.size);
    }}

    function updateStats(chosenEdges, nodeCount) {{
      document.getElementById("visibleNodeCount").textContent = nodeCount;
      document.getElementById("visibleEdgeCount").textContent = chosenEdges.length;
      document.getElementById("coreEdgeCount").textContent = chosenEdges.filter((edge) => edge.tier === "core").length;
      document.getElementById("supportingEdgeCount").textContent = chosenEdges.filter((edge) => edge.tier === "supporting").length;
    }}

    function evidenceItems(text) {{
      return text.split(" || ").map((item) => item.trim()).filter(Boolean).slice(0, 5);
    }}

    function renderNodeDetails(node) {{
      const data = node.data();
      document.getElementById("detailPanel").innerHTML = `
        <div class="detail-title">${{escapeHtml(data.fullLabel)}}</div>
        <div class="chips">
          <span class="chip">${{escapeHtml(data.type)}}</span>
          <span class="chip">degree ${{data.degree}}</span>
        </div>
        <div class="metric-grid">
          <div class="metric"><span>Weighted degree</span><strong>${{Number(data.weightedDegree).toFixed(3)}}</strong></div>
          <div class="metric"><span>Core edges</span><strong>${{data.coreEdgeCount}}</strong></div>
          <div class="metric"><span>Supporting edges</span><strong>${{data.supportingEdgeCount}}</strong></div>
          <div class="metric"><span>Visible links</span><strong>${{node.connectedEdges().length}}</strong></div>
        </div>
      `;
    }}

    function renderEdgeDetails(edgeElement) {{
      const edge = edgeById.get(edgeElement.id());
      const evidence = evidenceItems(edge.evidence);
      const relationColor = graphData.predicateColors[edge.predicate] || "#8a8f98";
      document.getElementById("detailPanel").innerHTML = `
        <div class="detail-title">${{escapeHtml(edge.sourceName)}} → ${{escapeHtml(edge.targetName)}}</div>
        <div class="chips">
          <span class="chip" style="border-color:${{relationColor}}; color:${{relationColor}}">${{edge.predicate}}</span>
          <span class="chip">${{edge.tier}}</span>
        </div>
        <div class="metric-grid">
          <div class="metric"><span>Graph weight</span><strong>${{edge.weight.toFixed(3)}}</strong></div>
          <div class="metric"><span>PMID count</span><strong>${{edge.pmidCount}}</strong></div>
          <div class="metric"><span>Mention count</span><strong>${{edge.mentionCount}}</strong></div>
          <div class="metric"><span>Confidence</span><strong>${{edge.meanConfidence.toFixed(3)}}</strong></div>
        </div>
        <div class="evidence-list">
          ${{evidence.map((sentence) => `<div class="evidence">${{escapeHtml(sentence)}}</div>`).join("")}}
        </div>
      `;
    }}

    function clearFocus() {{
      cy.elements().removeClass("faded highlighted");
    }}

    function focusNeighborhood(element) {{
      clearFocus();
      const neighborhood = element.closedNeighborhood ? element.closedNeighborhood() : element.connectedNodes().union(element);
      cy.elements().not(neighborhood).addClass("faded");
      neighborhood.addClass("highlighted");
    }}

    function escapeHtml(value) {{
      return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
    }}

    function buildControls() {{
      const centerSelect = document.getElementById("centerSelect");
      graphData.topNodes.forEach((node) => {{
        const option = document.createElement("option");
        option.value = node.id;
        option.textContent = `${{node.fullLabel}} · ${{node.type}}`;
        if (node.id === state.centerId) option.selected = true;
        centerSelect.appendChild(option);
      }});
      centerSelect.addEventListener("change", () => {{
        state.centerId = centerSelect.value;
        state.mode = "ego";
        setModeButtons();
        rebuildGraph();
      }});

      const tierChecks = document.getElementById("tierChecks");
      [["core", "Core"], ["supporting", "Supporting"]].forEach(([tier, label]) => {{
        const row = document.createElement("label");
        row.className = "check-row";
        row.innerHTML = `<input type="checkbox" checked data-tier="${{tier}}"><span class="swatch" style="background:${{tier === "core" ? "#233447" : "#8794a3"}}"></span><span>${{label}}</span><span class="count"></span>`;
        row.querySelector("input").addEventListener("change", (event) => {{
          if (event.target.checked) state.tiers.add(tier);
          else state.tiers.delete(tier);
          rebuildGraph();
        }});
        tierChecks.appendChild(row);
      }});

      const predicateChecks = document.getElementById("predicateChecks");
      predicates.forEach((predicate) => {{
        const row = document.createElement("label");
        row.className = "check-row";
        row.innerHTML = `<input type="checkbox" checked data-predicate="${{predicate}}"><span class="swatch" style="background:${{graphData.predicateColors[predicate] || "#8a8f98"}}"></span><span>${{predicate}}</span><span class="count">${{graphData.predicateCounts[predicate]}}</span>`;
        row.querySelector("input").addEventListener("change", (event) => {{
          if (event.target.checked) state.predicates.add(predicate);
          else state.predicates.delete(predicate);
          rebuildGraph();
        }});
        predicateChecks.appendChild(row);
      }});

      const topNodeList = document.getElementById("topNodeList");
      graphData.topNodes.slice(0, 12).forEach((node) => {{
        const row = document.createElement("div");
        row.className = "node-row";
        row.innerHTML = `<strong>${{escapeHtml(node.fullLabel)}}</strong><span>${{escapeHtml(node.type)}} · degree ${{node.degree}}</span>`;
        row.addEventListener("click", () => {{
          state.centerId = node.id;
          document.getElementById("centerSelect").value = node.id;
          state.mode = "ego";
          setModeButtons();
          rebuildGraph();
        }});
        topNodeList.appendChild(row);
      }});
    }}

    function setModeButtons() {{
      document.getElementById("egoModeBtn").classList.toggle("active", state.mode === "ego");
      document.getElementById("topModeBtn").classList.toggle("active", state.mode === "top");
    }}

    document.getElementById("egoModeBtn").addEventListener("click", () => {{
      state.mode = "ego";
      setModeButtons();
      rebuildGraph();
    }});
    document.getElementById("topModeBtn").addEventListener("click", () => {{
      state.mode = "top";
      setModeButtons();
      rebuildGraph();
    }});
    document.getElementById("maxEdges").addEventListener("input", (event) => {{
      state.maxEdges = Number(event.target.value);
      document.getElementById("maxEdgesValue").textContent = state.maxEdges;
      rebuildGraph();
    }});
    document.getElementById("searchInput").addEventListener("input", (event) => {{
      state.query = event.target.value;
      rebuildGraph();
    }});
    document.getElementById("fitBtn").addEventListener("click", () => cy.fit(undefined, 34));
    document.getElementById("resetBtn").addEventListener("click", () => {{
      state.mode = "ego";
      state.centerId = graphData.defaultCenter;
      state.tiers = new Set(["core", "supporting"]);
      state.predicates = new Set(predicates);
      state.maxEdges = 260;
      state.query = "";
      document.getElementById("centerSelect").value = state.centerId;
      document.getElementById("maxEdges").value = 260;
      document.getElementById("maxEdgesValue").textContent = 260;
      document.getElementById("searchInput").value = "";
      document.querySelectorAll("input[type='checkbox']").forEach((input) => input.checked = true);
      setModeButtons();
      rebuildGraph();
    }});
    document.getElementById("exportBtn").addEventListener("click", () => {{
      const current = {{
        nodes: cy.nodes().map((node) => node.data()),
        edges: cy.edges().map((edge) => edgeById.get(edge.id()))
      }};
      const blob = new Blob([JSON.stringify(current, null, 2)], {{ type: "application/json" }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "visible_pubmed_graph.json";
      a.click();
      URL.revokeObjectURL(url);
    }});

    cy.on("tap", "node", (event) => {{
      renderNodeDetails(event.target);
      focusNeighborhood(event.target);
    }});
    cy.on("tap", "edge", (event) => {{
      renderEdgeDetails(event.target);
      focusNeighborhood(event.target);
    }});
    cy.on("tap", (event) => {{
      if (event.target === cy) clearFocus();
    }});

    buildControls();
    rebuildGraph();
    if (window.lucide) window.lucide.createIcons();
  </script>
</body>
</html>
"""


def build_graphml(nodes: list[dict[str, str]], edges: list[dict[str, str]]) -> str:
    graphml = ET.Element(
        "graphml",
        {
            "xmlns": "http://graphml.graphdrawing.org/xmlns",
            "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
            "xsi:schemaLocation": "http://graphml.graphdrawing.org/xmlns http://graphml.graphdrawing.org/xmlns/1.0/graphml.xsd",
        },
    )
    keys = [
        ("node_name", "node", "entity_name", "string"),
        ("node_key", "node", "entity_key", "string"),
        ("node_type", "node", "entity_type", "string"),
        ("degree", "node", "degree", "int"),
        ("weighted_degree", "node", "weighted_degree", "double"),
        ("predicate", "edge", "predicate", "string"),
        ("graph_tier", "edge", "graph_tier", "string"),
        ("graph_weight", "edge", "graph_weight", "double"),
        ("pmid_count", "edge", "pmid_count", "int"),
        ("mention_count", "edge", "mention_count", "int"),
        ("mean_confidence", "edge", "mean_confidence", "double"),
    ]
    for key_id, target, attr_name, attr_type in keys:
        ET.SubElement(
            graphml,
            "key",
            {"id": key_id, "for": target, "attr.name": attr_name, "attr.type": attr_type},
        )

    graph = ET.SubElement(graphml, "graph", {"id": "ESRD_PubMed_KG", "edgedefault": "directed"})
    for row in nodes:
        node = ET.SubElement(graph, "node", {"id": row["node_id"]})
        for key_id, source_key in [
            ("node_name", "entity_name"),
            ("node_key", "entity_key"),
            ("node_type", "entity_type"),
            ("degree", "degree"),
            ("weighted_degree", "weighted_degree"),
        ]:
            data = ET.SubElement(node, "data", {"key": key_id})
            data.text = row[source_key]

    for row in edges:
        edge = ET.SubElement(
            graph,
            "edge",
            {"id": row["edge_id"], "source": row["source_id"], "target": row["target_id"]},
        )
        for key_id, source_key in [
            ("predicate", "predicate"),
            ("graph_tier", "graph_tier"),
            ("graph_weight", "graph_weight"),
            ("pmid_count", "pmid_count"),
            ("mention_count", "mention_count"),
            ("mean_confidence", "mean_confidence"),
        ]:
            data = ET.SubElement(edge, "data", {"key": key_id})
            data.text = row[source_key]

    ET.indent(graphml, space="  ")
    return ET.tostring(graphml, encoding="unicode", xml_declaration=True)


def build_cypher() -> str:
    return """// Neo4j import script for ESRD PubMed knowledge graph
// Put these files in Neo4j's import directory before running:
//   07_pubmed_graph_nodes_esrd.csv
//   07_pubmed_graph_edges_esrd.csv

CREATE CONSTRAINT entity_key IF NOT EXISTS
FOR (e:Entity) REQUIRE e.key IS UNIQUE;

LOAD CSV WITH HEADERS FROM 'file:///07_pubmed_graph_nodes_esrd.csv' AS row
MERGE (e:Entity {key: row.entity_key})
SET e.node_id = row.node_id,
    e.name = row.entity_name,
    e.type = row.entity_type,
    e.degree = toInteger(row.degree),
    e.weighted_degree = toFloat(row.weighted_degree),
    e.core_edge_count = toInteger(row.core_edge_count),
    e.supporting_edge_count = toInteger(row.supporting_edge_count);

LOAD CSV WITH HEADERS FROM 'file:///07_pubmed_graph_edges_esrd.csv' AS row
MATCH (source:Entity {key: row.source_key})
MATCH (target:Entity {key: row.target_key})
MERGE (source)-[rel:PUBMED_RELATION {edge_id: row.edge_id}]->(target)
SET rel.predicate = row.predicate,
    rel.graph_tier = row.graph_tier,
    rel.graph_weight = toFloat(row.graph_weight),
    rel.pmid_count = toInteger(row.pmid_count),
    rel.mention_count = toInteger(row.mention_count),
    rel.mean_confidence = toFloat(row.mean_confidence),
    rel.max_confidence = toFloat(row.max_confidence),
    rel.qc_score = toInteger(row.qc_score),
    rel.recommended_action = row.recommended_action,
    rel.decision_reasons = row.decision_reasons,
    rel.source_corpus = row.source_corpus,
    rel.evidence_sentences = row.evidence_sentences;

CREATE INDEX entity_name IF NOT EXISTS
FOR (e:Entity) ON (e.name);

CREATE INDEX entity_type IF NOT EXISTS
FOR (e:Entity) ON (e.type);

CREATE INDEX relation_predicate IF NOT EXISTS
FOR ()-[rel:PUBMED_RELATION]-() ON (rel.predicate);

CREATE INDEX relation_tier IF NOT EXISTS
FOR ()-[rel:PUBMED_RELATION]-() ON (rel.graph_tier);

// Example queries:
// MATCH (e:Entity)-[r:PUBMED_RELATION]->(o:Entity)
// WHERE e.name = 'end-stage renal disease' AND r.graph_tier = 'core'
// RETURN e, r, o
// ORDER BY r.graph_weight DESC
// LIMIT 50;
//
// MATCH path = (e:Entity {name:'end-stage renal disease'})-[r:PUBMED_RELATION*1..2]-(o:Entity)
// RETURN path
// LIMIT 100;
"""


def write_report(nodes: list[dict[str, str]], edges: list[dict[str, str]], context_rows: list[dict[str, str]]) -> None:
    tier_counts = Counter(row["graph_tier"] for row in edges)
    predicate_counts = Counter(row["predicate"] for row in edges)
    type_counts = Counter(row["entity_type"] for row in nodes)

    report = f"""# 阶段 8 建图与可视化摘要

## 产物
- 交互式图谱浏览器：`{OUTPUT_HTML.name}`
- GraphML：`{OUTPUT_GRAPHML.name}`
- Neo4j 导入脚本：`{OUTPUT_CYPHER.name}`

## 规模
- 节点：{len(nodes)}
- 主图边：{len(edges)}
- context-only 证据池：{len(context_rows)}

## 主图层级
{format_counter(tier_counts)}

## 主图关系分布
{format_counter(predicate_counts)}

## 实体类型分布
{format_counter(type_counts)}

## 展示建议
- 汇报时优先打开 `{OUTPUT_HTML.name}`，默认从 `end-stage renal disease` 邻域开始展示。
- 讲系统设计时展示 core/supporting 分层：core 是较强图谱事实，supporting 是弱证据辅助边。
- Neo4j 用 `{OUTPUT_CYPHER.name}` 导入后适合做路径查询和后端图检索。
- GraphML 可导入 Gephi 或 Cytoscape Desktop 做更艺术化的静态大图。
"""
    write_text(OUTPUT_REPORT, report)


def format_counter(counter: Counter[str]) -> str:
    return "\n".join(f"- {key}: {value}" for key, value in counter.most_common())


def main() -> None:
    nodes = read_csv(NODES_FILE)
    edges = read_csv(EDGES_FILE)
    context_rows = read_csv(CONTEXT_FILE)

    payload = build_browser_payload(nodes, edges)
    write_text(OUTPUT_HTML, build_html(payload))
    write_text(OUTPUT_GRAPHML, build_graphml(nodes, edges))
    write_text(OUTPUT_CYPHER, build_cypher())
    write_report(nodes, edges, context_rows)

    print(f"html: {OUTPUT_HTML}")
    print(f"graphml: {OUTPUT_GRAPHML}")
    print(f"cypher: {OUTPUT_CYPHER}")
    print(f"nodes: {len(nodes)}")
    print(f"edges: {len(edges)}")


if __name__ == "__main__":
    main()
