<template>
  <div>
    <h2 style="margin-bottom: 20px;">工作台</h2>
    <el-row :gutter="20">
      <el-col :span="4">
        <el-card shadow="hover">
          <el-statistic title="企业总数" :value="stats.enterprises" />
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <el-statistic title="合格证总数" :value="stats.certificates" />
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <el-statistic title="待审批合格证" :value="stats.pending_certs" />
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <el-statistic title="基地总数" :value="stats.farms" />
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <el-statistic title="待审核批次" :value="stats.pending_submissions" />
        </el-card>
      </el-col>
      <el-col :span="4">
        <el-card shadow="hover">
          <el-statistic title="待审批企业证件" :value="stats.pending_enterprise_certs" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 过期预警 -->
    <el-card style="margin-top: 20px;" :body-style="{ padding: '0' }">
      <template #header>
        <div style="display: flex; align-items: center; justify-content: space-between;">
          <span><el-icon style="color: #E6A23C; margin-right: 6px;"><Warning /></el-icon>过期预警</span>
          <el-tag v-if="expiryList.length > 0" type="danger" size="small">{{ expiryList.length }} 项</el-tag>
        </div>
      </template>
      <el-table :data="expiryList" stripe style="width: 100%;" empty-text="暂无过期预警" :show-header="expiryList.length > 0">
        <el-table-column prop="kind_label" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="kindTagType(row.kind)" size="small">
              {{ row.kind_label || row.kind }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="enterprise_name" label="所属企业/基地" />
        <el-table-column prop="expire_date" label="过期日期" width="130" />
        <el-table-column prop="days_left" label="剩余天数" width="110">
          <template #default="{ row }">
            <el-tag :type="row.days_left <= 7 ? 'danger' : row.days_left <= 15 ? 'warning' : 'info'" size="small">
              {{ row.days_left }} 天
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card style="margin-top: 20px;">
      <template #header>最近待审批合格证</template>
      <el-table :data="recentPending" stripe style="width: 100%;">
        <el-table-column prop="cert_no" label="合格证编号" />
        <el-table-column prop="product_name" label="产品名称" />
        <el-table-column prop="enterprise_name" label="所属企业" />
        <el-table-column prop="created_at" label="创建时间" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/api'
import { Warning } from '@element-plus/icons-vue'

const stats = ref({ enterprises: 0, certificates: 0, pending_certs: 0, farms: 0, pending_submissions: 0, pending_enterprise_certs: 0 })
const recentPending = ref<any[]>([])
const expiryList = ref<any[]>([])

function kindTagType(kind: string) {
  return { certificate: 'primary', enterprise_field: 'warning', enterprise_cert: 'success', withdrawal: 'danger' }[kind] || 'info'
}

onMounted(async () => {
  try {
    const [statsRes, pendRes, expiryRes]: any[] = await Promise.all([
      api.get('/dashboard/stats'),
      api.get('/certificates', { params: { status: 'pending', per_page: 5 } }),
      api.get('/dashboard/expiry'),
    ])
    stats.value = statsRes.data
    recentPending.value = pendRes.data.items
    expiryList.value = expiryRes.data.items || []
  } catch (e) {}
})
</script>
