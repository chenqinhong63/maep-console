"use client";

import { FormEvent, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { api, type MemoryHit, type Project } from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, PageHeader, Panel, StatusBadge } from "@/components/ui";
import { MEMORY_TYPE_LABELS, ROLE_LABELS } from "@/lib/labels";

export default function MemoryPage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState("");
  const [query, setQuery] = useState("");
  const [agentFilter, setAgentFilter] = useState("");
  const [hits, setHits] = useState<MemoryHit[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  async function refresh(tok: string, pid?: string, q?: string) {
    const list = await api.searchMemories(tok, {
      q: q || undefined,
      project_id: pid || undefined,
      include_pending: true,
    });
    setHits(list);
  }

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    api
      .listProjects(token)
      .then(async (p) => {
        setProjects(p);
        const pid = p[0]?.id || "";
        setProjectId(pid);
        await refresh(token, pid || undefined, query);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  const visible = hits.filter((h) =>
    agentFilter ? h.memory.source_agent === agentFilter : true,
  );

  if (loading) return <LoadingBlock />;

  return (
    <div className="animate-rise">
      <PageHeader
        title="统一记忆中心"
        description="按项目检索共享记忆，审核冲突与版本，撤销错误条目。"
      />
      <ErrorBanner message={error} />

      <Panel className="mb-4">
        <div className="flex flex-wrap gap-2">
          <select className="field max-w-[200px]" value={projectId} onChange={(e) => setProjectId(e.target.value)}>
            <option value="">全部项目</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          <select className="field max-w-[160px]" value={agentFilter} onChange={(e) => setAgentFilter(e.target.value)}>
            <option value="">全部来源 Agent</option>
            {Object.entries(ROLE_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
          <input
            className="field max-w-sm"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="搜索记忆内容"
          />
          <button
            type="button"
            className="btn-secondary"
            disabled={!token || busy}
            onClick={async () => {
              if (!token) return;
              setBusy(true);
              setError(null);
              try {
                await refresh(token, projectId || undefined, query);
              } catch (e) {
                setError(e instanceof Error ? e.message : "搜索失败");
              } finally {
                setBusy(false);
              }
            }}
          >
            搜索
          </button>
        </div>
      </Panel>

      <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
        <Panel>
          <ul className="space-y-2">
            {visible.map((h) => (
              <li key={h.memory.id} className="rounded-lg border border-[var(--line)] px-3 py-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs text-[var(--muted)]">
                    {MEMORY_TYPE_LABELS[h.memory.memory_type] || h.memory.memory_type} · v
                    {h.memory.version} · 来源{" "}
                    {ROLE_LABELS[h.memory.source_agent || ""] || h.memory.source_agent || "人工"}
                  </span>
                  <StatusBadge status={h.memory.review_status} />
                </div>
                <p className="mt-2 text-[var(--text)]">{h.memory.content}</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {h.memory.review_status === "pending" && (
                    <>
                      <button
                        type="button"
                        className="btn-primary"
                        disabled={busy}
                        onClick={async () => {
                          if (!token) return;
                          setBusy(true);
                          try {
                            await api.reviewMemory(token, h.memory.id, "approved");
                            await refresh(token, projectId || undefined, query);
                          } catch (e) {
                            setError(e instanceof Error ? e.message : "审核失败");
                          } finally {
                            setBusy(false);
                          }
                        }}
                      >
                        通过
                      </button>
                      <button
                        type="button"
                        className="btn-secondary"
                        disabled={busy}
                        onClick={async () => {
                          if (!token) return;
                          setBusy(true);
                          try {
                            await api.reviewMemory(token, h.memory.id, "rejected");
                            await refresh(token, projectId || undefined, query);
                          } catch (e) {
                            setError(e instanceof Error ? e.message : "拒绝失败");
                          } finally {
                            setBusy(false);
                          }
                        }}
                      >
                        拒绝
                      </button>
                    </>
                  )}
                  {h.memory.review_status !== "revoked" && (
                    <button
                      type="button"
                      className="btn-secondary"
                      disabled={busy}
                      onClick={async () => {
                        if (!token) return;
                        setBusy(true);
                        try {
                          await api.revokeMemory(token, h.memory.id);
                          await refresh(token, projectId || undefined, query);
                        } catch (e) {
                          setError(e instanceof Error ? e.message : "撤销失败");
                        } finally {
                          setBusy(false);
                        }
                      }}
                    >
                      撤销
                    </button>
                  )}
                </div>
              </li>
            ))}
            {visible.length === 0 && <EmptyState title="暂无记忆" hint="运行流水线或手动写入后会出现在此。" />}
          </ul>
        </Panel>

        <Panel>
          <h3 className="text-sm text-[var(--accent)]">写入记忆</h3>
          <form
            className="mt-3 space-y-2"
            onSubmit={async (e: FormEvent<HTMLFormElement>) => {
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
                  project_id: projectId || undefined,
                  auto_approve: false,
                });
                form.reset();
                await refresh(token, projectId || undefined, query);
              } catch (err) {
                setError(err instanceof Error ? err.message : "写入失败");
              } finally {
                setBusy(false);
              }
            }}
          >
            <textarea name="content" required rows={4} className="field resize-y" placeholder="记忆内容" />
            <select name="memory_type" className="field" defaultValue="note">
              {Object.entries(MEMORY_TYPE_LABELS).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
            <button type="submit" className="btn-primary" disabled={busy}>
              提交待审核
            </button>
          </form>
        </Panel>
      </div>
    </div>
  );
}
