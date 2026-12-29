import { createRouter, createWebHistory } from 'vue-router'

import ChatView from '@/views/ChatView.vue'
import FavoritesView from '@/views/FavoritesView.vue'
import SessionsView from '@/views/SessionsView.vue'
import NotFoundView from '@/views/NotFoundView.vue'

const router = createRouter({
  // history 模式需要后端做 SPA fallback（backend 已经配置）
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/chat' },
    { path: '/chat/:sessionId?', name: 'chat', component: ChatView },
    // 不能用 /sessions：后端同名 GET 接口会先匹配，刷新页面会直接看到 JSON。
    // 所以会话管理页单独用 /history，/sessions 留给 API。
    { path: '/history', name: 'sessions', component: SessionsView },
    // 同理：/favorites 是收藏 API，前端收藏页用 /bookmarks。
    { path: '/bookmarks', name: 'favorites', component: FavoritesView },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
})

export default router
