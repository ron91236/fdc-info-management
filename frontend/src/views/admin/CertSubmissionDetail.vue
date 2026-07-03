<template>
  <div>
    <el-page-header @back="router.back()" title="返回列表" style="margin-bottom: 20px;">
      <template #content>
        <span>{{ submission?.batch_no }} - 批次审核详情</span>
        <el-tag :type="submissionStatusType(submission?.submit_status)" style="margin-left: 10px;">{{ submissionStatusLabel(submission?.submit_status) }}</el-tag>
      </template>
    </el-page-header>

    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>批次内证书列表（共 {{ certs.length }} 条）</span>
          <el-descriptions :column="2" size="small" style="margin: 0;">
            <el-descriptions-item label="提交企业">{{ submission?.enterprise_name }}</el-descriptions-item>
            <el-descriptions-item label="提交人">{{ submission?.submitter_name }}</el-descriptions-item>
          </el-descriptions>
        </div>
      </template>

      <el-table :data="certs" stripe v-loading="loading">
        <el-table-column prop="cert_no" label="证书编号" width="140" />
        <el-table-column prop="cert_type_name" label="证件类型" width="150" />
        <el-table-column prop="product_name" label="产品名称" min-width="120" />
        <el-table-column prop="batch_no" label="批次号" width="100" />
        <el-table-column prop="issue_date" label="签发日期" width="110" />
        <el-table-column prop="expiry_date" label="有效期至" width="110" />
        <el-table-column label="证件图片" width="80">
          <template #default="{ row }">
            <el-image v-if="row.cert_image" :src="row.cert_image" style="width: 40px; height: 40px; border-radius: 4px; cursor: pointer;" fit="cover" :preview-src-list="[row.cert_image]" />
            <span v-else style="color: #999;">无</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <el-tooltip v-if="row.status === 'rejected'" :content="row.reject_reason" placement="top">
              <el-tag type="danger">已驳回</el-tag>
            </el-tooltip>
            <el-tag v-else :type="certStatusType(row.status)">{{ certStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button size="small" type="success" @click="handleApprove(row)">通过</el-button>
              <el-button size="small" type="warning" @click="openRejectDialog(row)">驳回</el-button>
            </template>
            <el-button size="small" @click="showCoreFields(row)">查看字段</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 驳回弹窗 -->
    <el-dialog v-model="rejectVisible" title="驳回证书" width="400px">
      <el-input v-model="rejectReason" type="textarea" :rows="3" placeholder="请输入驳回原因" />
      <template #footer>
        <el-button @click="rejectVisible = false">取消</el-button>
        <el-button type="danger" @click="handleReject">确认驳回</el-button>
      </template>
    </el-dialog>

    <!-- 核心字段查看弹窗 -->
    <el-dialog v-model="coreFieldsVisible" :title="coreFieldsTitle" width="500px">
      <el-descriptions :column="1" border>
        <el-descriptions-item v-for="(val, key) in coreFieldsData" :key="key" :label="String(key)">
          {{ val }}
        </el-descriptions-item>
      </el-descriptions>
      <div v-if="Object.keys(coreFieldsData).length === 0" style="text-align: center; color: #999; padding: 20px;">暂无核心字段数据</div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const submissionId = Number(route.params.id)

const loading = ref(false)
const submission = ref<any>(null)
const certs = ref<any[]>([])
const rejectVisible = ref(false)
const rejectReason = ref('')
const rejectTargetId = ref<number | null>(null)
const coreFieldsVisible = ref(false)
const coreFieldsTitle = ref('')
const coreFieldsData = ref<Record<string, any>>({})

function submissionStatusLabel(s: string) {
  return { draft: '草稿', submitted: '已提交', completed: '已完成' }[s] || s || ''
}
function submissionStatusType(s: string) {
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
    const res: any = await api.get(`/cert-submissions/${submissionId}`)
    submission.value = res.data
    certs.value = res.data.certificates || []
  } finally {
    loading.value = false
  }
}

async function handleApprove(row: any) {
  await ElMessageBox.confirm('确定通过该证书吗？', '审批确认')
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

function showCoreFields(row: any) {
  coreFieldsTitle.value = `${row.cert_type_name || '证书'} - 核心字段`
  coreFieldsData.value = row.core_field_values || {}
  coreFieldsVisible.value = true
}

onMounted(loadData)
</script>
