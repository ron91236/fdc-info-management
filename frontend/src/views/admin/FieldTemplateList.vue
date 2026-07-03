<template>
  <div>
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>字段模板管理</span>
          <el-button type="primary" @click="openDialog()">新增字段</el-button>
        </div>
      </template>

      <el-tabs v-model="activeType" @tab-change="loadData">
        <el-tab-pane label="种植" name="planting" />
        <el-tab-pane label="养殖" name="breeding" />
        <el-tab-pane label="加工" name="processing" />
      </el-tabs>

      <el-table :data="list" stripe v-loading="loading" row-key="id">
        <el-table-column prop="sort_order" label="排序" width="70" />
        <el-table-column prop="field_name" label="字段名称" min-width="120" />
        <el-table-column prop="field_key" label="字段标识" width="140" />
        <el-table-column prop="field_type" label="字段类型" width="100">
          <template #default="{ row }">
            {{ fieldTypeLabel(row.field_type) }}
          </template>
        </el-table-column>
        <el-table-column label="选项" width="160">
          <template #default="{ row }">
            <span v-if="row.options?.length">{{ row.options.join(', ') }}</span>
            <span v-else style="color: #999;">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="required" label="必填" width="60">
          <template #default="{ row }">
            <el-tag v-if="row.required" type="danger" size="small">是</el-tag>
            <span v-else style="color: #999;">否</span>
          </template>
        </el-table-column>
        <el-table-column label="过期字段" width="80">
          <template #default="{ row }">
            <el-tag v-if="row.is_expiry_field" type="warning" size="small">是</el-tag>
            <span v-else style="color: #999;">否</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除该字段吗？删除后关联数据也会被清除。" @confirm="handleDelete(row.id)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑字段' : '新增字段'" width="520px">
      <el-form :model="form" :rules="formRules" ref="formRef" label-width="100px">
        <el-form-item label="字段名称" prop="field_name">
          <el-input v-model="form.field_name" placeholder="如：种植面积、许可证号" />
        </el-form-item>
        <el-form-item label="字段标识" prop="field_key">
          <el-input v-model="form.field_key" placeholder="英文标识，如：area、license_no" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="字段类型" prop="field_type">
          <el-select v-model="form.field_type" style="width: 100%;" @change="onFieldTypeChange">
            <el-option label="文本" value="text" />
            <el-option label="数字" value="number" />
            <el-option label="日期" value="date" />
            <el-option label="单选" value="select" />
            <el-option label="多选" value="multi_select" />
            <el-option label="图片" value="image" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="form.field_type === 'select' || form.field_type === 'multi_select'" label="选项值">
          <el-select v-model="form.options" multiple filterable allow-create default-first-option placeholder="输入后回车添加选项" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="排序">
          <el-input-number v-model="form.sort_order" :min="0" :max="999" />
        </el-form-item>
        <el-form-item label="是否必填">
          <el-switch v-model="form.required" />
        </el-form-item>
        <el-form-item label="过期判断字段" v-if="form.field_type === 'date'">
          <el-switch v-model="form.is_expiry_field" />
          <div style="color: #999; font-size: 12px; margin-top: 4px;">开启后，系统会在该日期临近时发送过期提醒</div>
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
import api from '@/api'
import { ElMessage } from 'element-plus'

const loading = ref(false)
const submitLoading = ref(false)
const list = ref<any[]>([])
const activeType = ref('planting')
const dialogVisible = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref()

const form = reactive({
  field_name: '', field_key: '', field_type: 'text',
  options: [] as string[], required: false, sort_order: 0, is_expiry_field: false
})

const formRules = {
  field_name: [{ required: true, message: '请输入字段名称', trigger: 'blur' }],
  field_key: [{ required: true, message: '请输入字段标识', trigger: 'blur' }],
  field_type: [{ required: true, message: '请选择字段类型', trigger: 'change' }]
}

function fieldTypeLabel(t: string) {
  return { text: '文本', number: '数字', date: '日期', select: '单选', multi_select: '多选', image: '图片' }[t] || t
}

function onFieldTypeChange() {
  if (form.field_type !== 'date') {
    form.is_expiry_field = false
  }
  if (form.field_type !== 'select' && form.field_type !== 'multi_select') {
    form.options = []
  }
}

async function loadData() {
  loading.value = true
  try {
    const res: any = await api.get('/field-templates', { params: { type: activeType.value } })
    list.value = res.data
  } finally {
    loading.value = false
  }
}

function openDialog(row?: any) {
  isEdit.value = !!row
  editId.value = row?.id || null
  Object.assign(form, {
    field_name: '', field_key: '', field_type: 'text',
    options: [], required: false, sort_order: 0, is_expiry_field: false
  })
  if (row) {
    Object.assign(form, {
      field_name: row.field_name, field_key: row.field_key, field_type: row.field_type,
      options: row.options || [], required: row.required, sort_order: row.sort_order,
      is_expiry_field: row.is_expiry_field
    })
  }
  dialogVisible.value = true
}

async function handleSubmit() {
  await formRef.value?.validate()
  submitLoading.value = true
  try {
    const payload = { ...form, enterprise_type: activeType.value }
    if (isEdit.value) {
      await api.put(`/field-templates/${editId.value}`, payload)
      ElMessage.success('更新成功')
    } else {
      await api.post('/field-templates', payload)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    submitLoading.value = false
  }
}

async function handleDelete(id: number) {
  await api.delete(`/field-templates/${id}`)
  ElMessage.success('删除成功')
  loadData()
}

onMounted(loadData)
</script>
