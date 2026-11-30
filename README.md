# Multi-Agent Enterprise Platform

企业级多 Agent 协作管理平台：统一调度、共享记忆、企业知识库、复杂工作流、监控评测与企业级治理。

> **当前阶段：P0 项目初始化（架构与工程骨架 + 前端预览页）**  
> 按阶段交付，**请先确认后再进入 P1**。业务 API 尚未实现；`frontend/` 提供 P0 架构预览页便于评审。

## 我们在做什么

这不是聊天 Demo，而是可扩展的 Agent 基础设施：

| 能力 | 技术选型 |
|------|----------|
| 多 Agent 编排 / 状态 / 恢复 | **LangGraph** + PostgreSQL Checkpointer |
| 长期语义记忆 | **Mem0**（适配器）+ 平台治理表 |
| 企业知识库 | **RAGFlow**（HTTP / SDK 适配器） |
| 业务与审计数据 | **PostgreSQL** |
| 追踪 / 成本 / 评测 | **Langfuse**（OSS） |
| API | **FastAPI** |
| 管理台 | **React / Next.js**（P7） |
| 部署 | **Docker Compose**（P8；P1 先起 PostgreSQL） |
| 工具协议 | **MCP** |

详细架构见 [`docs/architecture.md`](docs/architecture.md)。  
许可证审计见 [`docs/license-audit.md`](docs/license-audit.md)。  
路线图见 [`docs/development-roadmap.md`](docs/development-roadmap.md)。

## 第一版 8 个 Agent

1. **Manager** — 接收任务、分配、跟踪、失败重派、汇总  
2. **Planner** — 拆解、依赖、优先级  
3. **Research** — 检索与结构化研究报告  
4. **Analyst** — 数据分析与指标  
5. **Executor** — MCP / API / 业务操作  
6. **Reviewer** — 结果审核与返工意见  
7. **Knowledge** — RAGFlow 知识服务  
8. **Reporter** — Markdown / PDF / Excel 汇总报告  

## 仓库结构

```text
.
├── frontend/              # Next.js（P7）
├── backend/
│   ├── api/               # FastAPI 路由
│   ├── agents/            # Agent 实现与注册
│   ├── orchestration/     # LangGraph 引擎
│   ├── memory/            # 统一记忆服务
│   ├── knowledge/         # RAGFlow 适配
│   ├── database/          # 模型与会话
│   ├── tools/             # MCP / API 工具
│   ├── monitoring/        # Langfuse 适配
│   ├── security/          # 认证授权与防护
│   └── services/          # 应用服务
├── tests/
├── migrations/            # Alembic
├── docker/
├── docs/
├── .env.example
├── pyproject.toml
└── README.md
```

## 环境要求

| 组件 | 最低要求 |
|------|----------|
| Python | 3.11+（推荐 3.12） |
| Node.js | 20+（前端阶段） |
| Git | 2.x |
| Docker Desktop / Engine | 本地与云端依赖服务 |
| PostgreSQL | 16（Compose 提供） |

当前 Cursor Cloud 环境检查结果：[`docs/environment-check.md`](docs/environment-check.md)  
（该 VM **无 Docker**；完整联调请在 Windows Docker Desktop 或 Linux 主机进行。）

## 快速开始

### P0 前端预览（当前可用）

```bash
cd frontend
npm install
npm run dev -- --port 3847
# 打开 http://127.0.0.1:3847
```

### 后端（P1 起）

```bash
# 1. 克隆后复制环境变量
cp .env.example .env
# 编辑 .env —— 填入数据库口令等；切勿提交真实 API Key

# 2. Python 环境（推荐 uv）
# curl -LsSf https://astral.sh/uv/install.sh | sh
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"

# 3. 启动 PostgreSQL
# docker compose -f docker/docker-compose.yml up -d

# 4. 迁移与启动 API
# alembic upgrade head
# uvicorn backend.api.main:app --host 0.0.0.0 --port 8741
```

## 配置与安全

- 所有密钥放在 `.env` 或密钥管理系统；**禁止写入源码或提交到 Git**
- `.gitignore` 已忽略 `.env` 与常见密钥文件
- 对外工具调用必须经过权限与（可选）人工审批

## 文档索引

| 文档 | 内容 |
|------|------|
| [docs/architecture.md](docs/architecture.md) | 系统架构、编排流、ER 图、风险与决策 |
| [docs/development-roadmap.md](docs/development-roadmap.md) | 分阶段路线图与纪律 |
| [docs/development-standards.md](docs/development-standards.md) | 开发规范 |
| [docs/license-audit.md](docs/license-audit.md) | 开源许可证审计 |
| [docs/environment-check.md](docs/environment-check.md) | 环境检查 |
| [docs/p1-next-tasks.md](docs/p1-next-tasks.md) | P1 任务清单 |

## 阶段状态

- [x] **P0** 初始化 — 待你确认  
- [ ] P1 后端和数据库  
- [ ] P2 多 Agent 核心  
- [ ] P3 共享记忆  
- [ ] P4 知识库  
- [ ] P5 监控评测  
- [ ] P6 企业级能力  
- [ ] P7 Web 前端  
- [ ] P8 部署  

确认「进入 P1」后，将按 [`docs/p1-next-tasks.md`](docs/p1-next-tasks.md) 实施。
