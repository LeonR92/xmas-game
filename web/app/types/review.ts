/** Types of the review API (plan decision D20). */

export type ReviewStatus = 'needs_check' | 'unreviewed' | 'broken' | 'good'
export const REVIEW_STATUSES: ReviewStatus[] = ['needs_check', 'unreviewed', 'broken', 'good']

export interface PipelineInfo {
  flags: string[]
  year_status: string | null
  mb_year: number | null
  year_diff: number | null
  confidence: string | null
  embed_status: string | null
  play_status: string | null
}

export interface ReviewSong {
  id: number
  artist: string
  title: string
  year: number
  tags: string[]
  difficulty: number
  video_id: string
  start_seconds: number
  fallback_url: string
  review_status: ReviewStatus
  pipeline: PipelineInfo | null
}

export interface ReviewSummary {
  total: number
  by_status: Record<string, number>
}

export interface SongPage {
  total: number
  items: ReviewSong[]
}

export interface SongQuery {
  status: ReviewStatus | ''
  q: string
  offset: number
  limit: number
}

export interface SongPatch {
  review_status?: ReviewStatus
  start_seconds?: number
}
