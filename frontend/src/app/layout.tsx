import type { Metadata } from "next";
import { Noto_Sans_SC, Sora } from "next/font/google";
import { AuthProvider } from "@/lib/auth";
import "./globals.css";

const sora = Sora({
  variable: "--font-display",
  subsets: ["latin"],
  weight: ["500", "600", "700"],
});

const noto = Noto_Sans_SC({
  variable: "--font-body",
  subsets: ["latin"],
  weight: ["400", "500", "700"],
});

export const metadata: Metadata = {
  title: "多智能体企业平台",
  description: "企业级多 Agent 协作管理台 — 中文优先",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body className={`${sora.variable} ${noto.variable} antialiased font-[family-name:var(--font-body)]`}>
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
