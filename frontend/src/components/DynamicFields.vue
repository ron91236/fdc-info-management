<template>
  <div class="dynamic-fields">
    <el-form-item
      v-for="field in templates"
      :key="field.id"
      :label="field.field_name"
      :required="field.required"
    >
      <!-- 文本 -->
      <el-input
        v-if="field.field_type === 'text'"
        v-model="modelValue[field.id]"
        :placeholder="'请输入' + field.field_name"
        @update:model-value="emitUpdate"
      />

      <!-- 数字 -->
      <el-input-number
        v-else-if="field.field_type === 'number'"
        v-model="modelValue[field.id]"
        :placeholder="'请输入' + field.field_name"
        style="width: 100%;"
        @update:model-value="emitUpdate"
      />

      <!-- 日期 -->
      <el-date-picker
        v-else-if="field.field_type === 'date'"
        v-model="modelValue[field.id]"
        type="date"
        value-format="YYYY-MM-DD"
        :placeholder="'选择' + field.field_name"
        style="width: 100%;"
        @update:model-value="emitUpdate"
      />

      <!-- 单选 -->
      <el-select
        v-else-if="field.field_type === 'select'"
        v-model="modelValue[field.id]"
        :placeholder="'选择' + field.field_name"
        style="width: 100%;"
        @update:model-value="emitUpdate"
      >
        <el-option
          v-for="opt in (field.options || [])"
          :key="opt"
          :label="opt"
          :value="opt"
        />
      </el-select>

      <!-- 多选 -->
      <el-select
        v-else-if="field.field_type === 'multi_select'"
        v-model="modelValue[field.id]"
        multiple
        :placeholder="'选择' + field.field_name"
        style="width: 100%;"
        @update:model-value="emitUpdate"
      >
        <el-option
          v-for="opt in (field.options || [])"
          :key="opt"
          :label="opt"
          :value="opt"
        />
      </el-select>

      <!-- 图片上传 -->
      <el-upload
        v-else-if="field.field_type === 'image'"
        :action="uploadUrl"
        :headers="uploadHeaders"
        list-type="picture-card"
        :file-list="getFileList(field.id)"
        :on-success="(res) => handleImageSuccess(field.id, res)"
        :on-remove="(file) => handleImageRemove(field.id, file)"
        accept="image/*"
        name="file"
      >
        <el-icon><Plus /></el-icon>
      </el-upload>
    </el-form-item>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Plus } from '@element-plus/icons-vue'

const props = defineProps<{
  templates: any[]
  modelValue: Record<string, any>
}>()

const emit = defineEmits(['update:modelValue'])

const uploadUrl = '/api/farms/upload-image'
const uploadHeaders = computed(() => ({
  Authorization: `Bearer ${localStorage.getItem('token')}`
}))

function emitUpdate() {
  emit('update:modelValue', { ...props.modelValue })
}

function getFileList(fieldId: number) {
  const images = props.modelValue[fieldId] || []
  return images.map((url: string, i: number) => ({ name: `img_${i}`, url }))
}

function handleImageSuccess(fieldId: number, response: any) {
  if (response.data?.url) {
    const current = props.modelValue[fieldId] || []
    const updated = { ...props.modelValue, [fieldId]: [...current, response.data.url] }
    emit('update:modelValue', updated)
  }
}

function handleImageRemove(fieldId: number, file: any) {
  const url = file.response?.data?.url || file.url
  const current = props.modelValue[fieldId] || []
  const updated = { ...props.modelValue, [fieldId]: current.filter((u: string) => u !== url) }
  emit('update:modelValue', updated)
}
</script>
