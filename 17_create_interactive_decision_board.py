from __future__ import annotations

import json
from collections import Counter
from datetime import datetime
from html import escape
from pathlib import Path
from string import Template
from typing import Any


ROOT_BOARD_JSON = Path("16_patientA_clinical_decision_board.json")
EVAL_OUTPUT_DIR = Path("16_eval_outputs")
EVAL_SET_JSON = Path("15_case_eval_set.json")
OUTPUT_HTML = Path("17_interactive_clinical_decision_board.html")


def load_eval_case_meta() -> dict[str, dict[str, str]]:
    if not EVAL_SET_JSON.exists():
        return {}
    config = json.loads(EVAL_SET_JSON.read_text(encoding="utf-8"))
    meta = {}
    for case in config.get("cases", []):
        case_id = case.get("case_id", "")
        if not case_id:
            continue
        meta[case_id] = {
            "case_name": case.get("case_name", case_id),
            "case_file": case.get("case_file", ""),
        }
    return meta


def board_summary(board: dict[str, Any]) -> dict[str, Any]:
    rows = board.get("board_rows", [])
    risk_counts = Counter(row.get("risk_level", "待评估") for row in rows)
    total_pubmed = sum(int(row.get("pubmed_edge_count", 0)) for row in rows)
    total_pdf = sum(int(row.get("pdf_evidence_count", 0)) for row in rows)
    total_evidence = sum(len(row.get("top_evidence", [])) for row in rows)
    return {
        "issue_count": len(rows),
        "risk_counts": dict(risk_counts),
        "high_risk_count": risk_counts.get("高", 0),
        "total_pubmed_edges": total_pubmed,
        "total_pdf_evidence": total_pdf,
        "visible_evidence_count": total_evidence,
    }


def load_board_file(path: Path, case_id: str, meta: dict[str, dict[str, str]]) -> dict[str, Any]:
    board = json.loads(path.read_text(encoding="utf-8"))
    patient = board.get("patient", {})
    case_meta = meta.get(case_id, {})
    case_name = case_meta.get("case_name") or patient.get("name") or case_id
    board["case_id"] = case_id
    board["case_name"] = case_name
    board["case_file"] = case_meta.get("case_file", "")
    board["json_file"] = str(path)
    board["markdown_file"] = str(path.with_suffix(".md"))
    board["summary"] = board_summary(board)
    return board


def load_boards() -> list[dict[str, Any]]:
    meta = load_eval_case_meta()
    boards: list[dict[str, Any]] = []
    seen = set()

    if ROOT_BOARD_JSON.exists():
        boards.append(load_board_file(ROOT_BOARD_JSON, "patientA", meta))
        seen.add("patientA")

    if EVAL_OUTPUT_DIR.exists():
        for path in sorted(EVAL_OUTPUT_DIR.glob("*_decision_board.json")):
            case_id = path.name.removesuffix("_decision_board.json")
            if case_id in seen:
                continue
            boards.append(load_board_file(path, case_id, meta))
            seen.add(case_id)

    if not boards:
        raise FileNotFoundError("No Clinical Decision Board JSON files found. Run 16_clinical_decision_board.py first.")

    boards.sort(key=lambda item: (0 if item["case_id"] == "patientA" else 1, item["case_id"]))
    return boards


def render_html(boards: list[dict[str, Any]]) -> str:
    payload = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "default_case_id": boards[0]["case_id"],
        "cases": boards,
    }
    data_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    generated_at = escape(payload["generated_at"])
    case_count = str(len(boards))
    primary_case_name = escape(boards[0].get("case_name", boards[0]["case_id"]))

    template = Template(
        r"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Clinical Decision Board</title>
  <script src="assets/cytoscape.min.js"></script>
  <script src="assets/lucide.min.js"></script>
  <style>
    :root {
      --bg: #f6f7f5;
      --surface: #ffffff;
      --surface-2: #f0f4f3;
      --ink: #18212a;
      --muted: #64707a;
      --line: #d8dedb;
      --line-strong: #bac5c1;
      --blue: #2867a8;
      --teal: #22736f;
      --green: #2f7d4f;
      --amber: #a46916;
      --red: #b0443e;
      --violet: #6f5a9b;
      --shadow: 0 12px 28px rgba(24, 33, 42, 0.08);
    }
    * { box-sizing: border-box; }
    html, body {
      width: 100%;
      height: 100%;
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", sans-serif;
      letter-spacing: 0;
    }
    body { overflow: hidden; }
    button, input, select { font: inherit; }
    .app {
      height: 100vh;
      display: grid;
      grid-template-columns: 330px minmax(0, 1fr) 360px;
      grid-template-rows: 62px minmax(0, 1fr);
      background: var(--bg);
    }
    header {
      grid-column: 1 / -1;
      display: flex;
      align-items: center;
      gap: 14px;
      min-width: 0;
      padding: 0 18px;
      border-bottom: 1px solid var(--line);
      background: #fbfcfb;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      min-width: 286px;
    }
    .brand-mark {
      width: 34px;
      height: 34px;
      border-radius: 8px;
      display: grid;
      place-items: center;
      background: #e8f1ef;
      color: var(--teal);
      border: 1px solid #c8dbd6;
      flex: 0 0 auto;
    }
    .brand-mark svg { width: 19px; height: 19px; }
    .brand strong {
      display: block;
      font-size: 15px;
      line-height: 1.15;
      font-weight: 760;
    }
    .brand span {
      display: block;
      margin-top: 3px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.2;
    }
    .toolbar {
      display: flex;
      align-items: center;
      gap: 8px;
      min-width: 0;
      flex: 1;
    }
    select, input[type="search"] {
      height: 36px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--ink);
      padding: 0 10px;
      min-width: 0;
      outline: none;
    }
    select:focus, input[type="search"]:focus { border-color: var(--teal); box-shadow: 0 0 0 3px rgba(34, 115, 111, 0.12); }
    .case-select { width: 270px; }
    .search-box {
      position: relative;
      flex: 1;
      min-width: 190px;
    }
    .search-box input {
      width: 100%;
      padding-left: 34px;
    }
    .search-box svg {
      width: 16px;
      height: 16px;
      position: absolute;
      top: 10px;
      left: 11px;
      color: var(--muted);
    }
    .filter-select { width: 132px; }
    button {
      height: 36px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      color: var(--ink);
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 7px;
      padding: 0 10px;
      cursor: pointer;
      white-space: nowrap;
    }
    button:hover { border-color: var(--line-strong); background: #f8faf9; }
    .icon-button {
      width: 36px;
      padding: 0;
      flex: 0 0 auto;
    }
    button svg { width: 16px; height: 16px; }
    aside {
      min-height: 0;
      overflow: auto;
      background: var(--surface);
      border-right: 1px solid var(--line);
    }
    aside.right {
      border-left: 1px solid var(--line);
      border-right: 0;
      background: #fbfcfb;
    }
    main {
      min-width: 0;
      min-height: 0;
      overflow: auto;
      background: #f3f5f4;
    }
    .panel-head {
      position: sticky;
      top: 0;
      z-index: 2;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      min-height: 48px;
      padding: 13px 16px;
      border-bottom: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.96);
      backdrop-filter: blur(8px);
    }
    .panel-head h2 {
      margin: 0;
      font-size: 13px;
      font-weight: 760;
    }
    .panel-head span {
      color: var(--muted);
      font-size: 12px;
    }
    .issue-list {
      display: grid;
      gap: 8px;
      padding: 12px;
    }
    .issue-item {
      width: 100%;
      height: auto;
      align-items: stretch;
      justify-content: stretch;
      text-align: left;
      white-space: normal;
      border-radius: 8px;
      padding: 11px;
      display: grid;
      gap: 8px;
      background: #fff;
      border: 1px solid var(--line);
    }
    .issue-item.active {
      border-color: var(--teal);
      box-shadow: inset 3px 0 0 var(--teal), var(--shadow);
      background: #fcfffe;
    }
    .issue-top {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 8px;
    }
    .issue-title {
      font-size: 14px;
      font-weight: 720;
      line-height: 1.3;
      overflow-wrap: anywhere;
    }
    .issue-fact {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
      overflow-wrap: anywhere;
    }
    .mini-metrics {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
    }
    .badge {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      min-height: 22px;
      border-radius: 999px;
      padding: 2px 8px;
      font-size: 12px;
      line-height: 1.1;
      border: 1px solid var(--line);
      background: #f8faf9;
      color: var(--muted);
      white-space: nowrap;
    }
    .badge svg { width: 13px; height: 13px; }
    .risk-high { color: var(--red); background: #fff0ef; border-color: #efc4c1; }
    .risk-mid { color: var(--amber); background: #fff7e8; border-color: #e9cc99; }
    .risk-pending { color: #5f6670; background: #f0f2f4; border-color: #d2d7dc; }
    .source-pubmed { color: var(--blue); background: #edf5ff; border-color: #c8dcf1; }
    .source-pdf { color: var(--green); background: #eef8f1; border-color: #c9e5d0; }
    .source-drug { color: var(--amber); background: #fff7e8; border-color: #ebd0a1; }
    .source-guide { color: var(--teal); background: #eef8f6; border-color: #c8e2dd; }
    .source-none { color: #666; background: #f0f2f4; border-color: #d2d7dc; }
    .summary-band {
      display: grid;
      grid-template-columns: repeat(5, minmax(120px, 1fr));
      gap: 10px;
      padding: 14px;
      border-bottom: 1px solid var(--line);
      background: #fbfcfb;
    }
    .stat {
      min-height: 72px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      padding: 10px 12px;
      display: grid;
      align-content: center;
      gap: 5px;
    }
    .stat span {
      color: var(--muted);
      font-size: 12px;
      overflow-wrap: anywhere;
    }
    .stat strong {
      font-size: 22px;
      line-height: 1;
      font-weight: 780;
    }
    .detail {
      padding: 16px;
      display: grid;
      gap: 14px;
    }
    .issue-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 12px;
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 15px;
    }
    .issue-header h1 {
      margin: 0;
      font-size: 21px;
      line-height: 1.25;
      font-weight: 780;
      overflow-wrap: anywhere;
    }
    .issue-header p {
      margin: 8px 0 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.55;
      overflow-wrap: anywhere;
    }
    .section-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr) minmax(320px, 0.95fr);
      gap: 14px;
    }
    .section {
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      min-width: 0;
    }
    .section-title {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 12px 13px;
      border-bottom: 1px solid var(--line);
      font-size: 13px;
      font-weight: 740;
    }
    .section-title svg { width: 16px; height: 16px; color: var(--teal); }
    .kv {
      display: grid;
      gap: 10px;
      padding: 13px;
    }
    .kv-row {
      display: grid;
      grid-template-columns: 92px minmax(0, 1fr);
      gap: 10px;
      align-items: start;
      font-size: 13px;
      line-height: 1.55;
    }
    .kv-row label {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.55;
    }
    .kv-row div { overflow-wrap: anywhere; }
    .graph-wrap {
      height: 360px;
      position: relative;
      overflow: hidden;
      border-radius: 0 0 8px 8px;
    }
    #issue-graph {
      position: absolute;
      inset: 0;
      background: #fbfcfb;
    }
    .empty-graph {
      position: absolute;
      inset: 0;
      display: grid;
      place-items: center;
      color: var(--muted);
      font-size: 13px;
      text-align: center;
      padding: 24px;
    }
    .evidence-list {
      display: grid;
      gap: 10px;
      padding: 13px;
    }
    .evidence-item {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 11px;
      display: grid;
      gap: 8px;
      background: #fff;
      min-width: 0;
      width: 100%;
      white-space: normal;
      text-align: left;
      justify-content: stretch;
    }
    .evidence-item.active { border-color: var(--teal); box-shadow: inset 3px 0 0 var(--teal); }
    .triple {
      font-size: 13px;
      line-height: 1.45;
      font-weight: 680;
      overflow-wrap: anywhere;
    }
    .snippet {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.55;
      overflow-wrap: anywhere;
    }
    .right-content {
      display: grid;
      gap: 12px;
      padding: 12px;
    }
    .side-section {
      background: #fff;
      border: 1px solid var(--line);
      border-radius: 8px;
      overflow: hidden;
    }
    .side-section h3 {
      margin: 0;
      padding: 11px 12px;
      border-bottom: 1px solid var(--line);
      font-size: 13px;
      font-weight: 740;
      display: flex;
      align-items: center;
      gap: 8px;
    }
    .side-section h3 svg { width: 16px; height: 16px; color: var(--teal); }
    .side-body {
      padding: 11px 12px;
      display: grid;
      gap: 8px;
      font-size: 13px;
      line-height: 1.5;
    }
    .fact-pill, .missing-item, .constraint-item {
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 8px 9px;
      background: #fbfcfb;
      overflow-wrap: anywhere;
    }
    .fact-pill strong {
      display: block;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 3px;
      font-weight: 650;
    }
    .missing-item {
      width: 100%;
      height: auto;
      justify-content: flex-start;
      text-align: left;
      color: var(--ink);
      display: flex;
      align-items: flex-start;
      gap: 8px;
      white-space: normal;
    }
    .missing-item.checked {
      background: #eef8f6;
      border-color: #c8e2dd;
      color: #265d59;
    }
    .missing-item svg {
      width: 15px;
      height: 15px;
      flex: 0 0 auto;
      margin-top: 2px;
    }
    .constraint-item {
      color: #4c5963;
      background: #fffdf7;
      border-color: #e6d7b7;
    }
    .toast {
      position: fixed;
      left: 50%;
      bottom: 22px;
      transform: translateX(-50%);
      background: #1f2b36;
      color: #fff;
      border-radius: 8px;
      padding: 9px 12px;
      font-size: 13px;
      box-shadow: var(--shadow);
      opacity: 0;
      pointer-events: none;
      transition: opacity 160ms ease;
      z-index: 20;
    }
    .toast.show { opacity: 1; }
    .empty-list {
      padding: 18px;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.5;
    }
    @media (max-width: 1180px) {
      .app {
        grid-template-columns: 300px minmax(0, 1fr);
        grid-template-rows: 62px minmax(0, 1fr) 340px;
      }
      aside.right {
        grid-column: 1 / -1;
        border-left: 0;
        border-top: 1px solid var(--line);
      }
      .right-content {
        grid-template-columns: repeat(3, minmax(0, 1fr));
        align-items: start;
      }
      .summary-band { grid-template-columns: repeat(3, minmax(120px, 1fr)); }
    }
    @media (max-width: 860px) {
      body { overflow: auto; }
      .app {
        min-height: 100vh;
        height: auto;
        display: block;
      }
      header {
        position: sticky;
        top: 0;
        z-index: 10;
        min-height: 62px;
        flex-wrap: wrap;
        padding: 10px;
      }
      .brand { min-width: 100%; }
      .toolbar { flex-wrap: wrap; width: 100%; }
      .case-select, .filter-select, .search-box { width: 100%; flex: 1 1 100%; }
      aside, main, aside.right {
        height: auto;
        max-height: none;
        overflow: visible;
        border: 0;
      }
      .section-grid, .right-content, .summary-band {
        grid-template-columns: 1fr;
      }
      .graph-wrap { height: 300px; }
      .issue-header { display: grid; }
    }
  </style>
</head>
<body>
  <div class="app">
    <header>
      <div class="brand">
        <div class="brand-mark"><i data-lucide="activity"></i></div>
        <div>
          <strong>Clinical Decision Board</strong>
          <span>$primary_case_name · $case_count 个病例 · $generated_at</span>
        </div>
      </div>
      <div class="toolbar">
        <select id="case-select" class="case-select" aria-label="病例"></select>
        <div class="search-box">
          <i data-lucide="search"></i>
          <input id="query" type="search" placeholder="检索问题、事实、证据或缺失信息" aria-label="检索">
        </div>
        <select id="risk-filter" class="filter-select" aria-label="风险筛选">
          <option value="all">全部风险</option>
          <option value="高">高风险</option>
          <option value="中">中风险</option>
          <option value="待评估">待评估</option>
        </select>
        <select id="source-filter" class="filter-select" aria-label="来源筛选">
          <option value="all">全部来源</option>
          <option value="pubmed">PubMed</option>
          <option value="pdf">PDF/指南</option>
          <option value="insufficient">证据不足</option>
        </select>
        <button id="reset" class="icon-button" title="重置筛选" aria-label="重置筛选"><i data-lucide="rotate-ccw"></i></button>
        <button id="copy" class="icon-button" title="复制当前问题摘要" aria-label="复制当前问题摘要"><i data-lucide="copy"></i></button>
      </div>
    </header>

    <aside>
      <div class="panel-head">
        <h2>临床问题</h2>
        <span id="issue-count"></span>
      </div>
      <div id="issue-list" class="issue-list"></div>
    </aside>

    <main>
      <div id="summary" class="summary-band"></div>
      <div id="detail" class="detail"></div>
    </main>

    <aside class="right">
      <div class="panel-head">
        <h2>病例与边界</h2>
        <span id="case-id"></span>
      </div>
      <div id="right-content" class="right-content"></div>
    </aside>
  </div>

  <div id="toast" class="toast"></div>
  <script id="board-data" type="application/json">$data_json</script>
  <script>
    const DATA = JSON.parse(document.getElementById("board-data").textContent);
    const PREDICATES = [
      "INCREASES_RISK_OF", "DECREASES_RISK_OF", "ASSOCIATED_WITH", "CONTRIBUTES_TO",
      "COMPARED_WITH", "BIOMARKER_OF", "COMPLICATES", "REGULATES", "PREDICTS",
      "REQUIRES", "PREVENTS", "IMPROVES", "REDUCES", "TREATS", "CAUSES"
    ];
    const state = {
      caseId: DATA.default_case_id,
      issueId: "",
      query: "",
      risk: "all",
      source: "all",
      activeEvidence: -1
    };
    let cy = null;
    const els = {
      caseSelect: document.getElementById("case-select"),
      query: document.getElementById("query"),
      riskFilter: document.getElementById("risk-filter"),
      sourceFilter: document.getElementById("source-filter"),
      reset: document.getElementById("reset"),
      copy: document.getElementById("copy"),
      issueList: document.getElementById("issue-list"),
      issueCount: document.getElementById("issue-count"),
      summary: document.getElementById("summary"),
      detail: document.getElementById("detail"),
      right: document.getElementById("right-content"),
      caseId: document.getElementById("case-id"),
      toast: document.getElementById("toast")
    };

    function h(value) {
      return String(value == null ? "" : value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function currentCase() {
      return DATA.cases.find(item => item.case_id === state.caseId) || DATA.cases[0];
    }

    function rowsForCase() {
      return currentCase().board_rows || [];
    }

    function evidenceText(row) {
      const chunks = [
        row.clinical_issue, row.patient_fact, row.agent_judgment,
        row.evidence_source, row.missing_information, row.risk_level
      ];
      (row.top_evidence || []).forEach(item => {
        chunks.push(item.source, item.triple, item.tier, item.role, item.snippet);
      });
      return chunks.join(" ").toLowerCase();
    }

    function sourceMatches(row) {
      if (state.source === "all") return true;
      const pubmed = Number(row.pubmed_edge_count || 0);
      const pdf = Number(row.pdf_evidence_count || 0);
      if (state.source === "pubmed") return pubmed > 0;
      if (state.source === "pdf") return pdf > 0;
      if (state.source === "insufficient") return pubmed + pdf === 0 || String(row.evidence_source || "").includes("未召回");
      return true;
    }

    function filteredRows() {
      const query = state.query.trim().toLowerCase();
      return rowsForCase().filter(row => {
        const riskOk = state.risk === "all" || row.risk_level === state.risk;
        const queryOk = !query || evidenceText(row).includes(query);
        return riskOk && sourceMatches(row) && queryOk;
      });
    }

    function riskClass(level) {
      if (level === "高") return "risk-high";
      if (level === "中") return "risk-mid";
      return "risk-pending";
    }

    function sourceClass(source) {
      const value = String(source || "").toLowerCase();
      if (value.includes("pubmed")) return "source-pubmed";
      if (value.includes("drug")) return "source-drug";
      if (value.includes("guideline")) return "source-guide";
      if (value.includes("pdf") || value.includes("label")) return "source-pdf";
      return "source-none";
    }

    function shortText(value, limit) {
      const text = String(value || "");
      return text.length > limit ? text.slice(0, limit - 1) + "..." : text;
    }

    function parseTriple(triple) {
      const text = String(triple || "");
      for (const pred of PREDICATES) {
        const token = " " + pred + " ";
        const idx = text.indexOf(token);
        if (idx >= 0) {
          return {
            source: text.slice(0, idx).trim(),
            predicate: pred,
            target: text.slice(idx + token.length).trim()
          };
        }
      }
      return { source: text || "证据", predicate: "RELATES_TO", target: "临床问题" };
    }

    function renderCaseSelect() {
      els.caseSelect.innerHTML = DATA.cases.map(item =>
        "<option value=\"" + h(item.case_id) + "\">" + h(item.case_name || item.case_id) + "</option>"
      ).join("");
      els.caseSelect.value = state.caseId;
    }

    function renderSummary() {
      const c = currentCase();
      const s = c.summary || {};
      const linked = c.linked_entities || {};
      const high = s.high_risk_count || 0;
      els.caseId.textContent = c.case_id;
      els.summary.innerHTML = [
        ["问题数", s.issue_count || 0, "临床问题行"],
        ["高风险", high, "需优先复核"],
        ["PubMed", s.total_pubmed_edges || 0, "召回边"],
        ["PDF/指南", s.total_pdf_evidence || 0, "召回证据"],
        ["实体", String(linked.pubmed_count || 0) + " / " + String(linked.pdf_count || 0), "PubMed / PDF"]
      ].map(item =>
        "<div class=\"stat\"><span>" + h(item[0]) + "</span><strong>" + h(item[1]) +
        "</strong><span>" + h(item[2]) + "</span></div>"
      ).join("");
    }

    function renderIssueList() {
      const rows = filteredRows();
      els.issueCount.textContent = String(rows.length) + " / " + String(rowsForCase().length);
      if (!rows.length) {
        els.issueList.innerHTML = "<div class=\"empty-list\">无匹配问题。</div>";
        state.issueId = "";
        return;
      }
      if (!state.issueId || !rows.some(row => row.issue_id === state.issueId)) {
        state.issueId = rows[0].issue_id;
      }
      els.issueList.innerHTML = rows.map(row => {
        const active = row.issue_id === state.issueId ? " active" : "";
        const pubmed = Number(row.pubmed_edge_count || 0);
        const pdf = Number(row.pdf_evidence_count || 0);
        return "<button class=\"issue-item" + active + "\" data-issue=\"" + h(row.issue_id) + "\">" +
          "<div class=\"issue-top\"><div class=\"issue-title\">" + h(row.clinical_issue) + "</div>" +
          "<span class=\"badge " + riskClass(row.risk_level) + "\">" + h(row.risk_level) + "</span></div>" +
          "<div class=\"issue-fact\">" + h(shortText(row.patient_fact, 96)) + "</div>" +
          "<div class=\"mini-metrics\">" +
          "<span class=\"badge source-pubmed\">PubMed " + h(pubmed) + "</span>" +
          "<span class=\"badge source-pdf\">PDF " + h(pdf) + "</span>" +
          "</div></button>";
      }).join("");
      els.issueList.querySelectorAll("[data-issue]").forEach(btn => {
        btn.addEventListener("click", () => {
          state.issueId = btn.getAttribute("data-issue") || "";
          state.activeEvidence = -1;
          render();
        });
      });
    }

    function selectedRow() {
      const rows = rowsForCase();
      return rows.find(row => row.issue_id === state.issueId) || filteredRows()[0] || rows[0] || null;
    }

    function evidenceMarkup(row) {
      const evidence = row.top_evidence || [];
      if (!evidence.length) {
        return "<div class=\"empty-list\">未召回可展示证据。</div>";
      }
      return evidence.map((item, idx) => {
        const active = idx === state.activeEvidence ? " active" : "";
        return "<button class=\"evidence-item" + active + "\" data-evidence=\"" + idx + "\">" +
          "<div class=\"mini-metrics\">" +
          "<span class=\"badge " + sourceClass(item.source) + "\">" + h(item.source || "PDF") + "</span>" +
          "<span class=\"badge\">" + h(item.tier || "tier") + "</span>" +
          "<span class=\"badge\">" + h(item.role || "role") + "</span></div>" +
          "<div class=\"triple\">" + h(item.triple) + "</div>" +
          "<div class=\"snippet\">" + h(item.snippet) + "</div></button>";
      }).join("");
    }

    function renderDetail() {
      const row = selectedRow();
      if (!row) {
        els.detail.innerHTML = "<div class=\"empty-list\">无可展示问题。</div>";
        return;
      }
      const missing = String(row.missing_information || "").split("；").filter(Boolean);
      els.detail.innerHTML =
        "<div class=\"issue-header\">" +
          "<div><h1>" + h(row.clinical_issue) + "</h1><p>" + h(row.agent_judgment) + "</p></div>" +
          "<div class=\"mini-metrics\">" +
            "<span class=\"badge " + riskClass(row.risk_level) + "\">风险 " + h(row.risk_level) + "</span>" +
            "<span class=\"badge source-pubmed\">PubMed " + h(row.pubmed_edge_count || 0) + "</span>" +
            "<span class=\"badge source-pdf\">PDF " + h(row.pdf_evidence_count || 0) + "</span>" +
          "</div></div>" +
        "<div class=\"section-grid\">" +
          "<section class=\"section\"><div class=\"section-title\"><i data-lucide=\"clipboard-list\"></i>决策对齐</div>" +
            "<div class=\"kv\">" +
              "<div class=\"kv-row\"><label>患者事实</label><div>" + h(row.patient_fact) + "</div></div>" +
              "<div class=\"kv-row\"><label>证据来源</label><div>" + h(row.evidence_source) + "</div></div>" +
              "<div class=\"kv-row\"><label>缺失信息</label><div>" + h(missing.join("；") || "无") + "</div></div>" +
              "<div class=\"kv-row\"><label>任务</label><div>" + h(row.task_id) + "</div></div>" +
            "</div></section>" +
          "<section class=\"section\"><div class=\"section-title\"><i data-lucide=\"git-branch\"></i>证据三元组</div>" +
            "<div class=\"graph-wrap\"><div id=\"issue-graph\"></div><div id=\"empty-graph\" class=\"empty-graph\"></div></div></section>" +
        "</div>" +
        "<section class=\"section\"><div class=\"section-title\"><i data-lucide=\"book-open\"></i>证据片段</div>" +
          "<div id=\"evidence-list\" class=\"evidence-list\">" + evidenceMarkup(row) + "</div></section>";

      const list = document.getElementById("evidence-list");
      if (list) {
        list.querySelectorAll("[data-evidence]").forEach(btn => {
          btn.addEventListener("click", () => {
            state.activeEvidence = Number(btn.getAttribute("data-evidence"));
            renderDetail();
            renderRightPanel();
            if (window.lucide) window.lucide.createIcons();
          });
        });
      }
      renderGraph(row);
      if (window.lucide) window.lucide.createIcons();
    }

    function graphElements(row) {
      const evidence = row.top_evidence || [];
      const nodes = new Map();
      const edges = [];
      evidence.forEach((item, idx) => {
        const triple = parseTriple(item.triple);
        const sourceId = "n" + triple.source;
        const targetId = "n" + triple.target;
        nodes.set(sourceId, { data: { id: sourceId, label: triple.source, kind: sourceClass(item.source) } });
        nodes.set(targetId, { data: { id: targetId, label: triple.target, kind: sourceClass(item.source) } });
        edges.push({
          data: {
            id: "e" + String(idx),
            source: sourceId,
            target: targetId,
            label: triple.predicate,
            sourceKind: sourceClass(item.source),
            active: idx === state.activeEvidence ? "yes" : "no"
          }
        });
      });
      return Array.from(nodes.values()).concat(edges);
    }

    function renderGraph(row) {
      const container = document.getElementById("issue-graph");
      const empty = document.getElementById("empty-graph");
      if (!container || !empty) return;
      if (cy) {
        cy.destroy();
        cy = null;
      }
      const elements = graphElements(row);
      if (!elements.length || typeof cytoscape === "undefined") {
        empty.textContent = "未召回可展示证据。";
        container.style.display = "none";
        return;
      }
      empty.textContent = "";
      container.style.display = "block";
      cy = cytoscape({
        container,
        elements,
        layout: { name: "cose", animate: false, padding: 28, nodeRepulsion: 5200, idealEdgeLength: 120 },
        style: [
          {
            selector: "node",
            style: {
              "background-color": "#f9fbfb",
              "border-color": "#22736f",
              "border-width": 2,
              "label": "data(label)",
              "font-size": 11,
              "font-family": "Microsoft YaHei, Segoe UI, sans-serif",
              "color": "#18212a",
              "text-wrap": "wrap",
              "text-max-width": 120,
              "text-valign": "center",
              "text-halign": "center",
              "width": 54,
              "height": 54
            }
          },
          {
            selector: "edge",
            style: {
              "curve-style": "bezier",
              "target-arrow-shape": "triangle",
              "target-arrow-color": "#78858f",
              "line-color": "#9aa6ae",
              "width": 2,
              "label": "data(label)",
              "font-size": 9,
              "color": "#3b4750",
              "text-background-color": "#ffffff",
              "text-background-opacity": 0.92,
              "text-background-padding": 3
            }
          },
          {
            selector: "edge[active = 'yes']",
            style: {
              "line-color": "#b0443e",
              "target-arrow-color": "#b0443e",
              "width": 4,
              "z-index": 10
            }
          }
        ]
      });
      cy.on("tap", "edge", evt => {
        const id = String(evt.target.id()).replace("e", "");
        state.activeEvidence = Number(id);
        renderDetail();
        renderRightPanel();
      });
    }

    function renderRightPanel() {
      const c = currentCase();
      const row = selectedRow();
      const patient = c.patient || {};
      const missing = row ? String(row.missing_information || "").split("；").filter(Boolean) : [];
      const facts = rowsForCase().map(item =>
        "<div class=\"fact-pill\"><strong>" + h(item.clinical_issue) + "</strong>" + h(item.patient_fact) + "</div>"
      ).join("");
      const missingMarkup = missing.length ? missing.map(item =>
        "<button class=\"missing-item\" data-missing=\"" + h(item) + "\"><i data-lucide=\"square\"></i><span>" + h(item) + "</span></button>"
      ).join("") : "<div class=\"empty-list\">无缺失信息。</div>";
      const constraints = (c.usage_constraints || []).map(item =>
        "<div class=\"constraint-item\">" + h(item) + "</div>"
      ).join("");

      els.right.innerHTML =
        "<section class=\"side-section\"><h3><i data-lucide=\"user-round\"></i>病例</h3><div class=\"side-body\">" +
          "<div class=\"fact-pill\"><strong>姓名</strong>" + h(patient.name || c.case_name || c.case_id) + "</div>" +
          "<div class=\"fact-pill\"><strong>年龄/性别</strong>" + h([patient.age, patient.sex].filter(Boolean).join(" / ") || "未提供") + "</div>" +
          "<div class=\"fact-pill\"><strong>来源</strong>" + h(c.case_file || c.json_file || "") + "</div>" +
        "</div></section>" +
        "<section class=\"side-section\"><h3><i data-lucide=\"list-checks\"></i>当前缺失信息</h3><div class=\"side-body\">" + missingMarkup + "</div></section>" +
        "<section class=\"side-section\"><h3><i data-lucide=\"shield-alert\"></i>使用边界</h3><div class=\"side-body\">" + constraints + "</div></section>" +
        "<section class=\"side-section\"><h3><i data-lucide=\"file-text\"></i>患者事实</h3><div class=\"side-body\">" + facts + "</div></section>";

      els.right.querySelectorAll("[data-missing]").forEach(btn => {
        btn.addEventListener("click", () => {
          btn.classList.toggle("checked");
          const icon = btn.querySelector("svg");
          if (icon) {
            icon.setAttribute("data-lucide", btn.classList.contains("checked") ? "check-square" : "square");
            if (window.lucide) window.lucide.createIcons();
          }
        });
      });
      if (window.lucide) window.lucide.createIcons();
    }

    function showToast(text) {
      els.toast.textContent = text;
      els.toast.classList.add("show");
      window.setTimeout(() => els.toast.classList.remove("show"), 1600);
    }

    function copyCurrentIssue() {
      const row = selectedRow();
      if (!row) return;
      const text = [
        row.clinical_issue,
        "患者事实：" + row.patient_fact,
        "Agent判断：" + row.agent_judgment,
        "证据来源：" + row.evidence_source,
        "缺失信息：" + row.missing_information,
        "风险级别：" + row.risk_level
      ].join("\n");
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(() => showToast("已复制当前问题摘要。")).catch(() => showToast("复制失败。"));
      } else {
        showToast("当前浏览器不支持复制。");
      }
    }

    function render() {
      renderSummary();
      renderIssueList();
      renderDetail();
      renderRightPanel();
      if (window.lucide) window.lucide.createIcons();
    }

    function bindEvents() {
      renderCaseSelect();
      els.caseSelect.addEventListener("change", () => {
        state.caseId = els.caseSelect.value;
        state.issueId = "";
        state.activeEvidence = -1;
        render();
      });
      els.query.addEventListener("input", () => {
        state.query = els.query.value;
        state.issueId = "";
        state.activeEvidence = -1;
        render();
      });
      els.riskFilter.addEventListener("change", () => {
        state.risk = els.riskFilter.value;
        state.issueId = "";
        state.activeEvidence = -1;
        render();
      });
      els.sourceFilter.addEventListener("change", () => {
        state.source = els.sourceFilter.value;
        state.issueId = "";
        state.activeEvidence = -1;
        render();
      });
      els.reset.addEventListener("click", () => {
        state.query = "";
        state.risk = "all";
        state.source = "all";
        state.issueId = "";
        state.activeEvidence = -1;
        els.query.value = "";
        els.riskFilter.value = "all";
        els.sourceFilter.value = "all";
        render();
      });
      els.copy.addEventListener("click", copyCurrentIssue);
    }

    bindEvents();
    render();
  </script>
</body>
</html>
"""
    )

    return template.safe_substitute(
        data_json=data_json,
        generated_at=generated_at,
        case_count=case_count,
        primary_case_name=primary_case_name,
    )


def main() -> None:
    boards = load_boards()
    OUTPUT_HTML.write_text(render_html(boards), encoding="utf-8")
    print(f"cases: {len(boards)}")
    print(f"html: {OUTPUT_HTML}")


if __name__ == "__main__":
    main()
