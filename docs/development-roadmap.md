# 开发路线图

严格按阶段推进；**每阶段完成后暂停验收**，未经确认不进入下一阶段。

## 总览

| 阶段 | 名称 | 目标 | 状态 |
|------|------|------|------|
| **P0** | 项目初始化 | 环境、许可证、架构、目录、文档 | **已完成** |
| **P1** | 后端与数据库 | FastAPI + PostgreSQL + 核心 CRUD API | **已完成** |
| **P2** | 多 Agent 核心 | LangGraph + 注册调度 + 基础任务流 | **已完成** |
| **P3** | 共享记忆 | Mem0 适配 + 治理能力 | **已完成** |
| **P4** | 知识库 | RAGFlow 集成 | **已完成** |
| **P5** | 监控评测 | Langfuse Trace / 成本 / 评测 | **已完成** |
| **P6** | 企业级能力 | 审批、恢复、RBAC、审计强化 | **已完成** |
| **P7** | Web 前端 | 深色科技风管理台（中文优先） | **进行中 / 待确认** |
| **P8** | 部署 | Docker Compose、备份、部署文档 | 未开始 |

## P0 — 项目初始化

- [x] 环境检查（Python / Git / Node / Docker）
- [x] 五大开源项目版本、依赖、许可证与集成方式
- [x] 系统架构与 ER 设计
- [x] 目录结构
- [x] README / architecture / roadmap / .env.example
- [x] 技术风险与 P1 任务清单
- [x] **用户确认后进入 P1**

## P1 — 后端和数据库

1. [x] 安装 Python 虚拟环境（推荐 `uv`）与依赖锁定  
2. [x] SQLAlchemy 模型：14 张核心表  
3. [x] Alembic 初始迁移 `0001_initial_schema`  
4. [x] FastAPI 应用骨架：健康检查、配置加载、CORS  
5. [x] 用户 / 组织 / 项目 / 任务基础 API（真实 DB）  
6. [x] 基础认证（密码 + JWT；密钥来自环境变量）  
7. [x] 单元 / 集成测试：模型与 API  
8. [x] `docker/docker-compose.yml`：PostgreSQL 16  
9. [x] 更新 README；注册时种子化 8 Agent；CUD 写 `audit_logs`  

**验收**：Compose 起 PG → 迁移成功 → 创建组织/项目/任务 API 可调用且数据落库。  

## P2 — 多 Agent 核心

1. [x] Agent 统一 I/O 协议与 Registry  
2. [x] LangGraph 主图：Manager → Planner → 执行节点 → Reviewer → Reporter  
3. [x] PostgreSQL Checkpointer（失败时回退 MemorySaver）  
4. [x] 子任务依赖调度（按 depends_on / priority）  
5. [x] 取消写库；重试/超时配置预留（P2 Mock 路径）  
6. [x] 八角色 Mock 实现（无 LLM Key 时自动走模拟）  
7. [x] 集成测试：端到端任务 COMPLETED  
8. [x] 中文工作台：登录/项目/任务/运行流水线  

## P3 — 共享记忆

1. [x] `MemoryService` + Mem0 Adapter（无 Key 本地回退）  
2. [x] 读写权限与租户隔离（organization / project scope）  
3. [x] 来源、版本、去重、冲突、审核、撤销  
4. [x] Agent 统一 `MemoryTool`；流水线中调研写入 / 分析检索  
5. [x] 中文工作台「共享记忆」面板  

## P4 — 知识库

1. [x] RAGFlow 适配器（HTTP；无服务时本地回退）  
2. [x] 知识库创建、文档上传、解析状态（`knowledge_bases` / `knowledge_documents`）  
3. [x] 检索 + citation  
4. [x] Knowledge Agent / Tool；中文工作台知识库面板  

## P5 — 监控评测

1. [x] Langfuse 适配器（无密钥时本地 Mock，明确标注）  
2. [x] Trace / Token / 成本字段写入 `agent_runs` + `monitoring_traces`  
3. [x] 错误率与成功率聚合 API `/monitoring/summary`  
4. [x] 基础评测钩子（自动 score + 人工评分）与中文监控面板  

## P6 — 企业级能力（当前）

1. [x] 人工审批流与 `WAITING_APPROVAL`（`/approvals` + 任务 `require_approval`）  
2. [x] 失败重试与恢复策略（`/tasks/{id}/retry`，`TASK_MAX_RETRIES` / 超时配置，结果中 `recovery`）  
3. [x] RBAC 细化（`security/rbac.py` + `require_permission`）与工具网关越权防护（`/tools` + allowlist）  
4. [x] 审计完整性查询 API `/audit/logs` + 中文「企业治理」面板  
5. [x] 集成测试 `tests/integration/test_governance.py`  

**验收**：需审批任务进入待审批并可批准恢复；viewer 无法运行；工具白名单拦截；审计可查。

## P7 — Web 前端（当前）

1. [x] 深色科技风壳层：侧栏导航、登录、响应式  
2. [x] 总览 Dashboard（Agent / 任务 / Token / 成本）  
3. [x] Agent 管理（启用、模型与工具权限配置）  
4. [x] 任务中心（创建/运行/取消/重试/子任务与日志）  
5. [x] 多 Agent 协作图（流水线与依赖可视化）  
6. [x] 统一记忆中心  
7. [x] 知识库中心  
8. [x] 工具中心  
9. [x] 监控评测中心  
10. [x] 系统设置（组织/用户/审批/审计；密钥仅环境变量）  

**验收**：九大中文页面可路由访问并对接真实 API；桌面与移动可用。确认后进入 P8。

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
