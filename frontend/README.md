# MAEP 中文管理台（P7）

Next.js App Router 深色科技风控制台，九大中心对接 FastAPI。

## 本地运行

```bash
# 需后端已在 8741 监听
export NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8741
npm install
npm run dev -- --port 3847 --hostname 127.0.0.1
```

打开 `/login` 注册组织后进入 `/dashboard`。
