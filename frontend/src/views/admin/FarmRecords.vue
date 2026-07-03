<template>
  <div>
    <el-page-header @back="router.back()" title="返回基地列表" style="margin-bottom: 20px;">
      <template #content>
        <span>{{ farmName }} - 农事记录</span>
      </template>
    </el-page-header>

    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>农事记录列表</span>
          <div>
            <el-radio-group v-model="filterType" size="small" @change="handleFilterChange" style="margin-right: 12px;">
              <el-radio-button label="">全部</el-radio-button>
              <el-radio-button label="general">一般记录</el-radio-button>
              <el-radio-button label="input">投入品使用</el-radio-button>
            </el-radio-group>
            <el-button type="primary" @click="openDialog()">新增记录</el-button>
          </div>
        </div>
      </template>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="title" label="标题" min-width="140" />
        <el-table-column label="类型" width="110">
          <template #default="{ row }">
            <el-tag :type="row.record_type === 'input' ? 'warning' : 'info'" size="small">
              {{ row.record_type === 'input' ? '投入品使用' : '一般记录' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="record_date" label="农事日期" width="120" />
        <el-table-column prop="content" label="内容" min-width="160" show-overflow-tooltip />
        <el-table-column prop="input_name" label="投入品名称" width="120" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.record_type === 'input'">{{ row.input_name || '-' }}</span>
            <span v-else style="color: #ccc;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="休药到期" width="110">
          <template #default="{ row }">
            <span v-if="row.withdrawal_end">{{ row.withdrawal_end }}</span>
            <span v-else style="color: #ccc;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="图片" width="80">
          <template #default="{ row }">
            <span v-if="row.images?.length">{{ row.images.length }}张</span>
            <span v-else style="color: #999;">无</span>
          </template>
        </el-table-column>
        <el-table-column prop="creator_name" label="录入人" width="90" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="viewDetail(row)">查看</el-button>
            <el-button size="small" @click="openDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除吗？" @confirm="handleDelete(row.id)">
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
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑农事记录' : '新增农事记录'" width="650px">
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="100px">
        <el-form-item label="记录类型">
          <el-radio-group v-model="form.record_type">
            <el-radio label="general">一般记录</el-radio>
            <el-radio label="input">投入品使用</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="标题" prop="title">
          <el-input v-model="form.title" />
        </el-form-item>
        <el-form-item label="农事日期" prop="record_date">
          <el-date-picker v-model="form.record_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="内容描述">
          <el-input v-model="form.content" type="textarea" :rows="4" placeholder="请输入农事记录内容" />
        </el-form-item>
        <el-form-item label="上传图片">
          <el-upload
            :action="uploadUrl"
            :headers="uploadHeaders"
            list-type="picture-card"
            :file-list="fileList"
            :on-success="handleUploadSuccess"
            :on-remove="handleUploadRemove"
            accept="image/*"
            name="file"
          >
            <el-icon><Plus /></el-icon>
          </el-upload>
        </el-form-item>

        <!-- 投入品使用字段 -->
        <template v-if="form.record_type === 'input'">
          <el-divider>投入品信息</el-divider>
          <el-form-item label="投入品名称" prop="input_name">
            <el-input v-model="form.input_name" placeholder="如：复合肥、吡虫啉" />
          </el-form-item>
          <el-form-item label="投入品类型" prop="input_type">
            <el-radio-group v-model="form.input_type">
              <el-radio label="fertilizer">施肥</el-radio>
              <el-radio label="pesticide">施药</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="使用量">
            <el-input v-model="form.usage_amount" placeholder="如：50kg/亩、200ml/亩" />
          </el-form-item>
          <el-form-item label="使用时间">
            <el-date-picker v-model="form.usage_time" type="date" value-format="YYYY-MM-DD" placeholder="选择使用日期" style="width: 100%;" />
          </el-form-item>
          <el-form-item label="休药期(天)">
            <el-input-number v-model="form.withdrawal_days" :min="0" :max="365" @change="calcWithdrawalEnd" />
          </el-form-item>
          <el-form-item label="休药到期日">
            <el-input :model-value="calcWithdrawalEndDisplay" disabled placeholder="自动计算" />
          </el-form-item>
          <el-form-item label="标签图片">
            <el-upload
              :action="uploadUrl"
              :headers="uploadHeaders"
              list-type="picture-card"
              :file-list="labelFileList"
              :on-success="handleLabelUploadSuccess"
              :on-remove="handleLabelUploadRemove"
              accept="image/*"
              name="file"
            >
              <el-icon><Plus /></el-icon>
            </el-upload>
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="农事记录详情" width="650px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="类型">
          <el-tag :type="detail?.record_type === 'input' ? 'warning' : 'info'" size="small">
            {{ detail?.record_type === 'input' ? '投入品使用' : '一般记录' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="标题">{{ detail?.title }}</el-descriptions-item>
        <el-descriptions-item label="日期">{{ detail?.record_date }}</el-descriptions-item>
        <el-descriptions-item label="内容">{{ detail?.content }}</el-descriptions-item>
        <el-descriptions-item label="录入人">{{ detail?.creator_name }}</el-descriptions-item>
        <el-descriptions-item label="图片">
          <div v-if="detail?.images?.length" style="display: flex; flex-wrap: wrap; gap: 8px;">
            <el-image v-for="(img, i) in detail.images" :key="i" :src="img" :preview-src-list="detail.images" style="width: 80px; height: 80px; border-radius: 4px;" fit="cover" />
          </div>
          <span v-else>无图片</span>
        </el-descriptions-item>
        <template v-if="detail?.record_type === 'input'">
          <el-descriptions-item label="投入品名称">{{ detail.input_name || '-' }}</el-descriptions-item>
          <el-descriptions-item label="投入品类型">{{ detail.input_type === 'fertilizer' ? '施肥' : detail.input_type === 'pesticide' ? '施药' : '-' }}</el-descriptions-item>
          <el-descriptions-item label="使用量">{{ detail.usage_amount || '-' }}</el-descriptions-item>
          <el-descriptions-item label="使用时间">{{ detail.usage_time || '-' }}</el-descriptions-item>
          <el-descriptions-item label="休药期">{{ detail.withdrawal_days ? detail.withdrawal_days + '天' : '-' }}</el-descriptions-item>
          <el-descriptions-item label="休药到期日">{{ detail.withdrawal_end || '-' }}</el-descriptions-item>
          <el-descriptions-item label="标签图片">
            <div v-if="detail?.label_images?.length" style="display: flex; flex-wrap: wrap; gap: 8px;">
              <el-image v-for="(img, i) in detail.label_images" :key="i" :src="img" :preview-src-list="detail.label_images" style="width: 80px; height: 80px; border-radius: 4px;" fit="cover" />
            </div>
            <span v-else>无</span>
          </el-descriptions-item>
        </template>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const farmId = computed(() => Number(route.params.id))
const farmName = ref('')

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

const uploadUrl = '/api/farms/upload-image'
const uploadHeaders = computed(() => ({ Authorization: `Bearer ${localStorage.getItem('token')}` }))
const fileList = ref<any[]>([])
const uploadedImages = ref<string[]>([])
const labelFileList = ref<any[]>([])
const uploadedLabelImages = ref<string[]>([])
const filterType = ref('')

const form = reactive({
  title: '', content: '', record_date: '',
  record_type: 'general' as string,
  input_name: '', input_type: '' as string,
  usage_amount: '', usage_time: '',
  withdrawal_days: null as number | null
})

const calcWithdrawalEndDisplay = computed(() => {
  if (form.usage_time && form.withdrawal_days) {
    const d = new Date(form.usage_time)
    d.setDate(d.getDate() + form.withdrawal_days)
    return d.toISOString().split('T')[0]
  }
  return ''
})

function calcWithdrawalEnd() { /* trigger computed */ }

const formRules = {
  title: [{ required: true, message: '请输入标题', trigger: 'blur' }],
  record_date: [{ required: true, message: '请选择日期', trigger: 'change' }],
  input_name: [{ required: true, message: '请输入投入品名称', trigger: 'blur' }],
  input_type: [{ required: true, message: '请选择投入品类型', trigger: 'change' }]
}

async function loadFarmInfo() {
  try {
    const res: any = await api.get(`/farms/${farmId.value}`)
    farmName.value = res.data.name
  } catch (e) {}
}

async function loadData() {
  loading.value = true
  try {
    const params: any = { page: page.value, per_page: perPage }
    if (filterType.value) params.record_type = filterType.value
    const res: any = await api.get(`/farms/${farmId.value}/records`, { params })
    list.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

function handleFilterChange() {
  page.value = 1
  loadData()
}

function openDialog(row?: any) {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    title: '', content: '', record_date: '',
    record_type: 'general', input_name: '', input_type: '',
    usage_amount: '', usage_time: '', withdrawal_days: null
  })
  uploadedImages.value = []
  fileList.value = []
  uploadedLabelImages.value = []
  labelFileList.value = []

  if (row) {
    Object.assign(form, {
      title: row.title, content: row.content || '', record_date: row.record_date,
      record_type: row.record_type || 'general',
      input_name: row.input_name || '', input_type: row.input_type || '',
      usage_amount: row.usage_amount || '', usage_time: row.usage_time || '',
      withdrawal_days: row.withdrawal_days || null
    })
    uploadedImages.value = [...(row.images || [])]
    fileList.value = row.images?.map((url: string, i: number) => ({ name: `image_${i}`, url })) || []
    uploadedLabelImages.value = [...(row.label_images || [])]
    labelFileList.value = row.label_images?.map((url: string, i: number) => ({ name: `label_${i}`, url })) || []
  }
  dialogVisible.value = true
}

function handleUploadSuccess(response: any, file: any) {
  if (response.data?.url) {
    uploadedImages.value.push(response.data.url)
  }
}

function handleUploadRemove(file: any) {
  const url = file.response?.data?.url || file.url
  uploadedImages.value = uploadedImages.value.filter(u => u !== url)
}

function handleLabelUploadSuccess(response: any) {
  if (response.data?.url) uploadedLabelImages.value.push(response.data.url)
}

function handleLabelUploadRemove(file: any) {
  const url = file.response?.data?.url || file.url
  uploadedLabelImages.value = uploadedLabelImages.value.filter(u => u !== url)
}

async function handleSubmit() {
  await formRef.value?.validate()
  submitLoading.value = true
  try {
    const payload: any = {
      ...form,
      images: uploadedImages.value,
      label_images: form.record_type === 'input' ? uploadedLabelImages.value : []
    }
    if (form.record_type !== 'input') {
      delete payload.input_name
      delete payload.input_type
      delete payload.usage_amount
      delete payload.usage_time
      delete payload.withdrawal_days
      delete payload.label_images
    }
    if (isEdit.value) {
      await api.put(`/farms/records/${editId.value}`, payload)
      ElMessage.success('更新成功')
    } else {
      await api.post(`/farms/${farmId.value}/records`, payload)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    submitLoading.value = false
  }
}

async function handleDelete(id: number) {
  await api.delete(`/farms/records/${id}`)
  ElMessage.success('删除成功')
  loadData()
}

function viewDetail(row: any) {
  detail.value = row
  detailVisible.value = true
}

onMounted(() => { loadFarmInfo(); loadData() })
</script>
