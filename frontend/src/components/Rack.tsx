import type { Tile as TileType } from '../types'
import Tile from './Tile'

interface Props {
  tiles: TileType[]
  selectedIndices?: Set<number>
  highlightedIndices?: Set<number>
  onTileClick?: (index: number) => void
}

export default function Rack({ tiles, selectedIndices, highlightedIndices, onTileClick }: Props) {
  return (
    <div className="bg-amber-900/30 border border-amber-700/50 rounded-lg p-3">
      <div className="text-xs text-amber-400 font-semibold uppercase tracking-wider mb-2">
        Your Hand ({tiles.length} tiles)
      </div>
      {tiles.length === 0 ? (
        <div className="text-gray-500 text-sm py-4 text-center">No tiles in hand</div>
      ) : (
        <div className="flex flex-wrap gap-1.5">
          {tiles.map((tile, i) => (
            <Tile
              key={i}
              tile={tile}
              selected={selectedIndices?.has(i)}
              highlighted={highlightedIndices?.has(i)}
              onClick={onTileClick ? () => onTileClick(i) : undefined}
              size="md"
            />
          ))}
        </div>
      )}
    </div>
  )
}
