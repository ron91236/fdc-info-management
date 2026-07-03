import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { public: true }
  },
  // ===== 管理员路由 =====
  {
    path: '/admin',
    component: () => import('@/components/AdminLayout.vue'),
    meta: { role: 'admin' },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      { path: 'dashboard', name: 'AdminDashboard', component: () => import('@/views/admin/Dashboard.vue') },
      { path: 'enterprises', name: 'AdminEnterprises', component: () => import('@/views/admin/EnterpriseList.vue') },
      { path: 'enterprises/:id/archive', name: 'AdminSupplierArchive', component: () => import('@/views/admin/SupplierArchive.vue') },
      { path: 'field-templates', name: 'AdminFieldTemplates', component: () => import('@/views/admin/FieldTemplateList.vue') },
      { path: 'certificates', name: 'AdminCertificates', component: () => import('@/views/admin/CertificateList.vue') },
      { path: 'cert-submissions', name: 'AdminCertSubmissions', component: () => import('@/views/admin/CertSubmissionList.vue') },
      { path: 'cert-submissions/:id', name: 'AdminCertSubmissionDetail', component: () => import('@/views/admin/CertSubmissionDetail.vue') },
      { path: 'farms', name: 'AdminFarms', component: () => import('@/views/admin/FarmList.vue') },
      { path: 'farms/:id/records', name: 'AdminFarmRecords', component: () => import('@/views/admin/FarmRecords.vue') },
    ]
  },
  // ===== 供应商路由 =====
  {
    path: '/supplier',
    component: () => import('@/components/SupplierLayout.vue'),
    meta: { role: 'supplier' },
    children: [
      { path: '', redirect: '/supplier/dashboard' },
      { path: 'dashboard', name: 'SupplierDashboard', component: () => import('@/views/supplier/Dashboard.vue') },
      { path: 'certificates', name: 'SupplierCertificates', component: () => import('@/views/supplier/MyCertificates.vue') },
      { path: 'cert-submit', name: 'SupplierCertSubmit', component: () => import('@/views/supplier/CertBatchSubmit.vue') },
      { path: 'submissions', name: 'SupplierSubmissions', component: () => import('@/views/supplier/MySubmissions.vue') },
      { path: 'archive', name: 'SupplierArchive', component: () => import('@/views/supplier/MyArchive.vue') },
      { path: 'farms', name: 'SupplierFarms', component: () => import('@/views/supplier/MyFarms.vue') },
      { path: 'farms/:id/records', name: 'SupplierFarmRecords', component: () => import('@/views/supplier/FarmRecords.vue') },
    ]
  },
  { path: '/', redirect: '/login' },
  { path: '/:pathMatch(.*)*', redirect: '/login' }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const user = JSON.parse(localStorage.getItem('user') || 'null')

  if (to.meta.public) {
    // 已登录用户访问登录页，跳转到对应首页
    if (token && user) {
      next(user.role === 'admin' ? '/admin/dashboard' : '/supplier/dashboard')
    } else {
      next()
    }
    return
  }

  if (!token || !user) {
    next('/login')
    return
  }

  // 角色校验
  const requiredRole = to.matched.find(r => r.meta.role)?.meta.role
  if (requiredRole && user.role !== requiredRole) {
    next(user.role === 'admin' ? '/admin/dashboard' : '/supplier/dashboard')
    return
  }

  next()
})

export default router
