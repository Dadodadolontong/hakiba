<template>
  <div class="min-h-screen bg-gray-50">
    <header class="bg-white border-b border-gray-200 px-6 py-4">
      <div class="max-w-6xl mx-auto flex items-center justify-between">
        <div class="flex items-center gap-4">
          <router-link to="/" class="text-gray-400 hover:text-gray-700 text-sm">← Dashboard</router-link>
          <h1 class="text-xl font-bold text-gray-900">Graphic Studio</h1>
        </div>
        <div class="text-sm text-gray-500">
          <span class="font-medium text-gray-800">{{ totalPrompts }}</span> prompts ·
          <span class="font-medium text-gray-800">{{ totalUploaded }}</span> images uploaded
        </div>
      </div>
    </header>

    <main class="max-w-6xl mx-auto px-6 py-8">
      <!-- Filter bar -->
      <div class="flex gap-3 mb-6 flex-wrap">
        <select v-model="filterCampaign" class="input-sm">
          <option value="">All campaigns</option>
          <option v-for="id in campaignIds" :key="id" :value="id">Campaign #{{ id }}</option>
        </select>
        <select v-model="filterStatus" class="input-sm">
          <option value="">All statuses</option>
          <option value="prompt_ready">Prompt ready</option>
          <option value="image_uploaded">Image uploaded</option>
          <option value="approved">Approved</option>
        </select>
        <button @click="load" class="text-sm border border-gray-300 px-3 py-1 rounded-md hover:bg-gray-50">
          Refresh
        </button>
      </div>

      <div v-if="loading" class="text-center py-12 text-gray-400">Loading...</div>

      <div v-else-if="filtered.length === 0" class="text-center py-12 text-gray-400">
        No graphic prompts yet. Launch a campaign to generate image briefs.
      </div>

      <!-- Grid -->
      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="g in filtered"
          :key="g.id"
          class="bg-white rounded-xl border border-gray-200 overflow-hidden flex flex-col"
        >
          <!-- Image area -->
          <div
            class="aspect-square bg-gray-100 relative cursor-pointer group"
            @click="triggerUpload(g.id)"
            @dragover.prevent
            @drop.prevent="onDrop(g.id, $event)"
          >
            <img
              v-if="g.status === 'image_uploaded' && g.upload_filename"
              :src="`/uploads/${g.upload_filename}`"
              :alt="`Graphic ${g.id}`"
              class="w-full h-full object-cover"
            />
            <div v-else
              class="w-full h-full flex flex-col items-center justify-center gap-2 text-gray-400 group-hover:bg-gray-50 transition">
              <svg class="w-10 h-10" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5"
                  d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"/>
              </svg>
              <span class="text-sm">Upload image</span>
            </div>

            <!-- Uploading overlay -->
            <div v-if="uploadingId === g.id"
              class="absolute inset-0 bg-white/75 flex items-center justify-center">
              <svg class="animate-spin w-8 h-8 text-blue-500" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/>
                <path class="opacity-75" fill="currentColor"
                  d="M4 12a8 8 0 018-8v4l3-3-3-3v4a8 8 0 00-8 8h4l-3 3 3 3H4z"/>
              </svg>
            </div>

            <input
              :ref="el => fileInputs[g.id] = el as HTMLInputElement"
              type="file"
              accept="image/jpeg,image/png,image/webp"
              class="hidden"
              @change="onFileChange(g.id, $event)"
            />
          </div>

          <!-- Card body -->
          <div class="p-3 flex flex-col gap-2 flex-1">
            <!-- Badges row -->
            <div class="flex items-center gap-1.5 flex-wrap">
              <span class="px-1.5 py-0.5 bg-gray-800 text-white text-xs font-semibold rounded">
                {{ g.caption_variant }}
              </span>
              <span class="px-1.5 py-0.5 bg-gray-100 text-gray-600 text-xs rounded">
                {{ formatLabel(g.format) }}
              </span>
              <span :class="statusClass(g.status)" class="px-1.5 py-0.5 text-xs rounded">
                {{ g.status.replace(/_/g, ' ') }}
              </span>
              <span class="ml-auto text-xs text-gray-400">Campaign #{{ g.campaign_id }}</span>
            </div>

            <!-- Image prompt (truncated) -->
            <div v-if="g.image_prompt">
              <p
                class="text-xs text-gray-600 leading-relaxed font-mono"
                :class="expanded[g.id] ? '' : 'line-clamp-3'"
              >{{ g.image_prompt }}</p>
              <div class="flex items-center gap-3 mt-1">
                <button @click.stop="expanded[g.id] = !expanded[g.id]"
                  class="text-xs text-gray-400 hover:text-gray-700">
                  {{ expanded[g.id] ? 'Show less' : 'Show more' }}
                </button>
                <button @click.stop="copyPrompt(g.id, g.image_prompt)"
                  class="text-xs text-gray-400 hover:text-gray-700 underline">
                  {{ copiedId === g.id ? 'Copied!' : 'Copy prompt' }}
                </button>
              </div>
            </div>

            <!-- Actions -->
            <div class="flex gap-2 mt-auto pt-1">
              <button
                v-if="g.status !== 'image_uploaded'"
                @click.stop="triggerUpload(g.id)"
                class="flex-1 text-xs bg-gray-900 text-white py-1.5 rounded-md hover:bg-gray-700 transition">
                Upload
              </button>
              <template v-else>
                <button
                  @click.stop="triggerUpload(g.id)"
                  class="flex-1 text-xs border border-gray-300 text-gray-600 py-1.5 rounded-md hover:bg-gray-50">
                  Replace
                </button>
                <a
                  :href="`/uploads/${g.upload_filename}`"
                  download
                  class="flex-1 text-xs border border-gray-300 text-gray-600 py-1.5 rounded-md hover:bg-gray-50 text-center"
                  @click.stop
                >
                  Download
                </a>
                <button
                  @click.stop="deleteImage(g.id)"
                  class="text-xs text-red-500 hover:text-red-700 px-1">
                  Delete
                </button>
              </template>
            </div>
            <p v-if="uploadErrors[g.id]" class="text-xs text-red-500">{{ uploadErrors[g.id] }}</p>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive, onMounted } from 'vue'
import { orchestrateApi, type Graphic } from '../api'

const graphics = ref<Graphic[]>([])
const loading = ref(true)
const filterCampaign = ref('')
const filterStatus = ref('')
const uploadingId = ref<number | null>(null)
const copiedId = ref<number | null>(null)
const expanded = reactive<Record<number, boolean>>({})
const uploadErrors = reactive<Record<number, string>>({})
const fileInputs = reactive<Record<number, HTMLInputElement | null>>({})

const campaignIds = computed(() =>
  [...new Set(graphics.value.map(g => g.campaign_id).filter(Boolean))]
)

const filtered = computed(() =>
  graphics.value.filter(g => {
    if (filterCampaign.value && g.campaign_id !== Number(filterCampaign.value)) return false
    if (filterStatus.value && g.status !== filterStatus.value) return false
    return true
  })
)

const totalPrompts  = computed(() => graphics.value.length)
const totalUploaded = computed(() => graphics.value.filter(g => g.status === 'image_uploaded').length)

function formatLabel(fmt: string | null): string {
  if (fmt === 'feed_portrait') return 'feed portrait'
  if (fmt === 'feed_square')   return 'feed square'
  if (fmt === 'story')         return 'story'
  return fmt ?? ''
}

function statusClass(status: string): string {
  if (status === 'image_uploaded') return 'bg-green-100 text-green-700'
  if (status === 'approved')       return 'bg-blue-100 text-blue-700'
  return 'bg-gray-100 text-gray-500'
}

async function load() {
  loading.value = true
  try {
    const { data } = await orchestrateApi.listGraphics()
    graphics.value = data
  } finally {
    loading.value = false
  }
}

function triggerUpload(id: number) {
  fileInputs[id]?.click()
}

async function onFileChange(id: number, event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  await doUpload(id, file)
  input.value = ''
}

async function onDrop(id: number, event: DragEvent) {
  const file = event.dataTransfer?.files?.[0]
  if (!file) return
  await doUpload(id, file)
}

async function doUpload(id: number, file: File) {
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
    uploadErrors[id] = 'Only JPG, PNG, WebP allowed'
    return
  }
  if (file.size > 10 * 1024 * 1024) {
    uploadErrors[id] = 'File exceeds 10 MB'
    return
  }
  uploadErrors[id] = ''
  uploadingId.value = id
  try {
    await orchestrateApi.uploadGraphicImage(id, file)
    await load()
  } catch {
    uploadErrors[id] = 'Upload failed'
  } finally {
    uploadingId.value = null
  }
}

async function deleteImage(id: number) {
  uploadingId.value = id
  try {
    await orchestrateApi.deleteGraphicImage(id)
    await load()
  } finally {
    uploadingId.value = null
  }
}

async function copyPrompt(id: number, prompt: string | null) {
  if (!prompt) return
  try { await navigator.clipboard.writeText(prompt) } catch { /* noop */ }
  copiedId.value = id
  setTimeout(() => { copiedId.value = null }, 2000)
}

onMounted(load)
</script>

<style scoped>
.input-sm { @apply border border-gray-300 rounded-md px-3 py-1.5 text-sm bg-white focus:outline-none focus:ring-1 focus:ring-gray-400; }
.line-clamp-3 { display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
</style>
