<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-card-header">
          <div>
            <span class="section-index">LAB DETAIL &amp; INSTRUMENTS / 实验室与仪器台账</span>
            <div class="page-card-title" style="margin-top: 4px">
              <h2>{{ lab?.name || '实验室仪器列表' }}</h2>
              <el-tag v-if="lab" size="small" :type="lab.status === 0 ? 'danger' : 'success'">
                {{ lab.status === 0 ? '暂停开放' : '开放预约' }}
              </el-tag>
            </div>
          </div>
          <div class="toolbar-filters">
            <el-button :icon="ArrowLeft" @click="router.push('/manager/lablist')">返回预约大厅</el-button>
            <el-button
              type="primary"
              :icon="Calendar"
              :disabled="lab?.status === 0"
              @click="handleReserveLab"
            >
              预约整间实验室
            </el-button>
          </div>
        </div>
      </template>

      <div v-if="lab" class="lab-detail-banner">
        <div class="lab-detail-thumb">
          <img v-if="lab.img" :src="lab.img" :alt="lab.name" />
          <div v-else class="lab-detail-thumb-empty">
            <el-icon><OfficeBuilding /></el-icon>
          </div>
        </div>
        <div class="lab-detail-info">
          <p class="lab-detail-desc">
            {{ lab.description || '该实验室支持科研与课程实验预约，使用仪器前请查阅操作规范。' }}
          </p>
          <div class="lab-detail-chips">
            <span class="info-chip">
              <el-icon><Location /></el-icon>
              位置：{{ lab.location || '-' }}
            </span>
            <span class="info-chip">
              <el-icon><User /></el-icon>
              容量：<strong class="mono">{{ lab.capacity }}</strong> 人
            </span>
            <span class="info-chip">
              <el-icon><Clock /></el-icon>
              开放时段：
              <strong class="mono">
                {{ lab.open_time && lab.close_time ? `${lab.open_time} - ${lab.close_time}` : '-' }}
              </strong>
            </span>
          </div>
        </div>
      </div>

      <el-table :data="tableData" style="width: 100%" v-loading="loading">
        <el-table-column prop="img" label="仪器照片" width="100">
          <template #default="{ row }">
            <div class="equip-thumb-wrap">
              <el-image
                v-if="row.img"
                class="equip-thumb"
                :src="row.img"
                :preview-src-list="[row.img]"
                :preview-teleported="true"
                fit="cover"
              />
              <span v-else class="equip-thumb-empty"><el-icon><Cpu /></el-icon></span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="仪器名称" min-width="160">
          <template #default="{ row }">
            <div class="equip-name">{{ row.name }}</div>
            <div v-if="row.description" class="equip-sub">{{ row.description }}</div>
          </template>
        </el-table-column>
        <el-table-column prop="spec" label="型号规格" min-width="150">
          <template #default="{ row }">
            <span class="spec-badge">{{ row.spec || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="数量" width="90">
          <template #default="{ row }">
            <span class="mono">{{ row.quantity }} 台</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="运行状态" width="110">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'">
              {{ row.status === 1 ? '正常运行' : '维修停用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button
              :disabled="!row.status"
              type="primary"
              text
              bg
              @click="handleReserveEquipment(row)"
            >
              预约仪器
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty description="该实验室暂未登记独立仪器设备" :image-size="72" />
        </template>
      </el-table>

      <div class="table-footer">
        <el-pagination
          v-model:current-page="params.page"
          v-model:page-size="params.page_size"
          :total="total"
          background
          layout="total, prev, pager, next"
          @current-change="loadEquipment"
        />
      </div>
    </el-card>

    <reserve-dialog
      v-model:visible="reserveVisible"
      :lab-id="lab?.id"
      :lab-name="lab?.name"
      :equipment-id="currentEquipment?.id"
      :equipment-name="currentEquipment?.name"
      :open-time="lab?.open_time"
      :close-time="lab?.close_time"
    />
  </div>
</template>

<script setup>
import { getLab } from '@/api/lab'
import { ElMessage } from 'element-plus'
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getEquipmentPageList } from '@/api/equipment'
import { ArrowLeft, Calendar, Location, User, Clock, Cpu, OfficeBuilding } from '@element-plus/icons-vue'
import ReserveDialog from '@/components/ReserveDialog.vue'

const route = useRoute()
const router = useRouter()

const reserveVisible = ref(false)
const currentEquipment = ref(null)

const lab = ref(null)
const params = reactive({
  page: 1,
  page_size: 10,
  lab_id: Number(route.query.lab_id)
})
const loading = ref(false)
const tableData = ref([])
const total = ref(0)

const handleReserveLab = () => {
  currentEquipment.value = null
  reserveVisible.value = true
}

const handleReserveEquipment = (row) => {
  currentEquipment.value = row
  reserveVisible.value = true
}

const loadLab = async () => {
  if (!params.lab_id) {
    ElMessage.error('缺少实验室查询条件 [lab_id]')
    return
  }
  const res = await getLab(params.lab_id)
  if (res.code === 200) {
    lab.value = res.data
  }
}

const loadEquipment = async () => {
  loading.value = true
  try {
    const res = await getEquipmentPageList(params)
    if (res.code === 200) {
      tableData.value = res.data?.list || []
      total.value = res.data?.total || 0
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadLab()
  loadEquipment()
})
</script>

<style scoped>
.lab-detail-banner {
  display: flex;
  gap: 18px;
  align-items: center;
  padding: 16px 18px;
  margin-bottom: 20px;
  border-radius: 12px;
  background: var(--lab-surface-subtle);
  border: 1px solid var(--lab-border);
  flex-wrap: wrap;
}

.lab-detail-thumb {
  width: 112px;
  height: 78px;
  border-radius: 9px;
  overflow: hidden;
  flex: none;
  border: 1px solid var(--lab-border);
}

.lab-detail-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.lab-detail-thumb-empty {
  width: 100%;
  height: 100%;
  display: grid;
  place-items: center;
  background: #e9f0f8;
  color: var(--lab-primary);
  font-size: 24px;
}

.lab-detail-info {
  flex: 1;
  min-width: 240px;
}

.lab-detail-desc {
  font-size: 13.5px;
  line-height: 1.65;
  color: var(--lab-text-secondary);
  margin-bottom: 10px;
}

.lab-detail-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.info-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 7px;
  background: var(--lab-surface);
  border: 1px solid var(--lab-border);
  font-size: 12.5px;
  color: var(--lab-text-secondary);
}

.info-chip .el-icon {
  color: var(--lab-primary);
}

.equip-thumb-wrap {
  min-height: 50px;
  display: flex;
  align-items: center;
}

.equip-thumb {
  display: block;
  width: 50px;
  height: 50px;
  border-radius: 8px;
  border: 1px solid var(--lab-border);
}

.equip-thumb-empty {
  width: 50px;
  height: 50px;
  border-radius: 8px;
  background: #f1f5fb;
  border: 1px solid var(--lab-border);
  display: grid;
  place-items: center;
  color: var(--lab-text-muted);
  font-size: 18px;
}

.equip-name {
  font-weight: 600;
  color: var(--lab-text);
}

.equip-sub {
  font-size: 12px;
  color: var(--lab-text-muted);
  margin-top: 2px;
}
</style>
