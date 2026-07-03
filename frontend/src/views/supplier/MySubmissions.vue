<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>提交记录</span>
          <el-button type="primary" @click="router.push('/supplier/cert-submit')">新增提交</el-button>
        </div>
      </template>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="batch_no" label="批次号" width="180" />
        <el-table-column prop="certificate_count" label="证书数" width="80" align="center" />
        <el-table-column prop="submit_status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.submit_status)">{{ statusLabel(row.submit_status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="submitted_at" label="提交时间" width="170" />
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row)">查看</el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination style="margin-top: 16px; justify-content: flex-end;" background layout="total, prev, pager, next" :total="total" :page-size="perPage" v-model:current-page="page" @current-change="loadData" />
    </el-card>

    <el-dialog v-model="detailVisible" :title="detailSubmission?.batch_no + ' - 证书详情'" width="700px">
      <el-table :data="detailCerts" stripe>
        <el-table-column prop="cert_no" label="证书编号" width="140" />
        <el-table-column prop="cert_type_name" label="证件类型" width="140" />
        <el-table-column prop="product_name" label="产品名称" min-width="120" />
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <el-tooltip v-if="row.status === 'rejected'" :content="row.reject_reason" placement="top">
              <el-tag type="danger">已驳回</el-tag>
            </el-tooltip>
            <el-tag v-else :type="certStatusType(row.status)">{{ certStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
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
const detailVisible = ref(false)
const detailSubmission = ref<any>(null)
const detailCerts = ref<any[]>([])

function statusLabel(s: string) {
  return { draft: '草稿', submitted: '已提交', completed: '已完成' }[s] || s
}
function statusType(s: string) {
  return { draft: 'info', submitted: 'warning', completed: 'success' }[s] || 'info'
}
function certStatusLabel(s: string) {
  return { draft: '草稿', pending: '待审批', approved: '已通过', rejected: '已驳回' }[s] || s
}
function certStatusType(s: string) {
  return { draft: 'info', pending: 'warning', approved: 'success', rejected: 'danger' }[s] || 'info'
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/cert-submissions', { params: { page: page.value, per_page: perPage } })
    list.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

async function viewDetail(row: any) {
  const res: any = await api.get(`/cert-submissions/${row.id}`)
  detailSubmission.value = res.data
  detailCerts.value = res.data.certificates || []
  detailVisible.value = true
}

onMounted(loadData)
</script>
