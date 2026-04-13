import { useState } from 'react'
import type { Color, Tile } from '../types'
import TileComponent from './Tile'

interface Props {
  onAdd: (tile: Tile) => void
  label?: string
}

const COLORS: Color[] = ['red', 'blue', 'black', 'orange']
const NUMBERS = Array.from({ length: 13 }, (_, i) => i + 1)

export default function TileSelector({ onAdd, label = 'Add tile' }: Props) {
  const [open, setOpen] = useState(false)

  const handleSelect = (tile: Tile) => {
    onAdd(tile)
    setOpen(false)
  }

  return (
    <div className="relative">
      <button
        onClick={() => setOpen(o => !o)}
        className="px-3 py-1.5 text-sm bg-blue-600 hover:bg-blue-500 text-white rounded transition-colors"
      >
        + {label}
      </button>

      {open && (
        <div className="absolute z-50 top-full left-0 mt-1 bg-gray-900 border border-gray-700 rounded-lg p-3 shadow-xl min-w-max">
          <div className="text-xs text-gray-400 mb-2">Click a tile to add it</div>

          {/* Joker */}
          <div className="mb-3">
            <div className="text-xs text-gray-500 mb-1">Joker</div>
            <TileComponent
              tile={{ number: null, color: null, is_joker: true }}
              onClick={() => handleSelect({ number: null, color: null, is_joker: true })}
              size="sm"
            />
          </div>

          {/* Color × Number grid */}
          <div className="overflow-x-auto">
            <table className="border-separate border-spacing-0.5">
              <thead>
                <tr>
                  <td className="w-8" />
                  {NUMBERS.map(n => (
                    <td key={n} className="text-center text-xs text-gray-500 pb-1 w-8">{n}</td>
                  ))}
                </tr>
              </thead>
              <tbody>
                {COLORS.map(color => (
                  <tr key={color}>
                    <td className="text-xs text-gray-500 pr-1 capitalize">{color[0].toUpperCase()}</td>
                    {NUMBERS.map(n => (
                      <td key={n}>
                        <TileComponent
                          tile={{ number: n, color, is_joker: false }}
                          onClick={() => handleSelect({ number: n, color, is_joker: false })}
                          size="sm"
                        />
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <button
            onClick={() => setOpen(false)}
            className="mt-2 text-xs text-gray-500 hover:text-gray-300"
          >
            Cancel
          </button>
        </div>
      )}
    </div>
  )
}
