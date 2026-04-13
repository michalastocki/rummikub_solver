import type {
  BoardState,
  Difficulty,
  HintResponse,
  ValidationResponse,
  Group,
} from './types'

const BASE = '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${text}`)
  }
  return res.json()
}

export const api = {
  getState: () => request<BoardState>('/state'),

  setState: (state: BoardState) =>
    request<BoardState>('/state', {
      method: 'POST',
      body: JSON.stringify(state),
    }),

  resetState: () =>
    request<BoardState>('/state/reset', { method: 'POST' }),

  getHints: (difficulty: Difficulty) =>
    request<HintResponse>('/hint', {
      method: 'POST',
      body: JSON.stringify({ difficulty }),
    }),

  validate: (groups: Group[]) =>
    request<ValidationResponse>('/validate', {
      method: 'POST',
      body: JSON.stringify({ groups }),
    }),

  explain: (moveDescription: string, state: BoardState) =>
    request<{ explanation: string }>('/explain', {
      method: 'POST',
      body: JSON.stringify({
        move: {
          tiles_to_play: [],
          target_group_index: null,
          resulting_group: { tiles: [] },
          score: 0,
          description: moveDescription,
        },
        state,
      }),
    }),
}
