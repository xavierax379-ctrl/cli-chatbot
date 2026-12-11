<script setup>
defineProps({
  sessions: { type: Array, default: () => [] },
  activeId: { type: String, default: '' },
})

defineEmits(['select', 'create', 'remove'])
</script>

<template>
  <aside class="sessions">
    <button class="new-btn" type="button" @click="$emit('create')">＋ 新建会话</button>

    <ul v-if="sessions.length" class="list">
      <li v-for="session in sessions" :key="session.id" :class="{ active: session.id === activeId }">
        <button class="item" type="button" @click="$emit('select', session.id)">
          <span class="id">{{ session.id }}</span>
        </button>
        <button class="remove" type="button" title="删除会话" @click.stop="$emit('remove', session.id)">
          ×
        </button>
      </li>
    </ul>

    <p v-else class="empty">还没有会话</p>
  </aside>
</template>

<style scoped>
.sessions {
  width: 220px;
  flex: none;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  background: #ffffff;
  border-right: 1px solid #e5e7eb;
  overflow-y: auto;
}

.new-btn {
  padding: 8px 10px;
  border: 1px dashed #c7d2fe;
  border-radius: 10px;
  background: #eef2ff;
  color: #3730a3;
  cursor: pointer;
}

.new-btn:hover {
  background: #e0e7ff;
}

.list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 4px;
}

.list li {
  display: flex;
  align-items: center;
  gap: 4px;
  border-radius: 10px;
}

.list li.active {
  background: #e0e7ff;
}

.item {
  flex: 1;
  min-width: 0;
  padding: 8px 10px;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: pointer;
  border-radius: 10px;
}

.item:hover {
  background: #f3f4f6;
}

.id {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  color: #374151;
}

.remove {
  width: 24px;
  height: 24px;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #9ca3af;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
}

.remove:hover {
  background: #fee2e2;
  color: #b91c1c;
}

.empty {
  margin: 12px 4px;
  font-size: 13px;
  color: #9ca3af;
}

@media (max-width: 720px) {
  .sessions {
    width: 100%;
    flex-direction: row;
    align-items: center;
    overflow-x: auto;
    border-right: 0;
    border-bottom: 1px solid #e5e7eb;
  }

  .list {
    display: flex;
    gap: 4px;
  }

  .list li {
    flex: none;
  }
}
</style>
