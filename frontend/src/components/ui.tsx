"use client";

import type { ReactNode } from "react";
import { statusText } from "@/lib/labels";

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-wrap items-start justify-between gap-3">
      <div>
        <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight">
          {title}
        </h1>
        {description && <p className="mt-1 max-w-2xl text-sm text-[var(--muted)]">{description}</p>}
      </div>
      {actions}
    </div>
  );
}

export function Panel({
  children,
  className = "",
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-xl border border-[var(--line)] bg-[var(--bg-2)]/55 p-4 md:p-5 ${className}`}
    >
      {children}
    </section>
  );
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-dashed border-[var(--line)] px-4 py-10 text-center">
      <p className="text-sm text-[var(--text)]">{title}</p>
      {hint && <p className="mt-1 text-xs text-[var(--muted)]">{hint}</p>}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) return null;
  return (
    <div className="mb-4 rounded-lg border border-[var(--danger)]/40 bg-[var(--danger)]/10 px-4 py-3 text-sm text-[var(--danger)]">
      {message}
    </div>
  );
}

export function LoadingBlock({ label = "加载中…" }: { label?: string }) {
  return (
    <div className="grid place-items-center py-16 text-sm text-[var(--muted)]">
      <span className="flow-pulse">{label}</span>
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const tone =
    status === "COMPLETED" || status === "approved" || status === "active" || status === "ready"
      ? "text-[var(--ok)] border-[var(--ok)]/30 bg-[var(--ok)]/10"
      : status === "FAILED" || status === "rejected" || status === "CANCELLED"
        ? "text-[var(--danger)] border-[var(--danger)]/30 bg-[var(--danger)]/10"
        : status === "WAITING_APPROVAL" || status === "pending" || status === "RUNNING"
          ? "text-[var(--warn)] border-[var(--warn)]/30 bg-[var(--warn)]/10"
          : "text-[var(--muted)] border-[var(--line)] bg-[var(--bg-1)]";
  return (
    <span className={`inline-flex rounded-md border px-2 py-0.5 text-xs ${tone}`}>
      {statusText(status)}
    </span>
  );
}

export function MetricCard({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-[var(--line)] bg-[var(--bg-1)]/55 p-4">
      <p className="text-xs text-[var(--muted)]">{label}</p>
      <p className="mt-2 font-[family-name:var(--font-display)] text-2xl text-[var(--text)]">{value}</p>
      {hint && <p className="mt-1 text-xs text-[var(--muted)]">{hint}</p>}
    </div>
  );
}
