export type Color = 'red' | 'blue' | 'black' | 'orange'

export interface Tile {
  number: number | null
  color: Color | null
  is_joker: boolean
}

export interface Group {
  tiles: Tile[]
}

export interface BoardState {
  table_groups: Group[]
  hand: Tile[]
  pool_size: number
  initial_meld_done: boolean
}

export interface HintMove {
  tiles_to_play: Tile[]
  target_group_index: number | null
  resulting_group: Group
  score: number
  description: string
}

export interface MediumHintMove {
  mutation_description: string
  play: HintMove
  score: number
  description: string
}

export interface HardHintMove {
  tiles_to_play: Tile[]
  final_table: Group[]
  score: number
  description: string
}

export type AnyHintMove = HintMove | MediumHintMove | HardHintMove

export type Difficulty = 'easy' | 'medium' | 'hard'

export interface HintResponse {
  difficulty: Difficulty
  moves: AnyHintMove[]
}

export interface ValidationResponse {
  is_valid: boolean
  errors: string[]
}

// Type guards
export function isMediumHint(m: AnyHintMove): m is MediumHintMove {
  return 'mutation_description' in m
}

export function isHardHint(m: AnyHintMove): m is HardHintMove {
  return 'final_table' in m
}

export function isEasyHint(m: AnyHintMove): m is HintMove {
  return !isMediumHint(m) && !isHardHint(m)
}
