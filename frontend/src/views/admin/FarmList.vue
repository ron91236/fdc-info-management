<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>基地管理</span>
          <div>
            <el-input v-model="keyword" placeholder="搜索基地名称" clearable style="width: 220px; margin-right: 10px;" @clear="loadData" @keyup.enter="loadData" />
            <el-button type="primary" @click="openDialog()">新增基地</el-button>
          </div>
        </div>
      </template>
      <el-table :data="list" stripe v-loading="loading">
        <el-table-column prop="name" label="基地名称" min-width="140" />
        <el-table-column prop="enterprise_name" label="所属企业" width="150" />
        <el-table-column prop="location" label="地址" min-width="140" />
        <el-table-column prop="area" label="面积(亩)" width="90" />
        <el-table-column prop="crop_type" label="种植品种" width="120" />
        <el-table-column prop="status" label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.status === 'active' ? 'success' : 'info'">{{ row.status === 'active' ? '正常' : '停用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="goRecords(row)">农事记录</el-button>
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

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑基地' : '新增基地'" width="520px">
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="90px">
        <el-form-item label="所属企业" prop="enterprise_id" v-if="!isEdit">
          <el-select v-model="form.enterprise_id" placeholder="选择企业" filterable style="width: 100%;">
            <el-option v-for="e in enterprises" :key="e.id" :label="e.name" :value="e.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="基地名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="地址">
          <el-input v-model="form.location" />
        </el-form-item>
        <el-form-item label="面积(亩)">
          <el-input-number v-model="form.area" :min="0" :precision="2" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="种植品种">
          <el-input v-model="form.crop_type" />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio label="active">正常</el-radio>
            <el-radio label="inactive">停用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitLoading" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'
import { ElMessage } from 'element-plus'

const router = useRouter()
const loading = ref(false)
const submitLoading = ref(false)
const list = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const perPage = 20
const keyword = ref('')
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref()
const enterprises = ref<any[]>([])

const form = reactive({ enterprise_id: null as number | null, name: '', location: '', area: 0, crop_type: '', status: 'active' })
const formRules = {
  name: [{ required: true, message: '请输入基地名称', trigger: 'blur' }],
  enterprise_id: [{ required: true, message: '请选择企业', trigger: 'change' }]
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/farms', { params: { page: page.value, per_page: perPage, keyword: keyword.value } })
    list.value = res.data.items
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

async function loadEnterprises() {
  const res: any = await api.get('/enterprises', { params: { per_page: 200 } })
  enterprises.value = res.data.items
}

function openDialog(row?: any) {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, { enterprise_id: null, name: '', location: '', area: 0, crop_type: '', status: 'active' })
  if (row) {
    Object.assign(form, { name: row.name, location: row.location || '', area: row.area || 0, crop_type: row.crop_type || '', status: row.status })
  }
  if (!isEdit.value) loadEnterprises()
  dialogVisible.value = true
}

async function handleSubmit() {
  await formRef.value?.validate()
  submitLoading.value = true
  try {
    if (isEdit.value) {
      await api.put(`/farms/${editId.value}`, form)
      ElMessage.success('更新成功')
    } else {
      await api.post('/farms', form)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    submitLoading.value = false
  }
}

async function handleDelete(id: number) {
  await api.delete(`/farms/${id}`)
  ElMessage.success('删除成功')
  loadData()
}

function goRecords(row: any) {
  router.push(`/admin/farms/${row.id}/records`)
}

onMounted(loadData)
</script>
