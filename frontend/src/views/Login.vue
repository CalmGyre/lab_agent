<template>
  <div class="auth-page">
    <div class="auth-shell">
      <section class="auth-intro">
        <div class="auth-brand">
          <span class="brand-mark">
            <img src="@/assets/imgs/logo.png" alt="LabFlow" />
          </span>
          <span class="auth-brand-text">
            <strong>LabFlow <span class="brand-badge">LIMS</span></strong>
            <small>智能实验室预约与仪器调度平台</small>
          </span>
        </div>

        <div class="auth-story">
          <span class="hero-eyebrow">
            <span class="hero-eyebrow-dot"></span>
            LAB SCHEDULING &amp; INSTRUMENT PORTAL
          </span>
          <h1>
            精准调度每一间<br />
            <span>科研实验室</span>与仪器。
          </h1>
          <p>
            集中管理开放实验室、精密仪器时段预约、审批流程与安全规章检索，并内置 AI 预约助手，让实验筹备更有序高效。
          </p>

          <div class="auth-preview-card">
            <div class="auth-preview-head">
              <span>SYSTEM CAPABILITIES</span>
              <span class="telemetry-live">● READY</span>
            </div>
            <div class="auth-preview-grid">
              <div class="auth-preview-item">
                <strong>24/7</strong>
                <span>在线时段申请</span>
              </div>
              <div class="auth-preview-item">
                <strong>LAB + DEV</strong>
                <span>场地与仪器双预约</span>
              </div>
              <div class="auth-preview-item">
                <strong>AI AGENT</strong>
                <span>自然语言辅助预约</span>
              </div>
            </div>
          </div>
        </div>

        <div class="auth-footer">
          LabFlow LIMS v2.0 <span>科研空间与仪器共享管理中心</span>
        </div>
      </section>

      <section class="auth-form">
        <div class="auth-form-inner">
          <span class="section-index">USER SIGN IN / 01</span>
          <h2>登录预约系统</h2>
          <p>请选择登录身份并输入账号密码，进入实验室预约工作台。</p>

          <el-form
            ref="formRef"
            :rules="rules"
            :model="form"
            label-width="0px"
            style="width: 100%"
            @keyup.enter="login"
          >
            <el-form-item prop="username">
              <el-input
                size="large"
                v-model="form.username"
                placeholder="请输入账号 / 学工号"
                :prefix-icon="User"
              />
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                type="password"
                size="large"
                v-model="form.password"
                placeholder="请输入登录密码"
                :prefix-icon="Lock"
                show-password
              />
            </el-form-item>

            <div class="role-selector-block">
              <div class="role-selector-label">登录身份</div>
              <div class="role-selector-grid" role="radiogroup" aria-label="选择登录身份">
                <button
                  v-for="item in roleOptions"
                  :key="item.value"
                  type="button"
                  class="role-option-card"
                  :class="{ active: form.role === item.value }"
                  :aria-checked="form.role === item.value"
                  role="radio"
                  @click="form.role = item.value"
                >
                  <span class="role-option-icon">
                    <el-icon><component :is="item.icon" /></el-icon>
                  </span>
                  <span class="role-option-name">{{ item.label }}</span>
                  <span class="role-option-en">{{ item.en }}</span>
                </button>
              </div>
            </div>

            <div>
              <el-button
                size="large"
                type="primary"
                style="width: 100%"
                @click="login"
                :loading="loadingValue"
              >
                进入实验室工作台
              </el-button>
              <div class="auth-switch">
                还没有账号？立即
                <router-link to="/register">注册实验账号</router-link>
              </div>
            </div>
          </el-form>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { User, Lock, Briefcase, Setting } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { loginApi } from '@/api/auth'
import { useUser } from '@/utils/user'

const { saveLoginData } = useUser()

const formRef = ref()

const roleOptions = [
  { value: 'student', label: '学生', en: 'Student', icon: User },
  { value: 'teacher', label: '老师', en: 'Teacher', icon: Briefcase },
  { value: 'admin', label: '管理员', en: 'Admin', icon: Setting }
]

const form = reactive({
  username: '',
  password: '',
  role: 'student'
})

const loadingValue = ref(false)

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const login = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loadingValue.value = true
  try {
    const res = await loginApi({
      username: form.username.trim(),
      password: form.password,
      role: form.role
    })
    if (res.code === 200) {
      saveLoginData(res.data)
      ElMessage.success('登录成功')
      await router.push('/manager/home')
    }
  } finally {
    loadingValue.value = false
  }
}
</script>

<style scoped>
.role-selector-block {
  margin: 4px 0 22px;
}

.role-selector-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--lab-text-secondary);
  margin-bottom: 10px;
}

.role-selector-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.role-option-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 5px;
  padding: 13px 6px 11px;
  border-radius: 12px;
  border: 1.5px solid var(--lab-border);
  background: var(--lab-surface-subtle);
  cursor: pointer;
  transition: all 0.18s ease;
}

.role-option-card:hover {
  border-color: #9ec0fa;
  background: #f3f7ff;
  transform: translateY(-1px);
}

.role-option-icon {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  display: grid;
  place-items: center;
  background: #e8eff9;
  color: var(--lab-text-secondary);
  font-size: 17px;
  transition: all 0.18s ease;
}

.role-option-name {
  font-size: 13.5px;
  font-weight: 600;
  color: var(--lab-text);
  line-height: 1.2;
}

.role-option-en {
  font-family: var(--lab-font-mono);
  font-size: 10.5px;
  color: var(--lab-text-muted);
  line-height: 1;
}

.role-option-card.active {
  border-color: transparent;
  background: linear-gradient(135deg, #1d64f2 0%, #0e74e0 100%);
  box-shadow: 0 8px 18px rgba(29, 100, 242, 0.28);
  transform: translateY(-1px);
}

.role-option-card.active .role-option-icon {
  background: rgba(255, 255, 255, 0.2);
  color: #ffffff;
}

.role-option-card.active .role-option-name {
  color: #ffffff;
}

.role-option-card.active .role-option-en {
  color: rgba(255, 255, 255, 0.8);
}
</style>
