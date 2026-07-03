<template>
  <div style="display: flex; gap: 10px;">
    <el-select v-model="selectedParent" placeholder="供应商大类" clearable style="flex: 1;" @change="onParentChange">
      <el-option v-for="p in parents" :key="p.parent_code" :label="p.parent_label" :value="p.parent_code" />
    </el-select>
    <el-select v-model="selectedCategory" placeholder="子类" clearable :disabled="!selectedParent" style="flex: 1;" @change="onCategoryChange">
      <el-option v-for="c in categories" :key="c.category_code" :label="c.category_label" :value="c.category_code" />
    </el-select>
    <el-select v-model="selectedType" placeholder="证件类型" clearable :disabled="!selectedCategory" style="flex: 1.5;" @change="onTypeChange">
      <el-option v-for="t in certTypes" :key="t.id" :label="t.type_name" :value="t.id" />
    </el-select>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import api from '@/api'

const props = defineProps<{
  modelValue?: { parent_code?: string; category_code?: string; cert_type_id?: number }
}>()
const emit = defineEmits(['update:modelValue', 'typeSelected'])

const parents = ref<any[]>([])
const categories = ref<any[]>([])
const certTypes = ref<any[]>([])
const selectedParent = ref('')
const selectedCategory = ref('')
const selectedType = ref<number | undefined>()

onMounted(async () => {
  const res: any = await api.get('/cert-categories')
  parents.value = res.data || []
  // 回填
  if (props.modelValue?.parent_code) {
    selectedParent.value = props.modelValue.parent_code
    await loadCategories(props.modelValue.parent_code)
  }
  if (props.modelValue?.category_code) {
    selectedCategory.value = props.modelValue.category_code
    await loadCertTypes(props.modelValue.category_code)
  }
  if (props.modelValue?.cert_type_id) {
    selectedType.value = props.modelValue.cert_type_id
  }
})

async function loadCategories(parentCode: string) {
  const p = parents.value.find((x: any) => x.parent_code === parentCode)
  categories.value = p?.children || []
}

async function loadCertTypes(categoryCode: string) {
  const res: any = await api.get('/cert-categories/types', { params: { category_code: categoryCode } })
  certTypes.value = res.data || []
}

async function onParentChange(val: string) {
  selectedCategory.value = ''
  selectedType.value = undefined
  certTypes.value = []
  if (val) await loadCategories(val)
  emitValue()
}

async function onCategoryChange(val: string) {
  selectedType.value = undefined
  certTypes.value = []
  if (val) await loadCertTypes(val)
  emitValue()
}

function onTypeChange(val: number) {
  emitValue()
  const selected = certTypes.value.find((t: any) => t.id === val)
  emit('typeSelected', selected)
}

function emitValue() {
  emit('update:modelValue', {
    parent_code: selectedParent.value,
    category_code: selectedCategory.value,
    cert_type_id: selectedType.value
  })
}
</script>
