<template>
  <div class="space-y-3">
    <div v-for="(step, i) in steps" :key="i" class="flex items-start gap-4">
      <!-- Icon -->
      <div class="mt-0.5 flex-shrink-0">
        <div v-if="step.state === 'complete'"
          class="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center">
          <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M5 13l4 4L19 7"/>
          </svg>
        </div>
        <div v-else-if="step.state === 'running'"
          class="w-8 h-8 rounded-full bg-blue-50 flex items-center justify-center">
          <svg class="animate-spin w-5 h-5 text-blue-500" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
            <path class="opacity-75" fill="currentColor"
              d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4l-3 3 3 3H4z"/>
          </svg>
        </div>
        <div v-else-if="step.state === 'failed'"
          class="w-8 h-8 rounded-full bg-red-100 flex items-center justify-center">
          <svg class="w-4 h-4 text-red-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M6 18L18 6M6 6l12 12"/>
          </svg>
        </div>
        <div v-else class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
          <span class="text-xs font-bold text-gray-400">{{ i + 1 }}</span>
        </div>
      </div>

      <!-- Label + message -->
      <div class="flex-1 pt-1">
        <p :class="[
          'text-sm font-medium',
          step.state === 'complete' ? 'text-green-700' :
          step.state === 'running'  ? 'text-blue-700' :
          step.state === 'failed'   ? 'text-red-600'  : 'text-gray-400',
        ]">{{ step.label }}</p>
        <p v-if="step.state === 'running' && step.message"
          class="text-xs text-blue-500 mt-0.5">{{ step.message }}</p>
        <p v-if="step.state === 'failed' && step.message"
          class="text-xs text-red-400 mt-0.5">{{ step.message }}</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import { orchestrateApi } from '../api'

const props = defineProps<{ jobId: string }>()
const emit = defineEmits<{
  (e: 'complete', campaignId: number): void
  (e: 'failed', error: string): void
}>()

type StepState = 'pending' | 'running' | 'complete' | 'failed'

interface Step {
  label: string
  state: StepState
  message: string
}

const steps = ref<Step[]>([
  { label: 'Loading brand context',    state: 'pending', message: '' },
  { label: 'Generating captions',      state: 'pending', message: '' },
  { label: 'Creating image brief A',   state: 'pending', message: '' },
  { label: 'Creating image brief B',   state: 'pending', message: '' },
  { label: 'Creating image brief C',   state: 'pending', message: '' },
  { label: 'Scheduling + website copy', state: 'pending', message: '' },
])

let timer: ReturnType<typeof setInterval> | null = null

// step index: which step is "running" for each progress key
const STEP_IDX: Record<string, number> = {
  starting:          0,
  context_loaded:    0,
  caption_agent:     1,
  graphic_prompt_A:  2,
  graphic_prompt_B:  3,
  graphic_prompt_C:  4,
  calendar_agent:    5,
  website_agent:     5,
  saving:            5,
}

function applyProgress(progressStep: string, message: string) {
  const idx = STEP_IDX[progressStep] ?? -1
  steps.value.forEach((s, i) => {
    if (idx === -1) return
    if (i < idx)        s.state = 'complete'
    else if (i === idx) { s.state = 'running'; s.message = message }
    // future steps stay pending
  })
}

function stopPolling() {
  if (timer) { clearInterval(timer); timer = null }
}

async function poll() {
  try {
    const { data } = await orchestrateApi.getJob(props.jobId)
    const step = data.progress?.step || ''
    const msg  = data.progress?.message || ''

    if (data.status === 'running') {
      applyProgress(step, msg)
    } else if (data.status === 'complete') {
      steps.value.forEach(s => (s.state = 'complete'))
      stopPolling()
      const campaignId = (data.result as Record<string, unknown>)?.campaign_id as number
      emit('complete', campaignId)
    } else if (data.status === 'failed') {
      const runningIdx = steps.value.findIndex(s => s.state === 'running')
      if (runningIdx >= 0) {
        steps.value[runningIdx].state = 'failed'
        steps.value[runningIdx].message = data.error ?? 'Unknown error'
      }
      stopPolling()
      emit('failed', data.error ?? 'Unknown error')
    }
  } catch {
    // network glitch — keep polling
  }
}

onMounted(() => {
  if (props.jobId) {
    applyProgress('starting', 'Initialising campaign...')
    timer = setInterval(poll, 2000)
  }
})
onUnmounted(stopPolling)

watch(() => props.jobId, (id) => {
  stopPolling()
  if (id) {
    steps.value.forEach(s => { s.state = 'pending'; s.message = '' })
    applyProgress('starting', 'Initialising campaign...')
    timer = setInterval(poll, 2000)
  }
})
</script>
