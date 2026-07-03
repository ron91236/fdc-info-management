<template>
  <div class="core-fields-form">
    <el-form-item
      v-for="field in fields"
      :key="field.key"
      :label="field.label"
      :required="field.required"
    >
      <el-date-picker
        v-if="field.type === 'date'"
        v-model="values[field.key]"
        type="date"
        value-format="YYYY-MM-DD"
        :placeholder="'选择' + field.label"
        style="width: 100%;"
        @update:model-value="emitUpdate"
      />
      <el-input
        v-else
        v-model="values[field.key]"
        :placeholder="'请输入' + field.label"
        @update:model-value="emitUpdate"
      />
    </el-form-item>
  </div>
</template>

<script setup lang="ts">
import { watch, ref } from 'vue'

const props = defineProps<{
  fields: { key: string; label: string; type: string; required?: boolean }[]
  modelValue: Record<string, any>
}>()
const emit = defineEmits(['update:modelValue'])

const values = ref<Record<string, any>>({})

watch(() => props.modelValue, (val) => {
  values.value = { ...val }
}, { immediate: true, deep: true })

function emitUpdate() {
  emit('update:modelValue', { ...values.value })
}
</script>
