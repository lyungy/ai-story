// 项目类型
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

// 章节类型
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

// 角色类型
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

// 世界观类型
export interface WorldBuilding {
  id: number
  project_id: number
  category: string
  title: string
  content?: string
  is_core: boolean
  created_at?: string
  updated_at?: string
}

// 情节进展类型
export interface PlotProgress {
  id: number
  chapter_id: number
  project_id: number
  core_event?: string
  plot_status?: string
  character_changes?: string
  foreshadowing_ops?: string
  mood?: string
  created_at?: string
}

// 伏笔类型
export interface Foreshadowing {
  id: number
  project_id: number
  code: string
  description?: string
  foreshadowing_type?: string
  plot_line?: string
  setup_chapter_id?: number
  expected_recycle?: string
  actual_recycle_chapter_id?: number
  status: string
  related_characters?: string
  notes?: string
  created_at?: string
  updated_at?: string
}

// 卷级摘要类型
export interface VolumeSummary {
  id: number
  project_id: number
  volume_number: number
  title?: string
  chapter_range?: string
  total_word_count: number
  summary?: string
  created_at?: string
  updated_at?: string
}

// AI提供商类型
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
