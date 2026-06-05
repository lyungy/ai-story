export interface Project {
  id: number
  name: string
  description?: string
  author?: string
  genre?: string
  target_word_count: number
  status: string
  created_at?: string
  updated_at?: string
}

export interface Chapter {
  id: number
  project_id: number
  volume_number: number
  chapter_number: number
  title?: string
  content?: string
  word_count: number
  status: string
  blueprint?: string
  notes?: string
  created_at?: string
  updated_at?: string
}

export interface Character {
  id: number
  project_id: number
  name: string
  role_type: string
  age?: string
  identity?: string
  profile?: string
  current_status?: string
  created_at?: string
  updated_at?: string
}

export interface AIModel {
  id: string
  name: string
  reasoning: boolean
}

export interface AIProvider {
  name: string
  provider: string
  models: AIModel[]
}
