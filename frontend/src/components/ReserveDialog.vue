<template>
  <el-dialog
    :model-value="visible"
    :title="equipmentId ? '预约仪器设备' : '预约实验室'"
    width="500px"
    @open="handleOpen"
    @close="emit('update:visible', false)"
  >
    <div class="booking-summary">
      <div class="booking-summary-type">
        <el-tag size="small" :type="equipmentId ? 'primary' : 'success'">
          {{ equipmentId ? '仪器设备预约' : '实验室整间预约' }}
        </el-tag>
        <span v-if="openTime && closeTime" class="booking-hours mono">
          开放时段 {{ openTime }} - {{ closeTime }}
        </span>
      </div>
      <div class="booking-target-name">{{ labName || '-' }}</div>
      <div v-if="equipmentId" class="booking-target-equip">
        预约仪器：<strong>{{ equipmentName }}</strong>
      </div>
    </div>

    <el-form
      ref="formRef"
      :rules="rules"
      :model="form"
      label-width="84px"
      style="width: 100%; padding-top: 6px"
    >
      <el-form-item label="预约日期" prop="date">
        <el-date-picker
          v-model="form.date"
          type="date"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
          :disabled-date="disabledPastDate"
          placeholder="请选择实验日期"
          style="width: 100%"
        />
      </el-form-item>

      <el-form-item label="快捷时段">
        <div class="slot-presets">
          <button
            v-for="slot in slotPresets"
            :key="slot.label"
            type="button"
            class="slot-chip"
            :class="{ active: form.startTime === slot.start && form.endTime === slot.end }"
            @click="applyPreset(slot)"
          >
            <span>{{ slot.label }}</span>
            <small class="mono">{{ slot.start }}-{{ slot.end }}</small>
          </button>
        </div>
      </el-form-item>

      <el-form-item label="使用时段" required>
        <div class="time-range-row">
          <el-form-item prop="startTime" style="flex: 1; margin-bottom: 0">
            <el-time-picker
              v-model="form.startTime"
              format="HH:mm"
              value-format="HH:mm"
              placeholder="开始时间"
              style="width: 100%"
            />
          </el-form-item>
          <span class="time-sep">至</span>
          <el-form-item prop="endTime" style="flex: 1; margin-bottom: 0">
            <el-time-picker
              v-model="form.endTime"
              format="HH:mm"
              value-format="HH:mm"
              placeholder="结束时间"
              style="width: 100%"
            />
          </el-form-item>
        </div>
      </el-form-item>

      <el-form-item label="实验用途">
        <el-input
          type="textarea"
          :rows="3"
          v-model="form.remark"
          placeholder="请填写实验课题、课程名称或使用人数等备注信息（选填）"
        />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="handleSubmit">提交预约申请</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { createReservationApi } from '@/api/reservation'
import { ElMessage } from 'element-plus'
import { ref, reactive } from 'vue'

const props = defineProps({
  visible: Boolean,
  labId: Number,
  labName: String,
  equipmentId: Number,
  equipmentName: String,
  openTime: String,
  closeTime: String
})

const emit = defineEmits(['update:visible', 'success'])

const submitting = ref(false)
const formRef = ref()

const slotPresets = [
  { label: '上午场', start: '08:30', end: '12:00' },
  { label: '下午场', start: '14:00', end: '17:30' },
  { label: '晚间场', start: '18:30', end: '21:30' },
  { label: '全天', start: '09:00', end: '18:00' }
]

const form = reactive({
  date: '',
  startTime: '08:30',
  endTime: '12:00',
  remark: ''
})

const validateEndTime = (rule, value, callback) => {
  if (!value) {
    callback(new Error('请选择结束时间'))
  } else if (form.startTime && value <= form.startTime) {
    callback(new Error('结束时间需晚于开始时间'))
  } else {
    callback()
  }
}

const rules = {
  date: [{ required: true, message: '请选择预约日期', trigger: 'change' }],
  startTime: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
  endTime: [{ validator: validateEndTime, trigger: 'change' }]
}

const disabledPastDate = (time) => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  return time.getTime() < today.getTime()
}

const applyPreset = (slot) => {
  form.startTime = slot.start
  form.endTime = slot.end
  formRef.value?.clearValidate(['startTime', 'endTime'])
}

const handleOpen = () => {
  form.date = ''
  form.startTime = '08:30'
  form.endTime = '12:00'
  form.remark = ''
  formRef.value?.clearValidate()
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    const res = await createReservationApi({
      lab_id: props.labId,
      equipment_id: props.equipmentId,
      date: form.date,
      start_time: form.startTime,
      end_time: form.endTime,
      remark: form.remark
    })

    if (res.code === 200) {
      ElMessage.success('预约已提交，请等待管理员审核')
      emit('success')
      emit('update:visible', false)
    }
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.booking-summary {
  padding: 14px 16px;
  border-radius: 10px;
  background: var(--lab-surface-subtle);
  border: 1px solid var(--lab-border);
  margin-bottom: 18px;
}

.booking-summary-type {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.booking-hours {
  font-size: 11.5px;
  color: var(--lab-text-muted);
}

.booking-target-name {
  margin-top: 8px;
  font-size: 15.5px;
  font-weight: 700;
  color: var(--lab-text);
}

.booking-target-equip {
  margin-top: 4px;
  font-size: 13px;
  color: var(--lab-text-secondary);
}

.slot-presets {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  width: 100%;
}

.slot-chip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 7px 11px;
  border-radius: 8px;
  border: 1px solid var(--lab-border);
  background: var(--lab-surface-subtle);
  color: var(--lab-text-secondary);
  cursor: pointer;
  font-size: 12.5px;
  transition: all 0.16s ease;
}

.slot-chip small {
  font-size: 11.5px;
  color: var(--lab-text-muted);
}

.slot-chip:hover {
  border-color: #9ec0fa;
  background: #f2f7ff;
}

.slot-chip.active {
  border-color: var(--lab-primary);
  background: var(--lab-primary-soft);
  color: var(--lab-primary);
  font-weight: 600;
}

.slot-chip.active small {
  color: var(--lab-primary);
}

.time-range-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.time-sep {
  color: var(--lab-text-muted);
  font-size: 12.5px;
  flex: none;
}
</style>
