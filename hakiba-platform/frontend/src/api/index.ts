import axios from 'axios'
import type { Brand, BrandCreate, Product, ProductCreate } from '../types'

const api = axios.create({
  baseURL: '',  // relative — proxied by Vite to backend
  headers: { 'Content-Type': 'application/json' },
})

// ── Brands ────────────────────────────────────────────────────────────────────
export const brandsApi = {
  list: () => api.get<Brand[]>('/api/v1/brands'),
  get:  (id: number) => api.get<Brand>(`/api/v1/brands/${id}`),
  create: (data: BrandCreate) => api.post<Brand>('/api/v1/brands', data),
  update: (id: number, data: Partial<BrandCreate>) =>
    api.put<Brand>(`/api/v1/brands/${id}`, data),
}

// ── Products ──────────────────────────────────────────────────────────────────
export const productsApi = {
  list:   (brandId: number) => api.get<Product[]>(`/api/v1/brands/${brandId}/products`),
  create: (brandId: number, data: ProductCreate) =>
    api.post<Product>(`/api/v1/brands/${brandId}/products`, data),
  update: (id: number, data: Partial<ProductCreate>) =>
    api.put<Product>(`/api/v1/products/${id}`, data),
  delete: (id: number) => api.delete(`/api/v1/products/${id}`),
}

// ── Caption generation ────────────────────────────────────────────────────────
export interface GenerateCaptionsPayload {
  product_id: number
  post_goal?: string
  override_notes?: string
}

export interface JobResponse {
  job_id: string
  status: 'pending' | 'running' | 'complete' | 'failed'
  result: Record<string, unknown> | null
  error: string | null
  progress: Record<string, string>
}

export interface CaptionVariants {
  variant_a: string
  variant_b: string
  variant_c: string
  recommended: 'A' | 'B' | 'C'
  recommended_reason: string
  content_ids: Record<string, number>
}

export const captionApi = {
  generate: (data: GenerateCaptionsPayload) =>
    api.post<{ job_id: string }>('/api/v1/generate/captions', data),
  getJob: (jobId: string) => api.get<JobResponse>(`/api/v1/jobs/${jobId}`),
  approveContent: (contentId: number) =>
    api.put<{ id: number; status: string }>(`/api/v1/content/${contentId}/approve`),
}

// ── Orchestration ─────────────────────────────────────────────────────────────
export interface LaunchCampaignPayload {
  product_id: number
  post_goal: string
  override_notes?: string
}

export interface OrchestrationJob {
  status: 'pending' | 'running' | 'complete' | 'failed'
  progress: { step: string; message: string }
  result: Record<string, unknown> | null
  error: string | null
}

export interface Graphic {
  id: number
  brand_id: number
  product_id: number | null
  campaign_id: number | null
  caption_variant: string
  image_prompt: string | null
  prompt_style: string | null
  format: string
  upload_url: string | null
  upload_filename: string | null
  engine: string
  status: string
  created_at: string
  updated_at: string
}

export interface CampaignPackage {
  campaign: {
    id: number
    brand_id: number
    product_id: number
    post_goal: string
    status: string
    override_notes: string | null
    context_snapshot: Record<string, unknown> | null
    approved_at: string | null
    posted_at: string | null
  }
  captions: Array<{
    id: number
    content_type: string
    channel: string
    variant: string
    content: string
    status: string
    skill_used: string | null
    improvement_suggestions: Record<string, unknown> | null
  }>
  graphics: Graphic[]
  calendar_slots: Array<{
    id: number
    scheduled_day: string
    scheduled_date: string
    scheduled_time: string
    channel: string
    post_type: string
    caption_variant: string | null
    rationale: string | null
    status: string
  }>
  website_copy: Array<{
    id: number
    content_type: string
    channel: string
    variant: string | null
    content: string
    status: string
  }>
}

export const orchestrateApi = {
  launch: (data: LaunchCampaignPayload) =>
    api.post<{ job_id: string; campaign_id: number }>('/api/v1/orchestrate/launch-campaign', data),

  getJob: (jobId: string) =>
    api.get<OrchestrationJob>(`/api/v1/orchestrate/jobs/${jobId}`),

  getCampaignPackage: (campaignId: number) =>
    api.get<CampaignPackage>(`/api/v1/orchestrate/campaigns/${campaignId}`),

  approveCampaign: (campaignId: number, approvedVariants: string[]) =>
    api.put(`/api/v1/orchestrate/campaigns/${campaignId}/approve`, {
      approved_variants: approvedVariants,
    }),

  uploadGraphicImage: (graphicId: number, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return api.post<Graphic>(`/api/v1/graphics/${graphicId}/upload`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  deleteGraphicImage: (graphicId: number) =>
    api.delete<Graphic>(`/api/v1/graphics/${graphicId}/image`),

  listGraphics: (params?: { brand_id?: number; campaign_id?: number; status?: string }) =>
    api.get<Graphic[]>('/api/v1/graphics', { params }),
}

export default api
