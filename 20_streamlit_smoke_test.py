"""20_streamlit_app.py 的 smoke test：不启动 Streamlit runtime，不发真实 API。

强制 LLM_ENABLED=0 → 走患者A预计算结果；断言六个 agent 卡、决策板、双图谱子图叠加均正常。
运行：& 'D:\\Anaconda3\\python.exe' 20_streamlit_smoke_test.py
"""
import os
os.environ["LLM_ENABLED"] = "0"

import importlib.util
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


app = load(BASE / "20_streamlit_app.py", "app20_smoke")
import graph_viz

result = json.loads((BASE / "18_streamlit_patientA_result.json").read_text(encoding="utf-8"))
ao = result["agent_output"]
board = result["board"]

groups = app.case_fact_groups(ao.get("patient", {}))
assert len(groups) == 4, f"groups={len(groups)}"
align = app.entity_align_dataframe(ao.get("linked_entities", []))
assert len(align) > 0, "entity align empty"

rows = board["board_rows"]
assert len(rows) == 6, f"board_rows={len(rows)}"
assert rows[0].get("llm_judgment"), "board_row 缺 llm_judgment：预计算可能没带 LLM 增强"
tid0 = str(rows[0].get("task_id", ""))
pm0 = app.rows_for(ao, "retrieval", tid0)
tdf = app.triples_df(pm0)
assert len(tdf) == len(pm0), f"triples_df={len(tdf)} vs {len(pm0)}"

raw_pm, raw_pdf = app.raw_counts(ao)
assert raw_pm > 0 and raw_pdf > 0, (raw_pm, raw_pdf)

for which, key in [("pubmed", "retrieval"), ("pdf", "pdf_result")]:
    nodes_by_key, pos = graph_viz.compute_layout(which)
    assert len(pos) > 0, which
    by_task = ao[key]["by_task"]
    total_miss = 0
    for tid, rrows in by_task.items():
        nk, ep = graph_viz.subgraph_keys(rrows)
        total_miss += sum(1 for k in nk if k not in pos)
    assert total_miss == 0, f"{which} miss={total_miss}"
    tid0 = next(iter(by_task))
    nk, ep = graph_viz.subgraph_keys(by_task[tid0])
    fig = graph_viz.build_figure(which, nodes_by_key, pos, nk, ep, app.focus_for(ao, tid0), "t")
    assert len(fig.data) == 3, f"{which} traces={len(fig.data)}"

print("smoke_ok")
print("case_groups=", len(groups))
print("triples_rows=", len(tdf))
print("board_rows=", len(rows))
print("raw_pubmed=", raw_pm)
print("raw_pdf=", raw_pdf)
