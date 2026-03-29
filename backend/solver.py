"""
Easy-mode hint engine: finds direct plays from the player's hand.

"Direct plays" means:
  A) Extend an existing table group by adding one or more hand tiles
     to the start or end (no rearrangement of existing groups)
  B) Form a new valid group entirely from hand tiles (3+)

Initial meld constraint: if initial_meld_done is False, only new groups
(not extensions) are allowed, and the group's point total must be >= 30.
"""
from __future__ import annotations
import itertools
from dataclasses import dataclass, field
from backend.models import Tile, Group, BoardState
from backend.validator import is_valid_group


@dataclass
class HintMove:
    tiles_to_play: list[Tile]
    target_group_index: int | None  # None → brand-new group from hand tiles
    resulting_group: Group
    score: int                      # sum of point values of tiles_to_play
    description: str


def _tile_score(tiles: list[Tile]) -> int:
    return sum(t.point_value() for t in tiles)


def _describe_tiles(tiles: list[Tile]) -> str:
    return ", ".join(repr(t) for t in tiles)


def _find_extensions(state: BoardState) -> list[HintMove]:
    """Part A: add hand tile(s) to the start or end of an existing group."""
    moves: list[HintMove] = []
    seen: set[tuple] = set()  # deduplicate (group_idx, frozenset of hand tile ids)

    for i, group in enumerate(state.table_groups):
        for hand_tile in state.hand:
            for candidate_tiles in (
                group.tiles + [hand_tile],   # append to end
                [hand_tile] + group.tiles,   # prepend to start
            ):
                if is_valid_group(candidate_tiles):
                    key = (i, id(hand_tile))
                    if key not in seen:
                        seen.add(key)
                        moves.append(HintMove(
                            tiles_to_play=[hand_tile],
                            target_group_index=i,
                            resulting_group=Group(candidate_tiles),
                            score=hand_tile.point_value(),
                            description=(
                                f"Add {hand_tile!r} to group {i} "
                                f"[{_describe_tiles(group.tiles)}]"
                            ),
                        ))
                    break  # found a valid placement; no need to try both ends

    return moves


def _find_new_groups(state: BoardState) -> list[HintMove]:
    """Part B: form new valid groups entirely from hand tiles (3+)."""
    moves: list[HintMove] = []

    for size in range(3, len(state.hand) + 1):
        for combo in itertools.combinations(state.hand, size):
            tiles = list(combo)
            if is_valid_group(tiles):
                score = _tile_score(tiles)
                moves.append(HintMove(
                    tiles_to_play=tiles,
                    target_group_index=None,
                    resulting_group=Group(tiles),
                    score=score,
                    description=f"New group: [{_describe_tiles(tiles)}]",
                ))

    return moves


def find_easy_hints(state: BoardState) -> list[HintMove]:
    """
    Return all legal direct-play moves, ranked by:
      1. Most tiles played from hand (descending)
      2. Highest point score (descending)

    If initial_meld_done is False:
      - Only new groups are allowed (no table extensions)
      - The group's score must be >= 30
    """
    if state.initial_meld_done:
        moves = _find_extensions(state) + _find_new_groups(state)
    else:
        # Before initial meld: only new groups scoring >= 30
        candidates = _find_new_groups(state)
        moves = [m for m in candidates if m.score >= 30]

    # Sort: most tiles first, then highest score
    moves.sort(key=lambda m: (-len(m.tiles_to_play), -m.score))
    return moves
