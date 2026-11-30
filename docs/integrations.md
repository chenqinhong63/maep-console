# 五大核心开源项目集成方式（P0）

原则：**官方 SDK / HTTP API + 本平台 Adapter**，不复制对方完整源码。

## 1. LangGraph（编排）

| 项 | 内容 |
|----|------|
| 版本基线 | `langgraph` 1.2.x（调研时 1.2.24），Python ≥3.10 |
| 许可证 | MIT |
| 集成 | `StateGraph` 定义 Manager 主图；节点调用 AgentRegistry |
| 持久化 | `langgraph-checkpoint-postgres`（MIT，3.2.x） |
| HITL | `interrupt` + 本平台 `approvals` |
| 文档 | https://docs.langchain.com/oss/python/langgraph/overview |

## 2. Mem0（语义记忆）

| 项 | 内容 |
|----|------|
| 版本基线 | `mem0ai` 2.2.x |
| 许可证 | Apache-2.0 |
| 模式 | P3 优先 **library**；可选 self-hosted；慎用 Cloud 条款 |
| 集成 | `MemoryService` → `Mem0Adapter.add/search`；治理字段在 PostgreSQL `memories` |
| 向量 | 默认 Qdrant（Mem0 依赖）；可后续切 pgvector |
| 文档 | https://docs.mem0.ai |

## 3. RAGFlow（知识库）

| 项 | 内容 |
|----|------|
| 版本基线 | 服务 v1.0.0；客户端 `ragflow-sdk` |
| 许可证 | Apache-2.0（注意商标与附属模型许可） |
| 集成 | 独立 Docker 部署；平台用 SDK/HTTP（`Authorization: Bearer`） |
| 能力映射 | Dataset≈知识库；Document 上传；`retrieve` 带回 citation |
| 文档 | https://ragflow.io/docs/http_api_reference |

## 4. PostgreSQL（业务 + Checkpoint）

| 项 | 内容 |
|----|------|
| 版本 | 16.x |
| ORM / 迁移 | SQLAlchemy 2.x + Alembic |
| 职责 | 全部业务表 + LangGraph checkpoint 库（可同实例不同 schema） |
| 纪律 | 任务状态不得只存在内存 |

## 5. Langfuse（观测）

| 项 | 内容 |
|----|------|
| SDK | `langfuse` 5.x（需 Python ≥3.11；本环境 3.12 OK） |
| 许可证 | 核心 MIT；**EE 不用** |
| 集成 | `monitoring/LangfuseAdapter`；`@observe` / OTel span 绑定 `agent_run_id` |
| 部署 | Compose 自托管或 Langfuse Cloud（密钥走环境变量） |
| 文档 | https://langfuse.com/docs/observability/sdk/overview |

## 6. 附加：MCP 与 FastAPI

- **MCP**：官方 PyPI `mcp`（MIT）；工具登记在 `tool_registry`，Executor 经权限网关调用。  
- **FastAPI**：对外唯一 API 面；OpenAPI 自动生成。

## 失败时的处理纪律

若某组件无法集成：在 Issue/文档中写明阻塞原因、尝试步骤与替代方案（例如 Mem0 暂不可用时降级为「仅 PostgreSQL 全文 + 向量扩展」），**不得静默删除需求**。
