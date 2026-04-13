import type { Tile as TileType } from '../types'

interface Props {
  tile: TileType
  selected?: boolean
  highlighted?: boolean
  onClick?: () => void
  size?: 'sm' | 'md' | 'lg'
}

const COLOR_CLASSES: Record<string, string> = {
  red:    'bg-red-100 text-red-700 border-red-400',
  blue:   'bg-blue-100 text-blue-700 border-blue-400',
  black:  'bg-gray-800 text-white border-gray-500',
  orange: 'bg-orange-100 text-orange-700 border-orange-400',
}

const SIZE_CLASSES = {
  sm: 'w-8 h-10 text-xs',
  md: 'w-10 h-12 text-sm font-bold',
  lg: 'w-12 h-14 text-base font-bold',
}

export default function Tile({ tile, selected, highlighted, onClick, size = 'md' }: Props) {
  const colorClass = tile.is_joker
    ? 'bg-purple-100 text-purple-700 border-purple-400'
    : COLOR_CLASSES[tile.color ?? ''] ?? 'bg-white text-gray-800 border-gray-400'

  const label = tile.is_joker ? '★' : String(tile.number ?? '?')

  return (
    <button
      onClick={onClick}
      className={[
        'flex items-center justify-center rounded border-2 font-bold select-none transition-all',
        SIZE_CLASSES[size],
        colorClass,
        selected ? 'ring-2 ring-yellow-400 ring-offset-1 scale-105' : '',
        highlighted ? 'ring-2 ring-green-400 ring-offset-1' : '',
        onClick ? 'cursor-pointer hover:brightness-110 active:scale-95' : 'cursor-default',
      ].join(' ')}
      title={tile.is_joker ? 'Joker' : `${tile.color} ${tile.number}`}
    >
      {label}
    </button>
  )
}
