"""Deterministic mock LLM responses when no API key is configured."""

from __future__ import annotations

from typing import Any


def llm_available() -> bool:
    import os

    return bool(
        os.getenv("OPENAI_API_KEY")
        or os.getenv("ANTHROPIC_API_KEY")
        or os.getenv("LLM_GATEWAY_API_KEY")
    )


def mock_json(role: str, goal: str, locale: str = "zh-CN") -> dict[str, Any]:
    """Return structured Chinese mock outputs for each role."""
    if locale.startswith("zh"):
        catalog = {
            "manager": {
                "summary": f"已理解目标：{goal}",
                "complexity": "medium",
                "needs_approval": False,
                "notes": "将按标准流水线分配子任务。",
            },
            "planner": {
                "subtasks": [
                    {
                        "name": "调研与资料收集",
                        "role": "research",
                        "priority": 10,
                        "depends_on": [],
                    },
                    {
                        "name": "知识库检索",
                        "role": "knowledge",
                        "priority": 10,
                        "depends_on": [],
                    },
                    {
                        "name": "数据分析",
                        "role": "analyst",
                        "priority": 20,
                        "depends_on": ["调研与资料收集", "知识库检索"],
                    },
                    {
                        "name": "执行业务动作",
                        "role": "executor",
                        "priority": 30,
                        "depends_on": ["数据分析"],
                    },
                ]
            },
            "research": {
                "report": f"【调研】围绕「{goal}」整理的要点与来源摘要（模拟）。",
                "findings": ["关键背景已确认", "主要风险已列出", "建议优先验证假设 A"],
            },
            "knowledge": {
                "snippets": [
                    {"title": "内部规范摘录", "text": "（模拟）与目标相关的知识片段。"},
                ],
                "query": goal,
            },
            "analyst": {
                "metrics": {"confidence": 0.82, "risk_score": 0.31},
                "insight": f"数据分析表明「{goal}」可行，建议分阶段推进。",
            },
            "executor": {
                "actions": [{"tool": "mock.noop", "result": "ok"}],
                "message": "已完成模拟业务操作（未调用外部 MCP）。",
            },
            "reviewer": {
                "approved": True,
                "score": 0.9,
                "comments": "质量达标，可生成最终报告。",
            },
            "reporter": {
                "format": "markdown",
                "title": f"任务报告：{goal}",
                "body": (
                    f"# 任务报告\n\n## 目标\n{goal}\n\n"
                    "## 结论\n流水线已按 Manager → Planner → 执行 → Reviewer → Reporter 完成（模拟）。\n"
                ),
            },
        }
    else:
        catalog = {
            "manager": {"summary": f"Understood: {goal}", "complexity": "medium"},
            "planner": {"subtasks": []},
            "research": {"report": f"Research on {goal}"},
            "knowledge": {"snippets": []},
            "analyst": {"insight": f"Analysis for {goal}"},
            "executor": {"message": "noop"},
            "reviewer": {"approved": True, "score": 0.9},
            "reporter": {"body": f"# Report\n\n{goal}\n"},
        }
    return catalog.get(role, {"note": f"mock output for {role}", "goal": goal})
