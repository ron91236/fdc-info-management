<template>
  <div>
    <el-card>
      <template #header>
        <span>索票索证 - 批量提交</span>
      </template>

      <el-form label-width="100px" style="max-width: 700px; margin-bottom: 20px;">
        <el-form-item label="选择证件类型">
          <CertTypeSelector v-model="selectorValue" @type-selected="onTypeSelected" />
        </el-form-item>
      </el-form>

      <div v-if="certItems.length === 0" style="text-align: center; padding: 40px; color: #999;">
        请先选择证件类型，然后点击下方"添加一条证书"开始录入
      </div>

      <div v-for="(item, idx) in certItems" :key="idx" style="border: 1px solid #eee; border-radius: 8px; padding: 16px; margin-bottom: 16px; position: relative;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 12px;">
          <strong>证书 #{{ idx + 1 }}</strong>
          <el-button type="danger" size="small" text @click="removeItem(idx)">删除此条</el-button>
        </div>
        <el-form :model="item" label-width="100px">
          <el-form-item label="证书编号" required>
            <el-input v-model="item.cert_no" placeholder="请输入证书编号" />
          </el-form-item>
          <el-form-item label="产品名称" required>
            <el-input v-model="item.product_name" placeholder="请输入产品名称" />
          </el-form-item>
          <el-form-item label="批次号">
            <el-input v-model="item.batch_no" placeholder="请输入批次号" />
          </el-form-item>
          <el-form-item label="签发日期">
            <el-date-picker v-model="item.issue_date" type="date" value-format="YYYY-MM-DD" placeholder="选择签发日期" style="width: 100%;" />
          </el-form-item>
          <el-form-item label="有效期至">
            <el-date-picker v-model="item.expiry_date" type="date" value-format="YYYY-MM-DD" placeholder="选择有效期" style="width: 100%;" />
          </el-form-item>
          <el-form-item label="证件图片">
            <el-upload :action="uploadUrl" :headers="uploadHeaders" list-type="picture-card" :file-list="item._fileList" :on-success="(res) => onUploadSuccess(idx, res)" :on-remove="(f) => onUploadRemove(idx, f)" accept="image/*" name="file">
              <el-icon><Plus /></el-icon>
            </el-upload>
          </el-form-item>
          <template v-if="currentCoreFields.length > 0">
            <el-divider>核心字段</el-divider>
            <CoreFieldsForm :fields="currentCoreFields" v-model="item.core_field_values" />
          </template>
        </el-form>
      </div>

      <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 20px;">
        <el-button @click="addItem" :disabled="!selectedCertType" type="primary" plain>
          <el-icon style="margin-right: 4px;"><Plus /></el-icon>添加一条证书
        </el-button>
        <div>
          <el-button @click="router.back()">取消</el-button>
          <el-button type="primary" :loading="submitLoading" :disabled="certItems.length === 0" @click="handleSubmit">提交审核</el-button>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import CertTypeSelector from '@/components/CertTypeSelector.vue'
import CoreFieldsForm from '@/components/CoreFieldsForm.vue'

const router = useRouter()
const selectorValue = ref<any>({})
const selectedCertType = ref<any>(null)
const certItems = ref<any[]>([])
const submitLoading = ref(false)

const uploadUrl = '/api/farms/upload-image'
const uploadHeaders = computed(() => ({ Authorization: `Bearer ${localStorage.getItem('token')}` }))

const currentCoreFields = computed(() => selectedCertType.value?.core_fields || [])

function onTypeSelected(certType: any) {
  selectedCertType.value = certType
  certItems.value = []
}

function addItem() {
  certItems.value.push({
    cert_no: '',
    product_name: '',
    batch_no: '',
    issue_date: '',
    expiry_date: '',
    cert_image: '',
    _fileList: [],
    core_field_values: {}
  })
}

function removeItem(idx: number) {
  certItems.value.splice(idx, 1)
}

function onUploadSuccess(idx: number, response: any) {
  if (response.data?.url) {
    certItems.value[idx].cert_image = response.data.url
  }
}

function onUploadRemove(idx: number, file: any) {
  certItems.value[idx].cert_image = ''
}

async function handleSubmit() {
  // 校验
  for (let i = 0; i < certItems.value.length; i++) {
    const item = certItems.value[i]
    if (!item.cert_no?.trim() || !item.product_name?.trim()) {
      ElMessage.warning(`证书 #${i + 1} 的编号和产品名称不能为空`)
      return
    }
  }

  await ElMessageBox.confirm(`确定提交 ${certItems.value.length} 条证书进行审核吗？`, '提交确认')
  submitLoading.value = true
  try {
    const certificates = certItems.value.map(item => ({
      cert_type_id: selectedCertType.value?.id,
      cert_no: item.cert_no.trim(),
      product_name: item.product_name.trim(),
      batch_no: item.batch_no?.trim() || '',
      cert_image: item.cert_image || '',
      issue_date: item.issue_date || '',
      expiry_date: item.expiry_date || '',
      core_field_values: item.core_field_values || {}
    }))

    const res: any = await api.post('/cert-submissions', { certificates })
    ElMessage.success(res.msg || '提交成功')

    // 提交审核
    const submissionId = res.data?.id
    if (submissionId) {
      await api.post(`/cert-submissions/${submissionId}/submit`)
      ElMessage.success('已提交审核')
    }
    router.push('/supplier/submissions')
  } catch (e: any) {
    // error handled by interceptor
  } finally {
    submitLoading.value = false
  }
}
</script>
