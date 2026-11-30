# 开发路线图

严格按阶段推进；**每阶段完成后暂停验收**，未经确认不进入下一阶段。

## 总览

| 阶段 | 名称 | 目标 | 状态 |
|------|------|------|------|
| **P0** | 项目初始化 | 环境、许可证、架构、目录、文档 | **进行中 / 待确认** |
| **P1** | 后端与数据库 | FastAPI + PostgreSQL + 核心 CRUD API | 未开始 |
| **P2** | 多 Agent 核心 | LangGraph + 注册调度 + 基础任务流 | 未开始 |
| **P3** | 共享记忆 | Mem0 适配 + 治理能力 | 未开始 |
| **P4** | 知识库 | RAGFlow 集成 | 未开始 |
| **P5** | 监控评测 | Langfuse Trace / 成本 / 评测 | 未开始 |
| **P6** | 企业级能力 | 审批、恢复、RBAC、审计强化 | 未开始 |
| **P7** | Web 前端 | 深色科技风管理台（中文优先） | 未开始 |
| **P8** | 部署 | Docker Compose、备份、部署文档 | 未开始 |

## P0 — 项目初始化（当前）

- [x] 环境检查（Python / Git / Node / Docker）
- [x] 五大开源项目版本、依赖、许可证与集成方式
- [x] 系统架构与 ER 设计
- [x] 目录结构
- [x] README / architecture / roadmap / .env.example
- [x] 技术风险与 P1 任务清单
- [ ] **用户确认后进入 P1**

## P1 — 后端和数据库

1. 安装 Python 虚拟环境（推荐 `uv`）与依赖锁定  
2. SQLAlchemy 模型：`users` / `organizations` / `projects` / `agents` / `agent_configs` / `tasks` / `subtasks` / `agent_runs` / `agent_messages` / `task_artifacts` / `memories` / `approvals` / `audit_logs` / `tool_registry`  
3. Alembic 初始迁移  
4. FastAPI 应用骨架：健康检查、配置加载、错误模型  
5. 用户 / 组织 / 项目 / 任务基础 API（真实 DB，非假数据）  
6. 基础认证（可先密码 + JWT；密钥来自环境变量）  
7. 单元测试：模型与 API  
8. `docker/docker-compose.yml`：至少 PostgreSQL（为本地开发）  
9. 更新 README 与 API 约定文档  

**验收**：Compose 起 PG → 迁移成功 → 创建组织/项目/任务 API 可调用且数据落库。

## P2 — 多 Agent 核心

1. Agent 统一 I/O 协议与 Registry  
2. LangGraph 主图：Manager → Planner → 执行节点 → Reviewer → Reporter  
3. PostgreSQL Checkpointer  
4. 子任务依赖调度（顺序 / 并行）  
5. 失败重试、超时、取消（状态写库）  
6. 先落地：Manager / Planner / Research / Analyst / Executor / Reviewer（Reporter 可简化）  
7. 集成测试：一条端到端任务（LLM Key 缺失时明确 skip/Mock 标注）  

**验收**：提交任务后状态机完整走通并可从 checkpoint 恢复。

## P3 — 共享记忆

1. `MemoryService` + Mem0 Adapter  
2. 读写权限与租户隔离  
3. 来源、版本、去重、冲突、审核、撤销  
4. Agent 侧统一记忆工具  

**验收**：两 Agent 共享可检索记忆；重要记忆不可静默覆盖。

## P4 — 知识库

1. RAGFlow 适配器（SDK/HTTP）  
2. 知识库创建、文档上传、解析状态  
3. 检索 + citation  
4. Knowledge Agent / Tool  

**验收**：上传文档后 Agent 检索并带来源引用。

## P5 — 监控评测

1. Langfuse 适配器与中间件  
2. Trace / Token / 成本字段  
3. 错误率与成功率聚合 API  
4. 基础评测钩子  

**验收**：一次任务在 Langfuse 可见完整轨迹（或本地 Mock 明确标注）。

## P6 — 企业级能力

1. 人工审批流与 WAITING_APPROVAL  
2. 异常恢复与失败重试策略完善  
3. RBAC 细化与工具越权防护  
4. 审计完整性  

## P7 — Web 前端

深色科技风、中文优先、响应式；九大页面按产品说明实现；对接真实 API。

## P8 — 部署

Compose（Windows/Linux）、备份脚本、环境配置文档、生产检查清单。

## 开发纪律（强制）

1. 不允许一次性生成全部项目代码  
2. 每次只完成一个阶段  
3. 开发前阅读官方文档 / API  
4. 不擅自更换已定技术栈  
5. 不重复造轮子；不 vendor 整仓源码  
6. 禁止伪代码冒充实现；Mock 必须标注  
7. 每模块跑测试；回归不破坏已验收功能  
8. 更新 README 与 `docs/architecture.md`  
9. 集成失败须说明问题与替代方案，不得静默删除功能  
