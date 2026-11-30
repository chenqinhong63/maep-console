"use client";

import { useEffect, useMemo, useState } from "react";
import { useAuth } from "@/lib/auth";
import { api, type Subtask, type Task } from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, PageHeader, Panel, StatusBadge } from "@/components/ui";
import { ROLE_LABELS } from "@/lib/labels";

const PIPELINE = ["manager", "planner", "workers", "reviewer", "reporter"] as const;

function nodeTone(status: string | undefined) {
  if (status === "COMPLETED" || status === "ok") return "border-[var(--ok)]/50 bg-[var(--ok)]/15 text-[var(--ok)]";
  if (status === "FAILED" || status === "error") return "border-[var(--danger)]/50 bg-[var(--danger)]/15 text-[var(--danger)]";
  if (status === "RUNNING" || status === "WAITING_APPROVAL")
    return "border-[var(--warn)]/50 bg-[var(--warn)]/15 text-[var(--warn)] flow-pulse";
  return "border-[var(--line)] bg-[var(--bg-1)] text-[var(--muted)]";
}

export default function CollabPage() {
  const { token } = useAuth();
  const [tasks, setTasks] = useState<Task[]>([]);
  const [taskId, setTaskId] = useState("");
  const [subtasks, setSubtasks] = useState<Subtask[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    api
      .listTasks(token)
      .then(async (list) => {
        setTasks(list);
        const id = list[0]?.id || "";
        setTaskId(id);
        if (id) setSubtasks(await api.listSubtasks(token, id));
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [token]);

  useEffect(() => {
    if (!token || !taskId) return;
    api.listSubtasks(token, taskId).then(setSubtasks).catch((e) => setError(e.message));
  }, [token, taskId]);

  const task = tasks.find((t) => t.id === taskId) || null;

  const stageStatus = useMemo(() => {
    const result = (task?.result || {}) as Record<string, unknown>;
    const hasWorkers = Boolean(result.workers);
    return {
      manager: result.manager ? "COMPLETED" : task?.status === "RUNNING" ? "RUNNING" : task?.status,
      planner: task?.plan && Object.keys(task.plan).length ? "COMPLETED" : undefined,
      workers: hasWorkers ? "COMPLETED" : subtasks.some((s) => s.status === "FAILED") ? "FAILED" : undefined,
      reviewer: result.review ? ((result.review as { approved?: boolean }).approved === false ? "FAILED" : "COMPLETED") : undefined,
      reporter: result.report ? "COMPLETED" : task?.status === "FAILED" ? "FAILED" : undefined,
    } as Record<string, string | undefined>;
  }, [task, subtasks]);

  if (loading) return <LoadingBlock />;

  return (
    <div className="animate-rise">
      <PageHeader
        title="多 Agent 协作中心"
        description="可视化 Manager 调度、角色分工、依赖与错误节点。"
      />
      <ErrorBanner message={error} />

      <div className="mb-4">
        <select className="field max-w-md" value={taskId} onChange={(e) => setTaskId(e.target.value)}>
          {tasks.map((t) => (
            <option key={t.id} value={t.id}>
              {t.title} · {t.status}
            </option>
          ))}
        </select>
      </div>

      {!task ? (
        <EmptyState title="暂无任务可展示" hint="先在任务中心创建并运行一条流水线。" />
      ) : (
        <div className="space-y-4">
          <Panel>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-[family-name:var(--font-display)] text-lg">{task.title}</h2>
              <StatusBadge status={task.status} />
            </div>
            <div className="mt-6 overflow-x-auto pb-2">
              <div className="flex min-w-[720px] items-center gap-2">
                {PIPELINE.map((node, idx) => (
                  <div key={node} className="flex items-center gap-2">
                    <div
                      className={`min-w-[110px] rounded-lg border px-3 py-4 text-center text-sm ${nodeTone(
                        stageStatus[node] || (task.status === "PENDING" ? "PENDING" : undefined),
                      )}`}
                    >
                      <p className="font-medium">
                        {node === "workers" ? "执行组" : ROLE_LABELS[node] || node}
                      </p>
                      <p className="mt-1 text-xs opacity-80">
                        {stageStatus[node] || (idx === 0 ? task.status : "等待")}
                      </p>
                    </div>
                    {idx < PIPELINE.length - 1 && (
                      <div className="h-px w-8 bg-[var(--accent)]/40 flow-pulse" />
                    )}
                  </div>
                ))}
              </div>
            </div>
          </Panel>

          <Panel>
            <h3 className="text-sm text-[var(--accent)]">子任务依赖与进度</h3>
            <ul className="mt-3 space-y-2">
              {subtasks.map((s) => (
                <li key={s.id} className="rounded-md border border-[var(--line)] px-3 py-3 text-sm">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium">{s.name}</span>
                    <StatusBadge status={s.status} />
                  </div>
                  <p className="mt-1 text-xs text-[var(--muted)]">
                    角色 {ROLE_LABELS[String(s.input?.role || "")] || String(s.input?.role || "—")} · 优先级{" "}
                    {s.priority}
                    {Array.isArray(s.depends_on) && s.depends_on.length > 0
                      ? ` · 依赖 ${s.depends_on.join(", ")}`
                      : " · 无前置依赖"}
                  </p>
                </li>
              ))}
              {subtasks.length === 0 && (
                <EmptyState title="尚无子任务图" hint="运行任务后将展示 Planner 拆解结果。" />
              )}
            </ul>
          </Panel>
        </div>
      )}
    </div>
  );
}
