<script setup>
import { ref, watch } from 'vue'
import { RouterLink } from 'vue-router'

import InlineRename from '@/components/InlineRename.vue'

const props = defineProps({
  sessions: { type: Array, default: () => [] },
  activeId: { type: String, default: '' },
  favoritesCount: { type: Number, default: 0 },
})

const emit = defineEmits(['select', 'create', 'remove', 'rename'])

const editingId = ref('')

// 切换/新建会话时关闭未保存的行内编辑，避免输入框停在上一个会话上
watch(
  () => props.activeId,
  () => {
    editingId.value = ''
  },
)

function startRename(session) {
  editingId.value = session.id
}

function saveTitle(session, title) {
  emit('rename', session.id, title)
  editingId.value = ''
}

function cancelRename() {
  editingId.value = ''
}
</script>

<template>
  <aside class="sessions" :class="{ 'is-editing': editingId }">
    <button class="new-btn" type="button" @click="$emit('create')">＋ 新建会话</button>

    <ul v-if="sessions.length" class="list">
      <li
        v-for="session in sessions"
        :key="session.id"
        :data-session-id="session.id"
        :class="{ active: session.id === activeId, editing: editingId === session.id }"
      >
        <InlineRename
          v-if="editingId === session.id"
          compact
          :initial="session.title || ''"
          @save="saveTitle(session, $event)"
          @cancel="cancelRename"
        />
        <template v-else>
          <button
            class="item"
            type="button"
            :title="session.title ? `${session.title}（${session.id}）` : session.id"
            @click="$emit('select', session.id)"
          >
            <span class="name">{{ session.title || session.id }}</span>
          </button>
          <button
            class="rename-btn"
            type="button"
            title="重命名会话"
            aria-label="重命名会话"
            @click.stop="startRename(session)"
          >
            ✎
          </button>
          <button
            class="remove"
            type="button"
            title="删除会话"
            aria-label="删除会话"
            @click.stop="$emit('remove', session.id)"
          >
            ×
          </button>
        </template>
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

.name {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  color: #374151;
}

.rename-btn,
.remove {
  flex: none;
  width: 24px;
  height: 24px;
  padding: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: #9ca3af;
  cursor: pointer;
  line-height: 1;
}

.rename-btn {
  font-size: 13px;
}

.rename-btn:hover {
  background: #eff6ff;
  color: #1d4ed8;
}

.remove {
  font-size: 16px;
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

  /* 窄屏重命名时让会话列表独占一行，确保输入框与保存/取消按钮都能看到 */
  .sessions.is-editing .list {
    grid-column: 1 / -1;
    order: 4;
  }

  .sessions.is-editing .list li.editing {
    flex: 1;
    width: 100%;
  }

  .sessions.is-editing .list li:not(.editing) {
    display: none;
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
