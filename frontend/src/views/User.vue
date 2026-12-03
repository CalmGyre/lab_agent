<template>
  <div>
    <el-card>
      <template #header>
        <div class="page-card-header">
          <div>
            <span class="section-index">ENTITY ACCOUNTS / 三角色独立实体表管理</span>
            <div class="page-card-title" style="margin-top: 4px">
              <h2>三角色账号管理</h2>
              <span class="count-pill">{{ total }} 人</span>
            </div>
            <p class="page-card-subtitle">
              独立维护学生实体表（students）、教师实体表（teachers）与管理员实体表（admins）。
            </p>
          </div>
          <el-button type="primary" :icon="Plus" @click="handleCreate">
            新增{{ activeRoleLabel }}
          </el-button>
        </div>
      </template>

      <div class="toolbar-bar">
        <div class="filter-tabs" role="tablist" aria-label="切换实体表">
          <button
            v-for="tab in roleTabs"
            :key="tab.value"
            type="button"
            class="filter-tab"
            :class="{ active: params.role === tab.value }"
            @click="switchRole(tab.value)"
          >
            {{ tab.label }}
          </button>
        </div>

        <div class="toolbar-filters">
          <el-input
            placeholder="输入账号或姓名查询"
            v-model="params.keywords"
            style="width: 240px"
            clearable
            :prefix-icon="Search"
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          />
          <el-button type="primary" :icon="Search" @click="handleSearch">查询</el-button>
        </div>
      </div>

      <el-table :data="tableData" style="width: 100%" v-loading="loading">
        <el-table-column prop="username" label="账号" min-width="110">
          <template #default="{ row }">
            <span class="mono">{{ row.username }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="姓名" min-width="100" />
        <el-table-column prop="avatar" label="头像" width="76">
          <template #default="{ row }">
            <div style="min-height: 44px; display: flex; align-items: center">
              <img
                v-if="row.avatar"
                style="display: block; width: 38px; height: 38px; border-radius: 50%; object-fit: cover"
                :src="row.avatar"
                alt=""
              />
              <span v-else class="account-avatar" style="width: 36px; height: 36px">
                {{ (row.name || row.username || 'U').slice(0, 1) }}
              </span>
            </div>
          </template>
        </el-table-column>

        <!-- 学生表特有列 -->
        <el-table-column v-if="params.role === 'student'" label="学号" min-width="120">
          <template #default="{ row }">
            <span class="mono">{{ row.student_no || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column v-if="params.role === 'student'" label="专业班级" min-width="130">
          <template #default="{ row }">{{ row.major || '-' }}</template>
        </el-table-column>

        <!-- 教师表特有列 -->
        <el-table-column v-if="params.role === 'teacher'" label="工号 / 职称" min-width="140">
          <template #default="{ row }">
            <span class="mono">{{ row.teacher_no || '-' }}</span>
            <span v-if="row.title" style="margin-left: 6px; color: var(--lab-text-muted)">
              {{ row.title }}
            </span>
          </template>
        </el-table-column>
        <el-table-column v-if="params.role === 'teacher'" label="所属学院" min-width="130">
          <template #default="{ row }">{{ row.department || '-' }}</template>
        </el-table-column>
        <el-table-column v-if="params.role === 'teacher'" label="负责实验室" width="105">
          <template #default="{ row }">
            <el-tag size="small" type="warning">{{ row.managed_lab_count ?? 0 }} 间</el-tag>
          </template>
        </el-table-column>

        <!-- 管理员表特有列 -->
        <el-table-column v-if="params.role === 'admin'" label="所属部门" min-width="140">
          <template #default="{ row }">{{ row.department || '-' }}</template>
        </el-table-column>

        <el-table-column prop="email" label="邮箱" min-width="150">
          <template #default="{ row }">{{ row.email || '-' }}</template>
        </el-table-column>
        <el-table-column prop="phone" label="手机号" width="125">
          <template #default="{ row }">
            <span class="mono">{{ row.phone || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'">
              {{ row.status === 1 ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text bg @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" text bg @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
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

    <el-dialog
      v-model="dialogVisible"
      :title="form.id ? `编辑${activeRoleLabel}` : `新增${activeRoleLabel}`"
      width="480px"
    >
      <el-form
        ref="formRef"
        :rules="rules"
        :model="form"
        label-width="84px"
        style="width: 100%; padding-right: 16px; padding-top: 16px"
      >
        <el-form-item label="所属实体" prop="role">
          <el-select v-model="form.role" :disabled="!!form.id" style="width: 100%">
            <el-option label="学生（students 表）" value="student" />
            <el-option label="教师（teachers 表）" value="teacher" />
            <el-option label="管理员（admins 表）" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item label="账号" prop="username">
          <el-input :disabled="!!form.id" v-model="form.username" placeholder="请输入登录账号" />
        </el-form-item>
        <el-form-item v-if="!form.id" label="初始密码" prop="password">
          <el-input
            type="password"
            show-password
            v-model="form.password"
            placeholder="请输入初始密码（至少 3 位）"
          />
        </el-form-item>
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" placeholder="请输入姓名" />
        </el-form-item>

        <!-- 学生扩展字段 -->
        <template v-if="form.role === 'student'">
          <el-form-item label="学号">
            <el-input v-model="form.student_no" placeholder="例如 202408130212" />
          </el-form-item>
          <el-form-item label="专业班级">
            <el-input v-model="form.major" placeholder="例如 软件工程 2402 班" />
          </el-form-item>
        </template>

        <!-- 教师扩展字段 -->
        <template v-if="form.role === 'teacher'">
          <el-form-item label="工号">
            <el-input v-model="form.teacher_no" placeholder="例如 T2024001" />
          </el-form-item>
          <el-form-item label="职称">
            <el-input v-model="form.title" placeholder="例如 副教授 / 实验师" />
          </el-form-item>
          <el-form-item label="所属学院">
            <el-input v-model="form.department" placeholder="例如 计算机与软件学院" />
          </el-form-item>
        </template>

        <!-- 管理员扩展字段 -->
        <template v-if="form.role === 'admin'">
          <el-form-item label="所属部门">
            <el-input v-model="form.department" placeholder="例如 实验室管理中心" />
          </el-form-item>
        </template>

        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="form.phone" placeholder="请输入手机号" />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">正常</el-radio>
            <el-radio :value="0">禁用</el-radio>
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
import { createUserApi, deleteUserApi, getUserPageList, updateUserApi } from '@/api/user'
import { computed, ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

const roleTabs = [
  { label: '学生 (Students)', value: 'student' },
  { label: '教师 (Teachers)', value: 'teacher' },
  { label: '管理员 (Admins)', value: 'admin' }
]

const params = reactive({
  role: 'student',
  page: 1,
  pageSize: 10,
  keywords: ''
})

const activeRoleLabel = computed(
  () => ({ student: '学生', teacher: '教师', admin: '管理员' })[params.role] || '账号'
)

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const dialogVisible = ref(false)
const formRef = ref()
const form = reactive({
  id: null,
  role: 'student',
  username: '',
  password: '',
  name: '',
  email: '',
  phone: '',
  avatar: '',
  status: 1,
  student_no: '',
  major: '',
  teacher_no: '',
  title: '',
  department: ''
})
const formLoading = ref(false)

const rules = {
  username: [
    { required: true, message: '请输入账号', trigger: 'blur' },
    { min: 2, max: 50, message: '账号长度为 2-50 位', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入初始密码', trigger: 'blur' },
    { min: 3, max: 50, message: '密码长度为 3-50 位', trigger: 'blur' }
  ],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  email: [{ type: 'email', message: '邮箱格式错误', trigger: 'blur' }],
  phone: [{ pattern: /^1[3-9]\d{9}$/, message: '手机号格式错误', trigger: 'blur' }]
}

const resetForm = (roleValue = params.role) => {
  Object.assign(form, {
    id: null,
    role: roleValue,
    username: '',
    password: '',
    name: '',
    email: '',
    phone: '',
    avatar: '',
    status: 1,
    student_no: '',
    major: '',
    teacher_no: '',
    title: '',
    department: ''
  })
}

const switchRole = (roleValue) => {
  if (params.role === roleValue) return
  params.role = roleValue
  params.page = 1
  load()
}

const handleCreate = () => {
  resetForm(params.role)
  dialogVisible.value = true
}

const handleEdit = (row) => {
  resetForm(row.role)
  Object.assign(form, {
    id: row.id,
    role: row.role,
    username: row.username,
    name: row.name,
    email: row.email || '',
    phone: row.phone || '',
    avatar: row.avatar || '',
    status: row.status,
    student_no: row.student_no || '',
    major: row.major || '',
    teacher_no: row.teacher_no || '',
    title: row.title || '',
    department: row.department || ''
  })
  dialogVisible.value = true
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确认删除 [${row.username}] ？`, '确认删除', { type: 'warning' })
    .then(async () => {
      const res = await deleteUserApi(row.role, row.id)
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
      email: form.email || null,
      phone: form.phone || null,
      avatar: form.avatar || null,
      status: form.status,
      student_no: form.student_no || null,
      major: form.major || null,
      teacher_no: form.teacher_no || null,
      title: form.title || null,
      department: form.department || null
    }
    const res = form.id
      ? await updateUserApi(form.role, form.id, payload)
      : await createUserApi({
          ...payload,
          role: form.role,
          username: form.username.trim(),
          password: form.password
        })
    if (res.code === 200) {
      dialogVisible.value = false
      ElMessage.success('操作成功')
      params.role = form.role
      load()
    }
  } finally {
    formLoading.value = false
  }
}

const load = async () => {
  loading.value = true
  try {
    const res = await getUserPageList({
      role: params.role,
      page: params.page,
      page_size: params.pageSize,
      keywords: params.keywords || undefined
    })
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
