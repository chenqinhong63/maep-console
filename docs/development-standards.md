# 开发规范

## 语言与风格

- 后端：**Python 3.11+**（本环境为 3.12），类型注解优先
- 前端（P7）：TypeScript + Next.js；UI 文案默认中文
- 格式化：`ruff`；测试：`pytest`
- 提交信息：祈使句、说明「为什么」；一次提交聚焦一件事

## API 约定

- REST + JSON；成功响应统一信封或明确资源模型（P1 选定后写入 OpenAPI）
- 错误：`code` / `message` / `detail`；HTTP 状态语义正确
- 分页：`page` + `page_size`（上限明确）
- 所有写操作进入审计（敏感资源强制）

## Agent 约定

- 统一 `AgentRequest` / `AgentResponse`
- 禁止 Agent 直接写第三方 SDK；经 Service / Adapter
- 工具调用必须经过权限检查
- 输出必须可序列化并写入 `agent_runs` / `agent_messages`

## 数据与密钥

- 业务状态只存 PostgreSQL
- 密钥仅环境变量 / 密钥管理；`.env` 不入库
- 迁移必须可回滚；禁止手改生产库结构

## 测试

- 新 API / 状态机变更必须有测试
- 使用 Mock 时文件名或标记含 `mock`，文档说明原因
- 无外部依赖时 `pytest.mark.skip` 并写清条件

## 文档

- 架构决策记入 `docs/architecture.md` 决策表
- 阶段完成更新 `docs/development-roadmap.md` 状态
- 依赖升级更新 `docs/license-audit.md`
