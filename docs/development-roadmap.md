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
| **P7** | Web 前端 | 深色科技风管理台（中文优先） | **已完成** |
| **P8** | 部署 | Docker Compose、备份、部署文档 | **进行中 / 待确认** |

## P0–P7

见历史提交；均已验收完成。

## P8 — 部署（当前）

1. [x] `docker/docker-compose.yml`：PostgreSQL 16 + API + Web  
2. [x] `Dockerfile.api` / `Dockerfile.web`（Next standalone）+ 入口迁移脚本  
3. [x] Windows / Linux 一键部署脚本  
4. [x] `backup-postgres.sh` / `restore-postgres.sh`  
5. [x] `docs/deployment.md` + `docs/production-checklist.md`  
6. [x] 资产冒烟测试（无 Docker 环境可跑）  

**验收**：在装有 Docker 的 Windows Desktop 或 Linux 主机上 `compose up --build` 后可登录管理台；备份脚本可生成 dump。  

**说明**：当前 Cursor Cloud VM 无 Docker，完整 `compose up` 需在本机或云主机执行。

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
