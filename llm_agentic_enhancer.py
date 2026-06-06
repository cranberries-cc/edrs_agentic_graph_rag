from __future__ import annotations

import json
from typing import Any

from llm_client import LLMClient, LLMConfig, load_llm_config


LOGICAL_AGENTS = [
    {
        "name": "Clinical Parser Agent",
        "role": "从病例和规则解析结果中复核患者事实，不直接生成医嘱。",
    },
    {
        "name": "Graph Query Planner Agent",
        "role": "把患者事实转成可检索的图谱问题、焦点实体和扩展检索词。",
    },
    {
        "name": "Evidence Fusion Critic Agent",
        "role": "基于 PubMed 与说明书/指南证据进行重排、融合解释和安全边界审查。",
    },
]


SYSTEM_PROMPT = """你是血液透析临床决策辅助系统中的 LLM agent。
必须遵守：
1. 只能基于输入的患者事实和证据三元组作答，不能补充未提供的医学事实。
2. 输出是证据辅助判断，不是医嘱。
3. ASSOCIATED_WITH 只能表述为相关，不能写成因果。
4. 没有剂量、禁忌或处方调整直接证据时，必须明确证据不足。
5. 只输出 JSON 对象，不要 Markdown。"""


def compact(value: Any, limit: int = 900) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "..."


def compact_json(value: Any, limit: int = 6000) -> str:
    return compact(json.dumps(value, ensure_ascii=False), limit)


def public_status(config: LLMConfig) -> dict[str, Any]:
    status = config.public_dict()
    status["logical_agents"] = LOGICAL_AGENTS
    status["mode"] = "single_model_three_logical_agents"
    status["description"] = "一个 DeepSeek/OpenAI-compatible 模型实例，被三个逻辑 LLM agent 以不同 prompt 复用。"
    return status


def disabled_enrichment(config: LLMConfig) -> dict[str, Any]:
    return {
        "status": {
            **public_status(config),
            "active": False,
            "reason": "LLM disabled or API key missing. Set DEEPSEEK_API_KEY and optionally DEEPSEEK_MODEL.",
        },
        "case_parser": {},
        "query_planner": {},
        "evidence_fusion_critic": {},
        "errors": [],
    }


def enrich_with_llm(agent_output: dict[str, Any], board: dict[str, Any]) -> dict[str, Any]:
    config = load_llm_config()
    if not config.can_call:
        enrichment = disabled_enrichment(config)
        agent_output["llm_enrichment"] = enrichment
        board["llm_enrichment"] = enrichment
        return enrichment

    client = LLMClient(config)
    enrichment: dict[str, Any] = {
        "status": {**public_status(config), "active": True},
        "case_parser": {},
        "query_planner": {},
        "evidence_fusion_critic": {},
        "errors": [],
    }

    case_result = _safe_call(
        client,
        "Clinical Parser Agent",
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "请复核病例结构化结果，输出 JSON："
                    "{summary: string, key_facts: string[], missing_or_uncertain: string[], safety_note: string}。\n"
                    f"原始病例摘要：{compact(agent_output.get('case_text', ''), 3500)}\n"
                    f"规则结构化结果：{compact_json(agent_output.get('patient', {}), 3500)}"
                ),
            },
        ],
    )
    enrichment["case_parser"] = case_result

    planner_result = _safe_call(
        client,
        "Graph Query Planner Agent",
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "请把患者事实转成图谱检索任务。输出 JSON："
                    "{tasks: [{task_id: string, llm_query: string, graph_query_terms: string[], why: string}]}。\n"
                    "不要删除已有任务，只能补充更聚焦的 query 表达。\n"
                    f"患者事实：{compact_json(agent_output.get('patient', {}), 3500)}\n"
                    f"现有任务：{compact_json(agent_output.get('tasks', []), 4500)}"
                ),
            },
        ],
    )
    enrichment["query_planner"] = planner_result
    _attach_llm_queries(agent_output, planner_result)

    fusion_result = _safe_call(
        client,
        "Evidence Fusion Critic Agent",
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    "请审查每个临床问题的患者事实、规则判断、缺失信息和代表证据。"
                    "输出 JSON：{rows: [{issue_id: string, llm_judgment: string, "
                    "evidence_logic_steps: string[], selected_evidence_triples: string[], "
                    "missing_info_check: string, confidence: string, safety_flags: string[]}]}。\n"
                    "llm_judgment 必须简洁，不能输出医嘱。selected_evidence_triples 只能从输入证据中选择。\n"
                    f"Board 行：{compact_json(_board_rows_for_llm(board), 11000)}"
                ),
            },
        ],
    )
    enrichment["evidence_fusion_critic"] = fusion_result
    _attach_fusion_results(board, fusion_result)

    errors = [
        result
        for result in [case_result, planner_result, fusion_result]
        if isinstance(result, dict) and result.get("error")
    ]
    enrichment["errors"] = errors
    agent_output["llm_enrichment"] = enrichment
    board["llm_enrichment"] = enrichment
    return enrichment


def _safe_call(
    client: LLMClient,
    agent_name: str,
    messages: list[dict[str, str]],
    *,
    max_tokens: int | None = None,
) -> dict[str, Any]:
    try:
        result = client.chat_json(messages, max_tokens=max_tokens)
        result["_agent_name"] = agent_name
        return result
    except Exception as exc:  # noqa: BLE001 - keep clinical pipeline available if LLM fails.
        return {"_agent_name": agent_name, "error": str(exc)}


def _attach_llm_queries(agent_output: dict[str, Any], planner_result: dict[str, Any]) -> None:
    tasks = planner_result.get("tasks", [])
    if not isinstance(tasks, list):
        return
    by_task = {
        str(item.get("task_id", "")): item
        for item in tasks
        if isinstance(item, dict) and item.get("task_id")
    }
    for task in agent_output.get("tasks", []):
        item = by_task.get(task.get("task_id", ""))
        if not item:
            continue
        task["llm_query"] = item.get("llm_query", "")
        task["llm_query_terms"] = item.get("graph_query_terms", [])
        task["llm_query_reason"] = item.get("why", "")


def _attach_fusion_results(board: dict[str, Any], fusion_result: dict[str, Any]) -> None:
    rows = fusion_result.get("rows", [])
    if not isinstance(rows, list):
        return
    by_issue = {
        str(item.get("issue_id", "")): item
        for item in rows
        if isinstance(item, dict) and item.get("issue_id")
    }
    for row in board.get("board_rows", []):
        item = by_issue.get(row.get("issue_id", ""))
        if not item:
            continue
        row["llm_judgment"] = item.get("llm_judgment", "")
        row["llm_evidence_logic_steps"] = item.get("evidence_logic_steps", [])
        row["llm_selected_evidence_triples"] = item.get("selected_evidence_triples", [])
        row["llm_missing_info_check"] = item.get("missing_info_check", "")
        row["llm_confidence"] = item.get("confidence", "")
        row["llm_safety_flags"] = item.get("safety_flags", [])


def _board_rows_for_llm(board: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for row in board.get("board_rows", []):
        rows.append(
            {
                "issue_id": row.get("issue_id", ""),
                "clinical_issue": row.get("clinical_issue", ""),
                "patient_fact": row.get("patient_fact", ""),
                "deterministic_judgment": row.get("agent_judgment", ""),
                "evidence_source": row.get("evidence_source", ""),
                "missing_information": row.get("missing_information", ""),
                "risk_level": row.get("risk_level", ""),
                "top_evidence": row.get("top_evidence", []),
            }
        )
    return rows
