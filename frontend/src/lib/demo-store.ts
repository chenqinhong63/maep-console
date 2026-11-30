import type {
  Agent,
  AgentConfig,
  AgentRun,
  Approval,
  AuditLog,
  KnowledgeBase,
  KnowledgeDocument,
  KnowledgeHit,
  MemoryHit,
  MemoryItem,
  MonitoringSummary,
  MonitoringTrace,
  Organization,
  Project,
  Subtask,
  Task,
  ToolItem,
  User,
} from "@/lib/api";

export const DEMO_TOKEN = "demo-guest";

export const DEMO_USER: User = {
  id: "user-demo",
  organization_id: "org-demo",
  email: "guest@demo.local",
  display_name: "访客演示",
  role: "admin",
  is_active: true,
};

const now = () => new Date().toISOString();
const id = (prefix: string) => `${prefix}-${Math.random().toString(36).slice(2, 9)}`;

const org: Organization = { id: "org-demo", name: "演示组织", slug: "demo-org" };

const roles = [
  "manager",
  "planner",
  "research",
  "analyst",
  "executor",
  "reviewer",
  "knowledge",
  "reporter",
] as const;

let agents: Agent[] = roles.map((role_key, i) => ({
  id: `agent-${role_key}`,
  name: role_key,
  role_key,
  status: i % 3 === 0 ? "busy" : "idle",
  enabled: true,
}));

let configs: AgentConfig[] = agents.map((a) => ({
  id: `cfg-${a.id}`,
  agent_id: a.id,
  model_provider: "mock",
  model_name: "local-demo",
  model_params: { temperature: 0.2 },
  tool_permissions: ["web.search", "memory.write", "knowledge.retrieve"],
  prompt_overrides: {},
  version: 1,
}));

let projects: Project[] = [
  {
    id: "proj-demo",
    organization_id: org.id,
    name: "季度经营分析",
    description: "演示项目：多智能体协作样例",
    status: "active",
    created_at: now(),
  },
];

let tasks: Task[] = [
  {
    id: "task-1",
    project_id: "proj-demo",
    title: "竞品调研与报告",
    goal: "收集三家竞品公开信息并生成中文摘要报告",
    status: "COMPLETED",
    plan: { steps: ["调研", "分析", "撰写"] },
    result: { summary: "已生成竞品对比报告（演示数据）。" },
    error: null,
    created_at: now(),
    started_at: now(),
    finished_at: now(),
  },
  {
    id: "task-2",
    project_id: "proj-demo",
    title: "知识库问答试点",
    goal: "基于企业知识库回答产品合规问题",
    status: "RUNNING",
    plan: null,
    result: null,
    error: null,
    created_at: now(),
    started_at: now(),
    finished_at: null,
  },
  {
    id: "task-3",
    project_id: "proj-demo",
    title: "高风险操作审批样例",
    goal: "对外发送客户通知前需人工审批",
    status: "WAITING_APPROVAL",
    plan: null,
    result: null,
    error: null,
    created_at: now(),
    started_at: now(),
    finished_at: null,
  },
];

const subtasksByTask: Record<string, Subtask[]> = {
  "task-1": [
    { id: "st-1", name: "Manager 分解", status: "COMPLETED", priority: 1, input: {}, output: { ok: true }, retry_count: 0 },
    { id: "st-2", name: "Research 检索", status: "COMPLETED", priority: 2, depends_on: ["st-1"], input: {}, output: { hits: 12 }, retry_count: 0 },
    { id: "st-3", name: "Analyst 归纳", status: "COMPLETED", priority: 3, depends_on: ["st-2"], input: {}, output: { themes: 4 }, retry_count: 0 },
    { id: "st-4", name: "Reporter 成稿", status: "COMPLETED", priority: 4, depends_on: ["st-3"], input: {}, output: { pages: 3 }, retry_count: 0 },
  ],
  "task-2": [
    { id: "st-5", name: "Knowledge 召回", status: "RUNNING", priority: 1, input: { q: "合规" }, output: null, retry_count: 0 },
    { id: "st-6", name: "Reporter 答复", status: "PENDING", priority: 2, depends_on: ["st-5"], input: {}, output: null, retry_count: 0 },
  ],
  "task-3": [
    { id: "st-7", name: "Executor 准备发送", status: "WAITING_APPROVAL", priority: 1, input: {}, output: null, retry_count: 0 },
  ],
};

const runsByTask: Record<string, AgentRun[]> = {
  "task-1": agents.slice(0, 4).map((a, i) => ({
    id: `run-${i}`,
    task_id: "task-1",
    agent_id: a.id,
    status: "COMPLETED",
    metrics: { latency_ms: 400 + i * 80 },
    error: null,
    created_at: now(),
  })),
  "task-2": [
    {
      id: "run-k",
      task_id: "task-2",
      agent_id: "agent-knowledge",
      status: "RUNNING",
      metrics: {},
      error: null,
      created_at: now(),
    },
  ],
};

let memories: MemoryItem[] = [
  {
    id: "mem-1",
    content: "客户偏好：报告默认使用中文与表格摘要。",
    memory_type: "preference",
    version: 1,
    review_status: "approved",
    source_agent: "analyst",
    superseded_by: null,
    created_at: now(),
  },
  {
    id: "mem-2",
    content: "对外邮件发送需二级审批。",
    memory_type: "policy",
    version: 1,
    review_status: "pending",
    source_agent: "manager",
    superseded_by: null,
    created_at: now(),
  },
];

let knowledgeBases: KnowledgeBase[] = [
  {
    id: "kb-1",
    name: "产品手册",
    description: "演示知识库",
    status: "ready",
    project_id: "proj-demo",
  },
];

let documents: KnowledgeDocument[] = [
  {
    id: "doc-1",
    knowledge_base_id: "kb-1",
    name: "合规须知.md",
    parse_status: "ready",
    content_preview: "所有对外沟通需保留审计记录…",
    error: null,
  },
];

let tools: ToolItem[] = [
  {
    id: "tool-1",
    organization_id: org.id,
    name: "web.search",
    tool_type: "http",
    config: { mock: true },
    enabled: true,
  },
  {
    id: "tool-2",
    organization_id: org.id,
    name: "memory.write",
    tool_type: "internal",
    config: {},
    enabled: true,
  },
  {
    id: "tool-3",
    organization_id: org.id,
    name: "knowledge.retrieve",
    tool_type: "rag",
    config: { adapter: "local" },
    enabled: true,
  },
];

let approvals: Approval[] = [
  {
    id: "appr-1",
    task_id: "task-3",
    requested_by: DEMO_USER.id,
    decided_by: null,
    action: "send_external_email",
    status: "pending",
    comment: null,
    decided_at: null,
    created_at: now(),
  },
];

let auditLogs: AuditLog[] = [
  {
    id: "aud-1",
    organization_id: org.id,
    actor_user_id: DEMO_USER.id,
    action: "demo.bootstrap",
    resource_type: "system",
    resource_id: null,
    detail: { note: "访客演示模式已启动" },
    ip: null,
    created_at: now(),
  },
];

let traces: MonitoringTrace[] = [
  {
    id: "tr-1",
    task_id: "task-1",
    external_trace_id: "local-trace-001",
    name: "竞品调研流水线",
    status: "COMPLETED",
    adapter_mode: "local",
    spans: [{ name: "manager", ms: 120 }, { name: "reporter", ms: 340 }],
    token_usage: { prompt_tokens: 1200, completion_tokens: 800, total_tokens: 2000 },
    cost_usd: 0.0042,
    scores: [{ name: "usefulness", value: 0.9, comment: "演示评分" }],
    created_at: now(),
  },
];

let users: User[] = [DEMO_USER];

function pushAudit(action: string, resource_type: string, resource_id?: string, detail: Record<string, unknown> = {}) {
  auditLogs = [
    {
      id: id("aud"),
      organization_id: org.id,
      actor_user_id: DEMO_USER.id,
      action,
      resource_type,
      resource_id: resource_id ?? null,
      detail,
      ip: null,
      created_at: now(),
    },
    ...auditLogs,
  ].slice(0, 80);
}

export function isDemoToken(token?: string | null): boolean {
  return Boolean(token && (token === DEMO_TOKEN || token.startsWith("demo:")));
}

export async function demoHandle<T>(method: string, path: string, body?: unknown): Promise<T> {
  const [pathname, query = ""] = path.split("?");
  const sp = new URLSearchParams(query);
  const m = method.toUpperCase();

  if (pathname === "/auth/me" && m === "GET") return DEMO_USER as T;
  if (pathname === "/organizations/me" && m === "GET") return org as T;
  if (pathname === "/users" && m === "GET") return users as T;
  if (pathname === "/users" && m === "POST") {
    const b = body as { email: string; password: string; display_name: string; role: string };
    const u: User = {
      id: id("user"),
      organization_id: org.id,
      email: b.email,
      display_name: b.display_name,
      role: b.role,
      is_active: true,
    };
    users = [...users, u];
    pushAudit("user.create", "user", u.id);
    return u as T;
  }

  if (pathname === "/projects" && m === "GET") return projects as T;
  if (pathname === "/projects" && m === "POST") {
    const b = body as { name: string; description?: string };
    const p: Project = {
      id: id("proj"),
      organization_id: org.id,
      name: b.name,
      description: b.description ?? null,
      status: "active",
      created_at: now(),
    };
    projects = [p, ...projects];
    pushAudit("project.create", "project", p.id);
    return p as T;
  }

  if (pathname === "/tasks" && m === "GET") {
    let list = [...tasks];
    const pid = sp.get("project_id");
    const status = sp.get("status");
    if (pid) list = list.filter((t) => t.project_id === pid);
    if (status) list = list.filter((t) => t.status === status);
    return list as T;
  }
  if (pathname === "/tasks" && m === "POST") {
    const b = body as { project_id: string; title: string; goal: string; require_approval?: boolean };
    const t: Task = {
      id: id("task"),
      project_id: b.project_id,
      title: b.title,
      goal: b.goal,
      status: b.require_approval ? "WAITING_APPROVAL" : "PENDING",
      plan: null,
      result: null,
      error: null,
      created_at: now(),
      started_at: null,
      finished_at: null,
    };
    tasks = [t, ...tasks];
    subtasksByTask[t.id] = [];
    runsByTask[t.id] = [];
    pushAudit("task.create", "task", t.id);
    return t as T;
  }

  const taskMatch = pathname.match(/^\/tasks\/([^/]+)(?:\/(run|retry|cancel|subtasks|runs))?$/);
  if (taskMatch) {
    const taskId = taskMatch[1];
    const action = taskMatch[2];
    const task = tasks.find((t) => t.id === taskId);
    if (!task) throw new Error("任务不存在");
    if (!action && m === "GET") return task as T;
    if (action === "subtasks" && m === "GET") return (subtasksByTask[taskId] || []) as T;
    if (action === "runs" && m === "GET") return (runsByTask[taskId] || []) as T;
    if ((action === "run" || action === "retry") && m === "POST") {
      task.status = "RUNNING";
      task.started_at = now();
      task.finished_at = null;
      task.error = null;
      setTimeout(() => {
        /* keep RUNNING in demo for visibility */
      }, 0);
      pushAudit(`task.${action}`, "task", taskId);
      return task as T;
    }
    if (action === "cancel" && m === "POST") {
      task.status = "CANCELLED";
      task.finished_at = now();
      pushAudit("task.cancel", "task", taskId);
      return task as T;
    }
  }

  if (pathname === "/agents" && m === "GET") return agents as T;
  const agentMatch = pathname.match(/^\/agents\/([^/]+)(?:\/configs(?:\/([^/]+))?)?$/);
  if (agentMatch) {
    const agentId = agentMatch[1];
    const configId = agentMatch[2];
    const agent = agents.find((a) => a.id === agentId);
    if (!agent) throw new Error("Agent 不存在");
    if (pathname.endsWith("/configs") && m === "GET") {
      return configs.filter((c) => c.agent_id === agentId) as T;
    }
    if (configId && m === "PATCH") {
      const cfg = configs.find((c) => c.id === configId);
      if (!cfg) throw new Error("配置不存在");
      Object.assign(cfg, body as object, { version: cfg.version + 1 });
      pushAudit("agent.config.update", "agent_config", configId);
      return cfg as T;
    }
    if (m === "PATCH") {
      Object.assign(agent, body as object);
      pushAudit("agent.update", "agent", agentId);
      return agent as T;
    }
  }

  if (pathname === "/approvals" || pathname.startsWith("/approvals?")) {
    if (m === "GET") {
      const status = sp.get("status");
      return (status ? approvals.filter((a) => a.status === status) : approvals) as T;
    }
  }
  const apprMatch = pathname.match(/^\/approvals\/([^/]+)\/decide$/);
  if (apprMatch && m === "POST") {
    const a = approvals.find((x) => x.id === apprMatch[1]);
    if (!a) throw new Error("审批不存在");
    const b = body as { decision: "approved" | "rejected"; comment?: string };
    a.status = b.decision === "approved" ? "approved" : "rejected";
    a.comment = b.comment ?? null;
    a.decided_by = DEMO_USER.id;
    a.decided_at = now();
    const t = tasks.find((x) => x.id === a.task_id);
    if (t && b.decision === "approved") t.status = "COMPLETED";
    if (t && b.decision === "rejected") t.status = "FAILED";
    pushAudit("approval.decide", "approval", a.id, { decision: b.decision });
    return a as T;
  }

  if (pathname.startsWith("/audit/logs") && m === "GET") {
    const limit = Number(sp.get("limit") || 50);
    return auditLogs.slice(0, limit) as T;
  }

  if (pathname === "/tools" && m === "GET") return tools as T;
  if (pathname === "/tools" && m === "POST") {
    const b = body as { name: string; tool_type: string; config?: Record<string, unknown>; enabled?: boolean };
    const t: ToolItem = {
      id: id("tool"),
      organization_id: org.id,
      name: b.name,
      tool_type: b.tool_type,
      config: b.config || {},
      enabled: b.enabled ?? true,
    };
    tools = [t, ...tools];
    pushAudit("tool.create", "tool", t.id);
    return t as T;
  }
  const toolMatch = pathname.match(/^\/tools\/([^/]+)$/);
  if (toolMatch && m === "PATCH") {
    const t = tools.find((x) => x.id === toolMatch[1]);
    if (!t) throw new Error("工具不存在");
    Object.assign(t, body as object);
    pushAudit("tool.update", "tool", t.id);
    return t as T;
  }
  if (pathname === "/tools/invoke" && m === "POST") {
    const b = body as { tool_name: string; dry_run?: boolean };
    pushAudit("tool.invoke", "tool", undefined, { tool_name: b.tool_name });
    return { ok: true, tool: b.tool_name, dry_run: Boolean(b.dry_run), note: "演示模式：未真实调用外部服务" } as T;
  }

  if (pathname === "/memories" || pathname.startsWith("/memories?")) {
    if (m === "GET") {
      const q = (sp.get("q") || "").trim();
      const includePending = sp.get("include_pending") === "true";
      let list = memories.filter((x) => includePending || x.review_status === "approved");
      if (q) list = list.filter((x) => x.content.includes(q));
      const hits: MemoryHit[] = list.map((memory, i) => ({
        score: 1 - i * 0.05,
        source: "local",
        memory,
      }));
      return hits as T;
    }
    if (m === "POST") {
      const b = body as {
        content: string;
        memory_type: string;
        auto_approve?: boolean;
      };
      const mem: MemoryItem = {
        id: id("mem"),
        content: b.content,
        memory_type: b.memory_type,
        version: 1,
        review_status: b.auto_approve ? "approved" : "pending",
        source_agent: "guest",
        superseded_by: null,
        created_at: now(),
      };
      memories = [mem, ...memories];
      pushAudit("memory.create", "memory", mem.id);
      return mem as T;
    }
  }
  const memMatch = pathname.match(/^\/memories\/([^/]+)\/(review|revoke)$/);
  if (memMatch && m === "POST") {
    const mem = memories.find((x) => x.id === memMatch[1]);
    if (!mem) throw new Error("记忆不存在");
    if (memMatch[2] === "review") {
      const b = body as { status: "approved" | "rejected" };
      mem.review_status = b.status;
    } else {
      mem.review_status = "revoked";
    }
    pushAudit(`memory.${memMatch[2]}`, "memory", mem.id);
    return mem as T;
  }

  if (pathname === "/knowledge/bases" || pathname.startsWith("/knowledge/bases?")) {
    if (m === "GET") {
      const pid = sp.get("project_id");
      return (pid ? knowledgeBases.filter((k) => k.project_id === pid) : knowledgeBases) as T;
    }
    if (m === "POST") {
      const b = body as { name: string; description?: string; project_id?: string };
      const kb: KnowledgeBase = {
        id: id("kb"),
        name: b.name,
        description: b.description ?? null,
        status: "ready",
        project_id: b.project_id ?? null,
      };
      knowledgeBases = [kb, ...knowledgeBases];
      pushAudit("knowledge.create", "knowledge_base", kb.id);
      return kb as T;
    }
  }
  const kbDocMatch = pathname.match(/^\/knowledge\/bases\/([^/]+)\/documents$/);
  if (kbDocMatch) {
    const kbId = kbDocMatch[1];
    if (m === "GET") return documents.filter((d) => d.knowledge_base_id === kbId) as T;
    if (m === "POST") {
      const b = body as { name: string; content: string };
      const doc: KnowledgeDocument = {
        id: id("doc"),
        knowledge_base_id: kbId,
        name: b.name,
        parse_status: "ready",
        content_preview: b.content.slice(0, 120),
        error: null,
      };
      documents = [doc, ...documents];
      pushAudit("knowledge.upload", "document", doc.id);
      return doc as T;
    }
  }
  if (pathname === "/knowledge/retrieve" && m === "POST") {
    const b = body as { query: string };
    const hits: KnowledgeHit[] = documents.slice(0, 3).map((d) => ({
      content: d.content_preview,
      citation: {
        document_id: d.id,
        document_name: d.name,
        knowledge_base_id: d.knowledge_base_id,
        snippet: `${b.query} → ${d.content_preview}`,
        score: 0.82,
      },
    }));
    return hits as T;
  }

  if (pathname === "/monitoring/summary" && m === "GET") {
    const summary: MonitoringSummary = {
      adapter_mode: "local",
      tasks: {
        total: tasks.length,
        by_status: tasks.reduce<Record<string, number>>((acc, t) => {
          acc[t.status] = (acc[t.status] || 0) + 1;
          return acc;
        }, {}),
        success_rate: tasks.length ? tasks.filter((t) => t.status === "COMPLETED").length / tasks.length : 0,
        error_rate: tasks.length ? tasks.filter((t) => t.status === "FAILED").length / tasks.length : 0,
      },
      agent_runs: { total: 8, completed: 6, failed: 0 },
      tokens: { total_tokens: 2000 },
      cost: { total_usd: 0.0042, currency: "USD" },
      traces: { total: traces.length },
    };
    return summary as T;
  }
  if (pathname === "/monitoring/traces" || pathname.startsWith("/monitoring/traces?")) {
    if (m === "GET") {
      const tid = sp.get("task_id");
      return (tid ? traces.filter((t) => t.task_id === tid) : traces) as T;
    }
  }
  const scoreMatch = pathname.match(/^\/monitoring\/traces\/([^/]+)\/scores$/);
  if (scoreMatch && m === "POST") {
    const tr = traces.find((t) => t.id === scoreMatch[1]);
    if (!tr) throw new Error("Trace 不存在");
    const b = body as { name: string; value: number; comment?: string };
    tr.scores = [...tr.scores, { name: b.name, value: b.value, comment: b.comment }];
    pushAudit("monitoring.score", "trace", tr.id);
    return tr as T;
  }

  throw new Error(`演示模式未实现：${m} ${path}`);
}
