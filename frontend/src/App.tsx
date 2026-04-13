import { useState, useEffect, useCallback } from 'react'
import type { BoardState, Tile } from './types'
import { api } from './api'
import Rack from './components/Rack'
import Table from './components/Table'
import TileSelector from './components/TileSelector'
import HintPanel from './components/HintPanel'

const EMPTY_STATE: BoardState = {
  table_groups: [],
  hand: [],
  pool_size: 106,
  initial_meld_done: false,
}

interface Stats {
  movesPlayed: number
  hintsUsed: number
}

export default function App() {
  const [state, setState] = useState<BoardState>(EMPTY_STATE)
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [stats, setStats] = useState<Stats>({ movesPlayed: 0, hintsUsed: 0 })
  const [validationErrors, setValidationErrors] = useState<string[]>([])

  useEffect(() => {
    api.getState().then(setState).catch(console.error)
  }, [])

  const pushState = useCallback(async (next: BoardState) => {
    setSaving(true)
    setError(null)
    try {
      const saved = await api.setState(next)
      setState(saved)
      if (saved.table_groups.length > 0) {
        const v = await api.validate(saved.table_groups)
        setValidationErrors(v.errors)
      } else {
        setValidationErrors([])
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Server error')
    } finally {
      setSaving(false)
    }
  }, [])

  const addToHand = (tile: Tile) =>
    pushState({ ...state, hand: [...state.hand, tile] })

  const removeFromHand = (index: number) =>
    pushState({ ...state, hand: state.hand.filter((_, i) => i !== index) })

  const addTileToNewGroup = (tile: Tile) => {
    pushState({ ...state, table_groups: [...state.table_groups, { tiles: [tile] }] })
    setStats(s => ({ ...s, movesPlayed: s.movesPlayed + 1 }))
  }

  const removeLastGroup = () =>
    pushState({ ...state, table_groups: state.table_groups.slice(0, -1) })

  const reset = async () => {
    const fresh = await api.resetState()
    setState(fresh)
    setValidationErrors([])
    setStats({ movesPlayed: 0, hintsUsed: 0 })
  }

  const dealRandom = () => {
    const colors = ['red', 'blue', 'black', 'orange'] as const
    const hand: Tile[] = Array.from({ length: 14 }, () => ({
      number: Math.floor(Math.random() * 13) + 1,
      color: colors[Math.floor(Math.random() * 4)],
      is_joker: false,
    }))
    pushState({ ...EMPTY_STATE, hand, pool_size: 92 })
  }

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 p-4">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h1 className="text-2xl font-bold text-white">Rummikub Practice Tool</h1>
          <div className="flex items-center gap-3">
            <div className="flex gap-4 text-xs text-gray-400 bg-gray-800 rounded-lg px-3 py-2">
              <span>Moves: <span className="text-white font-semibold">{stats.movesPlayed}</span></span>
              <span>Hints used: <span className="text-white font-semibold">{stats.hintsUsed}</span></span>
            </div>
            <button onClick={dealRandom} className="px-3 py-1.5 text-sm bg-gray-700 hover:bg-gray-600 rounded transition-colors">
              Deal Random
            </button>
            <button onClick={reset} className="px-3 py-1.5 text-sm bg-red-900/60 hover:bg-red-800/60 text-red-300 rounded transition-colors">
              Reset
            </button>
          </div>
        </div>

        {/* Status messages */}
        {saving && <div className="mb-2 text-xs text-blue-400">Saving…</div>}
        {error && <div className="mb-2 text-xs text-red-400 bg-red-900/20 rounded px-3 py-1">{error}</div>}
        {validationErrors.map((e, i) => (
          <div key={i} className="mb-1 text-xs text-orange-400 bg-orange-900/20 rounded px-3 py-1">{e}</div>
        ))}

        <div className="grid grid-cols-[1fr_320px] gap-4">
          {/* Left: Table + Hand */}
          <div className="flex flex-col gap-4">
            {/* Board controls */}
            <div className="flex items-center gap-4 flex-wrap text-sm">
              <label className="flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={state.initial_meld_done}
                  onChange={e => pushState({ ...state, initial_meld_done: e.target.checked })}
                  className="accent-blue-500"
                />
                Initial meld done (≥30 pts)
              </label>
              <label className="flex items-center gap-2">
                Pool:
                <input
                  type="number"
                  value={state.pool_size}
                  min={0}
                  max={106}
                  onChange={e => pushState({ ...state, pool_size: Number(e.target.value) })}
                  className="w-16 bg-gray-800 border border-gray-600 rounded px-2 py-0.5 text-sm"
                />
              </label>
            </div>

            {/* Table section */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-semibold text-gray-300">Table</span>
                <div className="flex gap-2">
                  <TileSelector onAdd={addTileToNewGroup} label="Start group" />
                  {state.table_groups.length > 0 && (
                    <button onClick={removeLastGroup} className="px-2 py-1 text-xs bg-gray-700 hover:bg-gray-600 rounded transition-colors">
                      Remove last
                    </button>
                  )}
                </div>
              </div>
              <Table groups={state.table_groups} />
            </div>

            {/* Hand section */}
            <div>
              <div className="flex items-center justify-between mb-2">
                <span className="text-sm font-semibold text-gray-300">Hand</span>
                <TileSelector onAdd={addToHand} label="Add to hand" />
              </div>
              <Rack tiles={state.hand} onTileClick={removeFromHand} />
              <div className="text-xs text-gray-600 mt-1">Click a tile to remove it from hand</div>
            </div>
          </div>

          {/* Right: Hints */}
          <HintPanel
            state={state}
            onHintsUsed={() => setStats(s => ({ ...s, hintsUsed: s.hintsUsed + 1 }))}
          />
        </div>
      </div>
    </div>
  )
}
