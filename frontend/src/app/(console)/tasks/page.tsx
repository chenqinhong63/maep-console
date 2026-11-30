"use client";

import { FormEvent, Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useAuth } from "@/lib/auth";
import {
  api,
  type AgentRun,
  type Project,
  type Subtask,
  type Task,
} from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, PageHeader, Panel, StatusBadge } from "@/components/ui";

export default function TasksPage() {
  return (
    <Suspense fallback={<LoadingBlock />}>
      <TasksPageInner />
    </Suspense>
  );
}

function TasksPageInner() {
  const { token } = useAuth();
  const search = useSearchParams();
  const focus = search.get("focus");

  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState("");
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [subtasks, setSubtasks] = useState<Subtask[]>([]);
  const [runs, setRuns] = useState<AgentRun[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  const selected = useMemo(
    () => tasks.find((t) => t.id === selectedId) || null,
    [tasks, selectedId],
  );

  const loadDetail = useCallback(
    async (tok: string, taskId: string) => {
      const [subs, r] = await Promise.all([
        api.listSubtasks(tok, taskId),
        api.listRuns(tok, taskId),
      ]);
      setSubtasks(subs);
      setRuns(r);
    },
    [],
  );

  const refresh = useCallback(async () => {
    if (!token) return;
    const p = await api.listProjects(token);
    setProjects(p);
    const pid = projectId || p[0]?.id || "";
    if (!projectId && p[0]?.id) setProjectId(p[0].id);
    const t = await api.listTasks(token, pid || undefined);
    setTasks(t);
    const tid = focus || selectedId || t[0]?.id || "";
    if ((focus || !selectedId) && tid) setSelectedId(tid);
    if (tid) await loadDetail(token, tid);
  }, [token, projectId, selectedId, focus, loadDetail]);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    refresh()
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token, projectId]);

  useEffect(() => {
    if (!token || !selectedId) return;
    loadDetail(token, selectedId).catch((e) => setError(e.message));
  }, [token, selectedId, loadDetail]);

  async function createProject(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!token) return;
    const form = e.currentTarget;
    const fd = new FormData(form);
    setBusy(true);
    setError(null);
    try {
      const project = await api.createProject(token, {
        name: String(fd.get("name") || ""),
        description: String(fd.get("description") || "") || undefined,
      });
      setProjects((prev) => [project, ...prev]);
      setProjectId(project.id);
      form.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建项目失败");
    } finally {
      setBusy(false);
    }
  }

  async function createTask(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!token || !projectId) return;
    const form = e.currentTarget;
    const fd = new FormData(form);
    setBusy(true);
    setError(null);
    try {
      const task = await api.createTask(token, {
        project_id: projectId,
        title: String(fd.get("title") || ""),
        goal: String(fd.get("goal") || ""),
        require_approval: fd.get("require_approval") === "on",
      });
      setTasks((prev) => [task, ...prev]);
      setSelectedId(task.id);
      form.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建任务失败");
    } finally {
      setBusy(false);
    }
  }

  async function act(kind: "run" | "retry" | "cancel") {
    if (!token || !selectedId) return;
    setBusy(true);
    setError(null);
    try {
      const task =
        kind === "run"
          ? await api.runTask(token, selectedId)
          : kind === "retry"
            ? await api.retryTask(token, selectedId)
            : await api.cancelTask(token, selectedId);
      setTasks((prev) => prev.map((t) => (t.id === task.id ? task : t)));
      await loadDetail(token, task.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "操作失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <LoadingBlock />;

  return (
    <div className="animate-rise">
      <PageHeader
        title="任务中心"
        description="创建任务、查看子任务与执行日志，支持运行、取消与失败重试。"
      />
      <ErrorBanner message={error} />

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <select
          className="field max-w-xs"
          value={projectId}
          onChange={(e) => setProjectId(e.target.value)}
        >
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
        <form onSubmit={createProject} className="flex flex-wrap gap-2">
          <input name="name" required placeholder="新项目名称" className="field max-w-[180px]" />
          <button type="submit" className="btn-secondary" disabled={busy}>
            创建项目
          </button>
        </form>
      </div>

      <div className="grid gap-4 xl:grid-cols-[340px_1fr]">
        <Panel>
          <form onSubmit={createTask} className="space-y-2 border-b border-[var(--line)] pb-4">
            <input name="title" required placeholder="任务标题" className="field" disabled={!projectId} />
            <textarea
              name="goal"
              required
              rows={3}
              placeholder="任务目标（中文）"
              className="field resize-y"
              disabled={!projectId}
            />
            <label className="flex items-center gap-2 text-sm text-[var(--muted)]">
              <input name="require_approval" type="checkbox" />
              运行前需人工审批
            </label>
            <button type="submit" className="btn-primary" disabled={busy || !projectId}>
              创建任务
            </button>
          </form>
          <ul className="mt-4 space-y-2">
            {tasks.map((t) => (
              <li key={t.id}>
                <button
                  type="button"
                  onClick={() => setSelectedId(t.id)}
                  className={`w-full rounded-lg border px-3 py-3 text-left ${
                    selectedId === t.id
                      ? "border-[var(--accent)]/50 bg-[var(--accent)]/10"
                      : "border-[var(--line)]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-medium">{t.title}</span>
                    <StatusBadge status={t.status} />
                  </div>
                  <p className="mt-1 line-clamp-2 text-xs text-[var(--muted)]">{t.goal}</p>
                </button>
              </li>
            ))}
            {tasks.length === 0 && <EmptyState title="当前项目暂无任务" />}
          </ul>
        </Panel>

        <Panel>
          {selected ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="font-[family-name:var(--font-display)] text-xl">{selected.title}</h2>
                <StatusBadge status={selected.status} />
              </div>
              <p className="text-sm text-[var(--muted)]">{selected.goal}</p>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  className="btn-primary"
                  disabled={busy || selected.status === "RUNNING" || selected.status === "WAITING_APPROVAL"}
                  onClick={() => act("run")}
                >
                  运行流水线
                </button>
                {selected.status === "FAILED" && (
                  <button type="button" className="btn-secondary" disabled={busy} onClick={() => act("retry")}>
                    失败重试
                  </button>
                )}
                {!["COMPLETED", "CANCELLED"].includes(selected.status) && (
                  <button type="button" className="btn-secondary" disabled={busy} onClick={() => act("cancel")}>
                    取消任务
                  </button>
                )}
              </div>
              {selected.error && <p className="text-sm text-[var(--danger)]">错误：{selected.error}</p>}

              <div>
                <h3 className="text-sm text-[var(--accent)]">子任务 / 分工</h3>
                <ul className="mt-2 space-y-2">
                  {subtasks.map((s) => (
                    <li key={s.id} className="rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                      <div className="flex justify-between gap-2">
                        <span>
                          {s.name}
                          {s.input?.role ? (
                            <span className="ml-2 text-xs text-[var(--muted)]">角色 {String(s.input.role)}</span>
                          ) : null}
                        </span>
                        <StatusBadge status={s.status} />
                      </div>
                    </li>
                  ))}
                  {subtasks.length === 0 && (
                    <li className="text-sm text-[var(--muted)]">运行后将显示子任务。</li>
                  )}
                </ul>
              </div>

              <div>
                <h3 className="text-sm text-[var(--accent)]">执行日志（Agent Runs）</h3>
                <ul className="mt-2 max-h-56 space-y-1 overflow-auto">
                  {runs.map((r) => (
                    <li key={r.id} className="rounded-md border border-[var(--line)] px-3 py-2 text-xs text-[var(--muted)]">
                      <span className="text-[var(--text)]">{String(r.metrics?.role || "agent")}</span> ·{" "}
                      {r.status}
                      {r.error ? ` · ${r.error}` : ""}
                    </li>
                  ))}
                  {runs.length === 0 && <li className="text-sm text-[var(--muted)]">暂无运行记录。</li>}
                </ul>
              </div>

              {selected.result && (
                <div>
                  <h3 className="text-sm text-[var(--accent)]">结果预览</h3>
                  <pre className="mt-2 max-h-64 overflow-auto rounded-lg border border-[var(--line)] bg-[var(--bg-0)] p-3 text-xs text-[var(--muted)]">
                    {String(
                      (selected.result as { report?: { body?: string } })?.report?.body ||
                        JSON.stringify(selected.result, null, 2),
                    )}
                  </pre>
                </div>
              )}
            </div>
          ) : (
            <EmptyState title="请选择任务" hint="左侧创建或点选任务以查看详情。" />
          )}
        </Panel>
      </div>
    </div>
  );
}
