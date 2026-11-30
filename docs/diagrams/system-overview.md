# 系统架构图（速览）

完整说明见 [../architecture.md](../architecture.md)。

## 部署视图（目标）

```text
                    ┌─────────────────┐
                    │  Next.js Web UI │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │  FastAPI (MAEP) │
                    └────────┬────────┘
           ┌─────────────────┼─────────────────┐
           │                 │                 │
   ┌───────▼──────┐  ┌───────▼──────┐  ┌───────▼──────┐
   │ PostgreSQL   │  │   Mem0       │  │  RAGFlow     │
   │ + checkpoints│  │  (optional)  │  │  (optional)  │
   └──────────────┘  └──────────────┘  └──────────────┘
                             │
                    ┌────────▼────────┐
                    │ Langfuse OSS    │
                    └─────────────────┘
```

## 任务状态机

```text
PENDING → RUNNING → WAITING_APPROVAL → RUNNING
                 ↘ COMPLETED
                 ↘ FAILED
                 ↘ CANCELLED
```
