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
          <p>输入您的学工号或管理员账号，进入实验室预约工作台。</p>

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
import { User, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { loginApi } from '@/api/auth'
import { useUser } from '@/utils/user'

const { saveLoginData } = useUser()

const formRef = ref()

const form = reactive({
  username: '',
  password: ''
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
    const res = await loginApi(form)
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
