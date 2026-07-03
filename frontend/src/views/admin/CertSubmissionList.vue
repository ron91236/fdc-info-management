<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>索票索证 - 批次审核</span>
          <div>
            <el-select v-model="statusFilter" placeholder="状态筛选" clearable style="width: 140px; margin-right: 10px;" @change="loadData">
              <el-option label="草稿" value="draft" />
              <el-option label="已提交" value="submitted" />
              <el-option label="已完成" value="completed" />
            </el-select>
            <el-input v-model="keyword" placeholder="搜索批次号" clearable style="width: 200px;" @clear="loadData" @keyup.enter="loadData" />
          </div>
        </div>
      </template>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="batch_no" label="批次号" width="180" />
        <el-table-column prop="enterprise_name" label="所属企业" min-width="140" />
        <el-table-column prop="submitter_name" label="提交人" width="100" />
        <el-table-column prop="certificate_count" label="证书数" width="80" align="center" />
        <el-table-column prop="submit_status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="submissionStatusType(row.submit_status)">{{ submissionStatusLabel(row.submit_status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="submitted_at" label="提交时间" width="170" />
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row)">审核详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination style="margin-top: 16px; justify-content: flex-end;" background layout="total, prev, pager, next" :total="total" :page-size="perPage" v-model:current-page="page" @current-change="loadData" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'

const router = useRouter()
const loading = ref(false)
const list = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const perPage = 20
const keyword = ref('')
const statusFilter = ref('')

function submissionStatusLabel(s: string) {
  return { draft: '草稿', submitted: '已提交', completed: '已完成' }[s] || s
}
function submissionStatusType(s: string) {
  return { draft: 'info', submitted: 'warning', completed: 'success' }[s] || 'info'
}

async function loadData() {
  loading.value = true
  try {
    const params: any = { page: page.value, per_page: perPage, keyword: keyword.value }
    if (statusFilter.value) params.status = statusFilter.value
    const res: any = await api.get('/cert-submissions', { params })
    list.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

function viewDetail(row: any) {
  router.push(`/admin/cert-submissions/${row.id}`)
}

onMounted(loadData)
</script>
