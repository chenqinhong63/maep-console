"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { api, type Agent, type MonitoringSummary, type Task } from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, MetricCard, PageHeader, Panel, StatusBadge } from "@/components/ui";
import { ROLE_LABELS } from "@/lib/labels";

export default function DashboardPage() {
  const { token } = useAuth();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [summary, setSummary] = useState<MonitoringSummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    Promise.all([api.listAgents(token), api.listTasks(token), api.monitoringSummary(token)])
      .then(([a, t, s]) => {
        setAgents(a);
        setTasks(t);
        setSummary(s);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [token]);

  if (loading) return <LoadingBlock />;

  const online = agents.filter((a) => a.enabled && a.status !== "disabled").length;
  const running = tasks.filter((t) => t.status === "RUNNING").length;
  const completed = tasks.filter((t) => t.status === "COMPLETED").length;
  const failed = tasks.filter((t) => t.status === "FAILED").length;
  const recent = [...tasks].slice(0, 8);

  return (
    <div className="animate-rise">
      <PageHeader
        title="总览 Dashboard"
        description="一屏掌握 Agent 规模、任务态势与 Token / 成本消耗。"
        actions={
          <Link href="/tasks" className="btn-primary">
            进入任务中心
          </Link>
        }
      />
      <ErrorBanner message={error} />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard label="Agent 总数" value={String(agents.length)} hint={`在线/启用 ${online}`} />
        <MetricCard label="运行中任务" value={String(running)} />
        <MetricCard label="已完成" value={String(completed)} />
        <MetricCard label="失败任务" value={String(failed)} />
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        <MetricCard
          label="Token 消耗"
          value={String(summary?.tokens.total_tokens ?? 0)}
          hint={summary?.adapter_mode === "local" ? "本地模拟计量" : "Langfuse"}
        />
        <MetricCard
          label="模型调用成本"
          value={`$${(summary?.cost.total_usd ?? 0).toFixed(6)}`}
        />
        <MetricCard
          label="任务成功率"
          value={`${((summary?.tasks.success_rate ?? 0) * 100).toFixed(1)}%`}
          hint={`错误率 ${((summary?.tasks.error_rate ?? 0) * 100).toFixed(1)}%`}
        />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Panel>
          <h2 className="text-sm font-medium text-[var(--accent)]">最近执行记录</h2>
          <ul className="mt-3 space-y-2">
            {recent.map((t) => (
              <li key={t.id} className="flex items-center justify-between gap-2 rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                <Link href={`/tasks?focus=${t.id}`} className="truncate hover:text-[var(--accent)]">
                  {t.title}
                </Link>
                <StatusBadge status={t.status} />
              </li>
            ))}
            {recent.length === 0 && <EmptyState title="暂无任务记录" hint="在任务中心创建并运行流水线。" />}
          </ul>
        </Panel>
        <Panel>
          <h2 className="text-sm font-medium text-[var(--accent)]">Agent 快照</h2>
          <ul className="mt-3 grid gap-2 sm:grid-cols-2">
            {agents.map((a) => (
              <li key={a.id} className="rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                <div className="flex justify-between gap-2">
                  <span>{ROLE_LABELS[a.role_key] || a.name}</span>
                  <StatusBadge status={a.enabled ? a.status : "disabled"} />
                </div>
              </li>
            ))}
            {agents.length === 0 && <EmptyState title="尚未种子化 Agent" />}
          </ul>
        </Panel>
      </div>
    </div>
  );
}
