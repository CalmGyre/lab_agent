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
            NEW RESEARCHER REGISTRATION
          </span>
          <h1>
            开通您的<span>实验账号</span>，<br />
            快速预约开放空间。
          </h1>
          <p>
            注册后即可浏览各学院开放实验室与设备台账，按时段在线提交预约申请，实时追踪审核状态。
          </p>

          <div class="auth-preview-card">
            <div class="auth-preview-head">
              <span>BOOKING WORKFLOW</span>
              <span class="telemetry-live">3 STEPS</span>
            </div>
            <div class="auth-preview-grid">
              <div class="auth-preview-item">
                <strong>01</strong>
                <span>挑选实验室/仪器</span>
              </div>
              <div class="auth-preview-item">
                <strong>02</strong>
                <span>选定日期与时段</span>
              </div>
              <div class="auth-preview-item">
                <strong>03</strong>
                <span>审核通过即刻使用</span>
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
          <span class="section-index">CREATE ACCOUNT / 02</span>
          <h2>注册实验账号</h2>
          <p>填写账号与密码完成学生账号注册，注册后将自动开通预约权限。</p>

          <el-form
            ref="formRef"
            :rules="rules"
            :model="form"
            label-width="0px"
            style="width: 100%"
            @keyup.enter="register"
          >
            <el-form-item prop="username">
              <el-input
                size="large"
                v-model="form.username"
                placeholder="请输入账号 / 学号"
                :prefix-icon="User"
              />
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                type="password"
                size="large"
                v-model="form.password"
                placeholder="请设置登录密码"
                :prefix-icon="Lock"
                show-password
              />
            </el-form-item>
            <el-form-item prop="confirmPassword">
              <el-input
                type="password"
                size="large"
                v-model="form.confirmPassword"
                placeholder="请再次确认密码"
                :prefix-icon="Lock"
                show-password
              />
            </el-form-item>
            <div>
              <el-button
                size="large"
                type="primary"
                :loading="loadingValue"
                style="width: 100%"
                @click="register"
              >
                创建账号
              </el-button>
              <div class="auth-switch">
                已有账号？返回
                <router-link to="/login">立即登录</router-link>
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
import { registerApi } from '@/api/auth'
import router from '@/router'

const form = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

const loadingValue = ref(false)
const formRef = ref()

const validatePass = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请确认密码'))
  } else if (value !== form.password) {
    callback(new Error('两次密码输入不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [
    { required: true, message: '请输入账号', trigger: 'blur' },
    { min: 2, max: 50, message: '账号长度为 2-50 位', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 3, max: 50, message: '密码至少 3 位', trigger: 'blur' }
  ],
  confirmPassword: [{ validator: validatePass, trigger: 'blur' }]
}

const register = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loadingValue.value = true
  try {
    const res = await registerApi({
      username: form.username.trim(),
      password: form.password
    })
    if (res.code === 200) {
      ElMessage.success('注册成功，请以学生身份登录')
      await router.push('/login')
    }
  } finally {
    loadingValue.value = false
  }
}
</script>
