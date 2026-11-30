"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { useAuth } from "@/lib/auth";
import { NAV_ITEMS } from "@/lib/labels";
import { LoadingBlock } from "@/components/ui";

export function ConsoleShell({ children }: { children: ReactNode }) {
  const { token, user, bootstrapping, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!bootstrapping && !token) router.replace("/login");
  }, [bootstrapping, token, router]);

  useEffect(() => {
    setMobileOpen(false);
  }, [pathname]);

  if (bootstrapping) return <LoadingBlock label="正在加载管理台…" />;
  if (!token || !user) return <LoadingBlock label="正在跳转登录…" />;

  return (
    <div className="relative min-h-screen">
      <div className="pointer-events-none absolute inset-0 grid-noise" />
      <div className="relative z-10 mx-auto flex min-h-screen max-w-[1400px]">
        <aside
          className={`fixed inset-y-0 left-0 z-30 w-64 border-r border-[var(--line)] bg-[var(--bg-0)]/95 p-4 backdrop-blur transition-transform md:static md:translate-x-0 ${
            mobileOpen ? "translate-x-0" : "-translate-x-full"
          }`}
        >
          <div className="mb-6 px-2">
            <p className="font-[family-name:var(--font-display)] text-lg font-semibold">
              多智能体企业平台
            </p>
            <p className="mt-1 text-xs text-[var(--muted)]">
              {user.display_name} · {user.role}
            </p>
          </div>
          <nav className="space-y-1">
            {NAV_ITEMS.map((item) => {
              const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`block rounded-md px-3 py-2 text-sm transition-colors ${
                    active
                      ? "bg-[var(--accent)]/15 text-[var(--accent)]"
                      : "text-[var(--muted)] hover:bg-[var(--bg-1)] hover:text-[var(--text)]"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <button
            type="button"
            onClick={() => {
              logout();
              router.replace("/login");
            }}
            className="btn-secondary mt-8 w-full"
          >
            退出登录
          </button>
        </aside>

        {mobileOpen && (
          <button
            type="button"
            aria-label="关闭导航"
            className="fixed inset-0 z-20 bg-black/50 md:hidden"
            onClick={() => setMobileOpen(false)}
          />
        )}

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-[var(--line)] px-4 py-3 md:px-8">
            <button
              type="button"
              className="btn-secondary md:hidden"
              onClick={() => setMobileOpen(true)}
            >
              菜单
            </button>
            <p className="hidden text-sm text-[var(--muted)] md:block">企业级多智能体协作管理台</p>
            <p className="text-xs text-[var(--muted)]">{user.email}</p>
          </header>
          <main className="flex-1 px-4 py-6 md:px-8 md:py-8">{children}</main>
        </div>
      </div>
    </div>
  );
}
