<template>
  <div class="min-h-screen bg-gray-50">
    <header class="bg-white border-b border-gray-200 px-6 py-4">
      <div class="max-w-3xl mx-auto flex items-center gap-4">
        <router-link to="/" class="text-gray-400 hover:text-gray-700 text-sm">← Dashboard</router-link>
        <h1 class="text-xl font-bold text-gray-900">Generate Captions</h1>
      </div>
    </header>

    <main class="max-w-3xl mx-auto px-6 py-8 space-y-8">

      <!-- Section 1: Product selector -->
      <div v-if="phase === 'form'" class="bg-white rounded-xl border border-gray-200 p-6 space-y-5">
        <h2 class="font-semibold text-gray-800">Product</h2>

        <div>
          <label class="label">Select product</label>
          <select v-model="form.product_id" class="input">
            <option disabled value="">— choose a product —</option>
            <option v-for="p in products" :key="p.id" :value="p.id">
              {{ p.name }} <span v-if="p.color">({{ p.color }})</span>
            </option>
          </select>
        </div>

        <div>
          <label class="label">Post goal</label>
          <div class="flex gap-2">
            <button
              v-for="goal in ['awareness', 'sell', 'engagement']"
              :key="goal"
              @click="form.post_goal = goal"
              :class="[
                'px-4 py-1.5 rounded-full text-sm font-medium border transition',
                form.post_goal === goal
                  ? 'bg-gray-900 text-white border-gray-900'
                  : 'bg-white text-gray-600 border-gray-300 hover:border-gray-500',
              ]"
            >
              {{ goal }}
            </button>
          </div>
        </div>

        <div>
          <label class="label">Override notes <span class="text-gray-400 font-normal">(optional)</span></label>
          <textarea
            v-model="form.override_notes"
            class="input"
            rows="2"
            placeholder="Any specific context for this post? e.g. 'Focus on the color, launching this week'"
          />
        </div>

        <button
          @click="generate"
          :disabled="!form.product_id"
          class="w-full py-2.5 rounded-lg font-medium text-sm transition"
          :class="form.product_id
            ? 'bg-gray-900 text-white hover:bg-gray-700'
            : 'bg-gray-200 text-gray-400 cursor-not-allowed'"
        >
          Generate Captions
        </button>
      </div>

      <!-- Section 2: Loading state -->
      <div v-if="phase === 'loading'" class="bg-white rounded-xl border border-gray-200 p-10 text-center space-y-4">
        <div class="flex justify-center">
          <svg class="animate-spin h-8 w-8 text-gray-400" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4l-3 3 3 3H4z"/>
          </svg>
        </div>
        <p class="text-gray-700 font-medium">Agent is working...</p>
        <p class="text-sm text-gray-400">Crafting 3 caption variants for @hakiba.id</p>
        <p v-if="jobStatus" class="text-xs text-gray-400 font-mono">status: {{ jobStatus }}</p>
      </div>

      <!-- Section 3: Results -->
      <div v-if="phase === 'result' && variants" class="space-y-5">
        <div class="flex items-center justify-between">
          <h2 class="font-semibold text-gray-800 text-lg">Generated Captions</h2>
          <button @click="reset" class="text-sm text-gray-500 hover:text-gray-800 underline">
            Generate again
          </button>
        </div>

        <!-- Variant cards -->
        <div class="grid grid-cols-1 gap-4">
          <div
            v-for="(variant, key) in variantCards"
            :key="key"
            class="bg-white rounded-xl border-2 transition"
            :class="variants.recommended === key ? 'border-green-400' : 'border-gray-200'"
          >
            <div class="px-5 py-3 border-b border-gray-100 flex items-center justify-between">
              <div class="flex items-center gap-2">
                <span class="font-semibold text-gray-800">{{ variant.label }}</span>
                <span
                  v-if="variants.recommended === key"
                  class="px-2 py-0.5 bg-green-100 text-green-700 rounded-full text-xs font-medium"
                >
                  Recommended
                </span>
              </div>
              <div class="flex items-center gap-2">
                <button
                  @click="copyToClipboard(variant.text)"
                  class="text-xs text-gray-500 hover:text-gray-800 border border-gray-200 px-2 py-1 rounded-md transition hover:bg-gray-50"
                >
                  Copy
                </button>
                <button
                  v-if="variants.content_ids[key] && approvedIds[variants.content_ids[key]] !== true"
                  @click="approve(variants.content_ids[key])"
                  class="text-xs bg-green-600 text-white px-2 py-1 rounded-md hover:bg-green-700 transition"
                >
                  Approve
                </button>
                <span
                  v-else-if="variants.content_ids[key] && approvedIds[variants.content_ids[key]] === true"
                  class="text-xs text-green-600 font-medium"
                >
                  ✓ Approved
                </span>
              </div>
            </div>
            <div class="p-4">
              <textarea
                v-model="variant.text"
                class="w-full text-sm text-gray-700 leading-relaxed resize-none focus:outline-none focus:ring-1 focus:ring-gray-300 rounded p-1"
                :rows="variant.text.split('\n').length + 2"
              />
            </div>
          </div>
        </div>

        <!-- Recommended reason -->
        <p v-if="variants.recommended_reason" class="text-sm text-gray-500 italic text-center">
          "{{ variants.recommended_reason }}"
        </p>
      </div>

      <!-- Error state -->
      <div v-if="phase === 'error'" class="bg-red-50 border border-red-200 rounded-xl p-6 text-center space-y-3">
        <p class="font-medium text-red-700">Generation failed</p>
        <p class="text-sm text-red-500">{{ errorMessage }}</p>
        <button @click="reset" class="text-sm underline text-red-600 hover:text-red-800">Try again</button>
      </div>

    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { productsApi, captionApi } from '../api'
import type { CaptionVariants } from '../api'
import type { Product } from '../types'

type Phase = 'form' | 'loading' | 'result' | 'error'

const products = ref<Product[]>([])
const phase = ref<Phase>('form')
const jobStatus = ref<string>('')
const jobId = ref<string>('')
const variants = ref<CaptionVariants | null>(null)
const errorMessage = ref<string>('')
const approvedIds = reactive<Record<number, boolean>>({})
let pollTimer: ReturnType<typeof setInterval> | null = null

const form = reactive({
  product_id: '' as number | '',
  post_goal: 'sell',
  override_notes: '',
})

// Editable variant text cards
const variantCards = computed(() => {
  if (!variants.value) return {}
  return {
    A: { label: 'Variant A — Lifestyle', text: variants.value.variant_a },
    B: { label: 'Variant B — Product-forward', text: variants.value.variant_b },
    C: { label: 'Variant C — Aspirational', text: variants.value.variant_c },
  }
})

onMounted(async () => {
  try {
    const { data } = await productsApi.list(1)  // brand 1 = Hakiba
    products.value = data
  } catch {
    // fail silently — user will see empty dropdown
  }
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})

async function generate() {
  if (!form.product_id) return
  phase.value = 'loading'
  jobStatus.value = 'pending'

  try {
    const { data } = await captionApi.generate({
      product_id: form.product_id as number,
      post_goal: form.post_goal,
      override_notes: form.override_notes || undefined,
    })
    jobId.value = data.job_id
    startPolling()
  } catch (err: unknown) {
    phase.value = 'error'
    errorMessage.value = err instanceof Error ? err.message : 'Failed to start generation'
  }
}

function startPolling() {
  pollTimer = setInterval(async () => {
    try {
      const { data } = await captionApi.getJob(jobId.value)
      jobStatus.value = data.status

      if (data.status === 'complete') {
        stopPolling()
        if (data.result?.variants) {
          variants.value = data.result.variants
          phase.value = 'result'
        } else {
          // No structured variants — generation succeeded but tool wasn't called
          phase.value = 'error'
          errorMessage.value = 'Agent completed but did not save variants. Check backend logs.'
        }
      } else if (data.status === 'failed') {
        stopPolling()
        phase.value = 'error'
        errorMessage.value = data.error ?? 'Unknown error'
      }
    } catch {
      stopPolling()
      phase.value = 'error'
      errorMessage.value = 'Failed to poll job status'
    }
  }, 2000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

async function approve(contentId: number) {
  try {
    await captionApi.approveContent(contentId)
    approvedIds[contentId] = true
  } catch {
    // ignore
  }
}

async function copyToClipboard(text: string) {
  try {
    await navigator.clipboard.writeText(text)
  } catch {
    // fallback for non-https
    const el = document.createElement('textarea')
    el.value = text
    document.body.appendChild(el)
    el.select()
    document.execCommand('copy')
    document.body.removeChild(el)
  }
}

function reset() {
  stopPolling()
  phase.value = 'form'
  jobId.value = ''
  jobStatus.value = ''
  variants.value = null
  errorMessage.value = ''
  Object.keys(approvedIds).forEach((k) => delete approvedIds[+k])
}
</script>

<style scoped>
.label {
  @apply block text-sm font-medium text-gray-700 mb-1.5;
}
.input {
  @apply w-full border border-gray-300 rounded-lg px-3 py-2 text-sm
         focus:outline-none focus:ring-2 focus:ring-gray-400 bg-white;
}
</style>
