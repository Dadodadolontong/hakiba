import { defineStore } from 'pinia'
import { ref } from 'vue'
import { brandsApi } from '../api'
import type { Brand, BrandCreate } from '../types'

export const useBrandStore = defineStore('brand', () => {
  const brands = ref<Brand[]>([])
  const currentBrand = ref<Brand | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchBrands() {
    loading.value = true
    error.value = null
    try {
      const { data } = await brandsApi.list()
      brands.value = data
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to fetch brands'
    } finally {
      loading.value = false
    }
  }

  async function fetchBrand(id: number) {
    loading.value = true
    error.value = null
    try {
      const { data } = await brandsApi.get(id)
      currentBrand.value = data
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to fetch brand'
    } finally {
      loading.value = false
    }
  }

  async function createBrand(payload: BrandCreate) {
    loading.value = true
    error.value = null
    try {
      const { data } = await brandsApi.create(payload)
      brands.value.push(data)
      return data
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to create brand'
      throw e
    } finally {
      loading.value = false
    }
  }

  async function updateBrand(id: number, payload: Partial<BrandCreate>) {
    loading.value = true
    error.value = null
    try {
      const { data } = await brandsApi.update(id, payload)
      currentBrand.value = data
      const idx = brands.value.findIndex(b => b.id === id)
      if (idx >= 0) brands.value[idx] = data
      return data
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to update brand'
      throw e
    } finally {
      loading.value = false
    }
  }

  return { brands, currentBrand, loading, error, fetchBrands, fetchBrand, createBrand, updateBrand }
})
