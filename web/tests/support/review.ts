import type { ReviewSong } from '../../app/types/review'

export function song(id: number, over: Partial<ReviewSong> = {}): ReviewSong {
  return {
    id,
    artist: `Artist ${id}`,
    title: `Title ${id}`,
    year: 1980 + (id % 10),
    tags: ['mid'],
    difficulty: 1,
    video_id: `vid${id}`,
    start_seconds: 30 + id,
    fallback_url: `https://music.youtube.com/search?q=song${id}`,
    review_status: 'unreviewed',
    pipeline: null,
    ...over,
  }
}

export const SONGS: ReviewSong[] = [
  song(1, {
    review_status: 'needs_check',
    year: 1985,
    pipeline: { flags: ['year_mismatch'], year_status: 'mismatch', mb_year: 1984, year_diff: 1, confidence: 'low', embed_status: 'ok', play_status: null },
  }),
  song(2, { review_status: 'needs_check', video_id: '' }),
  song(3),
  song(4, { review_status: 'broken' }),
  song(5, { review_status: 'good' }),
]
