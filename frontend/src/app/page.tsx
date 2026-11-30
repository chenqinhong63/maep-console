"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

/** Client redirect — required for `output: "export"` (GitHub Pages). */
export default function Home() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/dashboard");
  }, [router]);
  return (
    <main className="grid min-h-screen place-items-center text-[var(--muted)]">正在跳转…</main>
  );
}
