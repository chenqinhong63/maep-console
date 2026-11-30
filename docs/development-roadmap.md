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
| **P5** | 监控评测 | Langfuse Trace / 成本 / 评测 | **进行中 / 待确认** |
| **P6** | 企业级能力 | 审批、恢复、RBAC、审计强化 | 未开始 |
| **P7** | Web 前端 | 深色科技风管理台（中文优先） | 未开始 |
| **P8** | 部署 | Docker Compose、备份、部署文档 | 未开始 |

## P0 — 项目初始化

- [x] 环境检查（Python / Git / Node / Docker）
- [x] 五大开源项目版本、依赖、许可证与集成方式
- [x] 系统架构与 ER 设计
- [x] 目录结构
- [x] README / architecture / roadmap / .env.example
- [x] 技术风险与 P1 任务清单
- [x] **用户确认后进入 P1**

## P1 — 后端和数据库（当前已完成）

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

**暂停**：P1 已验收通过。

## P2 — 多 Agent 核心（当前）

1. [x] Agent 统一 I/O 协议与 Registry  
2. [x] LangGraph 主图：Manager → Planner → 执行节点 → Reviewer → Reporter  
3. [x] PostgreSQL Checkpointer（失败时回退 MemorySaver）  
4. [x] 子任务依赖调度（按 depends_on / priority）  
5. [x] 取消写库；重试/超时配置预留（P2 Mock 路径）  
6. [x] 八角色 Mock 实现（无 LLM Key 时自动走模拟）  
7. [x] 集成测试：端到端任务 COMPLETED  
8. [x] 中文工作台：登录/项目/任务/运行流水线  

**验收**：提交任务后状态机完整走通；无 Key 时 Mock 可跑。

## P3 — 共享记忆（当前）

1. [x] `MemoryService` + Mem0 Adapter（无 Key 本地回退）  
2. [x] 读写权限与租户隔离（organization / project scope）  
3. [x] 来源、版本、去重、冲突、审核、撤销  
4. [x] Agent 统一 `MemoryTool`；流水线中调研写入 / 分析检索  
5. [x] 中文工作台「共享记忆」面板  

**验收**：两 Agent 共享可检索记忆；重要记忆不可静默覆盖。

## P4 — 知识库（当前）

1. [x] RAGFlow 适配器（HTTP；无服务时本地回退）  
2. [x] 知识库创建、文档上传、解析状态（`knowledge_bases` / `knowledge_documents`）  
3. [x] 检索 + citation  
4. [x] Knowledge Agent / Tool；中文工作台知识库面板  

**验收**：上传文档后 Agent 检索并带来源引用。

## P5 — 监控评测（当前）

1. [x] Langfuse 适配器（无密钥时本地 Mock，明确标注）  
2. [x] Trace / Token / 成本字段写入 `agent_runs` + `monitoring_traces`  
3. [x] 错误率与成功率聚合 API `/monitoring/summary`  
4. [x] 基础评测钩子（自动 score + 人工评分）与中文监控面板  

**验收**：一次任务可查看完整轨迹（Langfuse 或本地 Mock）。确认后进入 P6。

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
