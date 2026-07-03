<template>
  <div>
    <el-card>
      <template #header>
        <span>我的供应商档案</span>
      </template>

      <el-alert v-if="!enterprise" type="info" :closable="false" style="margin-bottom: 16px;">
        您的账号尚未关联企业信息，请联系管理员。
      </el-alert>

      <template v-if="enterprise">
        <el-descriptions :column="2" border style="margin-bottom: 20px;">
          <el-descriptions-item label="企业名称">{{ enterprise.name }}</el-descriptions-item>
          <el-descriptions-item label="营业执照号">{{ enterprise.license_no }}</el-descriptions-item>
          <el-descriptions-item label="供应商类别">{{ enterprise.supplier_category_label || '未设置' }}</el-descriptions-item>
          <el-descriptions-item label="供应商子类">{{ enterprise.supplier_subcategory_label || '未设置' }}</el-descriptions-item>
          <el-descriptions-item label="档案完整度">
            <el-progress :percentage="archiveStatus.completeness || 0" :status="archiveStatus.completeness === 100 ? 'success' : ''" style="width: 150px;" />
          </el-descriptions-item>
        </el-descriptions>

        <el-divider>需要的证件</el-divider>
        <el-table :data="archiveStatus.certs || []" stripe>
          <el-table-column prop="cert_type_name" label="证件类型" min-width="160" />
          <el-table-column prop="is_required" label="是否必须" width="90" align="center">
            <template #default="{ row }">
              <el-tag v-if="row.is_required" type="danger" size="small">必须</el-tag>
              <el-tag v-else size="small">可选</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="certStatusType(row.status)" size="small">{{ certStatusLabel(row.status) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="120">
            <template #default="{ row }">
              <el-button v-if="row.status === 'missing' || row.status === 'rejected'" size="small" type="primary" @click="openSubmitDialog(row)">提交</el-button>
              <el-button v-else size="small" @click="viewCert(row.enterprise_cert)">查看</el-button>
            </template>
          </el-table-column>
        </el-table>
      </template>
    </el-card>

    <!-- 提交证件弹窗 -->
    <el-dialog v-model="submitDialogVisible" :title="'提交 - ' + submitTarget?.cert_type_name" width="550px">
      <el-form :model="submitForm" label-width="100px">
        <el-form-item label="证件编号">
          <el-input v-model="submitForm.cert_no" placeholder="请输入证件编号" />
        </el-form-item>
        <el-form-item label="签发日期">
          <el-date-picker v-model="submitForm.issue_date" type="date" value-format="YYYY-MM-DD" placeholder="选择签发日期" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="有效期至">
          <el-date-picker v-model="submitForm.expiry_date" type="date" value-format="YYYY-MM-DD" placeholder="选择有效期" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="证件图片">
          <el-upload :action="uploadUrl" :headers="uploadHeaders" list-type="picture-card" :file-list="fileList" :on-success="handleUploadSuccess" :on-remove="handleUploadRemove" accept="image/*" name="file">
            <el-icon><Plus /></el-icon>
          </el-upload>
        </el-form-item>
        <template v-if="currentCoreFields.length > 0">
          <el-divider>核心字段</el-divider>
          <CoreFieldsForm :fields="currentCoreFields" v-model="submitForm.core_field_values" />
        </template>
      </el-form>
      <template #footer>
        <el-button @click="submitDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmitCert">提交</el-button>
      </template>
    </el-dialog>

    <!-- 查看证件弹窗 -->
    <el-dialog v-model="viewDialogVisible" title="证件详情" width="500px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="证件类型">{{ viewCertData?.cert_type_name }}</el-descriptions-item>
        <el-descriptions-item label="证件编号">{{ viewCertData?.cert_no }}</el-descriptions-item>
        <el-descriptions-item label="签发日期">{{ viewCertData?.issue_date }}</el-descriptions-item>
        <el-descriptions-item label="有效期至">{{ viewCertData?.expiry_date }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="certStatusType(viewCertData?.status)">{{ certStatusLabel(viewCertData?.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="viewCertData?.cert_image" label="证件图片">
          <el-image :src="viewCertData.cert_image" style="width: 100px; height: 100px; border-radius: 4px;" fit="cover" :preview-src-list="[viewCertData.cert_image]" />
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import api from '@/api'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import CoreFieldsForm from '@/components/CoreFieldsForm.vue'

const enterprise = ref<any>(null)
const archiveStatus = ref<any>({})
const submitDialogVisible = ref(false)
const viewDialogVisible = ref(false)
const submitTarget = ref<any>(null)
const viewCertData = ref<any>(null)
const submitLoading = ref(false)
const fileList = ref<any[]>([])

const uploadUrl = '/api/farms/upload-image'
const uploadHeaders = computed(() => ({ Authorization: `Bearer ${localStorage.getItem('token')}` }))

const submitForm = reactive<any>({ cert_no: '', issue_date: '', expiry_date: '', cert_image: '', core_field_values: {} })
const currentCoreFields = computed(() => submitTarget.value?.cert_type?.core_fields || [])

function certStatusLabel(s: string) {
  return { missing: '未提交', pending: '待审批', approved: '已通过', rejected: '已驳回', expired: '已过期' }[s] || s
}
function certStatusType(s: string) {
  return { missing: 'info', pending: 'warning', approved: 'success', rejected: 'danger', expired: 'danger' }[s] || 'info'
}

async function loadEnterprise() {
  const user = JSON.parse(localStorage.getItem('user') || 'null')
  if (!user?.enterprise_id) return
  try {
    const res: any = await api.get(`/enterprises/${user.enterprise_id}`)
    enterprise.value = res.data
    await loadArchiveStatus(user.enterprise_id)
  } catch (e) {}
}

async function loadArchiveStatus(enterpriseId: number) {
  try {
    const res: any = await api.get(`/enterprises/${enterpriseId}/archive-status`)
    archiveStatus.value = res.data
  } catch (e) {}
}

async function openSubmitDialog(row: any) {
  submitTarget.value = row
  Object.assign(submitForm, { cert_no: '', issue_date: '', expiry_date: '', cert_image: '', core_field_values: {} })
  fileList.value = []
  submitDialogVisible.value = true
}

function handleUploadSuccess(response: any) {
  if (response.data?.url) submitForm.cert_image = response.data.url
}
function handleUploadRemove() {
  submitForm.cert_image = ''
}

async function handleSubmitCert() {
  submitLoading.value = true
  try {
    await api.post(`/enterprises/${enterprise.value.id}/certs`, {
      cert_type_id: submitTarget.value.cert_type_id,
      cert_no: submitForm.cert_no,
      issue_date: submitForm.issue_date,
      expiry_date: submitForm.expiry_date,
      cert_image: submitForm.cert_image,
      core_field_values: submitForm.core_field_values
    })
    ElMessage.success('提交成功')
    submitDialogVisible.value = false
    loadEnterprise()
  } finally {
    submitLoading.value = false
  }
}

function viewCert(cert: any) {
  viewCertData.value = cert
  viewDialogVisible.value = true
}

onMounted(loadEnterprise)
</script>
