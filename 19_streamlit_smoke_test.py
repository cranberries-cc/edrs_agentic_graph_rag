"""阶段 25 冒烟测试：验证流程动画 payload 与 HTML 注入，不依赖浏览器、不发真实 API。

期望输出：smoke_ok / tasks=6 / board=6，以及非空的原始召回数。
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load_app():
    # 19_streamlit_app.py 以数字开头，不能普通 import，用 importlib 加载验证其可解析。
    spec = importlib.util.spec_from_file_location("streamlit_app_19_smoke", ROOT / "19_streamlit_app.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot import 19_streamlit_app.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    os.environ["LLM_ENABLED"] = "0"  # 阻止任何真实 DeepSeek 调用
    import flow_animation

    result = json.loads((ROOT / "18_streamlit_patientA_result.json").read_text(encoding="utf-8"))
    case_text = (ROOT / "患者A_透析前诊疗资料与处方总结.md").read_text(encoding="utf-8")

    payload = flow_animation.build_animation_payload(result["agent_output"], result["board"], case_text)

    assert len(payload["tasks"]) == 6, f"expected 6 tasks, got {len(payload['tasks'])}"
    assert len(payload["board"]) == 6, f"expected 6 board rows, got {len(payload['board'])}"
    assert payload["meta"]["raw_pubmed"] > 0, "PubMed raw recall should be positive"
    assert payload["meta"]["raw_pdf"] > 0, "PDF raw recall should be positive"
    assert payload["meta"]["case_excerpt"], "case excerpt should not be empty"
    assert any(t["pubmed_edges"] or t["pdf_edges"] for t in payload["tasks"]), "tasks must carry evidence edges"
    assert all("risk_key" in row for row in payload["board"]), "board rows need risk_key"

    html = flow_animation.render_animation_html(payload)
    assert flow_animation.PAYLOAD_PLACEHOLDER not in html, "payload placeholder must be replaced"
    assert 'id="flow-data"' in html, "data script tag missing"
    assert "</script>" in html and len(html) > 8000, "rendered html looks too small"

    # 确认 Streamlit 壳能被加载（语法 + 依赖完整），不调用 main()。
    app = load_app()
    assert hasattr(app, "main") and hasattr(app, "board_dataframe")

    print("smoke_ok")
    print(f"tasks={len(payload['tasks'])}")
    print(f"board={len(payload['board'])}")
    print(f"raw_pubmed={payload['meta']['raw_pubmed']}")
    print(f"raw_pdf={payload['meta']['raw_pdf']}")
    print(f"html_len={len(html)}")


if __name__ == "__main__":
    main()
