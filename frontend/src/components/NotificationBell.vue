<template>
  <el-popover placement="bottom" :width="360" trigger="click" @show="loadNotifications">
    <template #reference>
      <el-badge :value="unreadCount" :hidden="unreadCount === 0" :max="99" style="cursor: pointer;">
        <el-icon :size="22" style="color: #606266;"><Bell /></el-icon>
      </el-badge>
    </template>

    <div class="notification-panel">
      <div class="notification-header">
        <span style="font-weight: bold; font-size: 15px;">通知</span>
        <el-button v-if="unreadCount > 0" type="primary" link size="small" @click="markAllRead">全部已读</el-button>
      </div>
      <div class="notification-list" style="max-height: 360px; overflow-y: auto;">
        <div
          v-for="n in notifications"
          :key="n.id"
          class="notification-item"
          :class="{ unread: !n.is_read }"
          @click="handleRead(n)"
        >
          <div class="notification-title">
            <el-tag v-if="n.type === 'expiry'" type="warning" size="small">过期</el-tag>
            <el-tag v-else size="small">系统</el-tag>
            <span style="margin-left: 6px;">{{ n.title }}</span>
          </div>
          <div class="notification-content">{{ n.content }}</div>
          <div class="notification-time">{{ n.created_at }}</div>
        </div>
        <el-empty v-if="notifications.length === 0" description="暂无通知" :image-size="60" />
      </div>
    </div>
  </el-popover>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import api from '@/api'
import { Bell } from '@element-plus/icons-vue'

const unreadCount = ref(0)
const notifications = ref<any[]>([])
let timer: ReturnType<typeof setInterval> | null = null

async function fetchUnread() {
  try {
    const res: any = await api.get('/notifications/unread')
    unreadCount.value = res.data.count
  } catch (e) {}
}

async function loadNotifications() {
  try {
    const res: any = await api.get('/notifications', { params: { per_page: 20 } })
    notifications.value = res.data.items
  } catch (e) {}
}

async function handleRead(n: any) {
  if (!n.is_read) {
    try {
      await api.put(`/notifications/${n.id}/read`)
      n.is_read = true
      unreadCount.value = Math.max(0, unreadCount.value - 1)
    } catch (e) {}
  }
}

async function markAllRead() {
  try {
    await api.put('/notifications/read-all')
    unreadCount.value = 0
    notifications.value.forEach(n => n.is_read = true)
  } catch (e) {}
}

onMounted(() => {
  fetchUnread()
  timer = setInterval(fetchUnread, 60000) // 每分钟轮询
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.notification-panel { padding: 4px 0; }
.notification-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 0 0 10px 0; border-bottom: 1px solid #ebeef5;
}
.notification-item {
  padding: 10px 4px; border-bottom: 1px solid #f0f0f0; cursor: pointer;
  transition: background 0.2s;
}
.notification-item:hover { background: #f5f7fa; }
.notification-item.unread { background: #ecf5ff; }
.notification-title { font-size: 13px; font-weight: 500; display: flex; align-items: center; }
.notification-content { font-size: 12px; color: #666; margin-top: 4px; line-height: 1.4; }
.notification-time { font-size: 11px; color: #999; margin-top: 4px; }
</style>
