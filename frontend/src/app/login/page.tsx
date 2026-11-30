"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** Login removed — always enter the console as guest. */
export default function LoginPage() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/dashboard");
  }, [router]);
  return (
    <main className="grid min-h-screen place-items-center text-[var(--muted)]">
      正在进入管理台…
    </main>
  );
}
