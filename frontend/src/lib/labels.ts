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
  busy: "忙碌",
  pending: "待审核",
  approved: "已通过",
  rejected: "已拒绝",
  revoked: "已撤销",
  ready: "已就绪",
  parsing: "解析中",
  disabled: "已停用",
};

export const MEMORY_TYPE_LABELS: Record<string, string> = {
  note: "笔记",
  experience: "经验",
  preference: "偏好",
  verified_fact: "已验证事实",
  policy: "策略",
  task_context: "任务上下文",
};

export const NAV_ITEMS = [
  { href: "/dashboard", label: "总览" },
  { href: "/agents", label: "智能体" },
  { href: "/tasks", label: "任务中心" },
  { href: "/collab", label: "协作图" },
  { href: "/memory", label: "记忆中心" },
  { href: "/knowledge", label: "知识库" },
  { href: "/tools", label: "工具中心" },
  { href: "/monitoring", label: "监控评测" },
  { href: "/settings", label: "系统设置" },
] as const;

export function statusText(code: string) {
  return STATUS_LABELS[code] || code;
}
