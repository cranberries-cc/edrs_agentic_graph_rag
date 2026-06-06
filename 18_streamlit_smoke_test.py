from __future__ import annotations

import importlib.util
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent
APP_FILE = ROOT / "18_streamlit_app.py"


def load_app():
    spec = importlib.util.spec_from_file_location("streamlit_app_18_smoke", APP_FILE)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot import 18_streamlit_app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    os.environ["LLM_ENABLED"] = "0"
    app = load_app()
    case_text = (ROOT / "10_demo_patient_case.txt").read_text(encoding="utf-8")
    result = app.run_agentic_graph_rag(case_text)
    board = result["board"]
    agent_output = result["agent_output"]

    assert len(board["board_rows"]) == 6, "Board should contain 6 clinical issue rows"
    assert len(agent_output["tasks"]) == 6, "Agent should generate 6 query tasks"
    assert board["linked_entities"]["pubmed_count"] >= 1, "PubMed entity linking should not be empty"
    assert board["linked_entities"]["pdf_count"] >= 1, "PDF entity linking should not be empty"

    tables = app.load_graph_tables()
    assert len(tables["pubmed_nodes"]) > 0 and len(tables["pubmed_edges"]) > 0
    assert len(tables["pdf_nodes"]) > 0 and len(tables["pdf_edges"]) > 0

    sankey = app.make_sankey(agent_output, board)
    assert len(sankey.data) == 1, "Sankey figure should be populated"

    row = board["board_rows"][0]
    triple_fig = app.triples_to_network_figure(row)
    assert len(triple_fig.data) >= 1, "Triple network figure should be populated"

    pubmed_rows = app.graph_rows_for_task(agent_output, row["task_id"], "PubMed")
    pubmed_fig = app.rows_to_network_figure(pubmed_rows, "smoke", "PubMed")
    assert len(pubmed_fig.data) >= 1, "PubMed task graph should render"

    print("smoke_ok")
    print(f"board_rows={len(board['board_rows'])}")
    print(f"tasks={len(agent_output['tasks'])}")
    print(f"pubmed_entities={board['linked_entities']['pubmed_count']}")
    print(f"pdf_entities={board['linked_entities']['pdf_count']}")


if __name__ == "__main__":
    main()
