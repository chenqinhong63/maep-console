# 第三方依赖许可证审计（P0）

> 审计日期：2026-11-30（Asia/Shanghai）  
> 原则：不以「GitHub 开源」等同于可任意商用；以 SPDX / 官方 LICENSE 为准。  
> 本文件不是法律意见；企业交付前建议法务复核。

## 核心开源项目

| 组件 | 官方来源 | 调研时版本 | 许可证 | 商业使用要点 | 集成方式 |
|------|----------|------------|--------|--------------|----------|
| **LangGraph** | [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) / PyPI `langgraph` | **1.2.24** | **MIT** | 可商用；保留版权声明 | 官方 Python SDK；`langgraph-checkpoint-postgres` 持久化 |
| **LangGraph Checkpoint Postgres** | PyPI `langgraph-checkpoint-postgres` | **3.2.1** | **MIT** | 可商用 | 官方 checkpointer，不复制源码 |
| **Mem0** | [mem0ai/mem0](https://github.com/mem0ai/mem0) / PyPI `mem0ai` | **2.2.1** | **Apache-2.0** | 可商用；需保留 NOTICE/归属；标注修改文件 | 官方 SDK / 自托管服务 API；不 fork 整库 |
| **RAGFlow** | [infiniflow/ragflow](https://github.com/infiniflow/ragflow) | **v1.0.0** | **Apache-2.0** | 可商用；保留声明；**商标「RAGFlow」不可用作自有产品名**；依赖的模型权重另审 | Docker 部署 + `ragflow-sdk` / HTTP API 适配器 |
| **Langfuse（核心）** | [langfuse/langfuse](https://github.com/langfuse/langfuse) / PyPI `langfuse` | SDK **5.2.0** | **MIT（核心）** | 核心功能可商用自托管 | 官方 SDK；Docker Compose 自托管 |
| **Langfuse EE** | 仓库 `/ee` 目录 | — | **商业许可** | SCIM、扩展审计、数据保留等需商业 License | **第一版不启用 EE**；自建审计落在本平台 PostgreSQL |
| **FastAPI** | PyPI `fastapi` | **0.165.0** | **MIT** | 可商用 | 官方框架 |
| **MCP Python SDK** | PyPI `mcp` | **2.3.0** | **MIT** | 可商用 | 官方 SDK 接入工具 |
| **PostgreSQL** | postgresql.org | 16.x（部署选型） | **PostgreSQL License** | 可商用 | Docker / 托管实例 |
| **React / Next.js** | Vercel | 待 P7 锁定 | **MIT** | 可商用 | 官方脚手架，不复制第三方 UI 整站源码 |
| **Redis** | redis.io | 7.x（预留） | **RSALv2 / SSPLv1**（近年变更） | **第一版暂缓**；启用前需单独评估许可与替代（如 Valkey） | 配置预留，P0–P6 不强制依赖 |

## 许可证风险说明

1. **Langfuse EE**：核心可免费自托管；企业级 SCIM / 扩展审计等属 EE。本平台自建 `audit_logs` + RBAC，避免依赖 EE。
2. **RAGFlow 商标与模型**：Apache-2.0 覆盖软件本身；嵌入模型、LLM API、第三方解析组件需单独审查。
3. **Mem0**：开源 SDK 与托管 Platform 功能不完全等价；企业交付优先 **library / self-hosted**，避免默认绑定云平台条款。
4. **Redis**：许可政策曾调整；第一版 `REDIS_ENABLED=false`，队列可先用 PostgreSQL / 进程内，再评估 Valkey 等兼容方案。
5. **禁止**：把第三方完整源码拷入本仓库；统一通过依赖与适配器集成。

## 建议动作

- [x] P0 记录许可证与版本基线  
- [ ] P1 生成 `pip-licenses` / `pip-audit` 报告并归档到 `docs/licenses/`  
- [ ] 每次升级核心依赖时更新本表  
- [ ] 企业交付前法务签字确认  
