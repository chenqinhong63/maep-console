"""Observability service: persist traces and aggregate success/cost metrics."""

from __future__ import annotations

from collections import defaultdict
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.database.models import AgentRun, MonitoringTrace, Task
from backend.monitoring.langfuse_adapter import LangfuseAdapter, get_langfuse_adapter
from backend.services.audit import write_audit


class MonitoringService:
    def __init__(self, db: Session, adapter: LangfuseAdapter | None = None) -> None:
        self.db = db
        self.adapter = adapter or get_langfuse_adapter()

    @property
    def mode(self) -> str:
        return self.adapter.mode

    def persist_trace(
        self,
        *,
        organization_id: UUID,
        task_id: UUID | None,
        agent_run_id: UUID | None,
        trace: dict[str, Any],
        name: str,
        status: str,
        input_payload: dict[str, Any] | None = None,
        output_payload: dict[str, Any] | None = None,
    ) -> MonitoringTrace:
        spans = list(trace.get("spans") or [])
        token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        cost = 0.0
        for span in spans:
            usage = span.get("token_usage") or {}
            token_usage["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
            token_usage["completion_tokens"] += int(usage.get("completion_tokens") or 0)
            token_usage["total_tokens"] += int(usage.get("total_tokens") or 0)
            cost += float(span.get("cost_usd") or 0)

        row = MonitoringTrace(
            organization_id=organization_id,
            task_id=task_id,
            agent_run_id=agent_run_id,
            external_trace_id=str(trace.get("trace_id") or ""),
            name=name,
            status=status,
            adapter_mode=str(trace.get("mode") or self.adapter.mode),
            input=input_payload or {},
            output=output_payload or {},
            spans=spans,
            token_usage=token_usage,
            cost_usd=round(cost, 6),
            scores=list(trace.get("scores") or []),
        )
        self.db.add(row)
        self.db.flush()
        return row

    def add_score(
        self,
        *,
        organization_id: UUID,
        trace_id: UUID,
        name: str,
        value: float,
        comment: str | None,
        actor_user_id: UUID | None,
    ) -> MonitoringTrace:
        row = self.db.get(MonitoringTrace, trace_id)
        if row is None or row.organization_id != organization_id:
            raise ValueError("轨迹不存在")
        entry = self.adapter.score(
            {
                "trace_id": row.external_trace_id,
                "mode": row.adapter_mode,
                "scores": list(row.scores or []),
            },
            name=name,
            value=value,
            comment=comment,
        )
        scores = list(row.scores or [])
        scores.append(entry)
        row.scores = scores
        write_audit(
            self.db,
            organization_id=organization_id,
            actor_user_id=actor_user_id,
            action="score",
            resource_type="monitoring_trace",
            resource_id=row.id,
            detail={"name": name, "value": value},
        )
        self.db.flush()
        self.db.refresh(row)
        return row

    def list_traces(
        self,
        *,
        organization_id: UUID,
        task_id: UUID | None = None,
        limit: int = 50,
    ) -> list[MonitoringTrace]:
        stmt = select(MonitoringTrace).where(MonitoringTrace.organization_id == organization_id)
        if task_id is not None:
            stmt = stmt.where(MonitoringTrace.task_id == task_id)
        stmt = stmt.order_by(MonitoringTrace.created_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def summary(self, *, organization_id: UUID) -> dict[str, Any]:
        tasks = list(
            self.db.scalars(select(Task).where(Task.organization_id == organization_id)).all()
        )
        total = len(tasks)
        by_status: dict[str, int] = defaultdict(int)
        for t in tasks:
            by_status[t.status] += 1
        completed = by_status.get("COMPLETED", 0)
        failed = by_status.get("FAILED", 0)
        decided = completed + failed
        success_rate = (completed / decided) if decided else 0.0
        error_rate = (failed / decided) if decided else 0.0

        traces = list(
            self.db.scalars(
                select(MonitoringTrace).where(MonitoringTrace.organization_id == organization_id)
            ).all()
        )
        total_tokens = sum(int((t.token_usage or {}).get("total_tokens") or 0) for t in traces)
        total_cost = round(sum(float(t.cost_usd or 0) for t in traces), 6)

        runs = list(
            self.db.scalars(
                select(AgentRun)
                .join(Task, Task.id == AgentRun.task_id)
                .where(Task.organization_id == organization_id)
            ).all()
        )
        run_ok = sum(1 for r in runs if r.status == "COMPLETED")
        run_fail = sum(1 for r in runs if r.status == "FAILED")

        return {
            "adapter_mode": self.mode,
            "tasks": {
                "total": total,
                "by_status": dict(by_status),
                "success_rate": round(success_rate, 4),
                "error_rate": round(error_rate, 4),
            },
            "agent_runs": {"total": len(runs), "completed": run_ok, "failed": run_fail},
            "tokens": {"total_tokens": total_tokens},
            "cost": {"total_usd": total_cost, "currency": "USD"},
            "traces": {"total": len(traces)},
        }
