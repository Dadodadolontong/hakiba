<template>
  <div class="min-h-screen bg-gray-50">
    <header class="bg-white border-b border-gray-200 px-6 py-4">
      <div class="max-w-7xl mx-auto flex items-center justify-between">
        <h1 class="text-xl font-bold text-gray-900">Hakiba AI Platform</h1>
        <nav class="flex items-center gap-2">
          <router-link to="/launch" class="text-sm font-semibold bg-gray-900 text-white px-4 py-1.5 rounded-lg hover:bg-gray-700 transition">
            Launch Campaign
          </router-link>
          <router-link to="/studio" class="text-sm font-medium text-gray-700 border border-gray-300 px-3 py-1.5 rounded-lg hover:bg-gray-50 transition">
            Studio
          </router-link>
          <router-link to="/generate" class="text-sm font-medium text-gray-500 px-3 py-1.5 rounded-lg hover:bg-gray-100 transition">
            Captions
          </router-link>
        </nav>
      </div>
    </header>

    <main class="max-w-7xl mx-auto px-6 py-8">
      <div class="mb-6">
        <h2 class="text-2xl font-semibold text-gray-800">Dashboard</h2>
        <p class="text-gray-500 mt-1">Manage your brands and campaigns</p>
      </div>

      <!-- Stats row -->
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
        <div class="bg-white rounded-lg border border-gray-200 p-5">
          <p class="text-sm text-gray-500">Brands</p>
          <p class="text-3xl font-bold text-gray-900 mt-1">{{ brandStore.brands.length }}</p>
        </div>
        <div class="bg-white rounded-lg border border-gray-200 p-5">
          <p class="text-sm text-gray-500">Active Campaigns</p>
          <p class="text-3xl font-bold text-gray-900 mt-1">0</p>
        </div>
        <div class="bg-white rounded-lg border border-gray-200 p-5">
          <p class="text-sm text-gray-500">Generated Content</p>
          <p class="text-3xl font-bold text-gray-900 mt-1">0</p>
        </div>
      </div>

      <!-- Brands list -->
      <div class="bg-white rounded-lg border border-gray-200">
        <div class="px-5 py-4 border-b border-gray-200 flex items-center justify-between">
          <h3 class="font-medium text-gray-800">Brands</h3>
          <button
            @click="showCreate = true"
            class="text-sm bg-gray-900 text-white px-3 py-1.5 rounded-md hover:bg-gray-700 transition"
          >
            + Add Brand
          </button>
        </div>

        <div v-if="brandStore.loading" class="p-6 text-center text-gray-400">Loading...</div>
        <div v-else-if="brandStore.brands.length === 0" class="p-6 text-center text-gray-400">
          No brands yet. Add your first brand.
        </div>
        <ul v-else class="divide-y divide-gray-100">
          <li
            v-for="brand in brandStore.brands"
            :key="brand.id"
            class="px-5 py-4 flex items-center justify-between hover:bg-gray-50"
          >
            <router-link :to="`/brands/${brand.id}`" class="flex-1 min-w-0">
              <p class="font-medium text-gray-900 hover:text-blue-700 transition">{{ brand.name }}</p>
              <p class="text-sm text-gray-500">@{{ brand.handle }}</p>
            </router-link>
            <router-link
              :to="`/brands/${brand.id}/products`"
              class="text-sm text-blue-600 hover:underline ml-4 flex-shrink-0"
            >
              Products →
            </router-link>
          </li>
        </ul>
      </div>

      <!-- Create Brand Modal -->
      <div
        v-if="showCreate"
        class="fixed inset-0 bg-black/40 flex items-center justify-center z-50"
        @click.self="showCreate = false"
      >
        <div class="bg-white rounded-xl shadow-xl p-6 w-full max-w-md mx-4">
          <h3 class="font-semibold text-lg mb-4">New Brand</h3>
          <form @submit.prevent="submitCreate" class="space-y-3">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Name *</label>
              <input v-model="form.name" required class="input" placeholder="Hakiba" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Handle *</label>
              <input v-model="form.handle" required class="input" placeholder="hakiba.id" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Tone</label>
              <input v-model="form.tone" class="input" placeholder="casual, practical, warm" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Target Audience</label>
              <textarea v-model="form.target_audience" class="input" rows="2" />
            </div>
            <div class="flex gap-2 pt-2">
              <button type="submit" class="flex-1 bg-gray-900 text-white py-2 rounded-md hover:bg-gray-700">
                Create
              </button>
              <button type="button" @click="showCreate = false" class="flex-1 border border-gray-300 py-2 rounded-md hover:bg-gray-50">
                Cancel
              </button>
            </div>
          </form>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useBrandStore } from '../stores/brand'

const brandStore = useBrandStore()
const showCreate = ref(false)
const form = ref({
  name: '',
  handle: '',
  tone: '',
  target_audience: '',
})

onMounted(() => {
  brandStore.fetchBrands()
})

async function submitCreate() {
  await brandStore.createBrand({
    name: form.value.name,
    handle: form.value.handle,
    tone: form.value.tone || undefined,
    target_audience: form.value.target_audience || undefined,
  })
  showCreate.value = false
  form.value = { name: '', handle: '', tone: '', target_audience: '' }
}
</script>

<style scoped>
.input {
  @apply w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-400;
}
</style>
