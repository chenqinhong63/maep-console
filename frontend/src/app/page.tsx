"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import {
  Agent,
  api,
  Approval,
  AuditLog,
  KnowledgeBase,
  KnowledgeDocument,
  KnowledgeHit,
  MEMORY_TYPE_LABELS,
  MemoryHit,
  MonitoringSummary,
  MonitoringTrace,
  Project,
  ROLE_LABELS,
  STATUS_LABELS,
  Subtask,
  Task,
  ToolItem,
  User,
} from "@/lib/api";

const TOKEN_KEY = "maep_token";

type Mode = "login" | "register";

function statusText(code: string) {
  return STATUS_LABELS[code] || code;
}

export default function HomePage() {
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<User | null>(null);
  const [bootstrapping, setBootstrapping] = useState(true);
  const [mode, setMode] = useState<Mode>("login");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const [projects, setProjects] = useState<Project[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [selectedTaskId, setSelectedTaskId] = useState<string>("");
  const [subtasks, setSubtasks] = useState<Subtask[]>([]);
  const [memories, setMemories] = useState<MemoryHit[]>([]);
  const [memoryQuery, setMemoryQuery] = useState("");
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBase[]>([]);
  const [selectedKbId, setSelectedKbId] = useState("");
  const [kbDocuments, setKbDocuments] = useState<KnowledgeDocument[]>([]);
  const [knowledgeHits, setKnowledgeHits] = useState<KnowledgeHit[]>([]);
  const [knowledgeQuery, setKnowledgeQuery] = useState("");
  const [monitoringSummary, setMonitoringSummary] = useState<MonitoringSummary | null>(null);
  const [monitoringTraces, setMonitoringTraces] = useState<MonitoringTrace[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>([]);
  const [tools, setTools] = useState<ToolItem[]>([]);
  const [toolInvokeNote, setToolInvokeNote] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<
    "tasks" | "agents" | "report" | "memories" | "knowledge" | "monitoring" | "governance"
  >("tasks");

  const selectedTask = useMemo(
    () => tasks.find((t) => t.id === selectedTaskId) || null,
    [tasks, selectedTaskId],
  );

  const logout = useCallback(() => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setProjects([]);
    setTasks([]);
    setAgents([]);
    setSubtasks([]);
    setMemories([]);
    setKnowledgeBases([]);
    setKbDocuments([]);
    setKnowledgeHits([]);
    setMonitoringSummary(null);
    setMonitoringTraces([]);
    setApprovals([]);
    setAuditLogs([]);
    setTools([]);
    setToolInvokeNote(null);
  }, []);

  const refreshMonitoring = useCallback(async (tok: string, taskId?: string) => {
    const [summary, traces] = await Promise.all([
      api.monitoringSummary(tok),
      api.listMonitoringTraces(tok, taskId || undefined),
    ]);
    setMonitoringSummary(summary);
    setMonitoringTraces(traces);
  }, []);

  const refreshGovernance = useCallback(async (tok: string) => {
    const [a, t] = await Promise.all([api.listApprovals(tok), api.listTools(tok)]);
    setApprovals(a);
    setTools(t);
    try {
      setAuditLogs(await api.listAuditLogs(tok, 80));
    } catch {
      setAuditLogs([]);
    }
  }, []);

  const refreshKnowledge = useCallback(async (tok: string, projectId?: string, kbId?: string) => {
    const bases = await api.listKnowledgeBases(tok, projectId || undefined);
    setKnowledgeBases(bases);
    const activeKb = kbId || selectedKbId || bases[0]?.id || "";
    if (!selectedKbId && bases[0]?.id) setSelectedKbId(bases[0].id);
    if (activeKb) {
      const docs = await api.listKnowledgeDocuments(tok, activeKb);
      setKbDocuments(docs);
    } else {
      setKbDocuments([]);
    }
  }, [selectedKbId]);

  const refreshMemories = useCallback(
    async (tok: string, projectId?: string, q?: string) => {
      const hits = await api.searchMemories(tok, {
        q: q || undefined,
        project_id: projectId || undefined,
        include_pending: true,
      });
      setMemories(hits);
    },
    [],
  );

  const refreshWorkspace = useCallback(async (tok: string) => {
    const [p, a] = await Promise.all([api.listProjects(tok), api.listAgents(tok)]);
    setProjects(p);
    setAgents(a);
    const projectId = selectedProjectId || p[0]?.id || "";
    if (!selectedProjectId && p[0]?.id) setSelectedProjectId(p[0].id);
    const t = await api.listTasks(tok, projectId || undefined);
    setTasks(t);
    await refreshMemories(tok, projectId || undefined, memoryQuery);
    await refreshKnowledge(tok, projectId || undefined);
  }, [selectedProjectId, refreshMemories, memoryQuery, refreshKnowledge]);

  useEffect(() => {
    const saved = localStorage.getItem(TOKEN_KEY);
    if (!saved) {
      setBootstrapping(false);
      return;
    }
    api
      .me(saved)
      .then(async (u) => {
        setToken(saved);
        setUser(u);
        await refreshWorkspace(saved);
      })
      .catch(() => localStorage.removeItem(TOKEN_KEY))
      .finally(() => setBootstrapping(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (!token || !selectedProjectId) return;
    api.listTasks(token, selectedProjectId).then(setTasks).catch((e) => setError(e.message));
  }, [token, selectedProjectId]);

  async function onAuth(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    const fd = new FormData(e.currentTarget);
    try {
      const bundle =
        mode === "login"
          ? await api.login({
              email: String(fd.get("email") || ""),
              password: String(fd.get("password") || ""),
            })
          : await api.register({
              organization_name: String(fd.get("organization_name") || ""),
              organization_slug: String(fd.get("organization_slug") || ""),
              email: String(fd.get("email") || ""),
              password: String(fd.get("password") || ""),
              display_name: String(fd.get("display_name") || ""),
            });
      localStorage.setItem(TOKEN_KEY, bundle.access_token);
      setToken(bundle.access_token);
      setUser(bundle.user);
      await refreshWorkspace(bundle.access_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "认证失败");
    } finally {
      setBusy(false);
    }
  }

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
      setSelectedProjectId(project.id);
      form.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建项目失败");
    } finally {
      setBusy(false);
    }
  }

  async function createTask(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!token || !selectedProjectId) return;
    const form = e.currentTarget;
    const fd = new FormData(form);
    setBusy(true);
    setError(null);
    try {
      const task = await api.createTask(token, {
        project_id: selectedProjectId,
        title: String(fd.get("title") || ""),
        goal: String(fd.get("goal") || ""),
        require_approval: fd.get("require_approval") === "on",
      });
      setTasks((prev) => [task, ...prev]);
      setSelectedTaskId(task.id);
      form.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建任务失败");
    } finally {
      setBusy(false);
    }
  }

  async function runSelectedTask() {
    if (!token || !selectedTaskId) return;
    setBusy(true);
    setError(null);
    try {
      const task = await api.runTask(token, selectedTaskId);
      setTasks((prev) => prev.map((t) => (t.id === task.id ? task : t)));
      const subs = await api.listSubtasks(token, task.id);
      setSubtasks(subs);
      await refreshMemories(token, selectedProjectId || undefined, memoryQuery);
      await refreshMonitoring(token, task.id);
      if (task.status === "WAITING_APPROVAL") {
        await refreshGovernance(token);
        setActiveTab("governance");
      } else {
        setActiveTab("report");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "执行失败");
    } finally {
      setBusy(false);
    }
  }

  async function retrySelectedTask() {
    if (!token || !selectedTaskId) return;
    setBusy(true);
    setError(null);
    try {
      const task = await api.retryTask(token, selectedTaskId);
      setTasks((prev) => prev.map((t) => (t.id === task.id ? task : t)));
      const subs = await api.listSubtasks(token, task.id);
      setSubtasks(subs);
      await refreshMonitoring(token, task.id);
      setActiveTab("report");
    } catch (err) {
      setError(err instanceof Error ? err.message : "重试失败");
    } finally {
      setBusy(false);
    }
  }

  async function openTask(taskId: string) {
    setSelectedTaskId(taskId);
    if (!token) return;
    try {
      const subs = await api.listSubtasks(token, taskId);
      setSubtasks(subs);
    } catch {
      setSubtasks([]);
    }
  }

  if (bootstrapping) {
    return (
      <main className="grid min-h-screen place-items-center text-[var(--muted)]">
        正在加载工作台…
      </main>
    );
  }

  if (!token || !user) {
    return (
      <main className="relative min-h-screen overflow-hidden">
        <div className="pointer-events-none absolute inset-0 grid-noise" />
        <div className="relative z-10 mx-auto flex min-h-screen max-w-6xl flex-col justify-center px-6 py-12 md:px-10">
          <div className="animate-rise max-w-xl">
            <p className="mb-3 text-xs tracking-[0.2em] text-[var(--accent)]">多智能体企业平台</p>
            <h1 className="font-[family-name:var(--font-display)] text-4xl font-semibold leading-tight md:text-5xl">
              中文协作工作台
            </h1>
            <p className="mt-4 text-base text-[var(--muted)] md:text-lg">
              统一调度、任务编排与 Agent 角色管理。注册组织后即可创建项目、提交任务并运行多智能体流水线。
            </p>
          </div>

          <form
            onSubmit={onAuth}
            className="animate-rise-delay-1 mt-10 w-full max-w-md space-y-3 rounded-2xl border border-[var(--line)] bg-[var(--bg-2)]/70 p-6 backdrop-blur"
          >
            <div className="flex gap-2 text-sm">
              <button
                type="button"
                className={`rounded-md px-3 py-1.5 ${mode === "login" ? "bg-[var(--accent)] text-[#042f2e]" : "text-[var(--muted)]"}`}
                onClick={() => setMode("login")}
              >
                登录
              </button>
              <button
                type="button"
                className={`rounded-md px-3 py-1.5 ${mode === "register" ? "bg-[var(--accent)] text-[#042f2e]" : "text-[var(--muted)]"}`}
                onClick={() => setMode("register")}
              >
                注册组织
              </button>
            </div>

            {mode === "register" && (
              <>
                <input
                  name="organization_name"
                  required
                  placeholder="组织名称"
                  className="field"
                />
                <input
                  name="organization_slug"
                  required
                  pattern="[a-z0-9\-]+"
                  placeholder="组织标识（小写字母/数字/短横线）"
                  className="field"
                />
                <input name="display_name" required placeholder="显示名称" className="field" />
              </>
            )}
            <input name="email" type="email" required placeholder="邮箱" className="field" />
            <input
              name="password"
              type="password"
              required
              minLength={8}
              placeholder="密码（至少 8 位）"
              className="field"
            />
            {error && <p className="text-sm text-[var(--danger)]">{error}</p>}
            <button
              type="submit"
              disabled={busy}
              className="w-full rounded-md bg-[var(--accent)] px-4 py-2.5 font-medium text-[#042f2e] disabled:opacity-60"
            >
              {busy ? "处理中…" : mode === "login" ? "进入工作台" : "创建并进入"}
            </button>
            <p className="text-xs text-[var(--muted)]">API：{api.base}</p>
          </form>
        </div>
      </main>
    );
  }

  return (
    <main className="relative min-h-screen overflow-hidden">
      <div className="pointer-events-none absolute inset-0 grid-noise" />

      <header className="relative z-10 mx-auto flex max-w-7xl items-center justify-between px-6 py-5 md:px-8">
        <div>
          <p className="font-[family-name:var(--font-display)] text-lg font-semibold tracking-wide">
            多智能体企业平台
          </p>
          <p className="text-xs text-[var(--muted)]">
            {user.display_name} · {user.email} · {user.role}
          </p>
        </div>
        <button
          type="button"
          onClick={logout}
          className="rounded-md border border-[var(--line)] px-3 py-1.5 text-sm text-[var(--muted)] hover:text-[var(--text)]"
        >
          退出登录
        </button>
      </header>

      <section className="relative z-10 mx-auto grid max-w-7xl gap-6 px-6 pb-16 md:grid-cols-[280px_1fr] md:px-8">
        <aside className="space-y-4">
          <div className="rounded-xl border border-[var(--line)] bg-[var(--bg-2)]/55 p-4">
            <h2 className="text-sm font-medium text-[var(--accent)]">项目</h2>
            <ul className="mt-3 space-y-1">
              {projects.map((p) => (
                <li key={p.id}>
                  <button
                    type="button"
                    onClick={() => setSelectedProjectId(p.id)}
                    className={`w-full rounded-md px-2 py-2 text-left text-sm ${
                      selectedProjectId === p.id
                        ? "bg-[var(--accent)]/15 text-[var(--accent)]"
                        : "text-[var(--muted)] hover:bg-[var(--bg-1)]"
                    }`}
                  >
                    {p.name}
                  </button>
                </li>
              ))}
              {projects.length === 0 && (
                <li className="text-xs text-[var(--muted)]">暂无项目，请先创建。</li>
              )}
            </ul>
            <form onSubmit={createProject} className="mt-4 space-y-2">
              <input name="name" required placeholder="新项目名称" className="field" />
              <input name="description" placeholder="描述（可选）" className="field" />
              <button type="submit" className="btn-secondary w-full" disabled={busy}>
                创建项目
              </button>
            </form>
          </div>

          <div className="rounded-xl border border-[var(--line)] bg-[var(--bg-2)]/55 p-4">
            <h2 className="text-sm font-medium text-[var(--accent)]">八个智能体</h2>
            <ul className="mt-3 space-y-2">
              {agents.map((a) => (
                <li key={a.id} className="flex items-center justify-between text-sm">
                  <span>{ROLE_LABELS[a.role_key] || a.name}</span>
                  <span className="text-xs text-[var(--muted)]">{statusText(a.status)}</span>
                </li>
              ))}
            </ul>
          </div>
        </aside>

        <div className="space-y-4">
          {error && (
            <div className="rounded-lg border border-[var(--danger)]/40 bg-[var(--danger)]/10 px-4 py-3 text-sm text-[var(--danger)]">
              {error}
            </div>
          )}

          <div className="rounded-xl border border-[var(--line)] bg-[var(--bg-2)]/55 p-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="font-[family-name:var(--font-display)] text-xl font-semibold">任务中心</h2>
                <p className="mt-1 text-sm text-[var(--muted)]">
                  创建任务后点击「运行流水线」，将按 管理者→规划者→执行→审核→报告 完成（当前为模拟大模型）。
                </p>
              </div>
              <div className="flex flex-wrap gap-2 text-sm">
                {(
                  [
                    ["tasks", "任务列表"],
                    ["agents", "角色说明"],
                    ["report", "执行结果"],
                    ["memories", "共享记忆"],
                    ["knowledge", "知识库"],
                    ["monitoring", "监控评测"],
                    ["governance", "企业治理"],
                  ] as const
                ).map(([tab, label]) => (
                  <button
                    key={tab}
                    type="button"
                    onClick={() => {
                      setActiveTab(tab);
                      if (tab === "memories" && token) {
                        refreshMemories(token, selectedProjectId || undefined, memoryQuery).catch(
                          (e) => setError(e.message),
                        );
                      }
                      if (tab === "knowledge" && token) {
                        refreshKnowledge(token, selectedProjectId || undefined).catch((e) =>
                          setError(e.message),
                        );
                      }
                      if (tab === "monitoring" && token) {
                        refreshMonitoring(token, selectedTaskId || undefined).catch((e) =>
                          setError(e.message),
                        );
                      }
                      if (tab === "governance" && token) {
                        refreshGovernance(token).catch((e) => setError(e.message));
                      }
                    }}
                    className={`rounded-md px-3 py-1.5 ${
                      activeTab === tab ? "bg-[var(--accent)] text-[#042f2e]" : "border border-[var(--line)]"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
            </div>

            {activeTab === "tasks" && (
              <div className="mt-5 grid gap-5 lg:grid-cols-2">
                <form onSubmit={createTask} className="space-y-2">
                  <input name="title" required placeholder="任务标题" className="field" disabled={!selectedProjectId} />
                  <textarea
                    name="goal"
                    required
                    rows={4}
                    placeholder="任务目标（中文）"
                    className="field resize-y"
                    disabled={!selectedProjectId}
                  />
                  <label className="flex items-center gap-2 text-sm text-[var(--muted)]">
                    <input name="require_approval" type="checkbox" />
                    运行前需人工审批
                  </label>
                  <button type="submit" className="btn-primary" disabled={busy || !selectedProjectId}>
                    创建任务
                  </button>
                </form>

                <ul className="space-y-2">
                  {tasks.map((t) => (
                    <li key={t.id}>
                      <button
                        type="button"
                        onClick={() => openTask(t.id)}
                        className={`w-full rounded-lg border px-3 py-3 text-left ${
                          selectedTaskId === t.id
                            ? "border-[var(--accent)]/50 bg-[var(--accent)]/10"
                            : "border-[var(--line)] bg-[var(--bg-1)]/60"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-medium">{t.title}</span>
                          <span className="text-xs text-[var(--muted)]">{statusText(t.status)}</span>
                        </div>
                        <p className="mt-1 line-clamp-2 text-xs text-[var(--muted)]">{t.goal}</p>
                      </button>
                    </li>
                  ))}
                  {tasks.length === 0 && (
                    <li className="text-sm text-[var(--muted)]">当前项目暂无任务。</li>
                  )}
                </ul>
              </div>
            )}

            {activeTab === "agents" && (
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {agents.map((a) => (
                  <article key={a.id} className="rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/50 p-4">
                    <h3 className="text-[var(--accent)]">{ROLE_LABELS[a.role_key] || a.name}</h3>
                    <p className="mt-1 text-xs text-[var(--muted)]">角色键：{a.role_key}</p>
                    <p className="mt-2 text-sm text-[var(--muted)]">
                      {a.enabled ? "已启用" : "已停用"} · {statusText(a.status)}
                    </p>
                  </article>
                ))}
              </div>
            )}

            {activeTab === "report" && (
              <div className="mt-5 space-y-4">
                {selectedTask ? (
                  <>
                    <div className="flex flex-wrap items-center gap-3">
                      <p className="text-sm">
                        当前任务：<span className="text-[var(--text)]">{selectedTask.title}</span>
                        <span className="ml-2 text-[var(--muted)]">（{statusText(selectedTask.status)}）</span>
                      </p>
                      <button
                        type="button"
                        onClick={runSelectedTask}
                        disabled={
                          busy ||
                          selectedTask.status === "RUNNING" ||
                          selectedTask.status === "WAITING_APPROVAL"
                        }
                        className="btn-primary"
                      >
                        {busy
                          ? "流水线执行中…"
                          : selectedTask.status === "WAITING_APPROVAL"
                            ? "等待审批中"
                            : "运行流水线"}
                      </button>
                      {selectedTask.status === "FAILED" && (
                        <button
                          type="button"
                          onClick={retrySelectedTask}
                          disabled={busy}
                          className="btn-secondary"
                        >
                          失败重试
                        </button>
                      )}
                    </div>

                    {selectedTask.error && (
                      <p className="text-sm text-[var(--danger)]">错误：{selectedTask.error}</p>
                    )}

                    <div>
                      <h3 className="text-sm font-medium text-[var(--accent)]">子任务</h3>
                      <ul className="mt-2 space-y-2">
                        {subtasks.map((s) => (
                          <li key={s.id} className="rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                            <div className="flex justify-between">
                              <span>{s.name}</span>
                              <span className="text-[var(--muted)]">{statusText(s.status)}</span>
                            </div>
                          </li>
                        ))}
                        {subtasks.length === 0 && (
                          <li className="text-sm text-[var(--muted)]">运行后将显示子任务。</li>
                        )}
                      </ul>
                    </div>

                    {selectedTask.result && (
                      <div>
                        <h3 className="text-sm font-medium text-[var(--accent)]">报告预览</h3>
                        <pre className="mt-2 max-h-80 overflow-auto rounded-lg border border-[var(--line)] bg-[var(--bg-0)] p-3 text-xs leading-relaxed text-[var(--muted)]">
                          {String(
                            (selectedTask.result as { report?: { body?: string } })?.report?.body ||
                              JSON.stringify(selectedTask.result, null, 2),
                          )}
                        </pre>
                      </div>
                    )}
                  </>
                ) : (
                  <p className="text-sm text-[var(--muted)]">请先在任务列表中选择一个任务。</p>
                )}
              </div>
            )}

            {activeTab === "memories" && (
              <div className="mt-5 space-y-4">
                <p className="text-sm text-[var(--muted)]">
                  共享记忆经治理写入：重要事实不会原地覆盖；冲突进入待审核。流水线中调研者写入、分析师检索。
                </p>
                <div className="flex flex-wrap gap-2">
                  <input
                    value={memoryQuery}
                    onChange={(e) => setMemoryQuery(e.target.value)}
                    placeholder="搜索记忆内容"
                    className="field max-w-sm"
                  />
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={!token || busy}
                    onClick={() =>
                      token &&
                      refreshMemories(token, selectedProjectId || undefined, memoryQuery).catch((e) =>
                        setError(e.message),
                      )
                    }
                  >
                    搜索
                  </button>
                </div>

                <form
                  className="grid gap-2 rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/40 p-4 md:grid-cols-[1fr_160px_auto]"
                  onSubmit={async (e) => {
                    e.preventDefault();
                    if (!token) return;
                    const form = e.currentTarget;
                    const fd = new FormData(form);
                    setBusy(true);
                    setError(null);
                    try {
                      await api.createMemory(token, {
                        content: String(fd.get("content") || ""),
                        memory_type: String(fd.get("memory_type") || "note"),
                        project_id: selectedProjectId || undefined,
                        auto_approve: true,
                      });
                      form.reset();
                      await refreshMemories(token, selectedProjectId || undefined, memoryQuery);
                    } catch (err) {
                      setError(err instanceof Error ? err.message : "写入记忆失败");
                    } finally {
                      setBusy(false);
                    }
                  }}
                >
                  <input name="content" required placeholder="记忆内容（中文）" className="field" />
                  <select name="memory_type" className="field" defaultValue="note">
                    {Object.entries(MEMORY_TYPE_LABELS).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                  <button type="submit" className="btn-primary" disabled={busy}>
                    写入记忆
                  </button>
                </form>

                <ul className="space-y-2">
                  {memories.map((hit) => (
                    <li
                      key={hit.memory.id}
                      className="rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/50 px-3 py-3 text-sm"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[var(--accent)]">
                          {MEMORY_TYPE_LABELS[hit.memory.memory_type] || hit.memory.memory_type}
                          <span className="ml-2 text-xs text-[var(--muted)]">
                            v{hit.memory.version} · {statusText(hit.memory.review_status)}
                          </span>
                        </span>
                        <div className="flex gap-2">
                          {hit.memory.review_status === "pending" && (
                            <button
                              type="button"
                              className="btn-secondary"
                              onClick={async () => {
                                if (!token) return;
                                await api.reviewMemory(token, hit.memory.id, "approved");
                                await refreshMemories(token, selectedProjectId || undefined, memoryQuery);
                              }}
                            >
                              通过审核
                            </button>
                          )}
                          {hit.memory.review_status !== "revoked" && (
                            <button
                              type="button"
                              className="btn-secondary"
                              onClick={async () => {
                                if (!token) return;
                                await api.revokeMemory(token, hit.memory.id);
                                await refreshMemories(token, selectedProjectId || undefined, memoryQuery);
                              }}
                            >
                              撤销
                            </button>
                          )}
                        </div>
                      </div>
                      <p className="mt-2 text-[var(--text)]">{hit.memory.content}</p>
                      <p className="mt-1 text-xs text-[var(--muted)]">
                        来源：{hit.memory.source_agent || "人工"} · 检索分 {hit.score.toFixed(2)}
                        {hit.memory.superseded_by ? " · 已被新版本替代" : ""}
                      </p>
                    </li>
                  ))}
                  {memories.length === 0 && (
                    <li className="text-sm text-[var(--muted)]">暂无记忆。可手动写入，或运行流水线由智能体沉淀。</li>
                  )}
                </ul>
              </div>
            )}

            {activeTab === "knowledge" && (
              <div className="mt-5 space-y-4">
                <p className="text-sm text-[var(--muted)]">
                  企业知识库（RAGFlow 适配；无服务时本地检索）。上传文档后可检索并带来源引用；Knowledge 智能体也会在流水线中调用。
                </p>

                <div className="grid gap-4 lg:grid-cols-2">
                  <form
                    className="space-y-2 rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/40 p-4"
                    onSubmit={async (e) => {
                      e.preventDefault();
                      if (!token) return;
                      const form = e.currentTarget;
                      const fd = new FormData(form);
                      setBusy(true);
                      setError(null);
                      try {
                        const kb = await api.createKnowledgeBase(token, {
                          name: String(fd.get("name") || ""),
                          description: String(fd.get("description") || "") || undefined,
                          project_id: selectedProjectId || undefined,
                        });
                        setSelectedKbId(kb.id);
                        form.reset();
                        await refreshKnowledge(token, selectedProjectId || undefined, kb.id);
                      } catch (err) {
                        setError(err instanceof Error ? err.message : "创建知识库失败");
                      } finally {
                        setBusy(false);
                      }
                    }}
                  >
                    <h3 className="text-sm font-medium text-[var(--accent)]">创建知识库</h3>
                    <input name="name" required placeholder="知识库名称" className="field" />
                    <input name="description" placeholder="描述（可选）" className="field" />
                    <button type="submit" className="btn-primary" disabled={busy}>
                      创建
                    </button>
                  </form>

                  <form
                    className="space-y-2 rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/40 p-4"
                    onSubmit={async (e) => {
                      e.preventDefault();
                      if (!token || !selectedKbId) return;
                      const form = e.currentTarget;
                      const fd = new FormData(form);
                      setBusy(true);
                      setError(null);
                      try {
                        await api.uploadKnowledgeDocument(token, selectedKbId, {
                          name: String(fd.get("name") || "文档.txt"),
                          content: String(fd.get("content") || ""),
                        });
                        form.reset();
                        await refreshKnowledge(token, selectedProjectId || undefined, selectedKbId);
                      } catch (err) {
                        setError(err instanceof Error ? err.message : "上传失败");
                      } finally {
                        setBusy(false);
                      }
                    }}
                  >
                    <h3 className="text-sm font-medium text-[var(--accent)]">上传文档</h3>
                    <select
                      className="field"
                      value={selectedKbId}
                      onChange={(e) => {
                        setSelectedKbId(e.target.value);
                        if (token) {
                          refreshKnowledge(token, selectedProjectId || undefined, e.target.value).catch(
                            (err) => setError(err.message),
                          );
                        }
                      }}
                    >
                      <option value="">选择知识库</option>
                      {knowledgeBases.map((kb) => (
                        <option key={kb.id} value={kb.id}>
                          {kb.name}
                        </option>
                      ))}
                    </select>
                    <input name="name" required placeholder="文档名称" className="field" disabled={!selectedKbId} />
                    <textarea
                      name="content"
                      required
                      rows={4}
                      placeholder="粘贴文档正文（中文）"
                      className="field resize-y"
                      disabled={!selectedKbId}
                    />
                    <button type="submit" className="btn-primary" disabled={busy || !selectedKbId}>
                      上传并解析
                    </button>
                  </form>
                </div>

                <div className="flex flex-wrap gap-2">
                  <input
                    value={knowledgeQuery}
                    onChange={(e) => setKnowledgeQuery(e.target.value)}
                    placeholder="检索问题，例如：住宿标准"
                    className="field max-w-md"
                  />
                  <button
                    type="button"
                    className="btn-secondary"
                    disabled={!token || busy}
                    onClick={async () => {
                      if (!token || !knowledgeQuery.trim()) return;
                      setBusy(true);
                      setError(null);
                      try {
                        const hits = await api.retrieveKnowledge(token, {
                          query: knowledgeQuery,
                          knowledge_base_id: selectedKbId || undefined,
                          project_id: selectedProjectId || undefined,
                        });
                        setKnowledgeHits(hits);
                      } catch (err) {
                        setError(err instanceof Error ? err.message : "检索失败");
                      } finally {
                        setBusy(false);
                      }
                    }}
                  >
                    检索（含引用）
                  </button>
                </div>

                <div className="grid gap-4 lg:grid-cols-2">
                  <div>
                    <h3 className="text-sm font-medium text-[var(--accent)]">文档列表</h3>
                    <ul className="mt-2 space-y-2">
                      {kbDocuments.map((d) => (
                        <li key={d.id} className="rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                          <div className="flex justify-between gap-2">
                            <span>{d.name}</span>
                            <span className="text-xs text-[var(--muted)]">{statusText(d.parse_status)}</span>
                          </div>
                          <p className="mt-1 text-xs text-[var(--muted)] line-clamp-2">{d.content_preview}</p>
                        </li>
                      ))}
                      {kbDocuments.length === 0 && (
                        <li className="text-sm text-[var(--muted)]">暂无文档。</li>
                      )}
                    </ul>
                  </div>
                  <div>
                    <h3 className="text-sm font-medium text-[var(--accent)]">检索结果 / 引用</h3>
                    <ul className="mt-2 space-y-2">
                      {knowledgeHits.map((h, idx) => (
                        <li key={`${h.citation.document_id}-${idx}`} className="rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                          <p className="text-[var(--text)]">{h.content}</p>
                          <p className="mt-1 text-xs text-[var(--muted)]">
                            引用来源：{h.citation.document_name} · 分 {h.citation.score.toFixed(2)}
                          </p>
                        </li>
                      ))}
                      {knowledgeHits.length === 0 && (
                        <li className="text-sm text-[var(--muted)]">上传文档后发起检索，将显示带来源的片段。</li>
                      )}
                    </ul>
                  </div>
                </div>
              </div>
            )}

            {activeTab === "monitoring" && (
              <div className="mt-5 space-y-4">
                <p className="text-sm text-[var(--muted)]">
                  Langfuse 观测适配（未配置密钥时为本地 Mock，轨迹会明确标注 adapter_mode=local）。运行任务后可查看 Token、成本与评测分数。
                </p>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={!token || busy}
                  onClick={() =>
                    token &&
                    refreshMonitoring(token, selectedTaskId || undefined).catch((e) => setError(e.message))
                  }
                >
                  刷新监控数据
                </button>

                {monitoringSummary && (
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    {[
                      {
                        label: "适配模式",
                        value: monitoringSummary.adapter_mode === "local" ? "本地模拟" : "Langfuse",
                      },
                      {
                        label: "任务成功率",
                        value: `${(monitoringSummary.tasks.success_rate * 100).toFixed(1)}%`,
                      },
                      {
                        label: "错误率",
                        value: `${(monitoringSummary.tasks.error_rate * 100).toFixed(1)}%`,
                      },
                      {
                        label: "累计成本 (USD)",
                        value: monitoringSummary.cost.total_usd.toFixed(6),
                      },
                    ].map((card) => (
                      <div key={card.label} className="rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/50 p-4">
                        <p className="text-xs text-[var(--muted)]">{card.label}</p>
                        <p className="mt-2 font-[family-name:var(--font-display)] text-xl text-[var(--text)]">
                          {card.value}
                        </p>
                      </div>
                    ))}
                  </div>
                )}

                <div>
                  <h3 className="text-sm font-medium text-[var(--accent)]">轨迹列表</h3>
                  <ul className="mt-2 space-y-2">
                    {monitoringTraces.map((t) => (
                      <li key={t.id} className="rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/50 px-3 py-3 text-sm">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-medium">{t.name}</span>
                          <span className="text-xs text-[var(--muted)]">
                            {t.adapter_mode === "local" ? "本地模拟" : "Langfuse"} · {t.status}
                          </span>
                        </div>
                        <p className="mt-1 text-xs text-[var(--muted)]">
                          Trace：{t.external_trace_id} · Token {t.token_usage?.total_tokens ?? 0} · 成本 $
                          {Number(t.cost_usd).toFixed(6)} · Spans {t.spans?.length ?? 0}
                        </p>
                        <p className="mt-1 text-xs text-[var(--muted)]">
                          评测：
                          {(t.scores || []).map((s) => `${s.name}=${s.value}`).join("，") || "暂无"}
                        </p>
                        <button
                          type="button"
                          className="btn-secondary mt-2"
                          onClick={async () => {
                            if (!token) return;
                            await api.scoreMonitoringTrace(token, t.id, {
                              name: "human_rating",
                              value: 0.85,
                              comment: "工作台人工评测",
                            });
                            await refreshMonitoring(token, selectedTaskId || undefined);
                          }}
                        >
                          写入人工评分 0.85
                        </button>
                      </li>
                    ))}
                    {monitoringTraces.length === 0 && (
                      <li className="text-sm text-[var(--muted)]">暂无轨迹。请先运行流水线。</li>
                    )}
                  </ul>
                </div>
              </div>
            )}

            {activeTab === "governance" && (
              <div className="mt-5 space-y-6">
                <p className="text-sm text-[var(--muted)]">
                  企业治理：人工审批、RBAC 工具网关与审计日志。需审批的任务运行后进入「待审批」；管理员通过后可自动恢复流水线。
                </p>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={!token || busy}
                  onClick={() =>
                    token && refreshGovernance(token).catch((e) => setError(e.message))
                  }
                >
                  刷新治理数据
                </button>

                <div>
                  <h3 className="text-sm font-medium text-[var(--accent)]">审批队列</h3>
                  <ul className="mt-2 space-y-2">
                    {approvals.map((a) => (
                      <li key={a.id} className="rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/50 px-3 py-3 text-sm">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span>
                            动作 {a.action} · 任务 {a.task_id.slice(0, 8)}…
                          </span>
                          <span className="text-xs text-[var(--muted)]">{statusText(a.status)}</span>
                        </div>
                        {a.comment && (
                          <p className="mt-1 text-xs text-[var(--muted)]">{a.comment}</p>
                        )}
                        {a.status === "pending" && (
                          <div className="mt-2 flex flex-wrap gap-2">
                            <button
                              type="button"
                              className="btn-primary"
                              disabled={busy}
                              onClick={async () => {
                                if (!token) return;
                                setBusy(true);
                                setError(null);
                                try {
                                  await api.decideApproval(token, a.id, {
                                    decision: "approved",
                                    comment: "工作台批准",
                                    auto_resume: true,
                                  });
                                  await refreshGovernance(token);
                                  const tasksList = await api.listTasks(
                                    token,
                                    selectedProjectId || undefined,
                                  );
                                  setTasks(tasksList);
                                } catch (err) {
                                  setError(err instanceof Error ? err.message : "审批失败");
                                } finally {
                                  setBusy(false);
                                }
                              }}
                            >
                              批准并继续
                            </button>
                            <button
                              type="button"
                              className="btn-secondary"
                              disabled={busy}
                              onClick={async () => {
                                if (!token) return;
                                setBusy(true);
                                setError(null);
                                try {
                                  await api.decideApproval(token, a.id, {
                                    decision: "rejected",
                                    comment: "工作台拒绝",
                                  });
                                  await refreshGovernance(token);
                                  const tasksList = await api.listTasks(
                                    token,
                                    selectedProjectId || undefined,
                                  );
                                  setTasks(tasksList);
                                } catch (err) {
                                  setError(err instanceof Error ? err.message : "拒绝失败");
                                } finally {
                                  setBusy(false);
                                }
                              }}
                            >
                              拒绝
                            </button>
                          </div>
                        )}
                      </li>
                    ))}
                    {approvals.length === 0 && (
                      <li className="text-sm text-[var(--muted)]">
                        暂无审批单。创建任务时勾选「运行前需人工审批」后运行即可产生。
                      </li>
                    )}
                  </ul>
                </div>

                <div>
                  <h3 className="text-sm font-medium text-[var(--accent)]">工具注册与越权防护</h3>
                  <ul className="mt-2 space-y-2">
                    {tools.map((t) => (
                      <li
                        key={t.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-[var(--line)] px-3 py-2 text-sm"
                      >
                        <span>
                          {t.name}{" "}
                          <span className="text-xs text-[var(--muted)]">
                            · {t.tool_type} · {t.enabled ? "启用" : "停用"}
                          </span>
                        </span>
                        <button
                          type="button"
                          className="btn-secondary"
                          disabled={busy || !t.enabled}
                          onClick={async () => {
                            if (!token) return;
                            setBusy(true);
                            setError(null);
                            setToolInvokeNote(null);
                            try {
                              const res = await api.invokeTool(token, {
                                tool_name: t.name,
                                agent_role: "executor",
                                dry_run: true,
                              });
                              setToolInvokeNote(
                                `执行者 dry-run ${t.name}：${res.note || (res.ok ? "通过" : "失败")}`,
                              );
                              await refreshGovernance(token);
                            } catch (err) {
                              setError(err instanceof Error ? err.message : "工具调用被拒绝");
                            } finally {
                              setBusy(false);
                            }
                          }}
                        >
                          以执行者试调
                        </button>
                      </li>
                    ))}
                    {tools.length === 0 && (
                      <li className="text-sm text-[var(--muted)]">注册组织后会种子化默认工具。</li>
                    )}
                  </ul>
                  {toolInvokeNote && (
                    <p className="mt-2 text-xs text-[var(--accent)]">{toolInvokeNote}</p>
                  )}
                </div>

                <div>
                  <h3 className="text-sm font-medium text-[var(--accent)]">审计日志</h3>
                  <ul className="mt-2 max-h-96 space-y-1 overflow-auto">
                    {auditLogs.map((log) => (
                      <li
                        key={log.id}
                        className="rounded-md border border-[var(--line)] px-3 py-2 text-xs text-[var(--muted)]"
                      >
                        <span className="text-[var(--text)]">{log.action}</span> · {log.resource_type}
                        {log.resource_id ? ` · ${log.resource_id.slice(0, 8)}…` : ""} ·{" "}
                        {new Date(log.created_at).toLocaleString("zh-CN", {
                          timeZone: "Asia/Shanghai",
                        })}
                      </li>
                    ))}
                    {auditLogs.length === 0 && (
                      <li className="text-sm text-[var(--muted)]">暂无审计记录（需 admin/owner 权限）。</li>
                    )}
                  </ul>
                </div>
              </div>
            )}
          </div>
        </div>
      </section>
    </main>
  );
}
