<template>
  <div class="not-found">
    <p class="code">404</p>
    <h1>页面不存在</h1>
    <p class="hint">你访问的地址没有对应的页面。</p>
    <RouterLink class="back" to="/chat">回到聊天页</RouterLink>
  </div>
</template>

<style scoped>
.not-found {
  max-width: 480px;
  margin: 12vh auto 0;
  padding: 0 20px;
  text-align: center;
}

.code {
  margin: 0;
  font-size: 64px;
  font-weight: 800;
  color: #c7d2fe;
  line-height: 1;
}

h1 {
  margin: 8px 0 6px;
  font-size: 22px;
}

.hint {
  margin: 0 0 20px;
  color: #6b7280;
}

.back {
  display: inline-block;
  padding: 9px 16px;
  border-radius: 9px;
  background: #2563eb;
  color: #fff;
  text-decoration: none;
}

.back:hover {
  opacity: 0.9;
}
</style>
