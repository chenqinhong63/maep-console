const agents = [
  { role: "Manager", desc: "接收任务、分配、跟踪、失败重派与汇总" },
  { role: "Planner", desc: "拆解子任务、依赖关系与优先级" },
  { role: "Research", desc: "检索资料并输出结构化研究报告" },
  { role: "Analyst", desc: "数据分析、趋势识别与指标计算" },
  { role: "Executor", desc: "调用 MCP / API，执行业务操作" },
  { role: "Reviewer", desc: "审核结果、来源与完成度" },
  { role: "Knowledge", desc: "RAGFlow 知识检索与整理" },
  { role: "Reporter", desc: "汇总并生成 Markdown / PDF / Excel" },
];

const stack = [
  { name: "LangGraph", license: "MIT", ver: "1.2.x", use: "编排与 Checkpoint" },
  { name: "Mem0", license: "Apache-2.0", ver: "2.2.x", use: "长期语义记忆" },
  { name: "RAGFlow", license: "Apache-2.0", ver: "v1.0", use: "企业知识库" },
  { name: "PostgreSQL", license: "PostgreSQL", ver: "16", use: "业务与审计" },
  { name: "Langfuse", license: "MIT 核心", ver: "SDK 5.x", use: "追踪与评测" },
  { name: "FastAPI", license: "MIT", ver: "0.165+", use: "后端 API" },
];

const envRows = [
  { tool: "Python", status: "ok", detail: "3.12.3" },
  { tool: "Git", status: "ok", detail: "2.43.0" },
  { tool: "Node.js", status: "ok", detail: "v22.x" },
  { tool: "Docker", status: "warn", detail: "当前 Cloud VM 不可用" },
  { tool: "PostgreSQL 客户端", status: "warn", detail: "P1 由 Compose 提供" },
  { tool: "Redis", status: "skip", detail: "第一版暂缓" },
];

const phases = [
  { id: "P0", title: "项目初始化", state: "done", note: "架构 / 目录 / 文档" },
  { id: "P1", title: "后端和数据库", state: "next", note: "FastAPI + PostgreSQL" },
  { id: "P2", title: "多 Agent 核心", state: "todo", note: "LangGraph 调度" },
  { id: "P3", title: "共享记忆", state: "todo", note: "Mem0 + 治理" },
  { id: "P4", title: "知识库", state: "todo", note: "RAGFlow" },
  { id: "P5", title: "监控评测", state: "todo", note: "Langfuse" },
  { id: "P6", title: "企业级能力", state: "todo", note: "审批 / RBAC / 审计" },
  { id: "P7", title: "Web 前端", state: "todo", note: "完整管理工作台" },
  { id: "P8", title: "部署", state: "todo", note: "Compose / 备份" },
];

const risks = [
  "Cloud VM 无 Docker，完整联调需本机或 Linux 主机",
  "RAGFlow 资源占用高，独立部署并在 P4 接入",
  "Mem0 治理不足：版本/审批由本平台 memories 表承担",
  "Langfuse 仅用 OSS；审计自建，不用 EE",
  "Redis 许可待评估，第一版禁用",
];

function StatusDot({ status }: { status: string }) {
  const color =
    status === "ok" || status === "done"
      ? "bg-[var(--ok)]"
      : status === "warn" || status === "next"
        ? "bg-[var(--warn)]"
        : status === "skip"
          ? "bg-[var(--muted)]"
          : "bg-[var(--accent-2)]/50";
  return <span className={`inline-block h-2 w-2 rounded-full ${color}`} />;
}

export default function HomePage() {
  return (
    <main className="relative min-h-screen overflow-hidden">
      <div className="pointer-events-none absolute inset-0 grid-noise" />

      <header className="relative z-10 mx-auto flex max-w-6xl items-center justify-between px-6 py-5 md:px-8">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--line)] bg-[var(--bg-2)] font-[family-name:var(--font-display)] text-sm font-semibold text-[var(--accent)]">
            MA
          </div>
          <div>
            <p className="font-[family-name:var(--font-display)] text-sm font-semibold tracking-wide text-[var(--text)]">
              Multi-Agent Enterprise
            </p>
            <p className="text-xs text-[var(--muted)]">Platform · 中文优先</p>
          </div>
        </div>
        <div className="flex items-center gap-2 rounded-full border border-[var(--line)] bg-[var(--bg-2)]/80 px-3 py-1.5 text-xs text-[var(--accent)]">
          <StatusDot status="done" />
          P0 已完成 · 待确认进入 P1
        </div>
      </header>

      <section className="hero-sweep relative z-10 mx-auto max-w-6xl px-6 pb-10 pt-6 md:px-8 md:pt-10">
        <div className="animate-rise max-w-3xl">
          <p className="mb-3 font-[family-name:var(--font-display)] text-xs font-medium uppercase tracking-[0.22em] text-[var(--accent)]">
            Multi-Agent Enterprise Platform
          </p>
          <h1 className="font-[family-name:var(--font-display)] text-4xl font-semibold leading-tight tracking-tight text-[var(--text)] md:text-5xl">
            企业级多 Agent
            <br />
            协作基础设施
          </h1>
          <p className="mt-4 max-w-xl text-base leading-relaxed text-[var(--muted)] md:text-lg">
            统一调度、共享记忆、企业知识库、复杂工作流、监控评测与治理能力。
            当前页面为 <span className="text-[var(--text)]">P0 架构预览</span>
            ，展示设计基线与环境结论，业务 API 将在 P1 落地。
          </p>
        </div>

        <div className="animate-rise-delay-1 mt-8 flex flex-wrap gap-3 text-sm">
          <a
            href="#architecture"
            className="rounded-md bg-[var(--accent)] px-4 py-2.5 font-medium text-[#042f2e] transition hover:brightness-110"
          >
            查看架构
          </a>
          <a
            href="#roadmap"
            className="rounded-md border border-[var(--line)] bg-[var(--bg-2)]/70 px-4 py-2.5 text-[var(--text)] transition hover:border-[var(--accent)]/40"
          >
            阶段路线图
          </a>
        </div>
      </section>

      <section className="relative z-10 mx-auto grid max-w-6xl gap-4 px-6 pb-8 md:grid-cols-4 md:px-8">
        {[
          { label: "Agent 角色", value: "8", hint: "统一注册机制" },
          { label: "数据表设计", value: "14", hint: "UUID + 租户隔离" },
          { label: "核心开源集成", value: "5+", hint: "SDK / 适配器" },
          { label: "当前阶段", value: "P0", hint: "等待进入 P1" },
        ].map((item, i) => (
          <div
            key={item.label}
            className={`rounded-xl border border-[var(--line)] bg-[var(--bg-2)]/55 p-4 backdrop-blur-sm ${
              i === 0
                ? "animate-rise-delay-1"
                : i === 1
                  ? "animate-rise-delay-2"
                  : "animate-rise-delay-3"
            }`}
          >
            <p className="text-xs text-[var(--muted)]">{item.label}</p>
            <p className="mt-2 font-[family-name:var(--font-display)] text-3xl font-semibold text-[var(--text)]">
              {item.value}
            </p>
            <p className="mt-1 text-xs text-[var(--muted)]">{item.hint}</p>
          </div>
        ))}
      </section>

      <section id="architecture" className="relative z-10 mx-auto max-w-6xl px-6 py-8 md:px-8">
        <h2 className="font-[family-name:var(--font-display)] text-2xl font-semibold">技术架构</h2>
        <p className="mt-2 max-w-2xl text-sm text-[var(--muted)]">
          模块化单体：FastAPI 统一 API 面，外部能力经适配器接入，禁止 vendor 整仓源码。
        </p>

        <div className="mt-6 overflow-x-auto rounded-xl border border-[var(--line)] bg-[var(--bg-2)]/40 p-4 md:p-6">
          <div className="flex min-w-[640px] flex-col items-stretch gap-3 font-[family-name:var(--font-display)] text-xs md:text-sm">
            <div className="rounded-lg border border-[var(--accent)]/30 bg-[var(--accent)]/10 px-4 py-3 text-center text-[var(--accent)]">
              Next.js 管理台（本预览）
            </div>
            <div className="flow-pulse mx-auto h-6 w-px bg-[var(--accent)]/50" />
            <div className="rounded-lg border border-[var(--accent-2)]/30 bg-[var(--accent-2)]/10 px-4 py-3 text-center text-[#b7c9ff]">
              FastAPI · Auth / RBAC / 审计
            </div>
            <div className="flow-pulse mx-auto h-6 w-px bg-[var(--accent-2)]/50" />
            <div className="grid grid-cols-5 gap-2">
              {["Orchestration", "Memory", "Knowledge", "Tools", "Monitor"].map((n) => (
                <div
                  key={n}
                  className="rounded-lg border border-[var(--line)] bg-[var(--bg-1)] px-2 py-3 text-center text-[var(--text)]"
                >
                  {n}
                </div>
              ))}
            </div>
            <div className="flow-pulse mx-auto h-6 w-px bg-[var(--line)]" />
            <div className="rounded-lg border border-[var(--line)] bg-[var(--bg-0)] px-4 py-3 text-center text-[var(--muted)]">
              PostgreSQL · 业务表 + LangGraph Checkpoint
            </div>
          </div>
        </div>

        <p className="mt-4 text-sm text-[var(--muted)]">
          任务流：
          <span className="text-[var(--text)]">
            {" "}
            Manager → Planner → 并行/顺序 Agent → Reviewer → Reporter
          </span>
          ，状态持久化于 PostgreSQL，支持审批、重试、取消与 Checkpoint 恢复。
        </p>
      </section>

      <section className="relative z-10 mx-auto max-w-6xl px-6 py-8 md:px-8">
        <h2 className="font-[family-name:var(--font-display)] text-2xl font-semibold">八个 Agent</h2>
        <p className="mt-2 text-sm text-[var(--muted)]">统一注册与配置；简单操作可降级为 Tool。</p>
        <div className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {agents.map((a) => (
            <article
              key={a.role}
              className="rounded-xl border border-[var(--line)] bg-[var(--bg-2)]/45 p-4 transition hover:border-[var(--accent)]/35"
            >
              <h3 className="font-[family-name:var(--font-display)] text-base font-semibold text-[var(--accent)]">
                {a.role}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-[var(--muted)]">{a.desc}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="relative z-10 mx-auto max-w-6xl px-6 py-8 md:px-8">
        <div className="grid gap-8 lg:grid-cols-2">
          <div>
            <h2 className="font-[family-name:var(--font-display)] text-2xl font-semibold">
              依赖与许可证
            </h2>
            <p className="mt-2 text-sm text-[var(--muted)]">不以 GitHub 开源等同可商用；详见 docs/license-audit.md。</p>
            <div className="mt-4 overflow-hidden rounded-xl border border-[var(--line)]">
              <table className="w-full text-left text-sm">
                <thead className="bg-[var(--bg-2)] text-xs uppercase tracking-wider text-[var(--muted)]">
                  <tr>
                    <th className="px-3 py-2 font-medium">组件</th>
                    <th className="px-3 py-2 font-medium">版本</th>
                    <th className="px-3 py-2 font-medium">许可</th>
                  </tr>
                </thead>
                <tbody>
                  {stack.map((s) => (
                    <tr key={s.name} className="border-t border-[var(--line)]">
                      <td className="px-3 py-2.5">
                        <div className="text-[var(--text)]">{s.name}</div>
                        <div className="text-xs text-[var(--muted)]">{s.use}</div>
                      </td>
                      <td className="px-3 py-2.5 text-[var(--muted)]">{s.ver}</td>
                      <td className="px-3 py-2.5 text-[var(--accent)]">{s.license}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div>
            <h2 className="font-[family-name:var(--font-display)] text-2xl font-semibold">
              环境检查
            </h2>
            <p className="mt-2 text-sm text-[var(--muted)]">Cursor Cloud Agent · Ubuntu 24.04 · 2026-11-30</p>
            <ul className="mt-4 space-y-2">
              {envRows.map((row) => (
                <li
                  key={row.tool}
                  className="flex items-center justify-between rounded-lg border border-[var(--line)] bg-[var(--bg-2)]/40 px-3 py-2.5 text-sm"
                >
                  <span className="flex items-center gap-2">
                    <StatusDot status={row.status} />
                    {row.tool}
                  </span>
                  <span className="text-[var(--muted)]">{row.detail}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <section id="roadmap" className="relative z-10 mx-auto max-w-6xl px-6 py-8 md:px-8">
        <h2 className="font-[family-name:var(--font-display)] text-2xl font-semibold">开发路线图</h2>
        <p className="mt-2 text-sm text-[var(--muted)]">严格分阶段；确认后进入 P1，禁止一次生成全量代码。</p>
        <ol className="mt-6 grid gap-3 sm:grid-cols-3">
          {phases.map((p) => (
            <li
              key={p.id}
              className={`rounded-xl border p-4 ${
                p.state === "done"
                  ? "border-[var(--ok)]/35 bg-[var(--ok)]/5"
                  : p.state === "next"
                    ? "border-[var(--warn)]/40 bg-[var(--warn)]/5"
                    : "border-[var(--line)] bg-[var(--bg-2)]/35"
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-[family-name:var(--font-display)] text-sm font-semibold">
                  {p.id}
                </span>
                <StatusDot status={p.state} />
              </div>
              <p className="mt-2 text-sm text-[var(--text)]">{p.title}</p>
              <p className="mt-1 text-xs text-[var(--muted)]">{p.note}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="relative z-10 mx-auto max-w-6xl px-6 py-8 md:px-8">
        <h2 className="font-[family-name:var(--font-display)] text-2xl font-semibold">技术风险</h2>
        <ul className="mt-4 space-y-2">
          {risks.map((r) => (
            <li
              key={r}
              className="rounded-lg border border-[var(--line)] bg-[var(--bg-2)]/35 px-4 py-3 text-sm text-[var(--muted)]"
            >
              <span className="mr-2 text-[var(--warn)]">!</span>
              {r}
            </li>
          ))}
        </ul>
      </section>

      <section className="relative z-10 mx-auto max-w-6xl px-6 pb-16 pt-4 md:px-8">
        <div className="rounded-2xl border border-[var(--accent)]/25 bg-gradient-to-br from-[var(--accent)]/10 via-transparent to-[var(--accent-2)]/10 p-6 md:p-8">
          <h2 className="font-[family-name:var(--font-display)] text-xl font-semibold md:text-2xl">
            下一步
          </h2>
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--muted)] md:text-base">
            若架构与许可证结论无异议，请回复「进入 P1」。P1 将落地 FastAPI、PostgreSQL
            模型与迁移、组织/项目/任务真实 API，以及 Docker Compose（PostgreSQL）。
          </p>
          <p className="mt-4 text-xs text-[var(--muted)]">
            文档：README · docs/architecture.md · docs/p1-next-tasks.md · docs/license-audit.md
          </p>
        </div>
      </section>

      <footer className="relative z-10 border-t border-[var(--line)] py-6 text-center text-xs text-[var(--muted)]">
        Multi-Agent Enterprise Platform · P0 预览 · 非演示聊天机器人
      </footer>
    </main>
  );
}
