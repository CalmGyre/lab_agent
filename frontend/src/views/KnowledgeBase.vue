<template>
  <div class="kb-page">
    <el-card class="kb-card">
      <template #header>
        <div class="kb-header">
          <div>
            <span class="section-index">KNOWLEDGE BASE / 知识库管理</span>
            <div class="kb-title-row">
              <h2>知识库文件</h2>
              <span class="kb-count">共 {{ kbFiles.length }} 个文件</span>
            </div>
            <p>支持上传 .md、.txt 文档（单文件不超过 5MB），上传后自动同步至 AI 向量知识库，同名文件将覆盖更新。</p>
          </div>
          <div class="kb-actions">
            <el-button @click="loadKbFiles" :loading="loading">
              <el-icon style="margin-right: 6px"><Refresh /></el-icon>
              刷新
            </el-button>
            <el-upload
              :show-file-list="false"
              accept=".md,.txt"
              :before-upload="beforeUpload"
              :http-request="handleUpload"
              :disabled="uploading"
            >
              <el-button type="primary" :loading="uploading">
                <el-icon style="margin-right: 6px"><UploadFilled /></el-icon>
                上传知识库文件
              </el-button>
            </el-upload>
          </div>
        </div>
      </template>

      <el-upload
        class="kb-dragger"
        drag
        :show-file-list="false"
        accept=".md,.txt"
        :before-upload="beforeUpload"
        :http-request="handleUpload"
        :disabled="uploading"
      >
        <el-icon class="kb-dragger-icon"><UploadFilled /></el-icon>
        <div class="kb-dragger-text">
          将知识库文件拖拽到此处，或 <em>点击选择文件上传</em>
        </div>
        <div class="kb-dragger-tip">仅支持 .md、.txt 文本文件，单文件不超过 5MB</div>
      </el-upload>

      <el-table
        :data="kbFiles"
        style="width: 100%; margin-top: 20px"
        v-loading="loading"
        empty-text="暂无知识库文件，请先上传文档"
      >
        <el-table-column label="文件名称" min-width="240">
          <template #default="{ row }">
            <div class="kb-file-cell">
              <span class="kb-file-badge">
                <el-icon><Document /></el-icon>
              </span>
              <span class="kb-file-name">{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="格式" width="110">
          <template #default="{ row }">
            <el-tag size="small" :type="getExt(row.name) === '.md' ? 'success' : 'info'">
              {{ getExt(row.name) || '-' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="文件大小" width="130">
          <template #default="{ row }">
            {{ formatFileSize(row.size) }}
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="190" />
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button
              type="danger"
              text
              bg
              :loading="deletingFile === row.name"
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { deleteKbFileApi, getKbFilesApi, uploadKbFileApi } from '@/api/ai'
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Document, Refresh, UploadFilled } from '@element-plus/icons-vue'

const kbFiles = ref([])
const loading = ref(false)
const uploading = ref(false)
const deletingFile = ref('')

const loadKbFiles = async () => {
  loading.value = true
  try {
    const res = await getKbFilesApi()
    if (res.code === 200) {
      kbFiles.value = res.data || []
    }
  } finally {
    loading.value = false
  }
}

const beforeUpload = (rawFile) => {
  const lowerName = (rawFile.name || '').toLowerCase()
  const validExt = lowerName.endsWith('.md') || lowerName.endsWith('.txt')
  if (!validExt) {
    ElMessage.warning('仅支持上传 .md 或 .txt 格式的知识库文件')
    return false
  }
  if (rawFile.size > 5 * 1024 * 1024) {
    ElMessage.warning('知识库文件大小不能超过 5MB')
    return false
  }
  return true
}

const handleUpload = async ({ file }) => {
  uploading.value = true
  try {
    const res = await uploadKbFileApi(file)
    if (res.code === 200) {
      ElMessage.success(res.message || '知识库文件上传成功')
      await loadKbFiles()
    }
  } finally {
    uploading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确认删除知识库文件「${row.name}」吗？删除后将同步移出 AI 向量知识库。`, '删除确认', {
    type: 'warning',
    confirmButtonText: '确认删除',
    cancelButtonText: '取消'
  }).then(async () => {
    deletingFile.value = row.name
    try {
      const res = await deleteKbFileApi(row.name)
      if (res.code === 200) {
        ElMessage.success(res.message || '知识库文件已删除')
        await loadKbFiles()
      }
    } finally {
      deletingFile.value = ''
    }
  }).catch(() => {})
}

const getExt = (filename) => {
  const idx = (filename || '').lastIndexOf('.')
  return idx >= 0 ? filename.slice(idx).toLowerCase() : ''
}

const formatFileSize = (bytes) => {
  if (!bytes || bytes < 1024) return `${bytes || 0} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(2)} MB`
}

onMounted(() => {
  loadKbFiles()
})
</script>

<style scoped>
.kb-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
}

.kb-title-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin: 8px 0 5px;
}

.kb-title-row h2 {
  font-size: 18px;
  color: var(--lab-text);
}

.kb-count {
  font-family: var(--lab-font-mono);
  font-size: 11.5px;
  font-weight: 600;
  color: var(--lab-primary);
  background: var(--lab-primary-soft);
  border: 1px solid #d0e1fd;
  padding: 2px 10px;
  border-radius: 999px;
}

.kb-header p {
  font-size: 12.5px;
  color: var(--lab-text-muted);
}

.kb-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.kb-dragger :deep(.el-upload-dragger) {
  padding: 24px 16px;
  border-radius: 12px;
  border: 1px dashed #b9cde6;
  background: var(--lab-surface-subtle);
  transition: border-color 0.2s, background-color 0.2s;
}

.kb-dragger :deep(.el-upload-dragger:hover) {
  border-color: var(--lab-primary);
  background: var(--lab-primary-soft);
}

.kb-dragger-icon {
  font-size: 32px;
  color: var(--lab-primary);
  margin-bottom: 8px;
}

.kb-dragger-text {
  font-size: 14px;
  color: var(--lab-text);
}

.kb-dragger-text em {
  color: var(--lab-primary);
  font-style: normal;
  font-weight: 600;
}

.kb-dragger-tip {
  margin-top: 6px;
  font-size: 12px;
  color: var(--lab-text-muted);
}

.kb-file-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.kb-file-badge {
  width: 30px;
  height: 30px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 8px;
  background: var(--lab-primary-soft);
  color: var(--lab-primary);
  font-size: 15px;
}

.kb-file-name {
  font-weight: 600;
  color: var(--lab-text);
}
</style>
