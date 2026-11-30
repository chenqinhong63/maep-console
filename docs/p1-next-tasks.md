# P1 下一阶段实施计划（待确认后执行）

> 仅在用户确认「进入 P1」后开工。本清单可直接作为 P1 任务拆分。

## 目标

落地 FastAPI + PostgreSQL + Alembic，实现组织 / 用户 / 项目 / 任务的真实持久化 API。

## 任务拆分

| # | 任务 | 产出 | 验收 |
|---|------|------|------|
| 1 | 安装 `uv`、创建 `.venv`、按 `pyproject.toml` 安装依赖 | 可复现环境 | `python3 -c "import fastapi"` 成功 |
| 2 | 编写 `docker/docker-compose.yml`（PostgreSQL 16） | 本地依赖一键起 | `compose up` 健康 |
| 3 | `backend/database`：引擎、会话、Base、UUID mixin | 基础设施 | 单测连库或 SQLite 仅限单元层时需标注 |
| 4 | 实现全部 P0 表 SQLAlchemy 模型 | `models.py` | 模型可 metadata create（测试库） |
| 5 | Alembic 初始化与首版迁移 | `migrations/versions/0001_*.py` | upgrade / downgrade 成功 |
| 6 | 配置系统 `pydantic-settings` 读 `.env` | `backend/config.py` | 缺密钥时报错清晰 |
| 7 | FastAPI app：CORS、健康检查 `/health` | `backend/api/main.py` | 返回 200 |
| 8 | Organizations / Users / Projects CRUD API | 路由 + schema | 集成测试通过 |
| 9 | Tasks API：创建、查询、状态更新（尚不跑 Agent） | 任务中心后端雏形 | 状态写入 PG |
| 10 | Agents / agent_configs 只读种子 + CRUD 雏形 | 为 P2 准备 | 可列出 8 个角色模板 |
| 11 | 基础 JWT 登录（单租户可用） | `/auth/login` | 受保护路由 401/200 |
| 12 | `audit_logs` 写中间件（创建/更新/删除） | 审计落地 | 操作可查 |
| 13 | pytest：API + 迁移冒烟 | `tests/` | CI/本地全绿 |
| 14 | 更新 README「如何运行 P1」 | 文档 | 新人按文档可跑通 |

## 明确不做（留给后续阶段）

- LangGraph 图执行（P2）
- Mem0 / RAGFlow / Langfuse 实装（P3–P5）
- 完整前端（P7）
- Redis（暂缓）

## 依赖前置

- 本机或云主机需 **Docker** 运行 PostgreSQL（当前 Cloud VM 无 Docker，需在有 Docker 的环境验证 Compose，或使用托管 PG 连接串）。
- LLM API Key **非 P1 必需**。
