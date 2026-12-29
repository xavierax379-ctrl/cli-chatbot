<script setup>
import { RouterLink, RouterView } from 'vue-router'
</script>

<template>
  <div class="app">
    <header class="topbar">
      <RouterLink class="brand" :to="{ name: 'chat' }">Chatbot Agent</RouterLink>
      <nav class="nav">
        <RouterLink :to="{ name: 'chat' }">聊天</RouterLink>
        <RouterLink :to="{ name: 'sessions' }">会话</RouterLink>
        <RouterLink :to="{ name: 'favorites' }">收藏</RouterLink>
      </nav>
    </header>

    <main class="app-main">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.topbar {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 12px 24px;
  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;
}

.brand {
  font-weight: 700;
  color: #111827;
  text-decoration: none;
}

.nav {
  display: flex;
  gap: 8px;
}

.nav a {
  padding: 6px 12px;
  border-radius: 8px;
  color: #4b5563;
  text-decoration: none;
  font-size: 14px;
}

.nav a:hover {
  background: #f3f4f6;
}

.nav a.router-link-active {
  background: #e0e7ff;
  color: #1d4ed8;
}

.app-main {
  flex: 1;
  min-height: 0;
}

@media (max-width: 600px) {
  .topbar {
    padding: 10px 14px;
    gap: 12px;
  }
}
</style>
