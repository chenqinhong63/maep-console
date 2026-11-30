"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import { api } from "@/lib/api";

type Mode = "login" | "register";

export default function LoginPage() {
  const { token, bootstrapping, login, register, error, setError } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("login");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!bootstrapping && token) router.replace("/dashboard");
  }, [bootstrapping, token, router]);

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const fd = new FormData(e.currentTarget);
    try {
      if (mode === "login") {
        await login(String(fd.get("email") || ""), String(fd.get("password") || ""));
      } else {
        await register({
          organization_name: String(fd.get("organization_name") || ""),
          organization_slug: String(fd.get("organization_slug") || ""),
          email: String(fd.get("email") || ""),
          password: String(fd.get("password") || ""),
          display_name: String(fd.get("display_name") || ""),
        });
      }
      router.replace("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "认证失败");
    } finally {
      setBusy(false);
    }
  }

  if (bootstrapping) {
    return (
      <main className="grid min-h-screen place-items-center text-[var(--muted)]">正在加载…</main>
    );
  }

  return (
    <main className="relative min-h-screen overflow-hidden">
      <div className="pointer-events-none absolute inset-0 grid-noise" />
      <div className="relative z-10 mx-auto flex min-h-screen max-w-6xl flex-col justify-center px-6 py-12 md:px-10">
        <div className="animate-rise max-w-xl">
          <p className="mb-3 text-xs tracking-[0.2em] text-[var(--accent)]">多智能体企业平台</p>
          <h1 className="font-[family-name:var(--font-display)] text-4xl font-semibold leading-tight md:text-5xl">
            企业级协作管理台
          </h1>
          <p className="mt-4 text-base text-[var(--muted)] md:text-lg">
            九大中心统一调度 Agent、任务、记忆、知识库与评测。注册组织后即可进入深色科技风控制台。
          </p>
        </div>

        <form
          onSubmit={onSubmit}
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
              <input name="organization_name" required placeholder="组织名称" className="field" />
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
            {busy ? "处理中…" : mode === "login" ? "进入管理台" : "创建并进入"}
          </button>
          <p className="text-xs text-[var(--muted)]">API：{api.base}</p>
        </form>
      </div>
    </main>
  );
}
