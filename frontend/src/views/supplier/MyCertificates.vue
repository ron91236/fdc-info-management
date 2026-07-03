<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>我的合格证</span>
          <el-button type="primary" @click="openDialog()">新增合格证</el-button>
        </div>
      </template>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="cert_no" label="合格证编号" width="150" />
        <el-table-column prop="product_name" label="产品名称" min-width="140" />
        <el-table-column prop="batch_no" label="批次号" width="100" />
        <el-table-column prop="issue_date" label="签发日期" width="110" />
        <el-table-column prop="expiry_date" label="有效期至" width="110" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tooltip v-if="row.status === 'rejected'" :content="row.reject_reason" placement="top">
              <el-tag type="danger">已驳回</el-tag>
            </el-tooltip>
            <el-tag v-else :type="statusType(row.status)">{{ statusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 'draft' || row.status === 'rejected'" size="small" type="success" @click="handleSubmit(row)">提交审批</el-button>
            <el-button v-if="row.status === 'draft' || row.status === 'rejected'" size="small" @click="openDialog(row)">编辑</el-button>
            <el-button size="small" @click="viewDetail(row)">详情</el-button>
            <el-popconfirm v-if="row.status !== 'approved'" title="确定删除吗？" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      <el-pagination style="margin-top: 16px; justify-content: flex-end;" background layout="total, prev, pager, next" :total="total" :page-size="perPage" v-model:current-page="page" @current-change="loadData" />
    </el-card>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑合格证' : '新增合格证'" width="560px">
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="100px">
        <el-form-item label="合格证编号" prop="cert_no">
          <el-input v-model="form.cert_no" placeholder="请输入合格证编号" />
        </el-form-item>
        <el-form-item label="产品名称" prop="product_name">
          <el-input v-model="form.product_name" placeholder="请输入产品名称" />
        </el-form-item>
        <el-form-item label="批次号">
          <el-input v-model="form.batch_no" placeholder="请输入批次号" />
        </el-form-item>
        <el-form-item label="签发日期">
          <el-date-picker v-model="form.issue_date" type="date" value-format="YYYY-MM-DD" placeholder="选择签发日期" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="有效期至">
          <el-date-picker v-model="form.expiry_date" type="date" value-format="YYYY-MM-DD" placeholder="选择有效期" style="width: 100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmitForm">保存</el-button>
      </template>
    </el-dialog>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="合格证详情" width="500px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="合格证编号">{{ detail?.cert_no }}</el-descriptions-item>
        <el-descriptions-item label="产品名称">{{ detail?.product_name }}</el-descriptions-item>
        <el-descriptions-item label="批次号">{{ detail?.batch_no }}</el-descriptions-item>
        <el-descriptions-item label="签发日期">{{ detail?.issue_date }}</el-descriptions-item>
        <el-descriptions-item label="有效期至">{{ detail?.expiry_date }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(detail?.status)">{{ statusLabel(detail?.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="detail?.reject_reason" label="驳回原因">
          <span style="color: #f56c6c;">{{ detail?.reject_reason }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ detail?.created_at }}</el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const loading = ref(false)
const submitLoading = ref(false)
const list = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const perPage = 20
const dialogVisible = ref(false)
const detailVisible = ref(false)
const detail = ref<any>(null)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref()

const form = reactive({ cert_no: '', product_name: '', batch_no: '', issue_date: '', expiry_date: '' })
const formRules = {
  cert_no: [{ required: true, message: '请输入合格证编号', trigger: 'blur' }],
  product_name: [{ required: true, message: '请输入产品名称', trigger: 'blur' }]
}

function statusLabel(s: string) {
  return { draft: '草稿', pending: '待审批', approved: '已通过', rejected: '已驳回' }[s] || s
}
function statusType(s: string) {
  return { draft: 'info', pending: 'warning', approved: 'success', rejected: 'danger' }[s] || 'info'
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/certificates', { params: { page: page.value, per_page: perPage } })
    list.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

function openDialog(row?: any) {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, { cert_no: '', product_name: '', batch_no: '', issue_date: '', expiry_date: '' })
  if (row) {
    Object.assign(form, { cert_no: row.cert_no, product_name: row.product_name, batch_no: row.batch_no || '', issue_date: row.issue_date || '', expiry_date: row.expiry_date || '' })
  }
  dialogVisible.value = true
}

async function handleSubmitForm() {
  await formRef.value?.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) {
      await api.put(`/certificates/${editId.value}`, form)
      ElMessage.success('更新成功')
    } else {
      await api.post('/certificates', form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    submitLoading.value = false
  }
}

async function handleSubmit(row: any) {
  await ElMessageBox.confirm('确定提交该合格证进行审批吗？', '提交确认')
  await api.post(`/certificates/${row.id}/submit`)
  ElMessage.success('已提交审批')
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
