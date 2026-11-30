# 开发环境检查报告（P0）

> 检查时间：2026-11-30 15:19 Asia/Shanghai（机器侧约为 UTC）  
> 检查环境：Cursor Cloud Agent VM（Ubuntu 24.04.5 LTS, x86_64）

## 检查结果总览

| 工具 | 状态 | 版本 / 说明 |
|------|------|-------------|
| **操作系统** | ✅ | Ubuntu 24.04.5 LTS（Linux 6.12.x） |
| **Python** | ✅ | **3.12.3**（`python3`）；满足 LangGraph≥3.10、Langfuse SDK≥3.11、Mem0≥3.10 |
| **pip** | ✅ | 24.0 |
| **Git** | ✅ | 2.43.0 |
| **Node.js / npm** | ✅ | Node v22.23.4 / npm 10.9.9（前端 P7 可用） |
| **uv / Poetry** | ⚠️ 未安装 | P1 建议安装 `uv` 管理虚拟环境 |
| **Docker / Compose** | ❌ 不可用 | `docker` 命令不存在；本 Cloud VM **无 Docker Desktop** |
| **PostgreSQL 客户端** | ❌ 未装 | `psql` 不存在；P1 需通过 Docker 或托管 PG |
| **Redis** | ❌ 未装 | 符合第一版暂缓策略 |
| **Cursor IDE** | ✅ | 当前会话即在 Cursor Cloud Agent 中执行 |

## 对开发计划的影响

1. **本 Cloud 环境适合写代码、跑单测、文档与 CI 逻辑**；完整栈联调（Postgres + RAGFlow + Langfuse）需：
   - 开发者本机 Windows + Docker Desktop，或
   - Linux 云主机 + Docker Compose（P8）。
2. **P1 起**应提供：
   - `docker/docker-compose.yml`（本地一键起依赖）
   - 无 Docker 时的「仅 API + SQLite/跳过」**不允许**用于业务状态（纪律要求 PostgreSQL）；无 Docker 时测试可标注 **Mock / skip**。
3. Python 命令为 `python3`（无 `python` 别名）；文档与脚本统一使用 `python3` / `uv`。

## Windows 本地 + Linux 云端（目标部署）

| 场景 | 建议 |
|------|------|
| Windows 本地开发 | Docker Desktop + Compose；VS Code/Cursor；`.env` 本地私有 |
| Linux 云端 | Compose 或 K8s；密钥用环境变量 / 密钥管理；数据卷备份 |

## 磁盘与资源（本 VM 快照）

- 磁盘：约 254G，已用 ~3%
- 内存：标称约 15Gi（气球内存下 `free` 可能低估；构建时注意并行度）
