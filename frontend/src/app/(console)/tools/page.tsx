"use client";

import { FormEvent, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { api, type AuditLog, type ToolItem } from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, PageHeader, Panel, StatusBadge } from "@/components/ui";

export default function ToolsPage() {
  const { token, user } = useAuth();
  const [tools, setTools] = useState<ToolItem[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [note, setNote] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const canWrite = user?.role === "owner" || user?.role === "admin";

  async function refresh(tok: string) {
    setTools(await api.listTools(tok));
    try {
      const all = await api.listAuditLogs(tok, 80);
      setLogs(all.filter((l) => l.resource_type === "tool_registry" || l.action.startsWith("tool_")));
    } catch {
      setLogs([]);
    }
  }

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    refresh(token)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [token]);

  if (loading) return <LoadingBlock />;

  return (
    <div className="animate-rise">
      <PageHeader
        title="工具中心"
        description="注册 MCP / HTTP 工具，管理启用状态，经白名单网关试调并查看调用审计。"
      />
      <ErrorBanner message={error} />
      {note && <p className="mb-4 text-sm text-[var(--accent)]">{note}</p>}

      <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
        <Panel>
          <ul className="space-y-2">
            {tools.map((t) => (
              <li
                key={t.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--line)] px-3 py-3 text-sm"
              >
                <div>
                  <p className="font-medium">{t.name}</p>
                  <p className="text-xs text-[var(--muted)]">类型 {t.tool_type}</p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={t.enabled ? "ready" : "disabled"} />
                  {canWrite && (
                    <button
                      type="button"
                      className="btn-secondary"
                      disabled={busy}
                      onClick={async () => {
                        if (!token) return;
                        setBusy(true);
                        setError(null);
                        try {
                          await api.updateTool(token, t.id, { enabled: !t.enabled });
                          await refresh(token);
                        } catch (e) {
                          setError(e instanceof Error ? e.message : "更新失败");
                        } finally {
                          setBusy(false);
                        }
                      }}
                    >
                      {t.enabled ? "停用" : "启用"}
                    </button>
                  )}
                  <button
                    type="button"
                    className="btn-primary"
                    disabled={busy || !t.enabled}
                    onClick={async () => {
                      if (!token) return;
                      setBusy(true);
                      setError(null);
                      setNote(null);
                      try {
                        const res = await api.invokeTool(token, {
                          tool_name: t.name,
                          agent_role: "executor",
                          dry_run: true,
                        });
                        setNote(`试调 ${t.name}：${res.note || (res.ok ? "通过" : "失败")}`);
                        await refresh(token);
                      } catch (e) {
                        setError(e instanceof Error ? e.message : "调用被拒绝");
                      } finally {
                        setBusy(false);
                      }
                    }}
                  >
                    测试（执行者）
                  </button>
                </div>
              </li>
            ))}
            {tools.length === 0 && <EmptyState title="暂无工具" hint="注册组织会种子化默认工具，也可手动添加。" />}
          </ul>
        </Panel>

        <div className="space-y-4">
          <Panel>
            <h3 className="text-sm text-[var(--accent)]">注册工具</h3>
            <form
              className="mt-3 space-y-2"
              onSubmit={async (e: FormEvent<HTMLFormElement>) => {
                e.preventDefault();
                if (!token || !canWrite) return;
                const form = e.currentTarget;
                const fd = new FormData(form);
                setBusy(true);
                setError(null);
                try {
                  await api.createTool(token, {
                    name: String(fd.get("name") || ""),
                    tool_type: String(fd.get("tool_type") || "mcp"),
                    enabled: true,
                  });
                  form.reset();
                  await refresh(token);
                } catch (err) {
                  setError(err instanceof Error ? err.message : "注册失败");
                } finally {
                  setBusy(false);
                }
              }}
            >
              <input name="name" required placeholder="工具名称" className="field" disabled={!canWrite} />
              <select name="tool_type" className="field" defaultValue="mcp" disabled={!canWrite}>
                <option value="mcp">MCP</option>
                <option value="http">HTTP API</option>
                <option value="internal">内部</option>
              </select>
              <button type="submit" className="btn-primary" disabled={busy || !canWrite}>
                注册
              </button>
              {!canWrite && <p className="text-xs text-[var(--warn)]">需要 admin / owner 才能注册工具。</p>}
            </form>
          </Panel>

          <Panel>
            <h3 className="text-sm text-[var(--accent)]">工具调用日志</h3>
            <ul className="mt-2 max-h-80 space-y-1 overflow-auto">
              {logs.map((l) => (
                <li key={l.id} className="rounded-md border border-[var(--line)] px-2 py-2 text-xs text-[var(--muted)]">
                  <span className="text-[var(--text)]">{l.action}</span> ·{" "}
                  {new Date(l.created_at).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai" })}
                </li>
              ))}
              {logs.length === 0 && <li className="text-sm text-[var(--muted)]">暂无工具相关审计。</li>}
            </ul>
          </Panel>
        </div>
      </div>
    </div>
  );
}
