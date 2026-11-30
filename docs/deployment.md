# 部署指南（P8）

目标：**Windows 本地开发**与 **Linux 云端**均可使用同一套 Docker Compose 栈（PostgreSQL 16 + FastAPI + Next.js）。

> 本 Cloud Agent VM **无 Docker**；Compose 需在装有 Docker Desktop / Docker Engine 的机器上执行。无 Docker 时仍可用本机 PostgreSQL + `uvicorn` / `npm run dev`（见 README）。

## 架构（Compose）

```text
浏览器 ──► maep-web:3847 (Next.js)
              │  NEXT_PUBLIC_API_BASE_URL
              ▼
           maep-api:8741 (FastAPI + Alembic)
              │
              ▼
           maep-postgres:5432  ── volume maep_pg_data
                              └── bind ./backups
```

可选外部依赖（不纳入默认 Compose，经适配器降级 Mock）：

- Mem0 / RAGFlow / Langfuse —— 在 `.env` 配置；未配置时 API 使用本地回退并标注 Mock。

## 前置条件

| 环境 | 要求 |
|------|------|
| Windows | Docker Desktop（启用 WSL2 后端推荐）、PowerShell 5+ / Windows Terminal |
| Linux | Docker Engine + Compose plugin、`curl` |
| 共用 | 复制 `.env.example` → `.env`，改掉所有 `change-me` 密钥 |

## 快速启动

### Linux

```bash
cp .env.example .env
# 编辑 APP_SECRET_KEY / POSTGRES_PASSWORD / CORS_ORIGINS / NEXT_PUBLIC_API_BASE_URL
chmod +x scripts/*.sh docker/entrypoint-api.sh
./scripts/deploy-linux.sh
```

### Windows（Docker Desktop）

```powershell
Copy-Item .env.example .env
# 用编辑器修改密钥
.\scripts\deploy-windows.ps1
```

### 仅数据库（本机跑 API / 前端）

```bash
docker compose -f docker/docker-compose.yml --env-file .env up -d postgres
# 然后：alembic upgrade head && uvicorn ...
# 前端：cd frontend && npm run dev -- --port 3847
```

## 环境变量要点

| 变量 | 说明 |
|------|------|
| `APP_SECRET_KEY` | JWT 签名密钥，生产必须 ≥16 且随机 |
| `POSTGRES_PASSWORD` | 数据库密码；Compose 内 API 用主机名 `postgres` |
| `DATABASE_URL` | 本机开发用 `localhost`；容器内由 Compose `environment` 覆盖 |
| `CORS_ORIGINS` | 前端来源，逗号分隔 |
| `NEXT_PUBLIC_API_BASE_URL` | **浏览器**访问 API 的地址（非 Docker 内部主机名） |
| `LANGFUSE_*` / `RAGFLOW_*` / `MEM0_*` | 可选；空则 Mock |

云端若用域名，示例：

```env
NEXT_PUBLIC_API_BASE_URL=https://api.example.com
CORS_ORIGINS=https://console.example.com
```

重建前端镜像后 `NEXT_PUBLIC_*` 才会生效（构建期注入）。

## 备份与恢复

```bash
./scripts/backup-postgres.sh
# 输出：backups/maep_YYYYMMDDTHHMMSSZ.sql.gz

./scripts/restore-postgres.sh backups/maep_….sql.gz
# 交互确认 YES；会 DROP SCHEMA public
```

建议：

- Linux cron 每日备份：`0 2 * * * /opt/maep/scripts/backup-postgres.sh`
- 将 `backups/` 同步到对象存储；**勿**提交真实 dump 到 Git
- 恢复后 `docker compose … restart api`

## 常用运维

```bash
docker compose -f docker/docker-compose.yml --env-file .env ps
docker compose -f docker/docker-compose.yml --env-file .env logs -f api
docker compose -f docker/docker-compose.yml --env-file .env pull   # 仅 postgres 镜像
docker compose -f docker/docker-compose.yml --env-file .env up -d --build
docker compose -f docker/docker-compose.yml --env-file .env down   # 保留 volume
docker compose -f docker/docker-compose.yml --env-file .env down -v # 危险：删库
```

## 生产建议（摘要）

完整清单见 [`production-checklist.md`](./production-checklist.md)。

1. 反向代理（Nginx / Caddy）终结 TLS，反代 `3847` / `8741`  
2. 不要把 PostgreSQL 端口暴露到公网（Compose 可去掉 `ports` 仅保留内部网络）  
3. `APP_DEBUG=false`，强密钥，限制 CORS  
4. 定期备份 + 演练恢复  
5. 监控 `/health`；可选接入自托管 Langfuse  

## 验收

- [ ] `docker compose … up -d --build` 成功  
- [ ] `GET /health` 返回 200  
- [ ] 打开 `/login` 可注册组织并进入管理台  
- [ ] `backup-postgres.sh` 生成 `.sql.gz`  
- [ ] 生产检查清单已勾选关键项  
