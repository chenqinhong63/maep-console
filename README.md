# Multi-Agent Enterprise Platform

企业级多 Agent 协作管理平台：统一调度、共享记忆、企业知识库、复杂工作流、监控评测与企业级治理。

> **当前阶段：P1 后端与数据库（已完成）**  
> FastAPI + PostgreSQL + Alembic 已落地；组织 / 用户 / 项目 / 任务 CRUD、JWT、8 Agent 种子与审计可用。

## 我们在做什么

这不是聊天 Demo，而是可扩展的 Agent 基础设施：

| 能力 | 技术选型 |
|------|----------|
| 多 Agent 编排 / 状态 / 恢复 | **LangGraph** + PostgreSQL Checkpointer（P2） |
| 长期语义记忆 | **Mem0**（适配器）+ 平台治理表（P3） |
| 企业知识库 | **RAGFlow**（HTTP / SDK 适配器）（P4） |
| 业务与审计数据 | **PostgreSQL** |
| 追踪 / 成本 / 评测 | **Langfuse**（OSS）（P5） |
| API | **FastAPI** |
| 管理台 | **React / Next.js**（P7；P0 预览页可用） |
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

注册组织时会自动种子化上述角色（`role_key`），也可调用 `POST /agents/seed` 补齐。

## 仓库结构

```text
.
├── frontend/              # Next.js（P0 预览 / P7）
├── backend/
│   ├── api/               # FastAPI 路由
│   ├── agents/            # Agent 实现与注册（P2）
│   ├── orchestration/     # LangGraph 引擎（P2）
│   ├── memory/            # 统一记忆服务（P3）
│   ├── knowledge/         # RAGFlow 适配（P4）
│   ├── database/          # 模型与会话
│   ├── tools/             # MCP / API 工具
│   ├── monitoring/        # Langfuse 适配（P5）
│   ├── security/          # 认证授权
│   ├── schemas/           # Pydantic schemas
│   └── services/          # 应用服务（审计、种子）
├── tests/
├── migrations/            # Alembic
├── docker/
├── docs/
├── .env.example
├── alembic.ini
├── pyproject.toml
└── README.md
```

## 环境要求

| 组件 | 最低要求 |
|------|----------|
| Python | 3.11+（推荐 3.12） |
| Node.js | 20+（前端预览） |
| Git | 2.x |
| Docker Desktop / Engine | 推荐用于 PostgreSQL |
| PostgreSQL | 16 |

## 如何运行 P1

### 1. 环境变量

```bash
cp .env.example .env
# 至少确认 DATABASE_URL / APP_SECRET_KEY
```

### 2. Python 依赖

```bash
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
```

### 3. 启动 PostgreSQL

```bash
docker compose -f docker/docker-compose.yml up -d
# 或使用本机 PostgreSQL，库名/用户见 .env.example（默认 maep / maep_dev_password）
```

### 4. 迁移并启动 API

```bash
alembic upgrade head
uvicorn backend.api.main:app --host 0.0.0.0 --port 8741
# OpenAPI: http://127.0.0.1:8741/docs
```

### 5. 冒烟流程

```bash
# 注册（同时创建组织 + owner + 8 agents）
curl -s -X POST http://127.0.0.1:8741/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"organization_name":"Acme","organization_slug":"acme","email":"owner@acme.example","password":"password123","display_name":"Owner"}'

# 登录后创建项目 / 任务（把 TOKEN 换成 access_token）
curl -s -X POST http://127.0.0.1:8741/projects \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"name":"Demo","description":"P1 project"}'
```

主要路由：

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查（含 DB） |
| POST | `/auth/register` | 注册组织 + owner |
| POST | `/auth/login` | JWT 登录 |
| GET | `/auth/me` | 当前用户 |
| CRUD | `/organizations/*` `/users` `/projects` `/tasks` | 租户内资源 |
| GET | `/agents` | 列出 8 角色模板 |
| PATCH | `/tasks/{id}` | 更新状态（PENDING…CANCELLED） |

### 6. 测试

```bash
# 需要可写的测试库（默认 maep_test）
pytest -q
```

### P0 前端预览（可选）

```bash
cd frontend && npm install && npm run dev -- --port 3847
```

## 配置与安全

- 所有密钥放在 `.env` 或密钥管理系统；**禁止写入源码或提交到 Git**
- `.gitignore` 已忽略 `.env` 与常见密钥文件
- 对外工具调用必须经过权限与（可选）人工审批（后续阶段）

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

- [x] **P0** 初始化  
- [x] **P1** 后端和数据库  
- [ ] P2 多 Agent 核心  
- [ ] P3 共享记忆  
- [ ] P4 知识库  
- [ ] P5 监控评测  
- [ ] P6 企业级能力  
- [ ] P7 Web 前端  
- [ ] P8 部署  
