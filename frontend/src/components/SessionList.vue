<script setup>
import { RouterLink } from 'vue-router'

defineProps({
  sessions: { type: Array, default: () => [] },
  activeId: { type: String, default: '' },
  favoritesCount: { type: Number, default: 0 },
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

    <div class="sidebar-foot">
      <RouterLink class="favorites-link" :to="{ name: 'favorites' }" title="查看收藏的回答">
        <span class="star" aria-hidden="true">★</span>
        <span>我的收藏</span>
        <span v-if="favoritesCount" class="fav-count">{{ favoritesCount }}</span>
      </RouterLink>
    </div>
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
  overflow: hidden;
}

.new-btn {
  flex: none;
  padding: 8px 10px;
  border: 1px dashed #c7d2fe;
  border-radius: 10px;
  background: #eef2ff;
  color: #3730a3;
  cursor: pointer;
  white-space: nowrap;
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
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  align-content: start;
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

.sidebar-foot {
  flex: none;
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px solid #e5e7eb;
}

.favorites-link {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 10px;
  color: #4b5563;
  text-decoration: none;
  font-size: 14px;
}

.favorites-link:hover {
  color: #92400e;
  background: #fffbeb;
}

.favorites-link .star {
  color: #f59e0b;
  font-size: 16px;
  line-height: 1;
}

.fav-count {
  margin-left: auto;
  min-width: 20px;
  padding: 1px 7px;
  border-radius: 999px;
  background: #fef3c7;
  color: #b45309;
  font-size: 12px;
  text-align: center;
}

@media (max-width: 720px) {
  .sessions {
    width: 100%;
    display: grid;
    grid-template-columns: auto auto minmax(0, 1fr);
    align-items: center;
    gap: 8px;
    overflow: visible;
    border-right: 0;
    border-bottom: 1px solid #e5e7eb;
  }

  .new-btn {
    order: 1;
  }

  .sidebar-foot {
    order: 2;
    margin-top: 0;
    padding: 0;
    border: 0;
  }

  .list {
    order: 3;
    display: flex;
    gap: 4px;
    min-width: 0;
    overflow-x: auto;
    overflow-y: hidden;
    padding-bottom: 2px;
  }

  .list li {
    flex: none;
  }

  .empty {
    order: 3;
    margin: 0;
    white-space: nowrap;
  }

  .favorites-link {
    padding: 6px 8px;
    white-space: nowrap;
  }
}
</style>
