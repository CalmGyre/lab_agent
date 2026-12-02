<template>
  <div class="workspace">
    <aside class="sidebar">
      <router-link class="brand" to="/manager/home">
        <span class="brand-mark">
          <img src="@/assets/imgs/logo.png" alt="LabFlow" />
        </span>
        <span class="brand-text">
          <strong>LabFlow <span class="brand-badge">LIMS</span></strong>
          <small>智能实验室预约与调度平台</small>
        </span>
      </router-link>

      <el-menu router :default-active="route.path" class="workspace-menu">
        <div class="nav-group-label">OVERVIEW <span>总览</span></div>
        <el-menu-item index="/manager/home">
          <el-icon><Odometer /></el-icon>
          <span>预约工作台</span>
        </el-menu-item>

        <div class="nav-group-label">RESERVATION <span>预约服务</span></div>
        <el-menu-item v-if="userInfo?.role === 'student'" index="/manager/lablist">
          <el-icon><OfficeBuilding /></el-icon>
          <span>实验室预约大厅</span>
        </el-menu-item>
        <el-menu-item v-if="userInfo?.role === 'student'" index="/manager/my-reservation">
          <el-icon><Calendar /></el-icon>
          <span>我的预约记录</span>
        </el-menu-item>
        <el-menu-item v-if="userInfo?.role === 'admin'" index="/manager/audit-reservation">
          <el-icon><DocumentChecked /></el-icon>
          <span>预约审核管理</span>
        </el-menu-item>

        <template v-if="userInfo?.role === 'admin'">
          <div class="nav-group-label">RESOURCES <span>资源维护</span></div>
          <el-menu-item index="/manager/lab">
            <el-icon><OfficeBuilding /></el-icon>
            <span>实验室管理</span>
          </el-menu-item>
          <el-menu-item index="/manager/equipment">
            <el-icon><Cpu /></el-icon>
            <span>仪器设备管理</span>
          </el-menu-item>
          <el-menu-item index="/manager/user">
            <el-icon><User /></el-icon>
            <span>人员与权限</span>
          </el-menu-item>
          <el-menu-item index="/manager/knowledge-base">
            <el-icon><FolderOpened /></el-icon>
            <span>规章知识库</span>
          </el-menu-item>
        </template>

        <div class="nav-group-label">INTELLIGENCE <span>智能辅助</span></div>
        <el-menu-item index="/manager/ai-chat">
          <el-icon><ChatDotRound /></el-icon>
          <span>AI 预约助手</span>
        </el-menu-item>
      </el-menu>

      <div class="sidebar-status">
        <span class="status-pulse"></span>
        <div>
          <strong>预约调度服务运行中</strong>
          <small>支持实验室与精密仪器在线申请</small>
        </div>
      </div>
    </aside>

    <div class="workspace-body">
      <header class="topbar">
        <div class="topbar-left">
          <span class="topbar-kicker">
            LAB RESERVATION / {{ userInfo?.role === 'admin' ? 'ADMIN CONSOLE' : 'RESEARCHER PORTAL' }}
          </span>
          <div class="topbar-title">{{ pageTitle }}</div>
        </div>

        <div class="topbar-right">
          <div class="topbar-clock mono">
            <span class="topbar-clock-dot"></span>
            <span>{{ todayLabel }}</span>
          </div>

          <el-dropdown @command="handleCommand" trigger="click">
            <button class="account-trigger" type="button" aria-label="账户菜单">
              <img v-if="userInfo?.avatar" :src="userInfo.avatar" alt="" />
              <span v-else class="account-avatar">
                {{ (userInfo?.name || userInfo?.username || 'U').slice(0, 1) }}
              </span>
              <span class="account-name">
                <strong>{{ userInfo?.name || userInfo?.username || '用户' }}</strong>
                <small>{{ userInfo?.role === 'admin' ? '实验室管理员' : '实验预约人' }}</small>
              </span>
              <el-icon><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">个人信息</el-dropdown-item>
                <el-dropdown-item command="password">修改密码</el-dropdown-item>
                <el-dropdown-item divided command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="workspace-main">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { logout } from '@/utils/auth'
import {
  Odometer,
  Cpu,
  User,
  OfficeBuilding,
  Calendar,
  DocumentChecked,
  FolderOpened,
  ChatDotRound,
  ArrowDown
} from '@element-plus/icons-vue'
import { useRouter, useRoute } from 'vue-router'
import { computed } from 'vue'
import { useUser } from '@/utils/user'

const router = useRouter()
const route = useRoute()

const pageTitle = computed(
  () =>
    ({
      '/manager/home': '预约工作台',
      '/manager/lablist': '实验室预约大厅',
      '/manager/lab': '实验室管理',
      '/manager/equipment': '仪器设备管理',
      '/manager/user': '人员与权限管理',
      '/manager/my-reservation': '我的预约记录',
      '/manager/audit-reservation': '预约审核管理',
      '/manager/knowledge-base': '规章知识库管理',
      '/manager/ai-chat': 'AI 预约助手',
      '/manager/profile': '个人信息',
      '/manager/password': '修改密码',
      '/manager/lab-equipment': '实验室详情与仪器预约'
    })[route.path] || '预约工作台'
)

const todayLabel = computed(() => {
  const now = new Date()
  const y = now.getFullYear()
  const m = String(now.getMonth() + 1).padStart(2, '0')
  const d = String(now.getDate()).padStart(2, '0')
  const weeks = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return `${y}-${m}-${d} ${weeks[now.getDay()]}`
})

const { userInfo } = useUser()

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/manager/profile')
  } else if (command === 'password') {
    router.push('/manager/password')
  } else if (command === 'logout') {
    logout()
    router.push('/login')
  }
}
</script>
