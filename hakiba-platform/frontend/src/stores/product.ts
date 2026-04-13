import { defineStore } from 'pinia'
import { ref } from 'vue'
import { productsApi } from '../api'
import type { Product, ProductCreate } from '../types'

export const useProductStore = defineStore('product', () => {
  const products = ref<Product[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchProducts(brandId: number) {
    loading.value = true
    error.value = null
    try {
      const { data } = await productsApi.list(brandId)
      products.value = data
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to fetch products'
    } finally {
      loading.value = false
    }
  }

  async function createProduct(brandId: number, payload: ProductCreate) {
    loading.value = true
    error.value = null
    try {
      const { data } = await productsApi.create(brandId, payload)
      products.value.push(data)
      return data
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to create product'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function deleteProduct(id: number) {
    loading.value = true
    error.value = null
    try {
      await productsApi.delete(id)
      products.value = products.value.filter((p) => p.id !== id)
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to delete product'
      throw e
    } finally {
      loading.value = false
    }
  }

  return { products, loading, error, fetchProducts, createProduct, deleteProduct }
})
