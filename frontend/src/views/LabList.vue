<template>
  <div class="lab-hall">
    <el-card>
      <template #header>
        <div class="page-card-header">
          <div>
            <span class="section-index">LAB DIRECTORY / 实验室预约大厅</span>
            <div class="page-card-title" style="margin-top: 4px">
              <h2>开放实验室列表</h2>
              <span class="count-pill">{{ total }} 间</span>
            </div>
            <p class="page-card-subtitle">
              浏览各实验室容量、开放时段与配套仪器，支持整间场地预约或单台精密仪器预约。
            </p>
          </div>
          <div class="toolbar-filters">
            <el-input
              v-model="params.keywords"
              placeholder="搜索实验室名称或楼栋位置..."
              style="width: 240px"
              clearable
              :prefix-icon="Search"
              @keyup.enter="handleSearch"
              @clear="handleSearch"
            />
            <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
          </div>
        </div>
      </template>

      <div v-loading="loading" class="lab-grid-wrap">
        <el-empty v-if="!loading && !tableData.length" description="暂无符合条件的实验室" />

        <div v-else class="lab-card-grid">
          <article v-for="item in tableData" :key="item.id" class="lab-card">
            <div class="lab-cover">
              <img v-if="item.img" :src="item.img" :alt="item.name" />
              <div v-else class="lab-cover-placeholder">
                <el-icon><OfficeBuilding /></el-icon>
                <span class="mono">LAB-{{ String(item.id).padStart(2, '0') }}</span>
              </div>
              <span class="lab-code-tag mono">LAB-{{ String(item.id).padStart(2, '0') }}</span>
              <span class="lab-status-pill" :class="item.status === 0 ? 'closed' : 'open'">
                <i class="dot"></i>
                {{ item.status === 0 ? '暂停开放' : '开放预约' }}
              </span>
            </div>

            <div class="lab-card-body">
              <h3 class="lab-name" :title="item.name">{{ item.name }}</h3>
              <p class="lab-desc">
                {{ item.description || '支持教学实验与科研测试，预约前请确认开放时段与安全规章。' }}
              </p>

              <div class="lab-meta-list">
                <div class="lab-meta-item">
                  <el-icon><Location /></el-icon>
                  <span>{{ item.location || '位置待更新' }}</span>
                </div>
                <div class="lab-meta-item">
                  <el-icon><User /></el-icon>
                  <span>
                    可容纳 <strong class="mono">{{ item.capacity }}</strong> 人
                    <template v-if="item.teacher_name"> · 负责教师：{{ item.teacher_name }}</template>
                  </span>
                </div>
                <div class="lab-meta-item">
                  <el-icon><Clock /></el-icon>
                  <span class="mono">
                    {{ item.open_time && item.close_time ? `${item.open_time} - ${item.close_time}` : '全天可约' }}
                  </span>
                </div>
              </div>

              <div class="lab-card-actions">
                <el-button :icon="Cpu" @click="handleViewEquipment(item)">查看仪器</el-button>
                <el-button
                  type="primary"
                  :icon="Calendar"
                  :disabled="item.status === 0"
                  @click="handleReserve(item)"
                >
                  立即预约
                </el-button>
              </div>
            </div>
          </article>
        </div>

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
      </div>
    </el-card>

    <reserve-dialog
      v-model:visible="reserveVisible"
      :lab-id="currentLab?.id"
      :lab-name="currentLab?.name"
      :open-time="currentLab?.open_time"
      :close-time="currentLab?.close_time"
    />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { getLabPageList } from '@/api/lab'
import { Search, Location, User, Clock, Cpu, Calendar, OfficeBuilding } from '@element-plus/icons-vue'
import router from '@/router'
import ReserveDialog from '@/components/ReserveDialog.vue'

const reserveVisible = ref(false)
const currentLab = ref(null)

const params = reactive({
  page: 1,
  page_size: 12,
  keywords: ''
})
const loading = ref(false)
const tableData = ref([])
const total = ref(0)

const handleViewEquipment = (lab) => {
  router.push({ path: '/manager/lab-equipment', query: { lab_id: lab.id } })
}

const handleReserve = (lab) => {
  currentLab.value = lab
  reserveVisible.value = true
}

const load = async () => {
  loading.value = true
  try {
    const res = await getLabPageList(params)
    if (res.code === 200) {
      tableData.value = res.data?.list || []
      total.value = res.data?.total || 0
    }
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  params.page = 1
  load()
}

onMounted(() => {
  load()
})
</script>

<style scoped>
.lab-card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
  gap: 18px;
}

.lab-card {
  background: var(--lab-surface);
  border: 1px solid var(--lab-border);
  border-radius: 14px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}

.lab-card:hover {
  transform: translateY(-3px);
  border-color: #aac6f8;
  box-shadow: var(--lab-shadow-md);
}

.lab-cover {
  position: relative;
  height: 162px;
  background: #0f2942;
  overflow: hidden;
}

.lab-cover img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.35s ease;
}

.lab-card:hover .lab-cover img {
  transform: scale(1.03);
}

.lab-cover-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #8cb3d9;
  font-size: 30px;
  background:
    linear-gradient(rgba(148, 184, 226, 0.08) 1px, transparent 1px),
    linear-gradient(90deg, rgba(148, 184, 226, 0.08) 1px, transparent 1px),
    linear-gradient(135deg, #0b1f33 0%, #153555 100%);
  background-size: 20px 20px, 20px 20px, 100% 100%;
}

.lab-cover-placeholder span {
  font-size: 12px;
  letter-spacing: 0.14em;
  color: #b7d2ec;
}

.lab-code-tag {
  position: absolute;
  left: 12px;
  top: 12px;
  padding: 3px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  color: #e6f0fa;
  background: rgba(11, 31, 51, 0.72);
  backdrop-filter: blur(6px);
  border: 1px solid rgba(255, 255, 255, 0.16);
}

.lab-status-pill {
  position: absolute;
  right: 12px;
  top: 12px;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  backdrop-filter: blur(6px);
}

.lab-status-pill .dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.lab-status-pill.open {
  background: rgba(5, 150, 105, 0.9);
  color: #ffffff;
}

.lab-status-pill.open .dot {
  background: #a7f3d0;
}

.lab-status-pill.closed {
  background: rgba(220, 38, 38, 0.88);
  color: #ffffff;
}

.lab-status-pill.closed .dot {
  background: #fecaca;
}

.lab-card-body {
  padding: 16px 18px 18px;
  display: flex;
  flex-direction: column;
  flex: 1;
}

.lab-name {
  font-size: 16px;
  font-weight: 700;
  color: var(--lab-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.lab-desc {
  margin-top: 6px;
  font-size: 12.5px;
  line-height: 1.55;
  color: var(--lab-text-muted);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  min-height: 38px;
}

.lab-meta-list {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px solid #edf2f7;
  display: grid;
  gap: 7px;
}

.lab-meta-item {
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 12.5px;
  color: var(--lab-text-secondary);
}

.lab-meta-item .el-icon {
  color: var(--lab-primary);
  font-size: 14px;
  flex: none;
}

.lab-card-actions {
  margin-top: 16px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}

.lab-card-actions .el-button {
  margin-left: 0;
}
</style>
