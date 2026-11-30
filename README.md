# 多智能体企业平台

企业级多 Agent 协作管理平台：统一调度、共享记忆、企业知识库、复杂工作流、监控评测与企业级治理。

> **当前阶段：P8 部署**  
> Docker Compose（PostgreSQL + API + Web）、备份/恢复脚本、Windows/Linux 部署文档与生产检查清单。

## 技术选型

| 能力 | 技术 |
|------|------|
| 编排 / Checkpoint | LangGraph + PostgreSQL |
| 记忆 / 知识 / 观测 | Mem0 · RAGFlow · Langfuse（适配器，可 Mock） |
| API / 管理台 | FastAPI · Next.js（九大中心） |
| 部署 | Docker Compose（P8） |

## 一键部署（P8）

前置：本机或云主机已安装 **Docker + Compose**（本 Cloud VM 无 Docker，请用 Windows Docker Desktop 或 Linux 主机）。

```bash
cp .env.example .env
# 修改 APP_SECRET_KEY、POSTGRES_PASSWORD、CORS_ORIGINS、NEXT_PUBLIC_API_BASE_URL

# Linux
chmod +x scripts/*.sh docker/entrypoint-api.sh
./scripts/deploy-linux.sh

# Windows PowerShell
.\scripts\deploy-windows.ps1
```

- 管理台：`http://127.0.0.1:3847/login`  
- API 文档：`http://127.0.0.1:8741/docs`  
- 备份：`./scripts/backup-postgres.sh`  
- 详情：[`docs/deployment.md`](docs/deployment.md) · 清单：[`docs/production-checklist.md`](docs/production-checklist.md)

仅起数据库（本机 `uv` / `npm` 开发）：

```bash
docker compose -f docker/docker-compose.yml --env-file .env up -d postgres
```

## 本地开发（无 Compose 全栈）

```bash
# API
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"
alembic upgrade head
uvicorn backend.api.main:app --host 0.0.0.0 --port 8741

# Web
cd frontend
NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8741 npm run dev -- --port 3847
```

## 测试

```bash
pytest -q
cd frontend && npm run build
```

## 在线预览

公开管理台（Cursor Apps）：https://maep-console.apps.grok.bot  
（注册后登录即可试用；无外部 API Key 时走本地 Mock。）

## 同步到你的 GitHub

本仓库当前托管在 Cursor Origin（`qinhong-chen/maep-console`）。Cloud Agent **没有** GitHub 写入权限，需要你本机用自己的 GitHub 账号推一次：

1. 打开 https://github.com/new ，新建 **空** 仓库（建议名 `maep-console`，Public；**不要**勾选 README / .gitignore / license）。
2. 在已克隆本项目的目录执行：

```bash
chmod +x scripts/mirror-to-github.sh
./scripts/mirror-to-github.sh https://github.com/<你的用户名>/maep-console.git
```

或手动：

```bash
git remote add github https://github.com/<你的用户名>/maep-console.git
git push -u github main
```

之后即可在 GitHub 上改代码、开 Issue，并用 Vercel / 本机 Docker 继续部署。

## 阶段状态

- [x] P0–P7  
- [x] P8 部署（待你在 Docker 主机验收）  

全阶段交付基线已齐备；请按生产检查清单在真实 Docker 环境验收后收尾。
