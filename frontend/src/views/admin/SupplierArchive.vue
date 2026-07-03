<template>
  <div>
    <el-page-header @back="router.push('/admin/enterprises')" title="返回企业列表" style="margin-bottom: 20px;">
      <template #content>
        <span>{{ enterprise?.name }} - 供应商档案</span>
      </template>
    </el-page-header>

    <el-row :gutter="20">
      <el-col :span="10">
        <el-card>
          <template #header><span>企业信息</span></template>
          <el-descriptions :column="1" border>
            <el-descriptions-item label="企业名称">{{ enterprise?.name }}</el-descriptions-item>
            <el-descriptions-item label="营业执照号">{{ enterprise?.license_no }}</el-descriptions-item>
            <el-descriptions-item label="企业类型">{{ enterprise?.type_label }}</el-descriptions-item>
            <el-descriptions-item label="供应商类别">{{ enterprise?.supplier_category_label || '未设置' }}</el-descriptions-item>
            <el-descriptions-item label="供应商子类">{{ enterprise?.supplier_subcategory_label || '未设置' }}</el-descriptions-item>
            <el-descriptions-item label="联系人">{{ enterprise?.contact_person }}</el-descriptions-item>
            <el-descriptions-item label="电话">{{ enterprise?.phone }}</el-descriptions-item>
            <el-descriptions-item label="地址">{{ enterprise?.address }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      <el-col :span="14">
        <el-card>
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span>档案完整度</span>
              <el-progress :percentage="archiveStatus.completeness || 0" :status="archiveStatus.completeness === 100 ? 'success' : ''" style="width: 150px;" />
            </div>
          </template>
          <el-table :data="archiveStatus.certs || []" stripe>
            <el-table-column prop="cert_type_name" label="证件类型" min-width="160" />
            <el-table-column prop="is_required" label="必须" width="70" align="center">
              <template #default="{ row }">
                <el-tag v-if="row.is_required" type="danger" size="small">是</el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="120">
              <template #default="{ row }">
                <el-button v-if="row.enterprise_cert?.status === 'pending'" size="small" type="success" @click="handleApprove(row.enterprise_cert)">通过</el-button>
                <el-button v-if="row.enterprise_cert" size="small" @click="viewCert(row.enterprise_cert)">查看</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <!-- 查看详情弹窗 -->
    <el-dialog v-model="detailVisible" title="证件详情" width="500px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="证件类型">{{ detailCert?.cert_type_name }}</el-descriptions-item>
        <el-descriptions-item label="证件编号">{{ detailCert?.cert_no }}</el-descriptions-item>
        <el-descriptions-item label="签发日期">{{ detailCert?.issue_date }}</el-descriptions-item>
        <el-descriptions-item label="有效期至">{{ detailCert?.expiry_date }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="statusType(detailCert?.status)">{{ statusLabel(detailCert?.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item v-if="detailCert?.cert_image" label="证件图片">
          <el-image :src="detailCert.cert_image" style="width: 100px; height: 100px; border-radius: 4px;" fit="cover" :preview-src-list="[detailCert.cert_image]" />
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const router = useRouter()
const enterpriseId = Number(route.params.id)

const enterprise = ref<any>(null)
const archiveStatus = ref<any>({})
const detailVisible = ref(false)
const detailCert = ref<any>(null)

function statusLabel(s: string) {
  return { missing: '未提交', pending: '待审批', approved: '已通过', rejected: '已驳回', expired: '已过期' }[s] || s
}
function statusType(s: string) {
  return { missing: 'info', pending: 'warning', approved: 'success', rejected: 'danger', expired: 'danger' }[s] || 'info'
}

async function loadData() {
  try {
    const res: any = await api.get(`/enterprises/${enterpriseId}`)
    enterprise.value = res.data
    const statusRes: any = await api.get(`/enterprises/${enterpriseId}/archive-status`)
    archiveStatus.value = statusRes.data
  } catch (e) {}
}

async function handleApprove(cert: any) {
  await ElMessageBox.confirm('确定通过该证件吗？', '审批确认')
  await api.post(`/enterprise-certs/${cert.id}/approve`)
  ElMessage.success('审批通过')
  loadData()
}

function viewCert(cert: any) {
  detailCert.value = cert
  detailVisible.value = true
}

onMounted(loadData)
</script>
