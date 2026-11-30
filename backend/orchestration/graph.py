"""LangGraph main pipeline: Manager → Planner → workers → Reviewer → Reporter."""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from langgraph.graph import END, StateGraph

from backend.agents.protocol import AgentRequest
from backend.agents.registry import registry
from backend.orchestration.context import get_knowledge_tool, get_memory_tool
from backend.orchestration.state import GraphState


def _req(state: GraphState, role: str, extra: dict[str, Any] | None = None) -> AgentRequest:
    payload = {
        "goal": state.get("goal", ""),
        "title": state.get("title", ""),
        **(extra or {}),
    }
    return AgentRequest(
        task_id=UUID(state["task_id"]),
        organization_id=UUID(state["organization_id"]),
        project_id=UUID(state["project_id"]),
        role=role,
        input=payload,
        locale=state.get("locale") or "zh-CN",
    )


def manager_node(state: GraphState) -> GraphState:
    if state.get("cancel_requested"):
        return {"status": "CANCELLED", "error": "任务已取消"}
    resp = registry.get("manager").run(_req(state, "manager"))
    if resp.status != "success":
        return {"status": "FAILED", "error": resp.error or "Manager 失败"}
    return {"manager_output": resp.output, "status": "RUNNING"}


def planner_node(state: GraphState) -> GraphState:
    if state.get("cancel_requested"):
        return {"status": "CANCELLED", "error": "任务已取消"}
    resp = registry.get("planner").run(
        _req(state, "planner", {"manager": state.get("manager_output") or {}})
    )
    if resp.status != "success":
        return {"status": "FAILED", "error": resp.error or "Planner 失败"}
    return {"plan": resp.output, "status": "RUNNING"}


def _share_memory(state: GraphState, role: str, output: dict[str, Any]) -> dict[str, Any]:
    """Research writes shared memory; Analyst recalls it — proves cross-agent sharing."""
    tool = get_memory_tool()
    if tool is None:
        return {}
    org_id = UUID(state["organization_id"])
    project_id = UUID(state["project_id"])
    task_id = UUID(state["task_id"])
    goal = state.get("goal") or ""

    if role == "research":
        text = str(output.get("report") or output.get("findings") or goal)
        saved = tool.remember(
            organization_id=org_id,
            content=f"【调研记忆】{text}",
            memory_type="experience",
            project_id=project_id,
            task_id=task_id,
            source_agent="research",
            auto_approve=True,
        )
        return {"memory_write": saved}

    if role == "analyst":
        hits = tool.recall(
            organization_id=org_id,
            query="调研",
            project_id=project_id,
            include_pending=False,
            limit=5,
        )
        return {"memory_hits": hits}

    if role == "knowledge":
        know = get_knowledge_tool()
        citations: list[dict[str, Any]] = []
        if know is not None:
            citations = know.retrieve(
                organization_id=org_id,
                query=goal,
                project_id=project_id,
                top_k=3,
            )
        saved = None
        if tool is not None and citations:
            saved = tool.remember(
                organization_id=org_id,
                content=f"【知识检索】{citations[0]['content']}",
                memory_type="note",
                project_id=project_id,
                task_id=task_id,
                source_agent="knowledge",
                auto_approve=True,
            )
        elif tool is not None:
            saved = tool.remember(
                organization_id=org_id,
                content=f"【知识记忆】未命中文档，目标摘要：{goal}",
                memory_type="note",
                project_id=project_id,
                task_id=task_id,
                source_agent="knowledge",
                auto_approve=True,
            )
        return {"knowledge_hits": citations, "memory_write": saved, "citations": citations}

    return {}


def workers_node(state: GraphState) -> GraphState:
    if state.get("cancel_requested"):
        return {"status": "CANCELLED", "error": "任务已取消"}
    plan = state.get("plan") or {}
    subtasks = list(plan.get("subtasks") or [])
    # Topological-ish: run by priority then name; respect depends_on by skipping until deps done.
    done: set[str] = set()
    outputs: dict[str, Any] = {}
    pending = list(subtasks)
    guard = 0
    while pending and guard < 50:
        guard += 1
        progressed = False
        for item in list(pending):
            deps = set(item.get("depends_on") or [])
            if not deps.issubset(done):
                continue
            role = item.get("role") or "research"
            name = item.get("name") or role
            resp = registry.get(role).run(
                _req(
                    state,
                    role,
                    {
                        "subtask_name": name,
                        "prior_outputs": outputs,
                        "manager": state.get("manager_output") or {},
                    },
                )
            )
            if resp.status != "success":
                return {
                    "status": "FAILED",
                    "error": resp.error or f"{role} 失败",
                    "worker_outputs": outputs,
                }
            mem_meta = _share_memory(state, role, resp.output or {})
            outputs[name] = {"role": role, "output": resp.output, **mem_meta}
            done.add(name)
            pending.remove(item)
            progressed = True
        if not progressed:
            # Cycle or unmet deps — run remaining in priority order.
            for item in pending:
                role = item.get("role") or "research"
                name = item.get("name") or role
                resp = registry.get(role).run(_req(state, role, {"subtask_name": name}))
                mem_meta = _share_memory(state, role, resp.output or {})
                outputs[name] = {"role": role, "output": resp.output, "forced": True, **mem_meta}
            break
    return {"worker_outputs": outputs, "status": "RUNNING"}


def reviewer_node(state: GraphState) -> GraphState:
    if state.get("cancel_requested"):
        return {"status": "CANCELLED", "error": "任务已取消"}
    resp = registry.get("reviewer").run(
        _req(
            state,
            "reviewer",
            {
                "worker_outputs": state.get("worker_outputs") or {},
                "plan": state.get("plan") or {},
            },
        )
    )
    if resp.status != "success":
        return {"status": "FAILED", "error": resp.error or "Reviewer 失败"}
    review = resp.output
    if not review.get("approved", False):
        return {"review": review, "status": "FAILED", "error": "审核未通过"}
    return {"review": review, "status": "RUNNING"}


def reporter_node(state: GraphState) -> GraphState:
    if state.get("cancel_requested"):
        return {"status": "CANCELLED", "error": "任务已取消"}
    resp = registry.get("reporter").run(
        _req(
            state,
            "reporter",
            {
                "worker_outputs": state.get("worker_outputs") or {},
                "review": state.get("review") or {},
            },
        )
    )
    if resp.status != "success":
        return {"status": "FAILED", "error": resp.error or "Reporter 失败"}
    return {"report": resp.output, "status": "COMPLETED"}


def route_after_manager(state: GraphState) -> Literal["planner", "__end__"]:
    if state.get("status") in {"FAILED", "CANCELLED"}:
        return "__end__"
    return "planner"


def route_after_planner(state: GraphState) -> Literal["workers", "__end__"]:
    if state.get("status") in {"FAILED", "CANCELLED"}:
        return "__end__"
    return "workers"


def route_after_workers(state: GraphState) -> Literal["reviewer", "__end__"]:
    if state.get("status") in {"FAILED", "CANCELLED"}:
        return "__end__"
    return "reviewer"


def route_after_reviewer(state: GraphState) -> Literal["reporter", "__end__"]:
    if state.get("status") in {"FAILED", "CANCELLED"}:
        return "__end__"
    return "reporter"


def build_graph(checkpointer: Any | None = None):
    graph = StateGraph(GraphState)
    graph.add_node("manager", manager_node)
    graph.add_node("planner", planner_node)
    graph.add_node("workers", workers_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("reporter", reporter_node)

    graph.set_entry_point("manager")
    graph.add_conditional_edges("manager", route_after_manager, {"planner": "planner", "__end__": END})
    graph.add_conditional_edges("planner", route_after_planner, {"workers": "workers", "__end__": END})
    graph.add_conditional_edges(
        "workers", route_after_workers, {"reviewer": "reviewer", "__end__": END}
    )
    graph.add_conditional_edges(
        "reviewer", route_after_reviewer, {"reporter": "reporter", "__end__": END}
    )
    graph.add_edge("reporter", END)

    return graph.compile(checkpointer=checkpointer)
