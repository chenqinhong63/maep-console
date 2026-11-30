"use client";

import { FormEvent, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { api, type Approval, type AuditLog, type Organization, type User } from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, PageHeader, Panel, StatusBadge } from "@/components/ui";

export default function SettingsPage() {
  const { token, user } = useAuth();
  const [org, setOrg] = useState<Organization | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [approvals, setApprovals] = useState<Approval[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const canAdmin = user?.role === "owner" || user?.role === "admin";

  async function refresh(tok: string) {
    setOrg(await api.getOrganization(tok));
    setUsers(await api.listUsers(tok));
    setApprovals(await api.listApprovals(tok));
    try {
      setLogs(await api.listAuditLogs(tok, 60));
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
        title="系统设置"
        description="组织信息、用户与角色、审批队列与审计日志。API Key 仅通过环境变量配置，不在界面明文存放。"
      />
      <ErrorBanner message={error} />

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel>
          <h3 className="text-sm text-[var(--accent)]">企业管理</h3>
          {org ? (
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between gap-2">
                <dt className="text-[var(--muted)]">名称</dt>
                <dd>{org.name}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-[var(--muted)]">标识</dt>
                <dd>{org.slug}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-[var(--muted)]">当前用户角色</dt>
                <dd>{user?.role}</dd>
              </div>
            </dl>
          ) : (
            <EmptyState title="无法加载组织" />
          )}
          <div className="mt-4 rounded-md border border-[var(--line)] bg-[var(--bg-0)] p-3 text-xs text-[var(--muted)]">
            <p className="text-[var(--text)]">环境配置（只读）</p>
            <p className="mt-2">API 基址：{api.base}</p>
            <p className="mt-1">模型 / Mem0 / RAGFlow / Langfuse 密钥请写在服务端 `.env`，本页不接收密钥。</p>
          </div>
        </Panel>

        <Panel>
          <h3 className="text-sm text-[var(--accent)]">用户与权限</h3>
          <ul className="mt-3 space-y-2">
            {users.map((u) => (
              <li key={u.id} className="flex items-center justify-between rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                <span>
                  {u.display_name} · {u.email}
                </span>
                <span className="text-xs text-[var(--muted)]">{u.role}</span>
              </li>
            ))}
          </ul>
          {canAdmin && (
            <form
              className="mt-4 space-y-2 border-t border-[var(--line)] pt-4"
              onSubmit={async (e: FormEvent<HTMLFormElement>) => {
                e.preventDefault();
                if (!token) return;
                const form = e.currentTarget;
                const fd = new FormData(form);
                setBusy(true);
                setError(null);
                try {
                  await api.createUser(token, {
                    email: String(fd.get("email") || ""),
                    password: String(fd.get("password") || ""),
                    display_name: String(fd.get("display_name") || ""),
                    role: String(fd.get("role") || "operator"),
                  });
                  form.reset();
                  await refresh(token);
                } catch (err) {
                  setError(err instanceof Error ? err.message : "创建用户失败");
                } finally {
                  setBusy(false);
                }
              }}
            >
              <p className="text-xs text-[var(--muted)]">新增用户（RBAC：owner / admin / operator / viewer）</p>
              <input name="display_name" required placeholder="显示名称" className="field" />
              <input name="email" type="email" required placeholder="邮箱" className="field" />
              <input name="password" type="password" required minLength={8} placeholder="初始密码" className="field" />
              <select name="role" className="field" defaultValue="operator">
                <option value="viewer">viewer</option>
                <option value="operator">operator</option>
                <option value="admin">admin</option>
              </select>
              <button type="submit" className="btn-primary" disabled={busy}>
                创建用户
              </button>
            </form>
          )}
        </Panel>
      </div>

      <Panel className="mt-4">
        <h3 className="text-sm text-[var(--accent)]">敏感操作审批</h3>
        <ul className="mt-3 space-y-2">
          {approvals.map((a) => (
            <li key={a.id} className="rounded-lg border border-[var(--line)] px-3 py-3 text-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span>
                  {a.action} · 任务 {a.task_id.slice(0, 8)}…
                </span>
                <StatusBadge status={a.status} />
              </div>
              {a.status === "pending" && canAdmin && (
                <div className="mt-2 flex gap-2">
                  <button
                    type="button"
                    className="btn-primary"
                    disabled={busy}
                    onClick={async () => {
                      if (!token) return;
                      setBusy(true);
                      try {
                        await api.decideApproval(token, a.id, {
                          decision: "approved",
                          auto_resume: true,
                          comment: "设置页批准",
                        });
                        await refresh(token);
                      } catch (e) {
                        setError(e instanceof Error ? e.message : "审批失败");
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
                      try {
                        await api.decideApproval(token, a.id, {
                          decision: "rejected",
                          comment: "设置页拒绝",
                        });
                        await refresh(token);
                      } catch (e) {
                        setError(e instanceof Error ? e.message : "拒绝失败");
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
          {approvals.length === 0 && <EmptyState title="暂无审批单" />}
        </ul>
      </Panel>

      <Panel className="mt-4">
        <h3 className="text-sm text-[var(--accent)]">系统审计日志</h3>
        <ul className="mt-3 max-h-96 space-y-1 overflow-auto">
          {logs.map((l) => (
            <li key={l.id} className="rounded-md border border-[var(--line)] px-3 py-2 text-xs text-[var(--muted)]">
              <span className="text-[var(--text)]">{l.action}</span> · {l.resource_type}
              {l.resource_id ? ` · ${l.resource_id.slice(0, 8)}…` : ""} ·{" "}
              {new Date(l.created_at).toLocaleString("zh-CN", { timeZone: "Asia/Shanghai" })}
            </li>
          ))}
          {logs.length === 0 && (
            <EmptyState title="暂无审计记录" hint="需要 admin / owner 权限，或尚无写操作。" />
          )}
        </ul>
      </Panel>
    </div>
  );
}
