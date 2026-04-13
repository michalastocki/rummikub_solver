import { useState } from 'react'
import type { AnyHintMove, BoardState, Difficulty } from '../types'
import { isMediumHint, isHardHint, isEasyHint } from '../types'
import { api } from '../api'
import Tile from './Tile'

interface Props {
  state: BoardState
  onHintsUsed: () => void
}

const DIFFICULTY_LABELS: Record<Difficulty, string> = {
  easy:   'Easy — direct plays only',
  medium: 'Medium — one-step manipulation',
  hard:   'Hard — full rearrangement',
}

function MoveCard({ move, state, index }: { move: AnyHintMove; state: BoardState; index: number }) {
  const [explanation, setExplanation] = useState<string | null>(null)
  const [loadingExplanation, setLoadingExplanation] = useState(false)

  const description = isEasyHint(move)
    ? move.description
    : isMediumHint(move)
    ? move.description
    : move.description

  const tiles = isEasyHint(move)
    ? move.tiles_to_play
    : isMediumHint(move)
    ? move.play.tiles_to_play
    : move.tiles_to_play

  const score = isEasyHint(move) ? move.score
    : isMediumHint(move) ? move.score
    : move.score

  const handleExplain = async () => {
    setLoadingExplanation(true)
    try {
      const res = await api.explain(description, state)
      setExplanation(res.explanation)
    } catch {
      setExplanation('Could not load explanation.')
    } finally {
      setLoadingExplanation(false)
    }
  }

  return (
    <div className="bg-gray-800 border border-gray-700 rounded-lg p-3 text-sm">
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex items-center gap-2">
          <span className="text-gray-500 text-xs font-mono">#{index + 1}</span>
          <span className="text-green-400 font-semibold text-xs">{score} pts</span>
        </div>
        {isMediumHint(move) && (
          <span className="text-xs bg-yellow-900/50 text-yellow-400 px-2 py-0.5 rounded">
            requires table change
          </span>
        )}
        {isHardHint(move) && (
          <span className="text-xs bg-purple-900/50 text-purple-400 px-2 py-0.5 rounded">
            full rearrangement
          </span>
        )}
      </div>

      {isMediumHint(move) && (
        <div className="text-yellow-300 text-xs mb-2 bg-yellow-900/20 rounded px-2 py-1">
          1. {move.mutation_description}
        </div>
      )}

      <div className="text-gray-300 text-xs mb-2">{description}</div>

      <div className="flex flex-wrap gap-1 mb-2">
        {tiles.map((t, i) => (
          <Tile key={i} tile={t} highlighted size="sm" />
        ))}
      </div>

      {explanation ? (
        <div className="mt-2 text-xs text-blue-300 bg-blue-900/20 rounded p-2 border border-blue-800/40">
          {explanation}
        </div>
      ) : (
        <button
          onClick={handleExplain}
          disabled={loadingExplanation}
          className="text-xs text-blue-400 hover:text-blue-300 disabled:opacity-50 transition-colors"
        >
          {loadingExplanation ? 'Loading...' : '💡 Why is this good?'}
        </button>
      )}
    </div>
  )
}

export default function HintPanel({ state, onHintsUsed }: Props) {
  const [difficulty, setDifficulty] = useState<Difficulty>('easy')
  const [hints, setHints] = useState<AnyHintMove[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [fetched, setFetched] = useState(false)

  const fetchHints = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.getHints(difficulty)
      setHints(res.moves)
      setFetched(true)
      onHintsUsed()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to fetch hints')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="bg-gray-900 border border-gray-700 rounded-lg p-4">
      <div className="text-sm font-semibold text-white mb-3">Hint Engine</div>

      {/* Difficulty selector */}
      <div className="flex flex-col gap-1 mb-3">
        {(Object.keys(DIFFICULTY_LABELS) as Difficulty[]).map(d => (
          <label key={d} className="flex items-center gap-2 cursor-pointer text-sm">
            <input
              type="radio"
              name="difficulty"
              value={d}
              checked={difficulty === d}
              onChange={() => { setDifficulty(d); setFetched(false); setHints([]) }}
              className="accent-blue-500"
            />
            <span className={difficulty === d ? 'text-white' : 'text-gray-400'}>
              {DIFFICULTY_LABELS[d]}
            </span>
          </label>
        ))}
      </div>

      <button
        onClick={fetchHints}
        disabled={loading}
        className="w-full py-2 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm font-semibold rounded transition-colors"
      >
        {loading ? 'Searching...' : 'Show Hints'}
      </button>

      {error && (
        <div className="mt-3 text-red-400 text-xs bg-red-900/20 rounded p-2">{error}</div>
      )}

      {fetched && !loading && (
        <div className="mt-3">
          {hints.length === 0 ? (
            <div className="text-gray-500 text-sm text-center py-3">
              No moves found at this difficulty level.
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              <div className="text-xs text-gray-500">{hints.length} move{hints.length !== 1 ? 's' : ''} found</div>
              {hints.map((h, i) => (
                <MoveCard key={i} move={h} state={state} index={i} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
