# 多智能体企业平台

企业级多 Agent 协作管理平台：统一调度、共享记忆、企业知识库、复杂工作流、监控评测与企业级治理。

> **当前阶段：P7 Web 管理台**  
> 深色科技风、中文优先、九大中心路由，对接 FastAPI 真实接口。

## 我们在做什么

这不是聊天 Demo，而是可扩展的 Agent 基础设施：

| 能力 | 技术选型 |
|------|----------|
| 多 Agent 编排 / 状态 / 恢复 | **LangGraph** + PostgreSQL Checkpointer |
| 长期语义记忆 | **Mem0**（适配器）+ 平台治理表 |
| 企业知识库 | **RAGFlow**（HTTP / SDK 适配器） |
| 业务与审计数据 | **PostgreSQL** |
| 追踪 / 成本 / 评测 | **Langfuse**（OSS） |
| 审批 / RBAC / 工具网关 | FastAPI + 自建矩阵 |
| API | **FastAPI** |
| 管理台 | **React / Next.js**（九大中心） |
| 部署 | **Docker Compose**（P8） |

## 中文管理台（P7）

| 页面 | 路径 |
|------|------|
| 总览 | `/dashboard` |
| 智能体 | `/agents` |
| 任务中心 | `/tasks` |
| 协作图 | `/collab` |
| 记忆中心 | `/memory` |
| 知识库 | `/knowledge` |
| 工具中心 | `/tools` |
| 监控评测 | `/monitoring` |
| 系统设置 | `/settings` |

## 如何运行

### 后端

```bash
cp .env.example .env
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
docker compose -f docker/docker-compose.yml up -d   # 或本机 PostgreSQL
alembic upgrade head
uvicorn backend.api.main:app --host 0.0.0.0 --port 8741
```

无 LLM Key 时自动走 **Mock** 编排。

### 前端

```bash
cd frontend
# 设置 NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8741
npm install
npm run dev -- --port 3847 --hostname 127.0.0.1
# 打开 http://127.0.0.1:3847/login
```

### 测试

```bash
pytest -q
cd frontend && npm run build
```

## 阶段状态

- [x] P0–P6  
- [x] P7 Web 前端（待确认）  
- [ ] P8 部署  

确认后进入 P8。
