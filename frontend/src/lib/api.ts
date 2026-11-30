const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://127.0.0.1:8741";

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
  result: Record<string, unknown> | null;
  error: string | null;
  created_at: string;
  finished_at: string | null;
};

export type Agent = {
  id: string;
  name: string;
  role_key: string;
  status: string;
  enabled: boolean;
};

export type Subtask = {
  id: string;
  name: string;
  status: string;
  priority: number;
  input: Record<string, unknown>;
  output: Record<string, unknown> | null;
};

type TokenBundle = { access_token: string; user: User };

function authHeaders(token?: string | null): HeadersInit {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token) headers.Authorization = `Bearer ${token}`;
  return headers;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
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
  listTasks(token: string, projectId?: string) {
    const q = projectId ? `?project_id=${projectId}` : "";
    return request<Task[]>(`/tasks${q}`, { headers: authHeaders(token) });
  },
  createTask(token: string, body: { project_id: string; title: string; goal: string }) {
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
  listSubtasks(token: string, taskId: string) {
    return request<Subtask[]>(`/tasks/${taskId}/subtasks`, { headers: authHeaders(token) });
  },
  listAgents(token: string) {
    return request<Agent[]>("/agents", { headers: authHeaders(token) });
  },
};

export const ROLE_LABELS: Record<string, string> = {
  manager: "管理者",
  planner: "规划者",
  research: "调研者",
  analyst: "分析师",
  executor: "执行者",
  reviewer: "审核者",
  knowledge: "知识库",
  reporter: "报告者",
};

export const STATUS_LABELS: Record<string, string> = {
  PENDING: "待执行",
  RUNNING: "执行中",
  WAITING_APPROVAL: "待审批",
  COMPLETED: "已完成",
  FAILED: "失败",
  CANCELLED: "已取消",
  active: "进行中",
  archived: "已归档",
  idle: "空闲",
};
