"use client";

import { FormEvent, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { api, type Agent, type AgentConfig } from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, PageHeader, Panel, StatusBadge } from "@/components/ui";
import { ROLE_LABELS } from "@/lib/labels";

export default function AgentsPage() {
  const { token, user } = useAuth();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [configs, setConfigs] = useState<AgentConfig[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const canAdmin = user?.role === "owner" || user?.role === "admin";

  async function refresh() {
    if (!token) return;
    const list = await api.listAgents(token);
    setAgents(list);
    const id = selectedId || list[0]?.id || "";
    if (!selectedId && list[0]?.id) setSelectedId(list[0].id);
    if (id) setConfigs(await api.listAgentConfigs(token, id));
    else setConfigs([]);
  }

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    refresh()
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(() => {
    if (!token || !selectedId) return;
    api.listAgentConfigs(token, selectedId).then(setConfigs).catch((e) => setError(e.message));
  }, [token, selectedId]);

  const selected = agents.find((a) => a.id === selectedId) || null;
  const config = configs[0] || null;

  async function toggleEnabled() {
    if (!token || !selected || !canAdmin) return;
    setBusy(true);
    setError(null);
    try {
      await api.updateAgent(token, selected.id, { enabled: !selected.enabled });
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "更新失败");
    } finally {
      setBusy(false);
    }
  }

  async function saveConfig(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!token || !selected || !config || !canAdmin) return;
    const fd = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const tools = String(fd.get("tool_permissions") || "")
        .split(/[,\s]+/)
        .map((s) => s.trim())
        .filter(Boolean);
      await api.updateAgentConfig(token, selected.id, config.id, {
        model_provider: String(fd.get("model_provider") || ""),
        model_name: String(fd.get("model_name") || ""),
        tool_permissions: tools,
      });
      setConfigs(await api.listAgentConfigs(token, selected.id));
    } catch (err) {
      setError(err instanceof Error ? err.message : "配置保存失败");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <LoadingBlock />;

  return (
    <div className="animate-rise">
      <PageHeader
        title="Agent 管理"
        description="查看八角色模板、启用状态、模型与工具权限配置。"
      />
      <ErrorBanner message={error} />

      <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
        <Panel>
          <h2 className="text-sm text-[var(--accent)]">Agent 列表</h2>
          <ul className="mt-3 space-y-1">
            {agents.map((a) => (
              <li key={a.id}>
                <button
                  type="button"
                  onClick={() => setSelectedId(a.id)}
                  className={`w-full rounded-md px-3 py-2 text-left text-sm ${
                    selectedId === a.id
                      ? "bg-[var(--accent)]/15 text-[var(--accent)]"
                      : "text-[var(--muted)] hover:bg-[var(--bg-1)]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span>{ROLE_LABELS[a.role_key] || a.name}</span>
                    <StatusBadge status={a.enabled ? a.status : "disabled"} />
                  </div>
                </button>
              </li>
            ))}
            {agents.length === 0 && <EmptyState title="暂无 Agent" hint="注册组织时会自动种子化。" />}
          </ul>
        </Panel>

        <Panel>
          {selected ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-[family-name:var(--font-display)] text-xl">
                    {ROLE_LABELS[selected.role_key] || selected.name}
                  </h2>
                  <p className="text-xs text-[var(--muted)]">角色键：{selected.role_key}</p>
                </div>
                <button
                  type="button"
                  className="btn-secondary"
                  disabled={!canAdmin || busy}
                  onClick={toggleEnabled}
                >
                  {selected.enabled ? "停用" : "启用"}
                </button>
              </div>

              {config ? (
                <form onSubmit={saveConfig} className="space-y-3">
                  <div className="grid gap-3 md:grid-cols-2">
                    <label className="block text-xs text-[var(--muted)]">
                      模型供应商
                      <input
                        name="model_provider"
                        className="field mt-1"
                        defaultValue={config.model_provider}
                        disabled={!canAdmin}
                      />
                    </label>
                    <label className="block text-xs text-[var(--muted)]">
                      模型名称
                      <input
                        name="model_name"
                        className="field mt-1"
                        defaultValue={config.model_name}
                        disabled={!canAdmin}
                      />
                    </label>
                  </div>
                  <label className="block text-xs text-[var(--muted)]">
                    工具权限（逗号分隔白名单）
                    <input
                      name="tool_permissions"
                      className="field mt-1"
                      defaultValue={(config.tool_permissions || []).join(", ")}
                      disabled={!canAdmin}
                    />
                  </label>
                  <p className="text-xs text-[var(--muted)]">配置版本 v{config.version}</p>
                  {canAdmin && (
                    <button type="submit" className="btn-primary" disabled={busy}>
                      保存配置
                    </button>
                  )}
                  {!canAdmin && (
                    <p className="text-xs text-[var(--warn)]">仅 admin / owner 可修改 Agent 配置。</p>
                  )}
                </form>
              ) : (
                <EmptyState title="暂无配置版本" />
              )}
            </div>
          ) : (
            <EmptyState title="请选择左侧 Agent" />
          )}
        </Panel>
      </div>
    </div>
  );
}
