<template>
  <div>
    <h2 style="margin-bottom: 20px;">工作台</h2>
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card shadow="hover">
          <el-statistic title="我的合格证" :value="stats.certificates" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <el-statistic title="待审批" :value="stats.pending" />
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover">
          <el-statistic title="我的基地" :value="stats.farms" />
        </el-card>
      </el-col>
    </el-row>
    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="12">
        <el-card>
          <template #header>最近合格证</template>
          <el-table :data="recentCerts" stripe>
            <el-table-column prop="cert_no" label="编号" />
            <el-table-column prop="product_name" label="产品" />
            <el-table-column prop="status" label="状态">
              <template #default="{ row }">
                <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>企业信息</template>
          <el-descriptions :column="1" border v-if="enterprise">
            <el-descriptions-item label="企业名称">{{ enterprise.name }}</el-descriptions-item>
            <el-descriptions-item label="营业执照号">{{ enterprise.license_no }}</el-descriptions-item>
            <el-descriptions-item label="联系人">{{ enterprise.contact_person }}</el-descriptions-item>
            <el-descriptions-item label="电话">{{ enterprise.phone }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '@/api'

const stats = ref({ certificates: 0, pending: 0, farms: 0 })
const recentCerts = ref<any[]>([])
const enterprise = ref<any>(null)

function statusLabel(s: string) {
  return { draft: '草稿', pending: '待审批', approved: '已通过', rejected: '已驳回' }[s] || s
}
function statusType(s: string) {
  return { draft: 'info', pending: 'warning', approved: 'success', rejected: 'danger' }[s] || 'info'
}

onMounted(async () => {
  try {
    const [certRes, pendRes, farmRes, entRes]: any[] = await Promise.all([
      api.get('/certificates', { params: { per_page: 5 } }),
      api.get('/certificates', { params: { status: 'pending', per_page: 1 } }),
      api.get('/farms', { params: { per_page: 1 } }),
      api.get('/enterprises', { params: { per_page: 1 } }),
    ])
    stats.value = { certificates: certRes.data.total, pending: pendRes.data.total, farms: farmRes.data.total }
    recentCerts.value = certRes.data.items
    if (entRes.data.items?.length) enterprise.value = entRes.data.items[0]
  } catch (e) {}
})
</script>
