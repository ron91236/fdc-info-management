<template>
  <el-container style="height: 100vh;">
    <el-aside width="220px" style="background: #304156;">
      <div style="padding: 20px; text-align: center; color: #fff; font-size: 18px; font-weight: bold; border-bottom: 1px solid #3d4a5a;">
        供应商系统
      </div>
      <el-menu :default-active="activeMenu" background-color="#304156" text-color="#bfcbd9" active-text-color="#409EFF" router>
        <el-menu-item index="/supplier/dashboard">
          <el-icon><HomeFilled /></el-icon>
          <span>工作台</span>
        </el-menu-item>
        <el-menu-item index="/supplier/certificates">
          <el-icon><Document /></el-icon>
          <span>合格证管理</span>
        </el-menu-item>
        <el-menu-item index="/supplier/cert-submit">
          <el-icon><Tickets /></el-icon>
          <span>索票索证</span>
        </el-menu-item>
        <el-menu-item index="/supplier/submissions">
          <el-icon><List /></el-icon>
          <span>提交记录</span>
        </el-menu-item>
        <el-menu-item index="/supplier/archive">
          <el-icon><Collection /></el-icon>
          <span>我的档案</span>
        </el-menu-item>
        <el-menu-item index="/supplier/farms">
          <el-icon><Location /></el-icon>
          <span>基地管理</span>
        </el-menu-item>
      </el-menu>
    </el-aside>
    <el-container>
      <el-header style="display: flex; align-items: center; justify-content: flex-end; background: #fff; box-shadow: 0 1px 4px rgba(0,0,0,0.08);">
        <NotificationBell style="margin-right: 20px;" />
        <span style="margin-right: 16px; color: #666;">供应商: {{ userStore.user?.username }}</span>
        <el-button type="danger" text @click="handleLogout">退出登录</el-button>
      </el-header>
      <el-main style="background: #f5f7fa; padding: 20px;">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { HomeFilled, Document, Location, Tickets, List, Collection } from '@element-plus/icons-vue'
import NotificationBell from '@/components/NotificationBell.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const activeMenu = computed(() => route.path)

function handleLogout() {
  userStore.logout()
  router.push('/login')
}
</script>
