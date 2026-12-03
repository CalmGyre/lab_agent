import { createRouter, createWebHistory } from 'vue-router'
import { getToken, getUserInfo } from '@/utils/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/manager/home' },
    {
      path: '/manager',
      name: 'Layout',
      component: () => import('@/layouts/Layout.vue'),
      children: [
        {
          path: 'home',
          name: 'Home',
          component: () => import('@/views/Home.vue'),
          meta: { roles: ['student', 'teacher', 'admin'] }
        },
        {
          path: 'lab',
          name: 'Lab',
          component: () => import('@/views/Lab.vue'),
          meta: { roles: ['admin', 'teacher'] }
        },
        {
          path: 'profile',
          name: 'Profile',
          component: () => import('@/views/Profile.vue'),
          meta: { roles: ['student', 'teacher', 'admin'] }
        },
        {
          path: 'password',
          name: 'Password',
          component: () => import('@/views/Password.vue'),
          meta: { roles: ['student', 'teacher', 'admin'] }
        },
        {
          path: 'user',
          name: 'User',
          component: () => import('@/views/User.vue'),
          meta: { roles: ['admin'] }
        },
        {
          path: 'equipment',
          name: 'Equipment',
          component: () => import('@/views/Equipment.vue'),
          meta: { roles: ['admin', 'teacher'] }
        },
        {
          path: 'lablist',
          name: 'LabList',
          component: () => import('@/views/LabList.vue'),
          meta: { roles: ['student'] }
        },
        {
          path: 'lab-equipment',
          name: 'LabEquipment',
          component: () => import('@/views/LabEquipment.vue'),
          meta: { roles: ['student'] }
        },
        {
          path: 'my-reservation',
          name: 'MyReservation',
          component: () => import('@/views/MyReservation.vue'),
          meta: { roles: ['student'] }
        },
        {
          path: 'audit-reservation',
          name: 'AuditReservation',
          component: () => import('@/views/AuditReservation.vue'),
          meta: { roles: ['admin', 'teacher'] }
        },
        {
          path: 'knowledge-base',
          name: 'KnowledgeBase',
          component: () => import('@/views/KnowledgeBase.vue'),
          meta: { roles: ['admin', 'teacher'] }
        },
        {
          path: 'ai-chat',
          name: 'AIChat',
          component: () => import('@/views/AIChat.vue'),
          meta: { roles: ['student', 'teacher', 'admin'] }
        }
      ]
    },
    { path: '/login', name: 'Login', component: () => import('@/views/Login.vue') },
    { path: '/register', name: 'Register', component: () => import('@/views/Register.vue') }
  ]
})

// 路由守卫：校验登录态与三角色页面访问权限
router.beforeEach((to) => {
  const token = getToken()
  if (to.path === '/login' || to.path === '/register') {
    return true
  }
  if (!token) {
    return '/login'
  }
  const allowedRoles = to.meta?.roles
  if (allowedRoles) {
    const user = getUserInfo()
    if (!user?.role || !allowedRoles.includes(user.role)) {
      return '/manager/home'
    }
  }
  return true
})

export default router
