<template>
  <div class="min-h-screen bg-gray-50">
    <header class="bg-white border-b border-gray-200 px-6 py-4">
      <div class="max-w-7xl mx-auto flex items-center gap-3">
        <router-link to="/" class="text-gray-400 hover:text-gray-700">← Back</router-link>
        <h1 class="text-xl font-bold text-gray-900">
          {{ brandStore.currentBrand?.name ?? 'Brand' }} — Products
        </h1>
      </div>
    </header>

    <main class="max-w-7xl mx-auto px-6 py-8">
      <div class="bg-white rounded-lg border border-gray-200">
        <div class="px-5 py-4 border-b border-gray-200 flex items-center justify-between">
          <h3 class="font-medium text-gray-800">Products</h3>
          <button
            @click="showCreate = true"
            class="text-sm bg-gray-900 text-white px-3 py-1.5 rounded-md hover:bg-gray-700 transition"
          >
            + Add Product
          </button>
        </div>

        <div v-if="productStore.loading" class="p-6 text-center text-gray-400">Loading...</div>
        <div v-else-if="productStore.products.length === 0" class="p-6 text-center text-gray-400">
          No products yet.
        </div>
        <table v-else class="w-full text-sm">
          <thead>
            <tr class="border-b border-gray-100 text-left text-gray-500">
              <th class="px-5 py-3 font-medium">Name</th>
              <th class="px-5 py-3 font-medium">Color</th>
              <th class="px-5 py-3 font-medium">Price</th>
              <th class="px-5 py-3 font-medium">Goal</th>
              <th class="px-5 py-3 font-medium">Status</th>
              <th class="px-5 py-3"></th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-50">
            <tr
              v-for="product in productStore.products"
              :key="product.id"
              class="hover:bg-gray-50"
            >
              <td class="px-5 py-3 font-medium text-gray-900">{{ product.name }}</td>
              <td class="px-5 py-3 text-gray-500">{{ product.color ?? '—' }}</td>
              <td class="px-5 py-3 text-gray-500">
                {{ product.price ? `Rp ${Number(product.price).toLocaleString('id-ID')}` : '—' }}
              </td>
              <td class="px-5 py-3">
                <span class="px-2 py-0.5 rounded-full text-xs font-medium bg-blue-50 text-blue-700">
                  {{ product.post_goal }}
                </span>
              </td>
              <td class="px-5 py-3">
                <span
                  :class="product.status === 'active' ? 'bg-green-50 text-green-700' : 'bg-gray-100 text-gray-500'"
                  class="px-2 py-0.5 rounded-full text-xs font-medium"
                >
                  {{ product.status }}
                </span>
              </td>
              <td class="px-5 py-3">
                <button
                  @click="removeProduct(product.id)"
                  class="text-red-400 hover:text-red-600 text-xs"
                >
                  Delete
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Create Product Modal -->
      <div
        v-if="showCreate"
        class="fixed inset-0 bg-black/40 flex items-center justify-center z-50"
        @click.self="showCreate = false"
      >
        <div class="bg-white rounded-xl shadow-xl p-6 w-full max-w-md mx-4">
          <h3 class="font-semibold text-lg mb-4">New Product</h3>
          <form @submit.prevent="submitCreate" class="space-y-3">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Name *</label>
              <input v-model="form.name" required class="input" placeholder="Tote Bag Linen" />
            </div>
            <div class="grid grid-cols-2 gap-3">
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">Color</label>
                <input v-model="form.color" class="input" placeholder="Stone" />
              </div>
              <div>
                <label class="block text-sm font-medium text-gray-700 mb-1">Material</label>
                <input v-model="form.material" class="input" placeholder="Linen" />
              </div>
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Price (IDR)</label>
              <input v-model.number="form.price" type="number" class="input" placeholder="299000" />
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Post Goal</label>
              <select v-model="form.post_goal" class="input">
                <option value="awareness">Awareness</option>
                <option value="sell">Sell</option>
                <option value="engagement">Engagement</option>
              </select>
            </div>
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Notes</label>
              <textarea v-model="form.notes" class="input" rows="2" />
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
import { useRoute } from 'vue-router'
import { useBrandStore } from '../stores/brand'
import { useProductStore } from '../stores/product'

const route = useRoute()
const brandId = Number(route.params.brandId)

const brandStore = useBrandStore()
const productStore = useProductStore()
const showCreate = ref(false)
const form = ref({
  name: '',
  color: '',
  material: '',
  price: undefined as number | undefined,
  post_goal: 'awareness' as 'awareness' | 'sell' | 'engagement',
  notes: '',
})

onMounted(async () => {
  await Promise.all([
    brandStore.fetchBrand(brandId),
    productStore.fetchProducts(brandId),
  ])
})

async function submitCreate() {
  await productStore.createProduct(brandId, {
    name: form.value.name,
    color: form.value.color || undefined,
    material: form.value.material || undefined,
    price: form.value.price,
    post_goal: form.value.post_goal,
    notes: form.value.notes || undefined,
  })
  showCreate.value = false
  form.value = { name: '', color: '', material: '', price: undefined, post_goal: 'awareness', notes: '' }
}

async function removeProduct(id: number) {
  if (confirm('Delete this product?')) {
    await productStore.deleteProduct(id)
  }
}
</script>

<style scoped>
.input {
  @apply w-full border border-gray-300 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-400;
}
</style>
