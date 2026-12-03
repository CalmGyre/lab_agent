<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-card-header">
          <div>
            <span class="section-index">MY RESERVATIONS / 预约记录</span>
            <div class="page-card-title" style="margin-top: 4px">
              <h2>我的预约记录</h2>
              <span class="count-pill">{{ total }} 条</span>
            </div>
            <p class="page-card-subtitle">实时追踪您的实验室与仪器预约审批状态，待审核记录支持随时撤销。</p>
          </div>
          <el-button type="primary" :icon="Calendar" @click="$router.push('/manager/lablist')">
            新增预约
          </el-button>
        </div>
      </template>

      <div class="toolbar-bar">
        <div class="filter-tabs" role="tablist" aria-label="按预约状态筛选">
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
        <el-button :icon="Refresh" @click="load" :loading="loading">刷新</el-button>
      </div>

      <el-table :data="tableData" style="width: 100%" v-loading="loading">
        <el-table-column prop="lab_name" label="实验室" min-width="150" />
        <el-table-column label="预约类型" width="110">
          <template #default="{ row }">
            <el-tag :type="row.type === '实验室' ? 'success' : 'primary'">{{ row.type }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="预约仪器" min-width="140">
          <template #default="{ row }">
            {{ row.equipment_name || '整间场地' }}
          </template>
        </el-table-column>
        <el-table-column label="预约日期与时段" min-width="200">
          <template #default="{ row }">
            <span class="time-badge">{{ row.date }} · {{ row.start_time }} - {{ row.end_time }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="remark" label="实验用途 / 备注" min-width="160">
          <template #default="{ row }">
            {{ row.remark || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="审核状态" width="105">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.status === 0" type="danger" text bg @click="handleCancel(row)">
              取消预约
            </el-button>
            <span v-else style="color: var(--lab-text-muted); font-size: 12px">-</span>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="暂无预约记录" :image-size="72" />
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
import { cancelReservationApi, getReservationPageList } from '@/api/reservation'
import { ref, reactive, onMounted } from 'vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { Calendar, Refresh } from '@element-plus/icons-vue'

const statusTabs = [
  { label: '全部记录', value: null },
  { label: '待审核', value: 0 },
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
  status: null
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

const handleCancel = (row) => {
  ElMessageBox.confirm(`确认取消 [${row.lab_name}] 在 ${row.date} 的预约申请？`, '取消预约', {
    type: 'warning',
    confirmButtonText: '确认取消',
    cancelButtonText: '暂不取消'
  })
    .then(async () => {
      const res = await cancelReservationApi(row.id)
      if (res.code === 200) {
        ElMessage.success('预约已取消')
        load()
      }
    })
    .catch(() => {})
}

onMounted(() => {
  load()
})
</script>
