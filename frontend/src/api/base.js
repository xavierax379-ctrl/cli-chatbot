// 接口前缀：
// - 开发态（npm run dev）：默认走 /api，由 Vite 代理到 http://127.0.0.1:8000
// - 生产态（由后端在 8000 托管）：前端与接口同源，直接请求根路径
// 前后端分开部署时，才需要用 VITE_API_BASE 指定接口地址（见 .env.example）
export const API_BASE =
  import.meta.env.VITE_API_BASE ?? (import.meta.env.DEV ? '/api' : '')
