<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>企业管理</span>
          <div>
            <el-select v-model="typeFilter" placeholder="企业类型" clearable style="width: 120px; margin-right: 8px;" @change="loadData">
              <el-option label="种植" value="planting" />
              <el-option label="养殖" value="breeding" />
              <el-option label="加工" value="processing" />
            </el-select>
            <el-input v-model="keyword" placeholder="搜索企业名称/营业执照号" clearable style="width: 220px; margin-right: 8px;" @clear="loadData" @keyup.enter="loadData" />
            <el-button type="primary" @click="openDialog()">新增企业</el-button>
          </div>
        </div>
      </template>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="name" label="企业名称" min-width="140" />
        <el-table-column prop="type_label" label="类型" width="80" />
        <el-table-column prop="supplier_category_label" label="供应商类别" width="120">
          <template #default="{ row }">{{ row.supplier_category_label || '-' }}</template>
        </el-table-column>
        <el-table-column prop="supplier_subcategory_label" label="供应商子类" width="120">
          <template #default="{ row }">{{ row.supplier_subcategory_label || '-' }}</template>
        </el-table-column>
        <el-table-column prop="archive_status" label="档案状态" width="90">
          <template #default="{ row }">
            <el-tag v-if="row.archive_status === 'complete'" type="success" size="small">完整</el-tag>
            <el-tag v-else-if="row.archive_status === 'expired'" type="danger" size="small">已过期</el-tag>
            <el-tag v-else size="small">不完整</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="license_no" label="营业执照号" width="170" />
        <el-table-column prop="contact_person" label="联系人" width="90" />
        <el-table-column prop="phone" label="电话" width="120" />
        <el-table-column prop="status" label="状态" width="70">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'" size="small">{{ row.status === 'active' ? '正常' : '停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="router.push(`/admin/enterprises/${row.id}/archive`)">档案</el-button>
            <el-button size="small" @click="openDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除该企业吗？" @confirm="handleDelete(row.id)">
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
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑企业' : '新增企业'" width="600px" top="5vh">
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="100px" style="max-height: 70vh; overflow-y: auto; padding-right: 10px;">
        <el-form-item label="企业类型" prop="type">
          <el-select v-model="form.type" @change="onTypeChange" style="width: 100%;">
            <el-option label="种植" value="planting" />
            <el-option label="养殖" value="breeding" />
            <el-option label="加工" value="processing" />
          </el-select>
        </el-form-item>
        <el-form-item label="供应商类别">
          <el-select v-model="form.supplier_category" placeholder="选择供应商类别" clearable style="width: 100%;">
            <el-option label="食用农产品" value="agricultural" />
            <el-option label="预包装食品" value="prepackaged" />
          </el-select>
        </el-form-item>
        <el-form-item label="供应商子类" v-if="form.supplier_category">
          <el-select v-model="form.supplier_subcategory" placeholder="选择子类" clearable style="width: 100%;">
            <template v-if="form.supplier_category === 'agricultural'">
              <el-option label="畜禽肉类" value="livestock" />
              <el-option label="水产类" value="aquatic" />
              <el-option label="果蔬类" value="vegetable" />
              <el-option label="干调类" value="dried" />
            </template>
            <template v-else>
              <el-option label="食品生产类" value="production" />
              <el-option label="食品经营类" value="operation" />
            </template>
          </el-select>
        </el-form-item>
        <el-form-item label="企业名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="营业执照号" prop="license_no">
          <el-input v-model="form.license_no" />
        </el-form-item>
        <el-form-item label="联系人">
          <el-input v-model="form.contact_person" />
        </el-form-item>
        <el-form-item label="联系电话">
          <el-input v-model="form.phone" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.address" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio label="active">正常</el-radio>
            <el-radio label="inactive">停用</el-radio>
          </el-radio-group>
        </el-form-item>

        <!-- 动态自定义字段 -->
        <template v-if="currentTemplates.length > 0">
          <el-divider>{{ typeLabelMap[form.type] || '' }}类型专有字段</el-divider>
          <DynamicFields :templates="currentTemplates" v-model="customFieldValues" />
        </template>

        <template v-if="!isEdit">
          <el-divider>供应商账号（选填）</el-divider>
          <el-form-item label="登录用户名">
            <el-input v-model="form.username" placeholder="填写后自动创建供应商账号" />
          </el-form-item>
          <el-form-item label="登录密码">
            <el-input v-model="form.password" type="password" />
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'
import { ElMessage } from 'element-plus'
import DynamicFields from '@/components/DynamicFields.vue'

const router = useRouter()

const loading = ref(false)
const submitLoading = ref(false)
const list = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const perPage = 20
const keyword = ref('')
const typeFilter = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref()
const allTemplates = ref<any[]>([])
const customFieldValues = ref<Record<string, any>>({})

const typeLabelMap: Record<string, string> = { planting: '种植', breeding: '养殖', processing: '加工' }

const form = reactive({
  name: '', license_no: '', type: 'planting', supplier_category: '', supplier_subcategory: '',
  contact_person: '', phone: '', address: '', status: 'active', username: '', password: ''
})

const formRules = {
  name: [{ required: true, message: '请输入企业名称', trigger: 'blur' }],
  license_no: [{ required: true, message: '请输入营业执照号', trigger: 'blur' }],
  type: [{ required: true, message: '请选择企业类型', trigger: 'change' }]
}

const currentTemplates = computed(() => {
  return allTemplates.value.filter(t => t.enterprise_type === form.type)
})

async function loadData() {
  loading.value = true
  try {
    const params: any = { page: page.value, per_page: perPage, keyword: keyword.value }
    if (typeFilter.value) params.type = typeFilter.value
    const res: any = await api.get('/enterprises', { params })
    list.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

async function loadTemplates() {
  const res: any = await api.get('/field-templates')
  allTemplates.value = res.data
}

function onTypeChange() {
  // 切换类型时清空自定义字段值
  customFieldValues.value = {}
}

function openDialog(row?: any) {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, { name: '', license_no: '', type: 'planting', supplier_category: '', supplier_subcategory: '', contact_person: '', phone: '', address: '', status: 'active', username: '', password: '' })
  customFieldValues.value = {}

  if (row) {
    Object.assign(form, {
      name: row.name, license_no: row.license_no, type: row.type,
      supplier_category: row.supplier_category || '', supplier_subcategory: row.supplier_subcategory || '',
      contact_person: row.contact_person || '', phone: row.phone || '',
      address: row.address || '', status: row.status
    })
    // 回填自定义字段值
    if (row.custom_fields) {
      for (const cf of row.custom_fields) {
        customFieldValues.value[cf.field_template_id] = cf.value
      }
    }
  }
  loadTemplates()
  dialogVisible.value = true
}

async function handleSubmit() {
  await formRef.value?.validate()
  submitLoading.value = true
  try {
    // 组装自定义字段
    const custom_fields = Object.entries(customFieldValues.value).map(([templateId, value]) => ({
      field_template_id: Number(templateId),
      value
    }))

    const payload = { ...form, custom_fields }

    if (isEdit.value) {
      await api.put(`/enterprises/${editId.value}`, payload)
      ElMessage.success('更新成功')
    } else {
      await api.post('/enterprises', payload)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    submitLoading.value = false
  }
}

async function handleDelete(id: number) {
  await api.delete(`/enterprises/${id}`)
  ElMessage.success('删除成功')
  loadData()
}

onMounted(loadData)
</script>
