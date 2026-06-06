"""用本地 .env 的真实 key，预计算 患者A / demo 的「带 LLM 增强」结果，写回预计算 json。

目的：线上（Streamlit Cloud）不放任何 key，直接读这两份缓存即可展示 LLM 增强效果，
零 key 泄露、零额度消耗。改了 prompt / 模型后重跑本脚本即可更新结果。

注意：本脚本会真实调用 DeepSeek API、消耗少量额度（一次性）。
前置：.env 里 DEEPSEEK_API_KEY 为有效 key，且 LLM_ENABLED=1。
运行：& 'D:\\Anaconda3\\python.exe' precompute_results.py
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
BOARD_AGENT_FILE = BASE / "16_clinical_decision_board.py"
CASES = [
    ("patientA", BASE / "患者A_透析前诊疗资料与处方总结.md"),
    ("demo", BASE / "10_demo_patient_case.txt"),
]


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> None:
    from llm_client import load_llm_config

    cfg = load_llm_config()
    print(f"LLM can_call={cfg.can_call}  model={cfg.model}  base={cfg.base_url}")
    if not cfg.can_call:
        raise SystemExit("LLM 未启用或无 key：请在 .env 设置有效的 DEEPSEEK_API_KEY 且 LLM_ENABLED=1。")

    board = load_module(BOARD_AGENT_FILE, "board_agent_precompute")
    for case_id, case_file in CASES:
        text = case_file.read_text(encoding="utf-8")
        print(f"[{case_id}] 运行 agents（含 LLM 调用，可能耗时与额度）…")
        agent_output = board.run_agents(text)
        result_board = board.build_board(agent_output)
        out = BASE / f"18_streamlit_{case_id}_result.json"
        out.write_text(
            json.dumps({"agent_output": agent_output, "board": result_board}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        active = (result_board.get("llm_enrichment", {}) or {}).get("status", {}).get("active")
        print(f"[{case_id}] 已写 {out.name}  llm_active={active}")
    print("done")


if __name__ == "__main__":
    main()
