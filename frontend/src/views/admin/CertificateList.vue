<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>合格证管理</span>
          <div>
            <el-select v-model="statusFilter" placeholder="状态筛选" clearable style="width: 140px; margin-right: 10px;" @change="loadData">
              <el-option label="草稿" value="draft" />
              <el-option label="待审批" value="pending" />
              <el-option label="已通过" value="approved" />
              <el-option label="已驳回" value="rejected" />
            </el-select>
            <el-input v-model="keyword" placeholder="搜索编号/产品名" clearable style="width: 220px;" @clear="loadData" @keyup.enter="loadData" />
          </div>
        </div>
      </template>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="cert_no" label="合格证编号" width="150" />
        <el-table-column prop="cert_type_name" label="证件类型" width="140">
          <template #default="{ row }">{{ row.cert_type_name || '-' }}</template>
        </el-table-column>
        <el-table-column prop="product_name" label="产品名称" min-width="140" />
        <el-table-column prop="enterprise_name" label="所属企业" width="150" />
        <el-table-column prop="batch_no" label="批次号" width="100" />
        <el-table-column prop="issue_date" label="签发日期" width="110" />
        <el-table-column prop="expiry_date" label="有效期至" width="110" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'pending'" size="small" type="success" @click="handleApprove(row)">通过</el-button>
            <el-button v-if="row.status === 'pending'" size="small" type="warning" @click="openRejectDialog(row)">驳回</el-button>
            <el-button size="small" @click="viewDetail(row)">详情</el-button>
            <el-popconfirm title="确定删除吗？" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button size="small" type="danger" :disabled="row.status === 'approved'">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination style="margin-top: 16px; justify-content: flex-end;" background layout="total, prev, pager, next" :total="total" :page-size="perPage" v-model:current-page="page" @current-change="loadData" />
    </el-card>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="合格证详情" width="500px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="合格证编号">{{ detail?.cert_no }}</el-descriptions-item>
        <el-descriptions-item label="产品名称">{{ detail?.product_name }}</el-descriptions-item>
        <el-descriptions-item label="所属企业">{{ detail?.enterprise_name }}</el-descriptions-item>
        <el-descriptions-item label="批次号">{{ detail?.batch_no }}</el-descriptions-item>
        <el-descriptions-item label="签发日期">{{ detail?.issue_date }}</el-descriptions-item>
        <el-descriptions-item label="有效期至">{{ detail?.expiry_date }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(detail?.status)">{{ statusLabel(detail?.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="detail?.reject_reason" label="驳回原因">{{ detail?.reject_reason }}</el-descriptions-item>
        <el-descriptions-item v-if="detail?.approver_name" label="审批人">{{ detail?.approver_name }}</el-descriptions-item>
        <el-descriptions-item v-if="detail?.approved_at" label="审批时间">{{ detail?.approved_at }}</el-descriptions-item>
        <el-descriptions-item label="创建人">{{ detail?.creator_name }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ detail?.created_at }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>

    <!-- 驳回弹窗 -->
    <el-dialog v-model="rejectVisible" title="驳回合格证" width="400px">
      <el-input v-model="rejectReason" type="textarea" :rows="3" placeholder="请输入驳回原因" />
      <template #footer>
        <el-button @click="rejectVisible = false">取消</el-button>
        <el-button type="danger" @click="handleReject">确认驳回</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const loading = ref(false)
const list = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const perPage = 20
const keyword = ref('')
const statusFilter = ref('')
const detailVisible = ref(false)
const detail = ref<any>(null)
const rejectVisible = ref(false)
const rejectReason = ref('')
const rejectTargetId = ref<number | null>(null)

function statusLabel(s: string) {
  return { draft: '草稿', pending: '待审批', approved: '已通过', rejected: '已驳回' }[s] || s
}
function statusType(s: string) {
  return { draft: 'info', pending: 'warning', approved: 'success', rejected: 'danger' }[s] || 'info'
}

async function loadData() {
  loading.value = true
  try {
    const params: any = { page: page.value, per_page: perPage, keyword: keyword.value }
    if (statusFilter.value) params.status = statusFilter.value
    const res: any = await api.get('/certificates', { params })
    list.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

async function handleApprove(row: any) {
  await ElMessageBox.confirm('确定通过该合格证吗？', '审批确认')
  await api.post(`/certificates/${row.id}/approve`)
  ElMessage.success('审批通过')
  loadData()
}

function openRejectDialog(row: any) {
  rejectTargetId.value = row.id
  rejectReason.value = ''
  rejectVisible.value = true
}

async function handleReject() {
  if (!rejectReason.value.trim()) {
    ElMessage.warning('请填写驳回原因')
    return
  }
  await api.post(`/certificates/${rejectTargetId.value}/reject`, { reason: rejectReason.value })
  ElMessage.success('已驳回')
  rejectVisible.value = false
  loadData()
}

function viewDetail(row: any) {
  detail.value = row
  detailVisible.value = true
}

async function handleDelete(id: number) {
  await api.delete(`/certificates/${id}`)
  ElMessage.success('删除成功')
  loadData()
}

onMounted(loadData)
</script>
