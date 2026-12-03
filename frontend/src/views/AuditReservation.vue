<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-card-header">
          <div>
            <span class="section-index">
              {{ isTeacher ? 'MY LAB AUDIT / 本室预约审批' : 'RESERVATION AUDIT / 全局预约审批' }}
            </span>
            <div class="page-card-title" style="margin-top: 4px">
              <h2>{{ isTeacher ? '本室预约审核' : '预约审核管理' }}</h2>
              <span class="count-pill">{{ total }} 条</span>
            </div>
            <p class="page-card-subtitle">
              {{
                isTeacher
                  ? '审核学生向您所负责实验室及仪器提交的预约申请。'
                  : '全局审核全校所有实验室与仪器预约申请，避免时段冲突并保障设备安全使用。'
              }}
            </p>
          </div>
          <el-button :icon="Refresh" @click="load" :loading="loading">刷新列表</el-button>
        </div>
      </template>

      <div class="toolbar-bar">
        <div class="filter-tabs" role="tablist" aria-label="按审核状态筛选">
          <button
            v-for="tab in statusTabs"
            :key="String(tab.value)"
            type="button"
            class="filter-tab"
            :class="{ active: params.status === tab.value }"
            @click="selectStatus(tab.value)"
          >
            {{ tab.label }}
          </button>
        </div>
      </div>

      <el-table :data="tableData" style="width: 100%" v-loading="loading">
        <el-table-column prop="lab_name" label="实验室" min-width="140" />
        <el-table-column label="预约类型" width="105">
          <template #default="{ row }">
            <el-tag :type="row.type === '实验室' ? 'success' : 'primary'">{{ row.type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="预约仪器" min-width="130">
          <template #default="{ row }">
            {{ row.equipment_name || '整间场地' }}
          </template>
        </el-table-column>
        <el-table-column label="预约日期与时段" min-width="200">
          <template #default="{ row }">
            <span class="time-badge">{{ row.date }} · {{ row.start_time }} - {{ row.end_time }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="student_name" label="预约学生" width="105" />
        <el-table-column prop="remark" label="实验用途 / 备注" min-width="150">
          <template #default="{ row }">
            {{ row.remark || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="审核状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="审批操作" width="160" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 0">
              <el-button type="success" text bg @click="handleAudit(row, 1)">通过</el-button>
              <el-button type="danger" text bg @click="handleAudit(row, 2)">拒绝</el-button>
            </template>
            <span v-else style="color: var(--lab-text-muted); font-size: 12px">已处理</span>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="当前筛选条件下暂无预约记录" :image-size="72" />
        </template>
      </el-table>

      <div class="table-footer">
        <el-pagination
          v-model:current-page="params.page"
          v-model:page-size="params.page_size"
          :total="total"
          background
          layout="total, prev, pager, next"
          @current-change="load"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { auditReservationApi, getReservationPageList } from '@/api/reservation'
import { useUser } from '@/utils/user'
import { computed, ref, reactive, onMounted } from 'vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { Refresh } from '@element-plus/icons-vue'

const { userInfo } = useUser()
const isTeacher = computed(() => userInfo.value?.role === 'teacher')

const statusTabs = [
  { label: '待审核', value: 0 },
  { label: '全部记录', value: null },
  { label: '已通过', value: 1 },
  { label: '已拒绝', value: 2 },
  { label: '已取消', value: 3 }
]

const statusType = (status) => ({ 0: 'warning', 1: 'success', 2: 'danger', 3: 'info' })[status] || 'info'
const statusText = (status) => ({ 0: '待审核', 1: '已通过', 2: '已拒绝', 3: '已取消' })[status] || '-'

const loading = ref(false)
const tableData = ref([])
const params = reactive({
  page: 1,
  page_size: 10,
  status: 0
})
const total = ref(0)

const load = async () => {
  loading.value = true
  try {
    const res = await getReservationPageList({
      page: params.page,
      page_size: params.page_size,
      status: params.status === null ? undefined : params.status
    })
    if (res.code === 200) {
      tableData.value = res.data?.list || []
      total.value = res.data?.total || 0
    }
  } finally {
    loading.value = false
  }
}

const selectStatus = (val) => {
  params.status = val
  params.page = 1
  load()
}

const handleAudit = (row, status) => {
  const action = status === 1 ? '通过' : '拒绝'
  ElMessageBox.confirm(
    `确认${action} [${row.student_name || row.user_name}] 对 [${row.lab_name}] 的预约申请？`,
    '审核确认',
    {
      type: status === 1 ? 'success' : 'warning',
      confirmButtonText: `确认${action}`,
      cancelButtonText: '取消'
    }
  )
    .then(async () => {
      const res = await auditReservationApi(row.id, status)
      if (res.code === 200) {
        ElMessage.success(`已${action}该预约申请`)
        load()
      }
    })
    .catch(() => {})
}

onMounted(() => {
  load()
})
</script>
