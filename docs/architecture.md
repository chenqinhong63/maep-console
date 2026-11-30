# Multi-Agent Enterprise Platform — 技术架构

> 版本：P0 设计基线  
> 状态：已定稿待 P1 实现；未经确认不得进入编码实现阶段以外的功能膨胀。

## 1. 系统目标

构建可扩展、可维护、可企业交付的多 Agent 基础设施：

- 统一注册与调度多个专业 Agent
- LangGraph 编排复杂工作流（并行 / 顺序 / 重试 / 审批 / 恢复）
- 共享记忆（Mem0 + PostgreSQL + Checkpointer）与企业知识库（RAGFlow）
- 可观测与评测（Langfuse）
- RBAC、租户隔离、审计、工具权限与人工审批

**不是**简单聊天机器人 Demo。

## 2. 架构风格

**模块化单体（Modular Monolith）**：

- 单一 FastAPI 进程暴露 HTTP API
- 按域划分包：`agents` / `orchestration` / `memory` / `knowledge` / `tools` / `monitoring` / `security`
- 外部系统通过 **适配器（Adapter）** 接入，禁止复制整仓源码
- 后续可按边界拆服务，但第一版保持单体以降低运维成本

## 3. 逻辑架构图

```text
┌──────────────────────────────────────────────────────────────────────────┐
│                         Web 管理台 (Next.js)                              │
│  Dashboard · Agents · Tasks · Collab Graph · Memory · Knowledge · Tools  │
│  Monitoring · Settings                                                   │
└───────────────────────────────┬──────────────────────────────────────────┘
                                │ HTTPS / REST + SSE
┌───────────────────────────────▼──────────────────────────────────────────┐
│                      FastAPI 应用层 (backend/api)                         │
│         Auth/RBAC · 请求校验 · 审计中间件 · OpenAPI                        │
└───────┬──────────┬──────────┬──────────┬──────────┬──────────┬───────────┘
        │          │          │          │          │          │
   ┌────▼────┐ ┌───▼────┐ ┌──▼───┐ ┌────▼────┐ ┌───▼────┐ ┌───▼────┐
   │ services│ │orchestr│ │memory│ │knowledge│ │ tools  │ │monitor │
   │ 业务编排│ │LangGraph│ │统一记忆│ │RAGFlow │ │ MCP/API│ │Langfuse│
   └────┬────┘ └───┬────┘ └──┬───┘ └────┬────┘ └───┬────┘ └───┬────┘
        │          │         │          │          │          │
        └──────────┴────┬────┴──────────┴──────────┴──────────┘
                        │
         ┌──────────────▼──────────────┐
         │     PostgreSQL (业务库)      │
         │  users/orgs/projects/tasks… │
         │  memories/approvals/audit   │
         │  + LangGraph Checkpoints    │
         └─────────────────────────────┘

外部依赖（适配器）：
  Mem0 (语义记忆) · RAGFlow (知识库) · Langfuse (Trace) · MCP Servers · LLM Providers
```

## 4. 任务编排流（LangGraph）

```text
用户提交任务
    │
    ▼
[Manager] 理解目标 / 复杂度 / 是否需审批
    │
    ▼
[Planner] 拆分子任务 · 依赖 · 优先级
    │
    ▼
[Manager] 创建 subtasks（持久化到 PostgreSQL）
    │
    ├──────────────┬──────────────┬──────────────┐
    ▼              ▼              ▼              ▼
[Research]    [Knowledge]    [Analyst]     [Executor]
 (可并行)       (可并行)       (依赖上游)     (MCP/API)
    │              │              │              │
    └──────────────┴──────┬───────┴──────────────┘
                          ▼
                     [Reviewer]
                    通过？──否──► 回退相关节点重试 / 人工审批
                          │是
                          ▼
                     [Reporter]
                   Markdown/PDF/Excel
                          │
                          ▼
                      COMPLETED
```

### 必须能力（引擎层）

| 能力 | 实现要点 |
|------|----------|
| 任务 / 子任务 UUID | PostgreSQL `tasks` / `subtasks` |
| 状态机 | `PENDING` / `RUNNING` / `WAITING_APPROVAL` / `COMPLETED` / `FAILED` / `CANCELLED` |
| Checkpoint | `langgraph-checkpoint-postgres` |
| 重试 / 超时 | 节点级配置 + DB 记录 |
| 中断恢复 | thread_id = task_id；从 checkpoint 续跑 |
| 人工审批 | interrupt + `approvals` 表 |
| 取消 | 协作取消标志 + 状态写库 |
| 结果持久化 | `agent_runs` / `task_artifacts` / `agent_messages` |

## 5. Agent 统一协议

所有 Agent 实现同一接口（P2 落地）：

```python
class AgentRequest(BaseModel):
    task_id: UUID
    subtask_id: UUID
    organization_id: UUID
    project_id: UUID
    role: str
    input: dict[str, Any]
    context_refs: list[str] = []  # memory / knowledge citations
    tools_allowed: list[str] = []
    locale: str = "zh-CN"

class AgentResponse(BaseModel):
    status: Literal["success", "failed", "needs_review", "waiting_approval"]
    output: dict[str, Any]
    citations: list[dict[str, Any]] = []
    memory_writes: list[dict[str, Any]] = []
    metrics: dict[str, Any] = {}
    error: str | None = None
```

**注册机制**：`agents` 表 + `agent_configs` + 代码内 `AgentRegistry`（role → 实现类）。  
知识检索、简单文件生成可作为 **Tool**，不必强行再套一层 LLM Agent。

### 第一版 8 个角色

| Role | 职责 | 备注 |
|------|------|------|
| manager | 接收、分配、跟踪、汇总 | 图中的控制节点 |
| planner | 计划与依赖 | |
| research | 联网检索与结构化报告 | 工具：搜索 |
| analyst | 数据分析 | |
| executor | MCP / 第三方 API / 业务操作 | 强权限校验 |
| reviewer | 质量审核 | 可触发重跑 |
| knowledge | RAGFlow 查询整理 | 也可降级为 tool |
| reporter | 最终报告 | 工具：文件生成 |

## 6. 统一记忆系统

### 四类记忆

| 类型 | 存储 | 说明 |
|------|------|------|
| 任务状态记忆 | LangGraph Checkpoint + `tasks`/`subtasks`/`agent_runs` | 进度、失败点、恢复 |
| 长期语义记忆 | Mem0（向量）+ 本库 `memories` 元数据镜像 | 偏好、经验、已验证事实 |
| 知识记忆 | RAGFlow Dataset/Document | 企业文档 |
| 业务事实记忆 | PostgreSQL 业务表 | 用户、任务结果、审计 |

### 记忆治理能力（平台层实现）

- 租户隔离：`organization_id` / `project_id` / `user_id` / `task_id`
- 读写权限：按 Agent 角色与 RBAC
- 来源追踪：`source_agent` / `source_run_id` / `source_refs`
- 版本：`version` + 不可原地覆盖重要记忆（写新版本）
- 去重 / 冲突检测：内容哈希 + 人工审核队列
- 审核：`review_status` ∈ pending / approved / rejected
- 撤销回滚：软删除 + `superseded_by`
- 过期：`expires_at` + 定时清理任务（P3+）

**适配器模式**：`MemoryService` → `Mem0Adapter` + `PostgresMemoryRepository`；Agent 只调用 `MemoryService`。

## 7. 知识库（RAGFlow）

- 部署：独立 Docker 服务
- 集成：`ragflow-sdk` 或 HTTP `/api/v1`（Bearer API Key）
- 平台职责：知识库元数据、权限映射、上传代理、检索结果引用规范化
- Agent 通过 `KnowledgeService.retrieve(...)` 获取带 citation 的片段

## 8. 监控评测（Langfuse）

- SDK：`langfuse`（OpenTelemetry 观测）
- 每个 `agent_run` 关联 trace / span
- 成本与 Token：从 generation 观测写入汇总视图；Dashboard 聚合展示
- 评测：P5 接入 dataset / score；第一版至少完成 Trace + 成本字段
- EE 功能不用；审计用自有 `audit_logs`

## 9. 工具与 MCP

- `tool_registry` 登记 MCP / HTTP 工具
- Executor 调用前：RBAC + Agent 工具白名单 + 可选人工审批
- Prompt Injection 防护：工具参数 schema 校验、危险操作二次确认、系统提示隔离用户内容

## 10. 安全

1. 身份认证（JWT / Session，P1 基础，P6 强化）
2. RBAC（角色：admin / org_admin / operator / viewer）
3. 企业 / 项目数据隔离（所有查询带 tenant scope）
4. Agent 工具权限
5. API Key 仅环境变量 / 密钥管理；禁止入库明文（可存加密引用）
6. 敏感操作审批
7. 审计日志
8. 备份：PostgreSQL dump（P8）

## 11. 数据库 ER 设计（第一版）

主键一律 **UUID**；重要表含 `created_at` / `updated_at`；多租户字段 `organization_id`（及可选 `project_id`）。

```mermaid
erDiagram
    organizations ||--o{ users : has
    organizations ||--o{ projects : owns
    organizations ||--o{ agents : owns
    projects ||--o{ tasks : contains
    projects ||--o{ memories : scopes
    users ||--o{ tasks : creates
    agents ||--o{ agent_configs : configured_by
    agents ||--o{ agent_runs : executes
    tasks ||--o{ subtasks : splits
    tasks ||--o{ agent_runs : tracks
    tasks ||--o{ task_artifacts : produces
    tasks ||--o{ approvals : may_need
    subtasks ||--o{ agent_runs : runs
    agent_runs ||--o{ agent_messages : logs
    memories ||--o{ memories : version_of
    tool_registry ||--o{ agent_configs : allowed_tools
    users ||--o{ audit_logs : performs

    organizations {
        uuid id PK
        string name
        string slug
        jsonb settings
        timestamptz created_at
        timestamptz updated_at
    }

    users {
        uuid id PK
        uuid organization_id FK
        string email
        string display_name
        string password_hash
        string role
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    projects {
        uuid id PK
        uuid organization_id FK
        string name
        string description
        string status
        timestamptz created_at
        timestamptz updated_at
    }

    agents {
        uuid id PK
        uuid organization_id FK
        string name
        string role_key
        string status
        boolean enabled
        timestamptz created_at
        timestamptz updated_at
    }

    agent_configs {
        uuid id PK
        uuid agent_id FK
        string model_provider
        string model_name
        jsonb model_params
        jsonb tool_permissions
        jsonb prompt_overrides
        int version
        timestamptz created_at
        timestamptz updated_at
    }

    tasks {
        uuid id PK
        uuid organization_id FK
        uuid project_id FK
        uuid created_by FK
        string title
        text goal
        string status
        jsonb plan
        jsonb result
        text error
        timestamptz started_at
        timestamptz finished_at
        timestamptz created_at
        timestamptz updated_at
    }

    subtasks {
        uuid id PK
        uuid task_id FK
        uuid assigned_agent_id FK
        string name
        string status
        int priority
        jsonb depends_on
        jsonb input
        jsonb output
        int retry_count
        timestamptz created_at
        timestamptz updated_at
    }

    agent_runs {
        uuid id PK
        uuid task_id FK
        uuid subtask_id FK
        uuid agent_id FK
        string status
        string langfuse_trace_id
        jsonb metrics
        text error
        timestamptz started_at
        timestamptz finished_at
        timestamptz created_at
        timestamptz updated_at
    }

    agent_messages {
        uuid id PK
        uuid agent_run_id FK
        string role
        jsonb content
        timestamptz created_at
    }

    task_artifacts {
        uuid id PK
        uuid task_id FK
        string artifact_type
        string name
        string storage_uri
        jsonb metadata
        timestamptz created_at
        timestamptz updated_at
    }

    memories {
        uuid id PK
        uuid organization_id FK
        uuid project_id FK
        uuid user_id FK
        uuid task_id FK
        string memory_type
        text content
        string content_hash
        int version
        uuid superseded_by FK
        string review_status
        string source_agent
        uuid source_run_id
        jsonb source_refs
        timestamptz expires_at
        timestamptz created_at
        timestamptz updated_at
    }

    approvals {
        uuid id PK
        uuid task_id FK
        uuid requested_by FK
        uuid decided_by FK
        string action
        string status
        text comment
        timestamptz decided_at
        timestamptz created_at
        timestamptz updated_at
    }

    audit_logs {
        uuid id PK
        uuid organization_id FK
        uuid actor_user_id FK
        string action
        string resource_type
        uuid resource_id
        jsonb detail
        string ip
        timestamptz created_at
    }

    tool_registry {
        uuid id PK
        uuid organization_id FK
        string name
        string tool_type
        jsonb config
        boolean enabled
        timestamptz created_at
        timestamptz updated_at
    }
```

### 索引建议（P1 落地）

- `tasks(organization_id, status, created_at DESC)`
- `subtasks(task_id, status)`
- `agent_runs(task_id, agent_id, created_at)`
- `memories(organization_id, project_id, memory_type, content_hash)`
- `audit_logs(organization_id, created_at DESC)`
- `users(organization_id, email)` UNIQUE

迁移工具：**Alembic**（目录 `migrations/`）。

## 12. 目录与模块职责

```text
multi-agent-platform/
├── frontend/          # Next.js 管理台（P7）
├── backend/
│   ├── api/           # 路由、依赖注入、中间件
│   ├── agents/        # 8 Agent 实现 + Registry
│   ├── orchestration/ # LangGraph 图、状态、恢复
│   ├── memory/        # MemoryService + Mem0 适配器
│   ├── knowledge/     # RAGFlow 适配器
│   ├── database/      # SQLAlchemy 模型、会话
│   ├── tools/         # MCP / HTTP 工具执行
│   ├── monitoring/    # Langfuse 适配器
│   ├── security/      # Auth、RBAC、注入防护
│   └── services/      # 跨域应用服务
├── tests/
├── migrations/
├── docker/
├── docs/
├── .env.example
├── pyproject.toml
└── README.md
```

## 13. 技术风险（P0 识别）

| 风险 | 影响 | 缓解 |
|------|------|------|
| Cloud VM 无 Docker | 无法在本环境完整联调 PG/RAGFlow/Langfuse | Compose 文档 + 本机/云主机联调；单测 Mock 明确标注 |
| RAGFlow 资源重 | 文档解析占 CPU/GPU/内存 | 独立服务部署；P4 再接；失败时保留适配器接口 |
| Mem0 与租户治理缺口 | SDK 默认能力不足版本/审批 | 平台 `memories` 表做治理真源，Mem0 作语义检索引擎 |
| Langfuse EE 边界 | 误用商业特性 | 只用 OSS；审计自建 |
| Redis 许可 | 合规不确定 | 第一版禁用；评估 Valkey |
| 多 Agent 成本失控 | Token / 费用暴涨 | Langfuse 计量 + 任务预算上限（P5/P6） |
| Prompt Injection / 工具越权 | 安全事故 | schema 校验、白名单、审批、审计 |
| Python 依赖冲突 | LangChain 生态版本快 | 锁定区间；CI 跑安装与测试 |

## 14. 设计决策记录

| ID | 决策 | 理由 |
|----|------|------|
| D001 | 模块化单体 + 适配器 | 交付快、边界清晰、可再拆分 |
| D002 | 业务状态只存 PostgreSQL | 企业可恢复、可审计 |
| D003 | LangGraph + PG checkpointer | 官方持久化与 HITL |
| D004 | Mem0 不单独承担治理 | 版本/审批在本平台 |
| D005 | P8 默认 Compose 三件套（PG+API+Web） | Windows/Linux 同一清单；外部 Mem0/RAGFlow/Langfuse 仍适配器可选 |
| D006 | 备份为 `pg_dump` gzip + 本地 `backups/` | 企业可恢复；异地同步由运维配置 |
| D005 | RAGFlow 作为外部服务 | 不造解析轮子、不 vendor 源码 |
| D006 | Langfuse OSS only | 许可证清晰 |
| D007 | Redis 暂缓 | 降低许可与运维复杂度 |
| D008 | 中文优先 UI | 产品要求；i18n 预留 |
| D009 | 分阶段交付，禁止一次生成全量代码 | 开发纪律 |

## 15. 参考链接

- LangGraph: https://docs.langchain.com/oss/python/langgraph/overview
- Mem0: https://docs.mem0.ai
- RAGFlow HTTP API: https://ragflow.io/docs/http_api_reference
- Langfuse SDK: https://langfuse.com/docs/observability/sdk/overview
- MCP: https://modelcontextprotocol.io
