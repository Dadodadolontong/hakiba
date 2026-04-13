<template>
  <div class="min-h-screen bg-gray-50">
    <header class="bg-white border-b border-gray-200 px-6 py-4">
      <div class="max-w-3xl mx-auto flex items-center justify-between">
        <div class="flex items-center gap-3">
          <router-link to="/" class="text-gray-400 hover:text-gray-700 text-sm">← Dashboard</router-link>
          <span class="text-gray-300">/</span>
          <h1 class="text-lg font-bold text-gray-900">
            {{ brand?.name ?? 'Brand' }}
          </h1>
          <span class="text-sm text-gray-400">@{{ brand?.handle }}</span>
        </div>
        <router-link
          :to="`/brands/${brandId}/products`"
          class="text-sm text-gray-600 border border-gray-300 px-3 py-1.5 rounded-lg hover:bg-gray-50 transition">
          Products →
        </router-link>
      </div>
    </header>

    <main class="max-w-3xl mx-auto px-6 py-8 space-y-6">

      <div v-if="brandStore.loading && !brand" class="text-center py-12 text-gray-400">Loading...</div>

      <template v-else-if="brand">

        <!-- Save bar -->
        <div v-if="dirty"
          class="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 flex items-center justify-between">
          <p class="text-sm text-amber-700">You have unsaved changes.</p>
          <div class="flex gap-2">
            <button @click="discardChanges"
              class="text-sm text-amber-600 hover:text-amber-800 px-3 py-1.5 rounded-md border border-amber-300 hover:bg-amber-100">
              Discard
            </button>
            <button @click="save" :disabled="saving"
              class="text-sm bg-amber-600 text-white px-4 py-1.5 rounded-md hover:bg-amber-700 disabled:opacity-50">
              {{ saving ? 'Saving…' : 'Save changes' }}
            </button>
          </div>
        </div>

        <!-- Success toast -->
        <div v-if="savedOk"
          class="bg-green-50 border border-green-200 rounded-xl px-4 py-3 text-sm text-green-700">
          ✓ Brand saved successfully.
        </div>

        <!-- Error -->
        <div v-if="saveError"
          class="bg-red-50 border border-red-200 rounded-xl px-4 py-3 text-sm text-red-700">
          {{ saveError }}
        </div>

        <!-- Section: Basic Info -->
        <section class="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
          <div class="px-5 py-4">
            <h2 class="text-sm font-semibold text-gray-700 uppercase tracking-wide">Basic Info</h2>
          </div>
          <div class="px-5 py-4 grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="label">Brand Name <span class="text-red-400">*</span></label>
              <input v-model="form.name" @input="markDirty" class="input" placeholder="Hakiba" />
            </div>
            <div>
              <label class="label">Instagram Handle <span class="text-red-400">*</span></label>
              <div class="relative">
                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm">@</span>
                <input v-model="form.handle" @input="markDirty" class="input pl-7" placeholder="hakiba.id" />
              </div>
            </div>
            <div>
              <label class="label">Language Mix</label>
              <input v-model="form.language_mix" @input="markDirty" class="input"
                placeholder="e.g. Bahasa+English" />
            </div>
          </div>
        </section>

        <!-- Section: Voice & Tone -->
        <section class="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
          <div class="px-5 py-4">
            <h2 class="text-sm font-semibold text-gray-700 uppercase tracking-wide">Voice & Tone</h2>
          </div>
          <div class="px-5 py-4 space-y-4">
            <div>
              <label class="label">Tone</label>
              <input v-model="form.tone" @input="markDirty" class="input"
                placeholder="e.g. casual, practical, warm" />
              <p class="text-xs text-gray-400 mt-1">Comma-separated adjectives used to guide caption style.</p>
            </div>
            <div>
              <label class="label">Target Audience</label>
              <textarea v-model="form.target_audience" @input="markDirty" class="input" rows="2"
                placeholder="e.g. Young professional women 22-32 urban Indonesia" />
            </div>
          </div>
        </section>

        <!-- Section: Social Config -->
        <section class="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
          <div class="px-5 py-4">
            <h2 class="text-sm font-semibold text-gray-700 uppercase tracking-wide">Social Config</h2>
          </div>
          <div class="px-5 py-4 space-y-4">
            <div>
              <label class="label">Competitor Handles</label>
              <div class="flex gap-2 mb-2 flex-wrap">
                <span
                  v-for="(h, i) in form.competitor_handles"
                  :key="i"
                  class="flex items-center gap-1 px-2 py-0.5 bg-gray-100 text-gray-700 text-sm rounded-full">
                  @{{ h }}
                  <button @click="removeCompetitor(i)" class="text-gray-400 hover:text-gray-700 ml-0.5">×</button>
                </span>
              </div>
              <div class="flex gap-2">
                <input v-model="newCompetitor" @keydown.enter.prevent="addCompetitor"
                  class="input flex-1" placeholder="Add handle and press Enter" />
                <button @click="addCompetitor"
                  class="text-sm border border-gray-300 px-3 rounded-md hover:bg-gray-50">Add</button>
              </div>
            </div>

            <div>
              <label class="label">Monitored Hashtags</label>
              <div class="flex gap-2 mb-2 flex-wrap">
                <span
                  v-for="(h, i) in form.monitored_hashtags"
                  :key="i"
                  class="flex items-center gap-1 px-2 py-0.5 bg-blue-50 text-blue-700 text-sm rounded-full">
                  #{{ h }}
                  <button @click="removeHashtag(i)" class="text-blue-400 hover:text-blue-700 ml-0.5">×</button>
                </span>
              </div>
              <div class="flex gap-2">
                <input v-model="newHashtag" @keydown.enter.prevent="addHashtag"
                  class="input flex-1" placeholder="Add hashtag and press Enter" />
                <button @click="addHashtag"
                  class="text-sm border border-gray-300 px-3 rounded-md hover:bg-gray-50">Add</button>
              </div>
            </div>
          </div>
        </section>

        <!-- Section: Meta -->
        <section class="bg-white rounded-xl border border-gray-200 divide-y divide-gray-100">
          <div class="px-5 py-4">
            <h2 class="text-sm font-semibold text-gray-700 uppercase tracking-wide">Info</h2>
          </div>
          <div class="px-5 py-4 grid grid-cols-2 gap-4 text-sm text-gray-600">
            <div>
              <p class="text-xs text-gray-400 mb-0.5">Brand ID</p>
              <p class="font-mono">{{ brand.id }}</p>
            </div>
            <div>
              <p class="text-xs text-gray-400 mb-0.5">Created</p>
              <p>{{ formatDate(brand.created_at) }}</p>
            </div>
            <div>
              <p class="text-xs text-gray-400 mb-0.5">Last updated</p>
              <p>{{ formatDate(brand.updated_at) }}</p>
            </div>
          </div>
        </section>

        <!-- Bottom save button (always visible) -->
        <div class="flex justify-end pb-8">
          <button @click="save" :disabled="!dirty || saving"
            :class="[
              'px-6 py-2 rounded-lg text-sm font-medium transition',
              dirty ? 'bg-gray-900 text-white hover:bg-gray-700' : 'bg-gray-100 text-gray-400 cursor-not-allowed'
            ]">
            {{ saving ? 'Saving…' : 'Save changes' }}
          </button>
        </div>

      </template>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useBrandStore } from '../stores/brand'

const route  = useRoute()
const brandStore = useBrandStore()

const brandId = computed(() => Number(route.params.brandId))
const brand   = computed(() => brandStore.currentBrand)

const dirty    = ref(false)
const saving   = ref(false)
const savedOk  = ref(false)
const saveError = ref('')

const newCompetitor = ref('')
const newHashtag    = ref('')

interface BrandForm {
  name: string
  handle: string
  tone: string
  target_audience: string
  language_mix: string
  competitor_handles: string[]
  monitored_hashtags: string[]
}

const form = ref<BrandForm>({
  name: '',
  handle: '',
  tone: '',
  target_audience: '',
  language_mix: '',
  competitor_handles: [],
  monitored_hashtags: [],
})

function populateForm() {
  const b = brand.value
  if (!b) return
  form.value = {
    name:                b.name ?? '',
    handle:              b.handle ?? '',
    tone:                b.tone ?? '',
    target_audience:     b.target_audience ?? '',
    language_mix:        b.language_mix ?? '',
    competitor_handles:  [...(b.competitor_handles ?? [])],
    monitored_hashtags:  [...(b.monitored_hashtags ?? [])],
  }
  dirty.value = false
}

function markDirty() {
  dirty.value = true
  savedOk.value = false
}

function discardChanges() {
  populateForm()
  saveError.value = ''
}

function addCompetitor() {
  const v = newCompetitor.value.trim().replace(/^@/, '')
  if (v && !form.value.competitor_handles.includes(v)) {
    form.value.competitor_handles.push(v)
    markDirty()
  }
  newCompetitor.value = ''
}

function removeCompetitor(i: number) {
  form.value.competitor_handles.splice(i, 1)
  markDirty()
}

function addHashtag() {
  const v = newHashtag.value.trim().replace(/^#/, '')
  if (v && !form.value.monitored_hashtags.includes(v)) {
    form.value.monitored_hashtags.push(v)
    markDirty()
  }
  newHashtag.value = ''
}

function removeHashtag(i: number) {
  form.value.monitored_hashtags.splice(i, 1)
  markDirty()
}

async function save() {
  if (!dirty.value) return
  saving.value = true
  saveError.value = ''
  try {
    await brandStore.updateBrand(brandId.value, {
      name:               form.value.name,
      handle:             form.value.handle,
      tone:               form.value.tone || undefined,
      target_audience:    form.value.target_audience || undefined,
      language_mix:       form.value.language_mix || undefined,
      competitor_handles: form.value.competitor_handles.length ? form.value.competitor_handles : undefined,
      monitored_hashtags: form.value.monitored_hashtags.length ? form.value.monitored_hashtags : undefined,
    })
    dirty.value = false
    savedOk.value = true
    setTimeout(() => { savedOk.value = false }, 3000)
  } catch (e: unknown) {
    saveError.value = e instanceof Error ? e.message : 'Save failed'
  } finally {
    saving.value = false
  }
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

onMounted(async () => {
  await brandStore.fetchBrand(brandId.value)
  populateForm()
})

watch(() => brand.value?.id, () => {
  populateForm()
})
</script>

<style scoped>
.label { @apply block text-sm font-medium text-gray-700 mb-1.5; }
.input { @apply w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-400 bg-white; }
</style>
