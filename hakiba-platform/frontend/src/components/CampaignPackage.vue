<template>
  <div v-if="loading" class="text-center py-12 text-gray-400">Loading campaign...</div>
  <div v-else-if="pkg" class="space-y-6">

    <!-- Header -->
    <div class="flex items-center justify-between flex-wrap gap-3">
      <div class="flex items-center gap-3 flex-wrap">
        <h2 class="text-xl font-bold text-gray-900">{{ productName }}</h2>
        <span class="px-2 py-0.5 bg-blue-50 text-blue-700 text-xs font-medium rounded-full">
          {{ pkg.campaign.post_goal }}
        </span>
        <span class="px-2 py-0.5 bg-green-50 text-green-700 text-xs font-medium rounded-full">
          {{ pkg.campaign.status }}
        </span>
      </div>
      <div class="flex gap-2">
        <button
          @click="approveAll"
          :disabled="!!uploadingVariant"
          class="px-4 py-2 bg-green-600 text-white text-sm font-medium rounded-lg hover:bg-green-700 disabled:opacity-50">
          Approve All
        </button>
        <button @click="$emit('reset')"
          class="px-4 py-2 border border-gray-300 text-gray-600 text-sm rounded-lg hover:bg-gray-50">
          Start Over
        </button>
      </div>
    </div>

    <!-- Upload status bar -->
    <div v-if="uploadingVariant"
      class="bg-blue-50 border border-blue-200 rounded-lg px-4 py-2 text-sm text-blue-700">
      Uploading image for Variant {{ uploadingVariant }}...
    </div>

    <!-- Three variant columns -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div
        v-for="v in ['A','B','C']"
        :key="v"
        class="bg-white rounded-xl border-2 flex flex-col"
        :class="recommendedVariant === v ? 'border-green-400' : 'border-gray-200'"
      >
        <!-- Card header -->
        <div class="px-4 py-3 border-b border-gray-100 flex items-center gap-2 flex-wrap">
          <span class="font-semibold text-gray-800 text-sm">Variant {{ v }}</span>
          <span class="text-xs text-gray-400">{{ VARIANT_LABELS[v] }}</span>
          <span v-if="recommendedVariant === v"
            class="px-2 py-0.5 bg-green-100 text-green-700 text-xs font-medium rounded-full">
            Recommended
          </span>
          <span v-if="approved[v]"
            class="ml-auto px-2 py-0.5 bg-green-50 text-green-700 text-xs rounded-full">✓ Approved</span>
        </div>

        <!-- Image area -->
        <div class="p-3">
          <div class="aspect-square bg-gray-100 rounded-lg overflow-hidden relative">
            <!-- Uploaded image -->
            <template v-if="graphicFor(v)?.status === 'image_uploaded'">
              <img
                :src="`/uploads/${graphicFor(v)?.upload_filename}`"
                :alt="`Variant ${v}`"
                class="w-full h-full object-cover"
              />
              <span class="absolute top-2 right-2 px-2 py-0.5 bg-green-500 text-white text-xs rounded-full">
                Image ready
              </span>
              <button
                @click="triggerUpload(v)"
                class="absolute top-2 left-2 px-2 py-0.5 bg-white text-gray-700 text-xs rounded border border-gray-300 hover:bg-gray-50">
                Replace
              </button>
            </template>

            <!-- Upload zone -->
            <template v-else>
              <div
                class="w-full h-full flex flex-col items-center justify-center gap-2 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:bg-gray-50 transition"
                @click="triggerUpload(v)"
                @dragover.prevent
                @drop.prevent="onDrop(v, $event)"
              >
                <svg class="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                    d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"/>
                </svg>
                <p class="text-sm font-medium text-gray-500">Upload image</p>
                <p class="text-xs text-gray-400">or drag and drop</p>
              </div>
            </template>

            <!-- Upload loading overlay -->
            <div v-if="uploadingVariant === v"
              class="absolute inset-0 bg-white/70 flex items-center justify-center rounded-lg">
              <svg class="animate-spin w-8 h-8 text-blue-500" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
                <path class="opacity-75" fill="currentColor"
                  d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4l-3 3 3 3H4z"/>
              </svg>
            </div>
          </div>
          <p v-if="uploadError[v]" class="text-xs text-red-500 mt-1">{{ uploadError[v] }}</p>

          <!-- Hidden file input per variant -->
          <input
            :ref="el => fileInputs[v] = el as HTMLInputElement"
            type="file"
            accept="image/jpeg,image/png,image/webp"
            class="hidden"
            @change="onFileChange(v, $event)"
          />
        </div>

        <!-- Image prompt (collapsible) -->
        <div class="px-3 pb-2" v-if="graphicFor(v)?.image_prompt">
          <details open class="group">
            <summary class="flex items-center justify-between cursor-pointer text-xs font-medium text-gray-600 py-1 select-none list-none">
              <span>Image brief</span>
              <div class="flex items-center gap-2">
                <span :class="promptStyleClass(v)"
                  class="px-1.5 py-0.5 rounded text-xs font-medium">
                  {{ graphicFor(v)?.prompt_style }}
                </span>
                <span class="px-1.5 py-0.5 bg-gray-100 text-gray-600 rounded text-xs">
                  {{ formatLabel(graphicFor(v)?.format) }}
                </span>
                <svg class="w-3 h-3 text-gray-400 group-open:rotate-180 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"/>
                </svg>
              </div>
            </summary>
            <div class="mt-1 bg-gray-50 rounded-md p-2">
              <p class="text-xs text-gray-600 leading-relaxed whitespace-pre-wrap font-mono">{{ graphicFor(v)?.image_prompt }}</p>
              <button
                @click="copyPrompt(v)"
                class="mt-1.5 text-xs text-gray-500 hover:text-gray-800 underline">
                {{ copiedPrompt[v] ? 'Copied!' : 'Copy prompt' }}
              </button>
            </div>
          </details>
        </div>

        <!-- Caption area -->
        <div class="px-3 pb-2 flex-1">
          <textarea
            v-model="editableCaption[v]"
            class="w-full text-xs text-gray-700 leading-relaxed resize-none border border-gray-200 rounded-md p-2 focus:outline-none focus:ring-1 focus:ring-gray-300"
            rows="7"
          />
        </div>

        <!-- Action buttons -->
        <div class="px-3 pb-4 flex gap-2">
          <button @click="copyCaption(v)"
            class="flex-1 text-xs border border-gray-200 text-gray-600 py-1.5 rounded-md hover:bg-gray-50 transition">
            {{ copiedCaption[v] ? 'Copied!' : 'Copy caption' }}
          </button>
          <button
            v-if="!approved[v]"
            @click="approveVariant(v)"
            :disabled="!!uploadingVariant"
            class="flex-1 text-xs bg-green-600 text-white py-1.5 rounded-md hover:bg-green-700 transition disabled:opacity-50">
            Approve
          </button>
        </div>
      </div>
    </div>

    <!-- Recommended reason -->
    <p v-if="recommendedReason" class="text-center text-sm text-gray-500 italic">
      Recommended: Variant {{ recommendedVariant }} — {{ recommendedReason }}
    </p>

    <!-- Calendar slot -->
    <div v-if="pkg.calendar_slots.length" class="bg-white rounded-xl border border-gray-200 p-5">
      <h3 class="font-medium text-gray-800 mb-3 flex items-center gap-2">
        <svg class="w-4 h-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
            d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z"/>
        </svg>
        Scheduled
      </h3>
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
        <div><p class="text-gray-400 text-xs mb-0.5">Day</p><p class="font-medium">{{ pkg.calendar_slots[0].scheduled_day }}</p></div>
        <div><p class="text-gray-400 text-xs mb-0.5">Date</p><p class="font-medium">{{ pkg.calendar_slots[0].scheduled_date }}</p></div>
        <div><p class="text-gray-400 text-xs mb-0.5">Time (WIB)</p><p class="font-medium">{{ pkg.calendar_slots[0].scheduled_time }}</p></div>
        <div><p class="text-gray-400 text-xs mb-0.5">Channel</p><p class="font-medium">{{ pkg.calendar_slots[0].channel }}</p></div>
      </div>
      <p v-if="pkg.calendar_slots[0]?.rationale" class="text-xs text-gray-500 mt-3 italic">
        {{ pkg.calendar_slots[0].rationale }}
      </p>
    </div>

    <!-- Website copy -->
    <div v-if="pkg.website_copy.length" class="bg-white rounded-xl border border-gray-200 p-5">
      <div class="flex items-center justify-between mb-3">
        <h3 class="font-medium text-gray-800 flex items-center gap-2">
          <svg class="w-4 h-4 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
              d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
          </svg>
          Website Copy — Product
        </h3>
        <button @click="copyWebsite" class="text-xs border border-gray-200 px-2 py-1 rounded-md hover:bg-gray-50">
          {{ webCopied ? 'Copied!' : 'Copy all' }}
        </button>
      </div>
      <pre class="text-xs text-gray-600 bg-gray-50 rounded-md p-3 overflow-auto whitespace-pre-wrap">{{ websiteCopyText }}</pre>
    </div>

  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, reactive } from 'vue'
import { orchestrateApi, type CampaignPackage, type Graphic } from '../api'

const props = defineProps<{ campaignId: number }>()
const emit = defineEmits<{ (e: 'reset'): void }>()

const loading = ref(true)
const pkg = ref<CampaignPackage | null>(null)
const editableCaption = reactive<Record<string, string>>({ A: '', B: '', C: '' })
const copiedCaption = reactive<Record<string, boolean>>({ A: false, B: false, C: false })
const copiedPrompt  = reactive<Record<string, boolean>>({ A: false, B: false, C: false })
const approved  = reactive<Record<string, boolean>>({ A: false, B: false, C: false })
const uploadingVariant = ref<string | null>(null)
const uploadError = reactive<Record<string, string>>({ A: '', B: '', C: '' })
const webCopied = ref(false)
const fileInputs = reactive<Record<string, HTMLInputElement | null>>({ A: null, B: null, C: null })

const VARIANT_LABELS: Record<string, string> = {
  A: 'Lifestyle', B: 'Product-forward', C: 'Aspirational',
}

const productName = computed(() =>
  pkg.value?.campaign ? `Product #${pkg.value.campaign.product_id}` : 'Campaign'
)

const recommendedVariant = computed<string>(() => {
  const cap = pkg.value?.captions ?? []
  const rec = cap.find(c => c.improvement_suggestions?.recommended)
  return (rec?.improvement_suggestions?.recommended as string) ?? ''
})

const recommendedReason = computed<string>(() => {
  const cap = pkg.value?.captions ?? []
  const rec = cap.find(c => c.improvement_suggestions?.recommended)
  return (rec?.improvement_suggestions?.recommended_reason as string) ?? ''
})

function graphicFor(v: string): Graphic | undefined {
  return pkg.value?.graphics?.find(g => g.caption_variant === v)
}

function promptStyleClass(v: string): string {
  const style = graphicFor(v)?.prompt_style
  if (style === 'lifestyle')    return 'bg-amber-100 text-amber-700'
  if (style === 'product')      return 'bg-blue-100 text-blue-700'
  if (style === 'aspirational') return 'bg-purple-100 text-purple-700'
  return 'bg-gray-100 text-gray-600'
}

function formatLabel(fmt: string | null | undefined): string {
  if (fmt === 'feed_portrait') return 'feed portrait'
  if (fmt === 'feed_square')   return 'feed square'
  if (fmt === 'story')         return 'story'
  return fmt ?? ''
}

const websiteCopyText = computed(() => {
  const wc = pkg.value?.website_copy?.[0]
  if (!wc) return ''
  try { return JSON.stringify(JSON.parse(wc.content), null, 2) } catch { return wc.content }
})

async function load() {
  loading.value = true
  try {
    const { data } = await orchestrateApi.getCampaignPackage(props.campaignId)
    pkg.value = data
    for (const v of ['A', 'B', 'C']) {
      const c = data.captions?.find(x => x.variant === v)
      editableCaption[v] = c?.content ?? ''
    }
  } finally {
    loading.value = false
  }
}

function triggerUpload(v: string) {
  fileInputs[v]?.click()
}

async function onFileChange(v: string, event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  await doUpload(v, file)
  input.value = ''
}

async function onDrop(v: string, event: DragEvent) {
  const file = event.dataTransfer?.files?.[0]
  if (!file) return
  await doUpload(v, file)
}

async function doUpload(v: string, file: File) {
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    uploadError[v] = 'Only JPG, PNG, or WebP allowed'
    return
  }
  if (file.size > 10 * 1024 * 1024) {
    uploadError[v] = 'File exceeds 10 MB'
    return
  }
  uploadError[v] = ''
  const graphic = graphicFor(v)
  if (!graphic) return

  uploadingVariant.value = v
  try {
    await orchestrateApi.uploadGraphicImage(graphic.id, file)
    await load()
  } catch {
    uploadError[v] = 'Upload failed. Please try again.'
  } finally {
    uploadingVariant.value = null
  }
}

async function copyCaption(v: string) {
  try { await navigator.clipboard.writeText(editableCaption[v]) } catch { /* noop */ }
  copiedCaption[v] = true
  setTimeout(() => { copiedCaption[v] = false }, 2000)
}

async function copyPrompt(v: string) {
  const prompt = graphicFor(v)?.image_prompt ?? ''
  try { await navigator.clipboard.writeText(prompt) } catch { /* noop */ }
  copiedPrompt[v] = true
  setTimeout(() => { copiedPrompt[v] = false }, 2000)
}

async function copyWebsite() {
  try { await navigator.clipboard.writeText(websiteCopyText.value) } catch { /* noop */ }
  webCopied.value = true
  setTimeout(() => { webCopied.value = false }, 2000)
}

async function approveVariant(v: string) {
  await orchestrateApi.approveCampaign(props.campaignId, [v])
  approved[v] = true
}

async function approveAll() {
  await orchestrateApi.approveCampaign(props.campaignId, ['A', 'B', 'C'])
  approved.A = approved.B = approved.C = true
}

onMounted(load)
</script>
