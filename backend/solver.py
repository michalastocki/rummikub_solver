"""
Hint engine for all three difficulty levels.

Easy:   Direct plays — extend existing groups or form new ones from hand tiles.
Medium: One-step manipulations — move a single table tile between groups, or
        split a run, then check what Easy plays are unlocked.
Hard:   Full search — rearrange ALL table tiles freely to maximise hand tiles played.
        Uses first-tile-anchoring DFS with depth cap to keep latency < 2 s.
"""
from __future__ import annotations
import itertools
from dataclasses import dataclass, field
from typing import Literal
from backend.models import Tile, Group, BoardState
from backend.validator import is_valid_group


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _tile_score(tiles: list[Tile]) -> int:
    return sum(t.point_value() for t in tiles)


def _describe_tiles(tiles: list[Tile]) -> str:
    return ", ".join(repr(t) for t in tiles)


# ---------------------------------------------------------------------------
# Easy mode
# ---------------------------------------------------------------------------

@dataclass
class HintMove:
    tiles_to_play: list[Tile]
    target_group_index: int | None  # None → brand-new group from hand tiles
    resulting_group: Group
    score: int
    description: str


def _find_extensions(state: BoardState) -> list[HintMove]:
    """Add a single hand tile to the start or end of an existing group."""
    moves: list[HintMove] = []
    seen: set[tuple] = set()

    for i, group in enumerate(state.table_groups):
        for hand_tile in state.hand:
            for candidate_tiles in (
                group.tiles + [hand_tile],
                [hand_tile] + group.tiles,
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
                    break

    return moves


def _find_new_groups(state: BoardState) -> list[HintMove]:
    """Form new valid groups entirely from hand tiles (3+)."""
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
    Return all legal direct-play moves, ranked by tiles played then score.
    Applies initial meld constraint when initial_meld_done is False.
    """
    if state.initial_meld_done:
        moves = _find_extensions(state) + _find_new_groups(state)
    else:
        candidates = _find_new_groups(state)
        moves = [m for m in candidates if m.score >= 30]

    moves.sort(key=lambda m: (-len(m.tiles_to_play), -m.score))
    return moves


# ---------------------------------------------------------------------------
# Medium mode
# ---------------------------------------------------------------------------

@dataclass
class TableMutation:
    kind: Literal["move_tile", "split_group"]
    description: str


@dataclass
class MediumHintMove:
    mutation: TableMutation
    subsequent_play: HintMove
    score: int
    description: str


def _apply_move_tile_mutation(
    state: BoardState, src_idx: int, tile_idx: int, tgt_idx: int
) -> BoardState | None:
    """
    Move tile at position tile_idx from group src_idx to group tgt_idx.
    Returns the new state if both groups remain valid, else None.
    """
    src_group = state.table_groups[src_idx]
    tgt_group = state.table_groups[tgt_idx]
    tile = src_group.tiles[tile_idx]

    new_src_tiles = src_group.tiles[:tile_idx] + src_group.tiles[tile_idx + 1:]

    # Source group must become either empty (dissolved) or stay valid (≥3 tiles)
    if 1 <= len(new_src_tiles) <= 2:
        return None
    if len(new_src_tiles) >= 3 and not is_valid_group(new_src_tiles):
        return None

    # Try appending tile to target group at end or start
    placed: list[Tile] | None = None
    for candidate in (tgt_group.tiles + [tile], [tile] + tgt_group.tiles):
        if is_valid_group(candidate):
            placed = candidate
            break
    if placed is None:
        return None

    new_groups = list(state.table_groups)
    new_groups[tgt_idx] = Group(placed)
    if len(new_src_tiles) == 0:
        new_groups.pop(src_idx)
    else:
        new_groups[src_idx] = Group(new_src_tiles)

    return BoardState(
        table_groups=new_groups,
        hand=state.hand,
        pool_size=state.pool_size,
        initial_meld_done=state.initial_meld_done,
    )


def find_medium_hints(state: BoardState) -> list[MediumHintMove]:
    """
    Return moves that require exactly one table mutation before an Easy play.
    Mutations:
      A) Move one tile from group i to group j
      B) Split a run of ≥6 tiles into two valid sub-runs
    """
    results: list[MediumHintMove] = []
    seen: set[tuple[str, str]] = set()

    # Mutation A: move a single tile between groups
    for i, src_group in enumerate(state.table_groups):
        for tile_idx, tile in enumerate(src_group.tiles):
            for j in range(len(state.table_groups)):
                if i == j:
                    continue
                mutated = _apply_move_tile_mutation(state, i, tile_idx, j)
                if mutated is None:
                    continue
                mutation = TableMutation(
                    kind="move_tile",
                    description=f"Move {tile!r} from group {i} to group {j}",
                )
                for play in find_easy_hints(mutated):
                    key = (mutation.description, play.description)
                    if key not in seen:
                        seen.add(key)
                        results.append(MediumHintMove(
                            mutation=mutation,
                            subsequent_play=play,
                            score=play.score,
                            description=f"{mutation.description}, then {play.description}",
                        ))

    # Mutation B: split a run (needs ≥6 tiles so both halves have ≥3)
    for i, group in enumerate(state.table_groups):
        if len(group.tiles) < 6:
            continue
        for k in range(3, len(group.tiles) - 2):
            left = group.tiles[:k]
            right = group.tiles[k:]
            if not (is_valid_group(left) and is_valid_group(right)):
                continue
            new_groups = list(state.table_groups)
            new_groups[i] = Group(left)
            new_groups.insert(i + 1, Group(right))
            mutated = BoardState(
                table_groups=new_groups,
                hand=state.hand,
                pool_size=state.pool_size,
                initial_meld_done=state.initial_meld_done,
            )
            mutation = TableMutation(
                kind="split_group",
                description=f"Split group {i} at position {k}",
            )
            for play in find_easy_hints(mutated):
                key = (mutation.description, play.description)
                if key not in seen:
                    seen.add(key)
                    results.append(MediumHintMove(
                        mutation=mutation,
                        subsequent_play=play,
                        score=play.score,
                        description=f"{mutation.description}, then {play.description}",
                    ))

    results.sort(key=lambda m: (-len(m.subsequent_play.tiles_to_play), -m.score))
    return results


# ---------------------------------------------------------------------------
# Hard mode
# ---------------------------------------------------------------------------

@dataclass
class HardHintMove:
    tiles_to_play: list[Tile]
    final_table: list[Group]
    score: int
    description: str


def _try_partition(tiles: list[Tile], depth: int, max_depth: int) -> list[Group] | None:
    """
    Recursively partition `tiles` into valid groups using first-tile-anchoring DFS.

    Strategy: tiles[0] must be assigned. Try all valid groups that include it
    (combined with subsets of the remaining tiles), recurse on the leftovers.
    Returns a list of Groups on success, None if no valid partition exists.
    """
    if not tiles:
        return []
    if depth >= max_depth:
        return None

    first = tiles[0]
    rest = tiles[1:]

    for size in range(3, len(tiles) + 1):
        for partner_idxs in itertools.combinations(range(len(rest)), size - 1):
            group_tiles = [first] + [rest[i] for i in partner_idxs]
            if not is_valid_group(group_tiles):
                continue
            partner_set = set(partner_idxs)
            remaining = [t for i, t in enumerate(rest) if i not in partner_set]
            result = _try_partition(remaining, depth + 1, max_depth)
            if result is not None:
                return [Group(group_tiles)] + result

    return None


def find_hard_hints(state: BoardState, max_depth: int = 12) -> list[HardHintMove]:
    """
    Find the maximum number of hand tiles that can be played via any legal
    full rearrangement of all table tiles.

    Iterates from largest to smallest hand subsets; stops once the maximum
    playable count is found (returns all plays at that count).
    """
    table_tiles = [t for g in state.table_groups for t in g.tiles]
    results: list[HardHintMove] = []

    for num_hand in range(len(state.hand), 0, -1):
        for hand_combo in itertools.combinations(state.hand, num_hand):
            pool = table_tiles + list(hand_combo)
            partition = _try_partition(pool, depth=0, max_depth=max_depth)
            if partition is None:
                continue
            played = list(hand_combo)
            score = _tile_score(played)
            results.append(HardHintMove(
                tiles_to_play=played,
                final_table=partition,
                score=score,
                description=(
                    f"Play {len(played)} tile(s) "
                    f"[{_describe_tiles(played)}] "
                    f"by rearranging table into {len(partition)} group(s)"
                ),
            ))
        if results:
            break  # found moves at maximum tile count; don't try smaller subsets

    if not state.initial_meld_done:
        results = [m for m in results if m.score >= 30]

    results.sort(key=lambda m: (-len(m.tiles_to_play), -m.score))
    return results
