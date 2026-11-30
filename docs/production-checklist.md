# 生产上线检查清单（P8）

在将 Multi-Agent Enterprise Platform 暴露给真实用户前勾选以下项。

## 密钥与配置

- [ ] `.env` 未入库；仅存在于主机 / 密钥管理器  
- [ ] `APP_SECRET_KEY` 为长随机串（≥32 字符推荐）  
- [ ] `POSTGRES_PASSWORD` 非默认值  
- [ ] `APP_DEBUG=false`、`APP_ENV=production`  
- [ ] `CORS_ORIGINS` 仅包含真实前端源  
- [ ] `NEXT_PUBLIC_API_BASE_URL` 指向对外可达 API（HTTPS）  
- [ ] LLM / Mem0 / RAGFlow / Langfuse 密钥仅环境变量，无硬编码  

## 网络安全

- [ ] TLS 由反向代理终止（禁止明文公网）  
- [ ] PostgreSQL 不对公网开放 5432  
- [ ] 防火墙仅放行 80/443（及运维 SSH）  
- [ ] 管理台与 API 分域名或同域路径反代策略已明确  

## 数据与备份

- [ ] 首次上线前已跑通 `scripts/backup-postgres.sh`  
- [ ] 已演练 `scripts/restore-postgres.sh`（非生产库）  
- [ ] 定时备份任务已配置，保留策略明确（默认脚本保留 14 份）  
- [ ] 备份文件异地存放（对象存储 / 另一区域）  

## 应用与迁移

- [ ] 容器启动日志中 Alembic `upgrade head` 成功  
- [ ] `/health` 探活纳入负载均衡 / 监控  
- [ ] 滚动更新流程：先备份 → 构建 → `up -d --build` → 冒烟  
- [ ] 已知 Mock 路径（无外部 Key 时）已向运维说明  

## 权限与治理

- [ ] 至少一名 `owner`/`admin`；生产勿用弱密码  
- [ ] 敏感任务开启审批（`require_approval`）策略已约定  
- [ ] 审计日志可查询（`/audit/logs` / 系统设置页）  
- [ ] 工具白名单与 Agent `tool_permissions` 已复核  

## 可观测性

- [ ] （可选）Langfuse 自托管或 Cloud 已接通且非 EE 功能  
- [ ] 磁盘、CPU、内存告警；Postgres volume 容量监控  
- [ ] 日志轮转 / 容器日志驱动已配置  

## 合规

- [ ] 第三方许可证见 `docs/license-audit.md`，法务已阅  
- [ ] 不使用「RAGFlow」等第三方商标作为自有产品名  
- [ ] 个人数据与租户隔离策略已文档化  

全部勾选后方可视为「可企业交付」的部署基线；后续可再叠加 HA / K8s。
