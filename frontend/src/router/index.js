import { createRouter, createWebHistory } from 'vue-router'

import ChatView from '@/views/ChatView.vue'
import SessionsView from '@/views/SessionsView.vue'
import NotFoundView from '@/views/NotFoundView.vue'

const router = createRouter({
  // history 模式需要后端做 SPA fallback（backend 已经配置）
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/chat' },
    { path: '/chat/:sessionId?', name: 'chat', component: ChatView },
    { path: '/sessions', name: 'sessions', component: SessionsView },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: NotFoundView },
  ],
})

export default router
