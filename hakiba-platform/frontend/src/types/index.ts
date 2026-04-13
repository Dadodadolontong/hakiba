export interface Brand {
  id: number
  name: string
  handle: string
  tone: string | null
  voice_config: Record<string, unknown> | null
  target_audience: string | null
  language_mix: string | null
  competitor_handles: string[] | null
  monitored_hashtags: string[] | null
  canva_brand_kit_id: string | null
  created_at: string
  updated_at: string
}

export interface BrandCreate {
  name: string
  handle: string
  tone?: string
  voice_config?: Record<string, unknown>
  target_audience?: string
  language_mix?: string
  competitor_handles?: string[]
  monitored_hashtags?: string[]
  canva_brand_kit_id?: string
}

export type PostGoal = 'awareness' | 'sell' | 'engagement'
export type ProductStatus = 'active' | 'archived'

export interface Product {
  id: number
  brand_id: number
  name: string
  color: string | null
  material: string | null
  price: string | null
  notes: string | null
  photo_url: string | null
  post_goal: PostGoal
  status: ProductStatus
  created_at: string
  updated_at: string
}

export interface ProductCreate {
  name: string
  color?: string
  material?: string
  price?: number
  notes?: string
  photo_url?: string
  post_goal?: PostGoal
  status?: ProductStatus
}
