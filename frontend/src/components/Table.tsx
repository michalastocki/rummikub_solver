import type { Group } from '../types'
import Tile from './Tile'

interface Props {
  groups: Group[]
  highlightedGroupIndex?: number | null
  highlightedTileIds?: Set<string>  // "groupIdx-tileIdx"
  onTileClick?: (groupIdx: number, tileIdx: number) => void
}

function tileId(g: number, t: number) { return `${g}-${t}` }

export default function Table({ groups, highlightedGroupIndex, highlightedTileIds, onTileClick }: Props) {
  return (
    <div className="bg-green-950/40 border border-green-800/40 rounded-lg p-3 min-h-32">
      <div className="text-xs text-green-400 font-semibold uppercase tracking-wider mb-2">
        Table ({groups.length} group{groups.length !== 1 ? 's' : ''})
      </div>
      {groups.length === 0 ? (
        <div className="text-gray-500 text-sm py-6 text-center">Table is empty</div>
      ) : (
        <div className="flex flex-col gap-2">
          {groups.map((group, gi) => (
            <div
              key={gi}
              className={[
                'flex flex-wrap gap-1 p-2 rounded border',
                highlightedGroupIndex === gi
                  ? 'border-green-400 bg-green-900/30'
                  : 'border-green-900/50 bg-black/20',
              ].join(' ')}
            >
              <span className="text-gray-500 text-xs self-center mr-1 w-4">{gi}</span>
              {group.tiles.map((tile, ti) => (
                <Tile
                  key={ti}
                  tile={tile}
                  highlighted={highlightedTileIds?.has(tileId(gi, ti))}
                  onClick={onTileClick ? () => onTileClick(gi, ti) : undefined}
                  size="md"
                />
              ))}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
