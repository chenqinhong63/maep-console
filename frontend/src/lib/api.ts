import { DEMO_TOKEN, demoHandle, isDemoToken } from "@/lib/demo-store";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://127.0.0.1:8741";

export { DEMO_TOKEN, isDemoToken };

export type User = {
  id: string;
  organization_id: string;
  email: string;
  display_name: string;
  role: string;
  is_active: boolean;
};

export type Project = {
  id: string;
  organization_id: string;
  name: string;
  description: string | null;
  status: string;
  created_at: string;
};

export type Task = {
  id: string;
  project_id: string;
  title: string;
  goal: string;
  status: string;
  plan?: Record<string, unknown> | null;
  result: Record<string, unknown> | null;
  error: string | null;
  created_at: string;
  started_at?: string | null;
  finished_at: string | null;
};

export type Agent = {
  id: string;
  name: string;
  role_key: string;
  status: string;
  enabled: boolean;
};

export type AgentConfig = {
  id: string;
  agent_id: string;
  model_provider: string;
  model_name: string;
  model_params: Record<string, unknown>;
  tool_permissions: string[];
  prompt_overrides: Record<string, unknown>;
  version: number;
};

export type Subtask = {
  id: string;
  name: string;
  status: string;
  priority: number;
  depends_on?: unknown[];
  input: Record<string, unknown>;
  output: Record<string, unknown> | null;
  retry_count?: number;
};

export type AgentRun = {
  id: string;
  task_id: string;
  agent_id: string;
  status: string;
  metrics: Record<string, unknown>;
  error: string | null;
  created_at: string;
};

export type MemoryItem = {
  id: string;
  content: string;
  memory_type: string;
  version: number;
  review_status: string;
  source_agent: string | null;
  superseded_by: string | null;
  conflict_with?: string[];
  created_at: string;
};

export type MemoryHit = {
  score: number;
  source: string;
  memory: MemoryItem;
};

export type KnowledgeBase = {
  id: string;
  name: string;
  description: string | null;
  status: string;
  project_id: string | null;
};

export type KnowledgeDocument = {
  id: string;
  knowledge_base_id: string;
  name: string;
  parse_status: string;
  content_preview: string;
  error: string | null;
};

export type KnowledgeHit = {
  content: string;
  citation: {
    document_id: string;
    document_name: string;
    knowledge_base_id: string;
    snippet: string;
    score: number;
  };
};

export type MonitoringSummary = {
  adapter_mode: string;
  tasks: {
    total: number;
    by_status: Record<string, number>;
    success_rate: number;
    error_rate: number;
  };
  agent_runs: { total: number; completed: number; failed: number };
  tokens: { total_tokens: number };
  cost: { total_usd: number; currency: string };
  traces: { total: number };
};

export type MonitoringTrace = {
  id: string;
  task_id: string | null;
  external_trace_id: string;
  name: string;
  status: string;
  adapter_mode: string;
  spans: Array<Record<string, unknown>>;
  token_usage: { prompt_tokens?: number; completion_tokens?: number; total_tokens?: number };
  cost_usd: number;
  scores: Array<{ name: string; value: number; comment?: string | null }>;
  created_at: string;
};

export type Approval = {
  id: string;
  task_id: string;
  requested_by: string;
  decided_by: string | null;
  action: string;
  status: string;
  comment: string | null;
  decided_at: string | null;
  created_at: string;
};

export type AuditLog = {
  id: string;
  organization_id: string | null;
  actor_user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  detail: Record<string, unknown>;
  ip: string | null;
  created_at: string;
};

export type ToolItem = {
  id: string;
  organization_id: string;
  name: string;
  tool_type: string;
  config: Record<string, unknown>;
  enabled: boolean;
};

export type Organization = {
  id: string;
  name: string;
  slug: string;
};

type TokenBundle = { access_token: string; user: User };

function authHeaders(token?: string | null): HeadersInit {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

function bearerFrom(init?: RequestInit): string | null {
  const h = init?.headers;
  if (!h) return null;
  const raw =
    h instanceof Headers
      ? h.get("Authorization")
      : Array.isArray(h)
        ? h.find(([k]) => k.toLowerCase() === "authorization")?.[1]
        : (h as Record<string, string>).Authorization ||
          (h as Record<string, string>).authorization;
  if (!raw) return null;
  const m = String(raw).match(/^Bearer\s+(.+)$/i);
  return m?.[1] ?? null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = bearerFrom(init);
  if (isDemoToken(token)) {
    let body: unknown;
    if (typeof init?.body === "string" && init.body) {
      try {
        body = JSON.parse(init.body);
      } catch {
        body = undefined;
      }
    }
    return demoHandle<T>(init?.method || "GET", path, body);
  }

  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(typeof detail === "string" ? detail : "请求失败");
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  base: API_BASE,
  register(body: {
    organization_name: string;
    organization_slug: string;
    email: string;
    password: string;
    display_name: string;
  }) {
    return request<TokenBundle>("/auth/register", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(body),
    });
  },
  login(body: { email: string; password: string }) {
    return request<TokenBundle>("/auth/login", {
      method: "POST",
      headers: authHeaders(),
      body: JSON.stringify(body),
    });
  },
  me(token: string) {
    return request<User>("/auth/me", { headers: authHeaders(token) });
  },
  getOrganization(token: string) {
    return request<Organization>("/organizations/me", { headers: authHeaders(token) });
  },
  listUsers(token: string) {
    return request<User[]>("/users", { headers: authHeaders(token) });
  },
  createUser(
    token: string,
    body: { email: string; password: string; display_name: string; role: string },
  ) {
    return request<User>("/users", {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  listProjects(token: string) {
    return request<Project[]>("/projects", { headers: authHeaders(token) });
  },
  createProject(token: string, body: { name: string; description?: string }) {
    return request<Project>("/projects", {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  listTasks(token: string, projectId?: string, status?: string) {
    const sp = new URLSearchParams();
    if (projectId) sp.set("project_id", projectId);
    if (status) sp.set("status", status);
    const q = sp.toString();
    return request<Task[]>(`/tasks${q ? `?${q}` : ""}`, { headers: authHeaders(token) });
  },
  getTask(token: string, taskId: string) {
    return request<Task>(`/tasks/${taskId}`, { headers: authHeaders(token) });
  },
  createTask(
    token: string,
    body: { project_id: string; title: string; goal: string; require_approval?: boolean },
  ) {
    return request<Task>("/tasks", {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  runTask(token: string, taskId: string) {
    return request<Task>(`/tasks/${taskId}/run`, {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify({ locale: "zh-CN" }),
    });
  },
  retryTask(token: string, taskId: string) {
    return request<Task>(`/tasks/${taskId}/retry`, {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify({ locale: "zh-CN", resume: false }),
    });
  },
  cancelTask(token: string, taskId: string) {
    return request<Task>(`/tasks/${taskId}/cancel`, {
      method: "POST",
      headers: authHeaders(token),
    });
  },
  listSubtasks(token: string, taskId: string) {
    return request<Subtask[]>(`/tasks/${taskId}/subtasks`, { headers: authHeaders(token) });
  },
  listRuns(token: string, taskId: string) {
    return request<AgentRun[]>(`/tasks/${taskId}/runs`, { headers: authHeaders(token) });
  },
  listAgents(token: string) {
    return request<Agent[]>("/agents", { headers: authHeaders(token) });
  },
  updateAgent(token: string, agentId: string, body: { name?: string; enabled?: boolean; status?: string }) {
    return request<Agent>(`/agents/${agentId}`, {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  listAgentConfigs(token: string, agentId: string) {
    return request<AgentConfig[]>(`/agents/${agentId}/configs`, { headers: authHeaders(token) });
  },
  updateAgentConfig(
    token: string,
    agentId: string,
    configId: string,
    body: Partial<Pick<AgentConfig, "model_provider" | "model_name" | "tool_permissions" | "model_params">>,
  ) {
    return request<AgentConfig>(`/agents/${agentId}/configs/${configId}`, {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  listApprovals(token: string, status?: string) {
    const q = status ? `?status=${status}` : "";
    return request<Approval[]>(`/approvals${q}`, { headers: authHeaders(token) });
  },
  decideApproval(
    token: string,
    approvalId: string,
    body: { decision: "approved" | "rejected"; comment?: string; auto_resume?: boolean },
  ) {
    return request<Approval>(`/approvals/${approvalId}/decide`, {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  listAuditLogs(token: string, limit = 50) {
    return request<AuditLog[]>(`/audit/logs?limit=${limit}`, { headers: authHeaders(token) });
  },
  listTools(token: string) {
    return request<ToolItem[]>("/tools", { headers: authHeaders(token) });
  },
  createTool(
    token: string,
    body: { name: string; tool_type: string; config?: Record<string, unknown>; enabled?: boolean },
  ) {
    return request<ToolItem>("/tools", {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  updateTool(token: string, toolId: string, body: { enabled?: boolean; tool_type?: string; config?: Record<string, unknown> }) {
    return request<ToolItem>(`/tools/${toolId}`, {
      method: "PATCH",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  invokeTool(
    token: string,
    body: { tool_name: string; agent_role?: string; dry_run?: boolean; payload?: Record<string, unknown> },
  ) {
    return request<{ ok: boolean; tool?: string; note?: string; dry_run?: boolean }>(
      "/tools/invoke",
      {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify(body),
      },
    );
  },
  searchMemories(
    token: string,
    params: { q?: string; project_id?: string; include_pending?: boolean } = {},
  ) {
    const sp = new URLSearchParams();
    if (params.q) sp.set("q", params.q);
    if (params.project_id) sp.set("project_id", params.project_id);
    if (params.include_pending) sp.set("include_pending", "true");
    const q = sp.toString();
    return request<MemoryHit[]>(`/memories${q ? `?${q}` : ""}`, { headers: authHeaders(token) });
  },
  createMemory(
    token: string,
    body: {
      content: string;
      memory_type: string;
      project_id?: string;
      auto_approve?: boolean;
      supersede_id?: string;
    },
  ) {
    return request<MemoryItem>("/memories", {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  reviewMemory(token: string, memoryId: string, status: "approved" | "rejected") {
    return request<MemoryItem>(`/memories/${memoryId}/review`, {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify({ status }),
    });
  },
  revokeMemory(token: string, memoryId: string) {
    return request<MemoryItem>(`/memories/${memoryId}/revoke`, {
      method: "POST",
      headers: authHeaders(token),
    });
  },
  listKnowledgeBases(token: string, projectId?: string) {
    const q = projectId ? `?project_id=${projectId}` : "";
    return request<KnowledgeBase[]>(`/knowledge/bases${q}`, { headers: authHeaders(token) });
  },
  createKnowledgeBase(
    token: string,
    body: { name: string; description?: string; project_id?: string },
  ) {
    return request<KnowledgeBase>("/knowledge/bases", {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  listKnowledgeDocuments(token: string, kbId: string) {
    return request<KnowledgeDocument[]>(`/knowledge/bases/${kbId}/documents`, {
      headers: authHeaders(token),
    });
  },
  uploadKnowledgeDocument(
    token: string,
    kbId: string,
    body: { name: string; content: string },
  ) {
    return request<KnowledgeDocument>(`/knowledge/bases/${kbId}/documents`, {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  retrieveKnowledge(
    token: string,
    body: { query: string; knowledge_base_id?: string; project_id?: string; top_k?: number },
  ) {
    return request<KnowledgeHit[]>("/knowledge/retrieve", {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
  monitoringSummary(token: string) {
    return request<MonitoringSummary>("/monitoring/summary", { headers: authHeaders(token) });
  },
  listMonitoringTraces(token: string, taskId?: string) {
    const q = taskId ? `?task_id=${taskId}` : "";
    return request<MonitoringTrace[]>(`/monitoring/traces${q}`, { headers: authHeaders(token) });
  },
  scoreMonitoringTrace(
    token: string,
    traceId: string,
    body: { name: string; value: number; comment?: string },
  ) {
    return request<MonitoringTrace>(`/monitoring/traces/${traceId}/scores`, {
      method: "POST",
      headers: authHeaders(token),
      body: JSON.stringify(body),
    });
  },
};

export {
  ROLE_LABELS,
  STATUS_LABELS,
  MEMORY_TYPE_LABELS,
} from "@/lib/labels";
