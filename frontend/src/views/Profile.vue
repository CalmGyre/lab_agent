<template>
  <div class="settings-page">
    <el-card>
      <template #header>
        <div class="page-card-header">
          <div>
            <span class="section-index">ACCOUNT PROFILE / 个人资料</span>
            <div class="page-card-title" style="margin-top: 4px">
              <h2>个人信息设置</h2>
            </div>
          </div>
        </div>
      </template>
      <el-form
        ref="formRef"
        :rules="rules"
        :model="form"
        label-width="84px"
        style="width: 100%; padding-right: 50px"
        v-loading="loading"
      >
        <el-form-item label="头像">
          <el-upload
            class="avatar-uploader"
            :http-request="handleFileUpload"
            :show-file-list="false"
            accept="image/jpeg,image/png,image/gif,image/webp"
            :before-upload="beforeAvatarUpload"
          >
            <img v-if="form.avatar" :src="form.avatar" class="avatar" />
            <el-icon v-else class="avatar-uploader-icon"><Plus /></el-icon>
          </el-upload>
        </el-form-item>
        <el-form-item label="账号">
          <el-input disabled v-model="form.username" />
        </el-form-item>
        <el-form-item label="登录身份">
          <el-input disabled :model-value="roleLabel" />
        </el-form-item>
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" placeholder="请输入姓名" />
        </el-form-item>

        <!-- 按身份显示专属字段 -->
        <template v-if="form.role === 'student'">
          <el-form-item label="学号">
            <el-input v-model="form.student_no" placeholder="请输入学号" />
          </el-form-item>
          <el-form-item label="专业班级">
            <el-input v-model="form.major" placeholder="例如 软件工程 2402 班" />
          </el-form-item>
        </template>
        <template v-if="form.role === 'teacher'">
          <el-form-item label="工号">
            <el-input v-model="form.teacher_no" placeholder="请输入工号" />
          </el-form-item>
          <el-form-item label="职称">
            <el-input v-model="form.title" placeholder="例如 副教授 / 实验师" />
          </el-form-item>
          <el-form-item label="所属学院">
            <el-input v-model="form.department" placeholder="请输入所属学院" />
          </el-form-item>
        </template>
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
        <el-form-item>
          <el-button type="primary" :loading="submitting" @click="handleSubmit">保存修改</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { getUserInfo, updateUserInfo } from '@/api/user'
import { uploadFileApi } from '@/api/file'
import { ref, reactive, onMounted, computed } from 'vue'
import { useUser } from '@/utils/user'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'

const { updateUser } = useUser()

const loading = ref(false)
const submitting = ref(false)
const formRef = ref()
const form = reactive({
  username: '',
  name: '',
  role: '',
  email: '',
  phone: '',
  avatar: '',
  student_no: '',
  major: '',
  teacher_no: '',
  title: '',
  department: ''
})

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  email: [{ type: 'email', message: '邮箱格式错误', trigger: 'blur' }],
  phone: [{ pattern: /^1[3-9]\d{9}$/, message: '手机号格式错误', trigger: 'blur' }]
}

const roleLabel = computed(() => {
  return (
    { admin: '全局管理员 (Admin)', teacher: '实验室负责教师 (Teacher)', student: '在校学生 (Student)' }[
      form.role
    ] || '未知身份'
  )
})

const beforeAvatarUpload = (file) => {
  const imageTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
  if (!imageTypes.includes(file.type)) {
    ElMessage.error('只能上传图片')
    return false
  }
  if (file.size / 1024 / 1024 > 2) {
    ElMessage.error('上传图片大小不能超过2M')
    return false
  }
  return true
}

const handleFileUpload = async ({ file }) => {
  const res = await uploadFileApi(file)
  if (res.code === 200) {
    form.avatar = res.data?.url
  }
}

const loadUserInfo = async () => {
  loading.value = true
  try {
    const res = await getUserInfo()
    if (res.code === 200) {
      Object.assign(form, {
        ...res.data,
        email: res.data?.email || '',
        phone: res.data?.phone || '',
        avatar: res.data?.avatar || '',
        student_no: res.data?.student_no || '',
        major: res.data?.major || '',
        teacher_no: res.data?.teacher_no || '',
        title: res.data?.title || '',
        department: res.data?.department || ''
      })
    }
  } finally {
    loading.value = false
  }
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    const res = await updateUserInfo({
      name: form.name,
      email: form.email || null,
      phone: form.phone || null,
      avatar: form.avatar || null,
      student_no: form.student_no || null,
      major: form.major || null,
      teacher_no: form.teacher_no || null,
      title: form.title || null,
      department: form.department || null
    })
    if (res.code === 200) {
      updateUser(res.data)
      ElMessage.success('更新成功')
    }
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadUserInfo()
})
</script>

<style scoped>
.avatar-uploader .avatar {
  width: 130px;
  height: 130px;
  display: block;
  object-fit: cover;
}
</style>
<style>
.avatar-uploader .el-upload {
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  transition: var(--el-transition-duration-fast);
}
.avatar-uploader .el-upload:hover {
  border-color: var(--el-color-primary);
}
.el-icon.avatar-uploader-icon {
  font-size: 28px;
  color: #8c939d;
  width: 130px;
  height: 130px;
  text-align: center;
}
</style>
