<template>
  <div>
    <el-card class="chat-card">
      <template #header>
        <div class="chat-heading">
          <div>
            <span class="section-index">LAB AI AGENT / 智能预约与规章助手</span>
            <h2>AI 实验室预约助手</h2>
            <p>支持查询开放实验室、检索安全管理规章、核对空余时段，并通过对话直接发起预约。</p>
          </div>
          <span class="chat-heading-icon">
            <el-icon><ChatDotRound /></el-icon>
          </span>
        </div>
      </template>

      <div ref="listRef" class="chat-list" aria-live="polite">
        <div v-for="(item, index) in messages" :key="index" class="chat-row" :class="item.role">
          <div v-if="item.role === 'assistant'" class="chat-avatar">
            <el-icon><Cpu /></el-icon>
          </div>
          <div class="chat-message">
            <div class="chat-message-label">
              {{ item.role === 'user' ? 'RESEARCHER' : 'LABFLOW AI' }}
            </div>
            <div v-if="item.status" class="chat-status">{{ item.status }}</div>
            <div v-if="item.steps?.length" class="chat-steps">
              <div v-for="(step, i) in item.steps" :key="i">› {{ step }}</div>
            </div>
            <div class="chat-content" v-html="parseMarkdown(item.content)"></div>
          </div>
        </div>
      </div>

      <div class="chat-prompts">
        <button
          v-for="prompt in quickPrompts"
          :key="prompt"
          type="button"
          class="chat-prompt-chip"
          :disabled="loading"
          @click="usePrompt(prompt)"
        >
          {{ prompt }}
        </button>
      </div>

      <div class="chat-compose">
        <el-input
          v-model="input"
          type="textarea"
          :rows="2"
          placeholder="输入需求，例如：查看目前开放的实验室、预约明天下午的实验室，或询问安全规章..."
          @keydown.enter.exact.prevent="handleSend"
          @keydown.enter.shift.stop
        />
        <el-button type="primary" @click="handleSend" :loading="loading">
          发送指令
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { chatStreamApi } from '@/api/ai'
import { ref, reactive, nextTick } from 'vue'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { ElMessage } from 'element-plus'
import { ChatDotRound, Cpu } from '@element-plus/icons-vue'

const quickPrompts = [
  '查看当前开放的实验室有哪些？',
  '帮我预约明天下午 14:00-17:00 的实验室',
  '实验室预约和安全管理规则是什么？',
  '查看我最近的预约记录'
]

const messages = ref([
  {
    role: 'assistant',
    content:
      '你好，我是 **LabFlow 智能实验室预约助手**。你可以直接向我查询开放实验室、仪器设备与安全管理规章，也可以说「帮我预约明天下午的实验室」，确认信息后我会为你自动提交预约申请。'
  }
])
const input = ref('')
const loading = ref(false)
const listRef = ref()

const scrollToBottom = () => {
  nextTick(() => {
    const elem = listRef.value
    if (elem) elem.scrollTop = elem.scrollHeight
  })
}

const usePrompt = (prompt) => {
  if (loading.value) return
  input.value = prompt
  handleSend()
}

const handleSend = async () => {
  const text = input.value.trim()
  if (!text || loading.value) return

  messages.value.push({ role: 'user', content: text })
  input.value = ''
  loading.value = true
  scrollToBottom()

  const assistant = reactive({
    role: 'assistant',
    content: '',
    status: '正在分析指令…',
    steps: []
  })
  messages.value.push(assistant)

  const history = messages.value
    .filter((item) => item.role === 'user' || item.role === 'assistant')
    .slice(0, -1)
    .map(({ role, content }) => ({ role, content }))

  try {
    await chatStreamApi({ messages: history }, (evt) => {
      if (evt.type === 'status') {
        assistant.status = evt.message || '正在思考…'
      } else if (evt.type === 'tool_start') {
        const label = evt.label || evt.name || '工具'
        assistant.status = `正在${label}…`
        assistant.steps.push(`开始：${label}`)
      } else if (evt.type === 'tool_end') {
        const label = evt.label || evt.name || '工具'
        assistant.status = `${label}完成`
        assistant.steps.push(`完成：${label}`)
      } else if (evt.type === 'token') {
        assistant.content += evt.content || ''
        assistant.status = ''
      } else if (evt.type === 'done') {
        assistant.status = ''
      } else if (evt.type === 'error') {
        assistant.status = ''
        if (!assistant.content) {
          assistant.content = evt.message || '请求失败'
        }
        ElMessage.error(evt.message || '请求失败')
      }
      scrollToBottom()
    })
  } catch (err) {
    assistant.status = ''
    if (!assistant.content) {
      assistant.content = err.message || '网络异常'
    }
    ElMessage.error(err.message || '网络异常')
  } finally {
    loading.value = false
    assistant.status = ''
    scrollToBottom()
  }
}

const parseMarkdown = (text) => {
  if (!text) return ''
  marked.setOptions({ breaks: true })
  const rawHtml = marked.parse(text)
  return DOMPurify.sanitize(rawHtml)
}
</script>
