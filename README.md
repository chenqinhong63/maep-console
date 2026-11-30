# 多智能体企业平台

企业级多 Agent 协作管理平台：统一调度、共享记忆、企业知识库、复杂工作流、监控评测与企业级治理。

> **当前阶段：P5 监控评测**  
> Langfuse 适配（本地 Mock）、Trace/Token/成本、成功率聚合与中文「监控评测」面板。

## 我们在做什么

这不是聊天 Demo，而是可扩展的 Agent 基础设施：

| 能力 | 技术选型 |
|------|----------|
| 多 Agent 编排 / 状态 / 恢复 | **LangGraph** + PostgreSQL Checkpointer |
| 长期语义记忆 | **Mem0**（适配器）+ 平台治理表（P3） |
| 企业知识库 | **RAGFlow**（HTTP / SDK 适配器）（P4） |
| 业务与审计数据 | **PostgreSQL** |
| 追踪 / 成本 / 评测 | **Langfuse**（OSS）（P5） |
| API | **FastAPI** |
| 管理台 | **React / Next.js**（中文优先） |
| 部署 | **Docker Compose**（P8） |
| 工具协议 | **MCP** |

## 第一版 8 个 Agent

1. **管理者 (Manager)** — 接收任务、分配、跟踪、失败重派、汇总  
2. **规划者 (Planner)** — 拆解、依赖、优先级  
3. **调研者 (Research)** — 检索与结构化研究报告  
4. **分析师 (Analyst)** — 数据分析与指标  
5. **执行者 (Executor)** — MCP / API / 业务操作  
6. **审核者 (Reviewer)** — 结果审核与返工意见  
7. **知识库 (Knowledge)** — RAGFlow 知识服务  
8. **报告者 (Reporter)** — Markdown / PDF / Excel 汇总报告  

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

无 LLM Key 时自动走 **Mock** 编排，`POST /tasks/{id}/run` 仍可跑通完整状态机。

### 中文前端工作台

```bash
cd frontend
cp ../.env.example .env.local   # 或设置 NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8741
npm install
npm run dev -- --port 3847
# 打开 http://127.0.0.1:3847
```

界面默认 **zh-CN**：注册组织 → 创建项目 → 创建任务 → 运行流水线 → 查看中文报告。

### 测试

```bash
pytest -q
```

## 主要 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/auth/register` | 注册组织 + owner + 8 Agent |
| POST | `/auth/login` | JWT 登录 |
| CRUD | `/projects` `/tasks` `/users` | 租户资源 |
| POST | `/tasks/{id}/run` | 运行 LangGraph 流水线 |
| POST | `/tasks/{id}/cancel` | 取消任务 |
| GET | `/tasks/{id}/subtasks` | 子任务 |
| GET | `/tasks/{id}/runs` | Agent 运行记录 |
| GET/POST | `/memories` | 搜索 / 写入共享记忆 |
| POST | `/memories/{id}/review` | 审核通过/拒绝 |
| POST | `/memories/{id}/revoke` | 撤销记忆 |
| GET/POST | `/knowledge/bases` | 知识库列表 / 创建 |
| POST | `/knowledge/bases/{id}/documents` | 上传文档 |
| POST | `/knowledge/retrieve` | 检索（含 citation） |
| GET | `/monitoring/summary` | 成功率 / Token / 成本汇总 |
| GET | `/monitoring/traces` | 任务轨迹（含 spans） |
| POST | `/monitoring/traces/{id}/scores` | 写入评测分数 |

## 阶段状态

- [x] P0 初始化  
- [x] P1 后端和数据库  
- [x] P2 多 Agent 核心（Mock + 中文工作台）  
- [x] P3 共享记忆  
- [x] P4 知识库  
- [x] P5 监控评测  
- [ ] P6 企业级能力  
- [ ] P7 Web 前端增强  
- [ ] P8 部署  

确认后进入 P6。
