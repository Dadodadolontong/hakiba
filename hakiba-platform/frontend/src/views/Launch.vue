<template>
  <div class="min-h-screen bg-gray-50">
    <header class="bg-white border-b border-gray-200 px-6 py-4">
      <div class="max-w-4xl mx-auto flex items-center gap-4">
        <router-link to="/" class="text-gray-400 hover:text-gray-700 text-sm">← Dashboard</router-link>
        <h1 class="text-xl font-bold text-gray-900">Launch Campaign</h1>
      </div>
    </header>

    <main class="max-w-4xl mx-auto px-6 py-8 space-y-8">

      <!-- Section 1: Launch form -->
      <div v-if="phase === 'form'" class="bg-white rounded-xl border border-gray-200 p-8 space-y-6">
        <div>
          <h2 class="text-lg font-semibold text-gray-800">New Campaign</h2>
          <p class="text-sm text-gray-500 mt-1">
            Orchestrator will run: Captions → Image Briefs × 3 → Calendar → Website Copy
          </p>
        </div>

        <div>
          <label class="label">Product</label>
          <select v-model="form.product_id" class="input">
            <option disabled value="">— select product —</option>
            <option v-for="p in products" :key="p.id" :value="p.id">
              {{ p.name }}<span v-if="p.color"> — {{ p.color }}</span>
            </option>
          </select>
        </div>

        <div>
          <label class="label">Post Goal</label>
          <div class="flex gap-2 flex-wrap">
            <button
              v-for="g in ['awareness','sell','engagement']"
              :key="g"
              @click="form.post_goal = g"
              :class="[
                'px-4 py-1.5 rounded-full text-sm font-medium border transition',
                form.post_goal === g
                  ? 'bg-gray-900 text-white border-gray-900'
                  : 'bg-white text-gray-600 border-gray-300 hover:border-gray-500',
              ]"
            >{{ g }}</button>
          </div>
        </div>

        <div>
          <label class="label">
            Override notes
            <span class="font-normal text-gray-400">(optional)</span>
          </label>
          <textarea
            v-model="form.override_notes"
            class="input"
            rows="2"
            placeholder="e.g. Focus on the sage green colorway, launching this week"
          />
        </div>

        <button
          @click="launch"
          :disabled="!form.product_id"
          :class="[
            'w-full py-3 rounded-xl font-semibold text-sm transition',
            form.product_id
              ? 'bg-gray-900 text-white hover:bg-gray-700'
              : 'bg-gray-200 text-gray-400 cursor-not-allowed',
          ]"
        >
          Launch Campaign
        </button>
      </div>

      <!-- Section 2: Agent progress -->
      <div v-if="phase === 'loading'" class="bg-white rounded-xl border border-gray-200 p-8">
        <div class="mb-6">
          <h2 class="font-semibold text-gray-800 text-lg">Running orchestration...</h2>
          <p class="text-sm text-gray-500 mt-1">All 5 agents running in sequence. This takes ~90s.</p>
        </div>
        <AgentProgress :job-id="jobId" @complete="onComplete" @failed="onFailed" />
      </div>

      <!-- Error -->
      <div v-if="phase === 'error'" class="bg-red-50 border border-red-200 rounded-xl p-6 text-center space-y-3">
        <p class="font-medium text-red-700">Campaign failed</p>
        <p class="text-sm text-red-500 font-mono">{{ errorMessage }}</p>
        <button @click="reset" class="text-sm underline text-red-600 hover:text-red-800">Try again</button>
      </div>

      <!-- Section 3: Campaign package -->
      <div v-if="phase === 'result' && campaignId">
        <CampaignPackage :campaign-id="campaignId" @reset="reset" />
      </div>

    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import AgentProgress from '../components/AgentProgress.vue'
import CampaignPackage from '../components/CampaignPackage.vue'
import { productsApi, orchestrateApi } from '../api'
import type { Product } from '../types'

type Phase = 'form' | 'loading' | 'result' | 'error'

const products = ref<Product[]>([])
const phase = ref<Phase>('form')
const jobId = ref('')
const campaignId = ref<number | null>(null)
const errorMessage = ref('')

const form = reactive({
  product_id: '' as number | '',
  post_goal: 'sell',
  override_notes: '',
})

onMounted(async () => {
  try {
    const { data } = await productsApi.list(1) // brand 1 = Hakiba
    products.value = data
  } catch { /* ignore */ }
})

async function launch() {
  if (!form.product_id) return
  phase.value = 'loading'
  try {
    const { data } = await orchestrateApi.launch({
      product_id: form.product_id,
      post_goal: form.post_goal,
      override_notes: form.override_notes || undefined,
    })
    jobId.value = data.job_id
    campaignId.value = data.campaign_id
  } catch (e: unknown) {
    phase.value = 'error'
    errorMessage.value = e instanceof Error ? e.message : 'Failed to start campaign'
  }
}

function onComplete(id: number) {
  if (id) campaignId.value = id
  phase.value = 'result'
}

function onFailed(err: string) {
  errorMessage.value = err
  phase.value = 'error'
}

function reset() {
  phase.value = 'form'
  jobId.value = ''
  campaignId.value = null
  errorMessage.value = ''
  form.product_id = ''
  form.post_goal = 'sell'
  form.override_notes = ''
}
</script>

<style scoped>
.label { @apply block text-sm font-medium text-gray-700 mb-1.5; }
.input { @apply w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-400 bg-white; }
</style>
