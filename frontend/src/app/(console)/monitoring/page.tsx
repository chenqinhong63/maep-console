"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import { api, type MonitoringSummary, type MonitoringTrace } from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, MetricCard, PageHeader, Panel } from "@/components/ui";

export default function MonitoringPage() {
  const { token } = useAuth();
  const [summary, setSummary] = useState<MonitoringSummary | null>(null);
  const [traces, setTraces] = useState<MonitoringTrace[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  async function refresh(tok: string) {
    const [s, t] = await Promise.all([api.monitoringSummary(tok), api.listMonitoringTraces(tok)]);
    setSummary(s);
    setTraces(t);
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
        title="监控评测中心"
        description="Langfuse 适配轨迹、Token、成本、错误率与评测分数（无密钥时为本地 Mock）。"
        actions={
          <button
            type="button"
            className="btn-secondary"
            disabled={!token || busy}
            onClick={async () => {
              if (!token) return;
              setBusy(true);
              setError(null);
              try {
                await refresh(token);
              } catch (e) {
                setError(e instanceof Error ? e.message : "刷新失败");
              } finally {
                setBusy(false);
              }
            }}
          >
            刷新
          </button>
        }
      />
      <ErrorBanner message={error} />

      {summary && (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <MetricCard
            label="适配模式"
            value={summary.adapter_mode === "local" ? "本地模拟" : "Langfuse"}
          />
          <MetricCard label="成功率" value={`${(summary.tasks.success_rate * 100).toFixed(1)}%`} />
          <MetricCard label="错误率" value={`${(summary.tasks.error_rate * 100).toFixed(1)}%`} />
          <MetricCard label="累计成本" value={`$${summary.cost.total_usd.toFixed(6)}`} />
          <MetricCard label="Token" value={String(summary.tokens.total_tokens)} />
          <MetricCard label="Agent Runs" value={String(summary.agent_runs.total)} />
          <MetricCard label="轨迹数" value={String(summary.traces.total)} />
          <MetricCard
            label="失败 Runs"
            value={String(summary.agent_runs.failed)}
            hint={`完成 ${summary.agent_runs.completed}`}
          />
        </div>
      )}

      <Panel className="mt-4">
        <h3 className="text-sm text-[var(--accent)]">执行轨迹</h3>
        <ul className="mt-3 space-y-2">
          {traces.map((t) => (
            <li key={t.id} className="rounded-lg border border-[var(--line)] px-3 py-3 text-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium">{t.name}</span>
                <span className="text-xs text-[var(--muted)]">
                  {t.adapter_mode === "local" ? "本地模拟" : "Langfuse"} · {t.status}
                </span>
              </div>
              <p className="mt-1 text-xs text-[var(--muted)]">
                Trace {t.external_trace_id} · Token {t.token_usage?.total_tokens ?? 0} · 成本 $
                {Number(t.cost_usd).toFixed(6)} · Spans {t.spans?.length ?? 0}
              </p>
              <p className="mt-1 text-xs text-[var(--muted)]">
                评测：{(t.scores || []).map((s) => `${s.name}=${s.value}`).join("，") || "暂无"}
              </p>
              <button
                type="button"
                className="btn-secondary mt-2"
                disabled={busy}
                onClick={async () => {
                  if (!token) return;
                  setBusy(true);
                  try {
                    await api.scoreMonitoringTrace(token, t.id, {
                      name: "human_rating",
                      value: 0.85,
                      comment: "管理台人工评测",
                    });
                    await refresh(token);
                  } catch (e) {
                    setError(e instanceof Error ? e.message : "评分失败");
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                写入人工评分 0.85
              </button>
            </li>
          ))}
          {traces.length === 0 && <EmptyState title="暂无轨迹" hint="运行任务后会出现完整执行轨迹。" />}
        </ul>
      </Panel>
    </div>
  );
}
