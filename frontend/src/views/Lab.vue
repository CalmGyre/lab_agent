<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-card-header">
          <div>
            <span class="section-index">
              {{ isTeacher ? 'MY MANAGED LABS / 分管实验室' : 'LAB RESOURCES / 全局实验室管理' }}
            </span>
            <div class="page-card-title" style="margin-top: 4px">
              <h2>{{ isTeacher ? '我管理的实验室' : '实验室台账管理' }}</h2>
              <span class="count-pill">{{ total }} 间</span>
            </div>
            <p class="page-card-subtitle">
              {{
                isTeacher
                  ? '仅展示并允许维护由您负责的实验室开放时段、容纳人数与开关状态。'
                  : '全局维护各实验室空间位置、开放时段、预约状态，并指派负责教师。'
              }}
            </p>
          </div>
          <el-button v-if="isAdmin" type="primary" :icon="Plus" @click="handleCreate">
            新增实验室
          </el-button>
        </div>
      </template>

      <div class="toolbar-bar">
        <div class="toolbar-filters">
          <el-input
            placeholder="输入实验室名称或位置查询"
            v-model="params.keywords"
            style="width: 260px"
            clearable
            :prefix-icon="Search"
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          />
          <el-select
            v-model="params.status"
            placeholder="按开放状态筛选"
            style="width: 150px"
            clearable
            @change="handleSearch"
            @clear="handleSearch"
          >
            <el-option label="开放预约" :value="1" />
            <el-option label="已关闭" :value="0" />
          </el-select>
          <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
        </div>
      </div>

      <el-table :data="tableData" style="width: 100%" v-loading="loading">
        <el-table-column prop="name" label="实验室名称" min-width="150" />
        <el-table-column prop="img" label="封面" width="84">
          <template #default="{ row }">
            <div style="min-height: 50px; display: flex; align-items: center">
              <img
                v-if="row.img"
                style="display: block; width: 52px; height: 52px; border-radius: 8px; object-fit: cover; border: 1px solid var(--lab-border)"
                :src="row.img"
                alt=""
              />
              <span v-else style="color: var(--lab-text-muted); font-size: 12px">-</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="location" label="位置" min-width="120" />
        <el-table-column label="负责教师" width="120">
          <template #default="{ row }">
            <el-tag v-if="row.teacher_name" size="small" type="warning" effect="plain">
              {{ row.teacher_name }}
            </el-tag>
            <span v-else style="color: var(--lab-text-muted); font-size: 12px">未分配</span>
          </template>
        </el-table-column>
        <el-table-column prop="capacity" label="容纳人数" width="100">
          <template #default="{ row }">
            <span class="mono">{{ row.capacity }} 人</span>
          </template>
        </el-table-column>
        <el-table-column label="开放时段" width="150">
          <template #default="{ row }">
            <span class="time-badge">
              {{ row.open_time && row.close_time ? `${row.open_time} - ${row.close_time}` : '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="96">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'">
              {{ row.status === 1 ? '开放预约' : '已关闭' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" :width="isAdmin ? 160 : 100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text bg @click="handleEdit(row)">编辑</el-button>
            <el-button v-if="isAdmin" type="danger" text bg @click="handleDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
        <template #empty>
          <el-empty
            :description="isTeacher ? '暂未向您分配负责的实验室，请联系管理员分配' : '暂无实验室记录'"
            :image-size="72"
          />
        </template>
      </el-table>

      <div class="table-footer">
        <el-pagination
          v-model:current-page="params.page"
          v-model:page-size="params.pageSize"
          :total="total"
          background
          layout="total, prev, pager, next"
          @current-change="load"
        />
      </div>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑实验室' : '新增实验室'" width="520px">
      <el-form
        ref="formRef"
        :rules="rules"
        :model="form"
        label-width="90px"
        style="width: 100%; padding-right: 16px; padding-top: 16px"
      >
        <el-form-item label="封面">
          <el-upload
            :http-request="handleFileUpload"
            :show-file-list="false"
            accept="image/jpeg,image/png,image/gif,image/webp"
          >
            <img
              v-if="form.img"
              :src="form.img"
              style="width: 84px; height: 84px; border-radius: 8px; object-fit: cover; display: block; border: 1px solid var(--lab-border)"
            />
            <el-button v-else type="primary" plain>上传封面</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入实验室名称" />
        </el-form-item>
        <el-form-item label="位置">
          <el-input v-model="form.location" placeholder="例如：实验楼 B 栋 302" />
        </el-form-item>
        <el-form-item v-if="isAdmin" label="负责教师">
          <el-select
            v-model="form.teacher_id"
            placeholder="请选择负责教师（可留空）"
            clearable
            style="width: 100%"
          >
            <el-option
              v-for="t in teacherOptions"
              :key="t.id"
              :label="`${t.name}${t.department ? ' · ' + t.department : ''}`"
              :value="t.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="容纳人数" prop="capacity">
          <el-input-number v-model="form.capacity" :min="1" :max="500" />
        </el-form-item>
        <el-form-item label="开放时间">
          <el-time-picker
            v-model="form.open_time"
            format="HH:mm"
            value-format="HH:mm"
            placeholder="开始"
            style="width: 140px; margin-right: 8px"
          />
          <el-time-picker
            v-model="form.close_time"
            format="HH:mm"
            value-format="HH:mm"
            placeholder="结束"
            style="width: 140px"
          />
        </el-form-item>
        <el-form-item label="简介">
          <el-input
            v-model="form.description"
            type="textarea"
            :rows="3"
            placeholder="请输入实验室功能简介与注意事项"
          />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">开放预约</el-radio>
            <el-radio :value="0">关闭</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="formLoading" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { Search, Plus } from '@element-plus/icons-vue'
import { createLabApi, deleteLabApi, getLabPageList, updateLabApi } from '@/api/lab'
import { getTeacherOptionsApi } from '@/api/user'
import { uploadFileApi } from '@/api/file'
import { useUser } from '@/utils/user'
import { computed, ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const { userInfo } = useUser()
const isAdmin = computed(() => userInfo.value?.role === 'admin')
const isTeacher = computed(() => userInfo.value?.role === 'teacher')

const params = reactive({
  page: 1,
  pageSize: 10,
  keywords: '',
  status: null
})
const loading = ref(false)
const tableData = ref([])
const teacherOptions = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref()
const formLoading = ref(false)
const form = reactive({
  id: null,
  name: '',
  location: '',
  capacity: 20,
  open_time: '08:00',
  close_time: '18:00',
  description: '',
  img: '',
  status: 1,
  teacher_id: null
})

const rules = {
  name: [{ required: true, message: '请输入实验室名称', trigger: 'blur' }],
  capacity: [{ required: true, message: '请输入容纳人数', trigger: 'blur' }]
}

const resetForm = () => {
  Object.assign(form, {
    id: null,
    name: '',
    location: '',
    capacity: 20,
    open_time: '08:00',
    close_time: '18:00',
    description: '',
    img: '',
    status: 1,
    teacher_id: null
  })
}

const handleFileUpload = async ({ file }) => {
  const res = await uploadFileApi(file)
  if (res.code === 200) {
    form.img = res.data?.url
  }
}

const handleCreate = () => {
  resetForm()
  dialogVisible.value = true
}

const handleEdit = (row) => {
  resetForm()
  Object.assign(form, {
    id: row.id,
    name: row.name,
    location: row.location,
    capacity: row.capacity,
    open_time: row.open_time,
    close_time: row.close_time,
    description: row.description,
    img: row.img,
    status: row.status,
    teacher_id: row.teacher_id ?? null
  })
  dialogVisible.value = true
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确认删除实验室 [${row.name}] ？`, '确认删除', { type: 'warning' })
    .then(async () => {
      const res = await deleteLabApi(row.id)
      if (res.code === 200) {
        ElMessage.success('删除成功')
        load()
      }
    })
    .catch(() => {})
}

const handleSave = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  formLoading.value = true
  try {
    const payload = {
      name: form.name,
      location: form.location,
      capacity: form.capacity,
      open_time: form.open_time,
      close_time: form.close_time,
      description: form.description,
      img: form.img,
      status: form.status
    }
    if (isAdmin.value) {
      if (form.teacher_id) {
        payload.teacher_id = form.teacher_id
      } else if (form.id) {
        payload.clear_teacher = true
      }
    }
    const res = form.id ? await updateLabApi(form.id, payload) : await createLabApi(payload)
    if (res.code === 200) {
      dialogVisible.value = false
      ElMessage.success('操作成功')
      load()
    }
  } finally {
    formLoading.value = false
  }
}

const load = async () => {
  loading.value = true
  try {
    const query = {
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords || undefined,
      status: params.status === null || params.status === '' ? undefined : params.status,
      mine: isTeacher.value ? true : undefined
    }
    const res = await getLabPageList(query)
    if (res.code === 200) {
      tableData.value = res.data?.list || []
      total.value = res.data?.total || 0
    }
  } finally {
    loading.value = false
  }
}

const loadTeachers = async () => {
  if (!isAdmin.value) return
  const res = await getTeacherOptionsApi()
  if (res.code === 200) {
    teacherOptions.value = res.data || []
  }
}

const handleSearch = () => {
  params.page = 1
  load()
}

onMounted(() => {
  loadTeachers()
  load()
})
</script>
