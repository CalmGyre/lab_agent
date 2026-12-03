<template>
  <div class="dashboard">
    <section class="lab-hero">
      <div class="lab-hero-copy">
        <div class="hero-eyebrow">
          <span class="hero-eyebrow-dot"></span>
          {{ heroEyebrow }}
        </div>
        <h1>{{ greetingText }}，{{ userInfo?.name || userInfo?.username || '用户' }}</h1>
        <p v-if="userInfo?.role === 'admin'">
          总览全校开放实验室、精密仪器、三类人员实体账号与 AI 规章知识库，统一分配实验室负责教师并监督全部预约审批。
        </p>
        <p v-else-if="userInfo?.role === 'teacher'">
          集中管理您所负责的实验室开放状态、仪器设备台账与学生预约申请，保障分管实验室安全高效运转。
        </p>
        <p v-else>
          随时查看开放实验室状态、仪器设备台账与可预约时段，支持在线提交预约或通过 AI 预约助手一句话完成申请。
        </p>
        <div class="hero-actions">
          <el-button
            v-if="userInfo?.role === 'admin' || userInfo?.role === 'teacher'"
            class="hero-btn-primary"
            type="primary"
            :icon="DocumentChecked"
            @click="$router.push('/manager/audit-reservation')"
          >
            {{ userInfo?.role === 'teacher' ? '审批本室预约' : '处理待审预约' }}
          </el-button>
          <el-button
            v-else
            class="hero-btn-primary"
            type="primary"
            :icon="Calendar"
            @click="$router.push('/manager/lablist')"
          >
            立即预约实验室
          </el-button>
          <el-button
            class="hero-btn-ghost"
            :icon="ChatDotRound"
            @click="$router.push('/manager/ai-chat')"
          >
            AI 预约助手
          </el-button>
        </div>
      </div>

      <div class="hero-telemetry">
        <div class="telemetry-header">
          <span>LAB TELEMETRY / 实时概览</span>
          <span class="telemetry-live">● SERVICE ONLINE</span>
        </div>
        <div class="telemetry-rows">
          <div class="telemetry-row">
            <span>{{ userInfo?.role === 'teacher' ? '我负责的实验室' : '当前开放实验室' }}</span>
            <strong>{{ openLabTotal }} 间</strong>
          </div>
          <div class="telemetry-row">
            <span>{{ userInfo?.role === 'teacher' ? '本室在库仪器' : '在库仪器设备' }}</span>
            <strong>{{ equipmentTotal }} 台/套</strong>
          </div>
          <div class="telemetry-row">
            <span>{{ pendingLabel }}</span>
            <strong>{{ pendingTotal }} 条</strong>
          </div>
          <div class="telemetry-row">
            <span>AI 智能预约引擎</span>
            <strong style="color: #6ee7b7">READY</strong>
          </div>
        </div>
      </div>
    </section>

    <div class="section-heading">
      <div>
        <span class="section-index">01 / RESOURCE METRICS</span>
        <h2>{{ userInfo?.role === 'teacher' ? '分管实验室运行指标' : '实验室运行指标' }}</h2>
      </div>
      <span>实时同步预约与设备台账</span>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">{{ userInfo?.role === 'teacher' ? '我管理的实验室' : '开放中实验室' }}</span>
          <span class="kpi-icon blue"><el-icon><OfficeBuilding /></el-icon></span>
        </div>
        <div class="kpi-value">{{ openLabTotal }}<small>间</small></div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">{{ userInfo?.role === 'teacher' ? '本室仪器设备' : '可预约仪器设备' }}</span>
          <span class="kpi-icon cyan"><el-icon><Cpu /></el-icon></span>
        </div>
        <div class="kpi-value">{{ equipmentTotal }}<small>种/项</small></div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">{{ pendingLabel }}</span>
          <span class="kpi-icon amber"><el-icon><Clock /></el-icon></span>
        </div>
        <div class="kpi-value">{{ pendingTotal }}<small>条待处理</small></div>
      </div>

      <div class="kpi-card">
        <div class="kpi-top">
          <span class="kpi-label">{{ totalResLabel }}</span>
          <span class="kpi-icon green"><el-icon><Tickets /></el-icon></span>
        </div>
        <div class="kpi-value">{{ reservationTotal }}<small>条记录</small></div>
      </div>
    </div>

    <div class="dashboard-split">
      <section class="panel-card">
        <div class="panel-card-head">
          <div>
            <span class="section-index">02 / RECENT SCHEDULE</span>
            <h3 style="margin-top: 3px">{{ recentTitle }}</h3>
          </div>
          <el-button
            type="primary"
            link
            @click="
              $router.push(
                userInfo?.role === 'student' ? '/manager/my-reservation' : '/manager/audit-reservation'
              )
            "
          >
            查看全部 →
          </el-button>
        </div>
        <div class="panel-card-body">
          <el-table :data="recentReservations" v-loading="recentLoading" style="width: 100%">
            <el-table-column prop="lab_name" label="实验室" min-width="130" />
            <el-table-column label="预约类型" width="96">
              <template #default="{ row }">
                <el-tag size="small" :type="row.type === '实验室' ? 'success' : 'primary'">
                  {{ row.type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="预约时段" min-width="170">
              <template #default="{ row }">
                <span class="time-badge">{{ row.date }} {{ row.start_time }}-{{ row.end_time }}</span>
              </template>
            </el-table-column>
            <el-table-column
              v-if="userInfo?.role !== 'student'"
              prop="student_name"
              label="预约学生"
              width="95"
            />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag size="small" :type="statusType(row.status)">
                  {{ statusText(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <template #empty>
              <el-empty description="暂无预约动态" :image-size="64" />
            </template>
          </el-table>
        </div>
      </section>

      <section class="panel-card">
        <div class="panel-card-head">
          <div>
            <span class="section-index">03 / QUICK ACCESS</span>
            <h3 style="margin-top: 3px">快捷操作入口</h3>
          </div>
        </div>
        <div class="panel-card-body">
          <div class="shortcut-grid">
            <button
              v-for="item in shortcuts"
              :key="item.path"
              class="shortcut-item"
              type="button"
              @click="$router.push(item.path)"
            >
              <span class="shortcut-icon">
                <el-icon><component :is="item.icon" /></el-icon>
              </span>
              <span class="shortcut-content">
                <strong>{{ item.label }}</strong>
                <small>{{ item.desc }}</small>
              </span>
              <span class="shortcut-arrow">→</span>
            </button>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  OfficeBuilding,
  Cpu,
  Clock,
  Tickets,
  Calendar,
  DocumentChecked,
  ChatDotRound,
  User,
  FolderOpened
} from '@element-plus/icons-vue'
import { useUser } from '@/utils/user'
import { getLabPageList } from '@/api/lab'
import { getEquipmentPageList } from '@/api/equipment'
import { getReservationPageList } from '@/api/reservation'

const { userInfo } = useUser()

const openLabTotal = ref('-')
const equipmentTotal = ref('-')
const reservationTotal = ref('-')
const pendingTotal = ref('-')
const recentReservations = ref([])
const recentLoading = ref(false)

const heroEyebrow = computed(() => {
  const map = {
    admin: 'ADMIN GLOBAL CONSOLE',
    teacher: 'TEACHER LAB MANAGEMENT',
    student: 'STUDENT RESERVATION HUB'
  }
  return map[userInfo.value?.role] || 'LABORATORY RESERVATION HUB'
})

const pendingLabel = computed(() => {
  if (userInfo.value?.role === 'admin') return '全校待审预约'
  if (userInfo.value?.role === 'teacher') return '本室待审预约'
  return '我的待审预约'
})

const totalResLabel = computed(() => {
  if (userInfo.value?.role === 'admin') return '全校累计预约'
  if (userInfo.value?.role === 'teacher') return '本室累计预约'
  return '我的预约总数'
})

const recentTitle = computed(() => {
  if (userInfo.value?.role === 'admin') return '全校最新预约申请动态'
  if (userInfo.value?.role === 'teacher') return '分管实验室最新预约申请'
  return '我的近期预约记录'
})

const greetingText = computed(() => {
  const hour = new Date().getHours()
  if (hour < 12) return '上午好'
  if (hour < 18) return '下午好'
  return '晚上好'
})

const statusType = (status) => ({ 0: 'warning', 1: 'success', 2: 'danger', 3: 'info' })[status] || 'info'
const statusText = (status) => ({ 0: '待审核', 1: '已通过', 2: '已拒绝', 3: '已取消' })[status] || '-'

const shortcuts = computed(() => {
  if (userInfo.value?.role === 'admin') {
    return [
      {
        label: '预约审核管理',
        desc: '全局审批所有实验室与仪器预约申请',
        path: '/manager/audit-reservation',
        icon: DocumentChecked
      },
      {
        label: '实验室管理与教师分配',
        desc: '维护全校实验室并为每间实验室指定负责教师',
        path: '/manager/lab',
        icon: OfficeBuilding
      },
      {
        label: '仪器设备管理',
        desc: '全局维护设备规格、数量与维修状态',
        path: '/manager/equipment',
        icon: Cpu
      },
      {
        label: '三角色账号管理',
        desc: '独立管理学生表、教师表与管理员表',
        path: '/manager/user',
        icon: User
      },
      {
        label: '规章知识库',
        desc: '上传实验室安全规范供 AI 检索',
        path: '/manager/knowledge-base',
        icon: FolderOpened
      }
    ]
  }
  if (userInfo.value?.role === 'teacher') {
    return [
      {
        label: '本室预约审核',
        desc: '审批您所负责实验室的学生预约申请',
        path: '/manager/audit-reservation',
        icon: DocumentChecked
      },
      {
        label: '我管理的实验室',
        desc: '维护分管实验室开放时段、容量与开关状态',
        path: '/manager/lab',
        icon: OfficeBuilding
      },
      {
        label: '本室仪器设备',
        desc: '登记、更新和报修您负责实验室下的仪器',
        path: '/manager/equipment',
        icon: Cpu
      },
      {
        label: '规章知识库',
        desc: '上传分管实验室安全规范与操作文档供 AI 检索',
        path: '/manager/knowledge-base',
        icon: FolderOpened
      },
      {
        label: 'AI 预约助手',
        desc: '查询实验室规章、开放情况与近期预约',
        path: '/manager/ai-chat',
        icon: ChatDotRound
      }
    ]
  }
  return [
    {
      label: '实验室预约大厅',
      desc: '浏览开放实验室与可预约仪器台账',
      path: '/manager/lablist',
      icon: OfficeBuilding
    },
    {
      label: '我的预约记录',
      desc: '查看审批进度或取消待审预约',
      path: '/manager/my-reservation',
      icon: Calendar
    },
    {
      label: 'AI 预约助手',
      desc: '自然语言查询规章、空余时段并代为提交',
      path: '/manager/ai-chat',
      icon: ChatDotRound
    }
  ]
})

onMounted(async () => {
  recentLoading.value = true
  const isTeacher = userInfo.value?.role === 'teacher'
  const labQuery = isTeacher
    ? { page: 1, page_size: 1, mine: true }
    : { page: 1, page_size: 1, status: 1 }
  const equipQuery = isTeacher ? { page: 1, page_size: 1, mine: true } : { page: 1, page_size: 1 }

  await Promise.allSettled([
    getLabPageList(labQuery).then((res) => {
      if (res.code === 200) openLabTotal.value = res.data?.total ?? 0
    }),
    getEquipmentPageList(equipQuery).then((res) => {
      if (res.code === 200) equipmentTotal.value = res.data?.total ?? 0
    }),
    getReservationPageList({ page: 1, page_size: 1, status: 0 }).then((res) => {
      if (res.code === 200) pendingTotal.value = res.data?.total ?? 0
    }),
    getReservationPageList({ page: 1, page_size: 5 }).then((res) => {
      if (res.code === 200) {
        reservationTotal.value = res.data?.total ?? 0
        recentReservations.value = res.data?.list || []
      }
    })
  ])
  recentLoading.value = false
})
</script>
