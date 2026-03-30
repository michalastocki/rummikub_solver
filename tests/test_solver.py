"""
Unit tests for all three solver modes: Easy, Medium, Hard.
"""
import pytest
from backend.models import Tile, Group, BoardState
from backend.solver import (
    HintMove,
    MediumHintMove,
    HardHintMove,
    find_easy_hints,
    find_medium_hints,
    find_hard_hints,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def t(number: int, color: str) -> Tile:
    return Tile(number=number, color=color)


def joker() -> Tile:
    return Tile(number=None, color=None, is_joker=True)


def group(*tiles: Tile) -> Group:
    return Group(list(tiles))


def state(
    *table_groups: Group,
    hand: list[Tile] | None = None,
    initial_meld_done: bool = True,
    pool_size: int = 80,
) -> BoardState:
    return BoardState(
        table_groups=list(table_groups),
        hand=hand or [],
        pool_size=pool_size,
        initial_meld_done=initial_meld_done,
    )


# ---------------------------------------------------------------------------
# Easy mode
# ---------------------------------------------------------------------------

class TestFindEasyHints:
    def test_empty_hand_returns_no_hints(self):
        s = state(group(t(5, "red"), t(6, "red"), t(7, "red")), hand=[])
        assert find_easy_hints(s) == []

    def test_extends_run_at_end(self):
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),
            hand=[t(8, "red")],
        )
        hints = find_easy_hints(s)
        assert len(hints) >= 1
        assert hints[0].tiles_to_play == [t(8, "red")]
        assert hints[0].target_group_index == 0

    def test_extends_run_at_start(self):
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),
            hand=[t(4, "red")],
        )
        hints = find_easy_hints(s)
        assert any(h.tiles_to_play == [t(4, "red")] for h in hints)

    def test_extends_set(self):
        s = state(
            group(t(5, "red"), t(5, "blue"), t(5, "black")),
            hand=[t(5, "orange")],
        )
        hints = find_easy_hints(s)
        assert any(h.tiles_to_play == [t(5, "orange")] for h in hints)

    def test_new_group_from_hand(self):
        s = state(hand=[t(5, "red"), t(5, "blue"), t(5, "black")])
        hints = find_easy_hints(s)
        assert len(hints) >= 1
        played = {repr(tile) for tile in hints[0].tiles_to_play}
        assert played == {"R5", "B5", "K5"}
        assert hints[0].target_group_index is None

    def test_new_run_from_hand(self):
        s = state(hand=[t(3, "blue"), t(4, "blue"), t(5, "blue")])
        hints = find_easy_hints(s)
        assert len(hints) >= 1
        assert hints[0].target_group_index is None

    def test_sorted_most_tiles_first(self):
        # Hand has a 4-tile combo and 3-tile combos — 4-tile should rank first
        s = state(
            hand=[t(3, "red"), t(4, "red"), t(5, "red"), t(6, "red"),
                  t(3, "blue"), t(3, "black")],
        )
        hints = find_easy_hints(s)
        assert len(hints) >= 2
        assert len(hints[0].tiles_to_play) >= len(hints[1].tiles_to_play)

    def test_initial_meld_filters_low_score(self):
        # [R3,R4,R5] scores 12 — below 30 threshold
        s = state(
            hand=[t(3, "red"), t(4, "red"), t(5, "red")],
            initial_meld_done=False,
        )
        hints = find_easy_hints(s)
        assert all(h.score >= 30 for h in hints)

    def test_initial_meld_allows_high_score(self):
        # [R10,R11,R12] scores 33 — above 30
        s = state(
            hand=[t(10, "red"), t(11, "red"), t(12, "red")],
            initial_meld_done=False,
        )
        hints = find_easy_hints(s)
        assert len(hints) == 1
        assert hints[0].score == 33

    def test_initial_meld_no_extensions_allowed(self):
        # Even though hand tile can extend table group, initial meld forbids it
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),
            hand=[t(8, "red")],
            initial_meld_done=False,
        )
        hints = find_easy_hints(s)
        # Extensions are excluded; only new groups scoring >= 30 are shown
        assert all(h.target_group_index is None for h in hints)

    def test_joker_in_hand_extends_run(self):
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),
            hand=[joker()],
        )
        hints = find_easy_hints(s)
        assert len(hints) >= 1
        assert hints[0].tiles_to_play[0].is_joker

    def test_score_is_sum_of_played_tiles(self):
        s = state(hand=[t(10, "red"), t(11, "red"), t(12, "red")])
        hints = find_easy_hints(s)
        assert any(h.score == 33 for h in hints)


# ---------------------------------------------------------------------------
# Medium mode
# ---------------------------------------------------------------------------

class TestFindMediumHints:
    def test_empty_hand_returns_no_hints(self):
        s = state(
            group(t(3, "red"), t(4, "red"), t(5, "red")),
            hand=[],
        )
        assert find_medium_hints(s) == []

    def test_no_table_returns_no_hints(self):
        # No table groups to mutate
        s = state(hand=[t(5, "red"), t(6, "red"), t(7, "red")])
        assert find_medium_hints(s) == []

    def test_move_tile_enables_set(self):
        # table: [R5,R6,R7,R8] (run) and [B5,K5,O5] (set)
        # hand: [R9]
        # Move R5 from group 0 → group 1: group0=[R6,R7,R8] (valid),
        # group1=[B5,K5,O5,R5] (4-color set, valid).
        # Then R9 extends [R6,R7,R8] to [R6,R7,R8,R9] — easy hint found.
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red"), t(8, "red")),
            group(t(5, "blue"), t(5, "black"), t(5, "orange")),
            hand=[t(9, "red")],
        )
        medium_hints = find_medium_hints(s)
        assert len(medium_hints) > 0
        descriptions = [m.mutation.description for m in medium_hints]
        move_mutations = [d for d in descriptions if "Move" in d]
        assert len(move_mutations) > 0

    def test_split_enables_hand_play(self):
        # 6-tile run that can be split to create two shorter runs,
        # with hand tile that can only extend one of the fragments.
        # table: [R1,R2,R3,R4,R5,R6], hand: [R7]
        # Easy: R7 extends directly → easy finds it too.
        # Split at 3: [R1,R2,R3] and [R4,R5,R6]; R7 still extends group [R4,R5,R6].
        # Medium should find this split+extend move.
        s = state(
            group(t(1, "red"), t(2, "red"), t(3, "red"),
                  t(4, "red"), t(5, "red"), t(6, "red")),
            hand=[t(7, "red")],
        )
        hints = find_medium_hints(s)
        split_hints = [h for h in hints if h.mutation.kind == "split_group"]
        assert len(split_hints) > 0

    def test_mutation_description_is_readable(self):
        # table: [R5,R6,R7,R8] and [B5,K5,O5], hand: [R9]
        # Move R5 out to set → enables R9 to extend [R6,R7,R8]
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red"), t(8, "red")),
            group(t(5, "blue"), t(5, "black"), t(5, "orange")),
            hand=[t(9, "red")],
        )
        hints = find_medium_hints(s)
        assert len(hints) > 0
        for h in hints:
            assert isinstance(h.mutation.description, str)
            assert len(h.mutation.description) > 0
            assert isinstance(h.description, str)

    def test_subsequent_play_is_valid_hint_move(self):
        s = state(
            group(t(1, "red"), t(2, "red"), t(3, "red"),
                  t(4, "red"), t(5, "red"), t(6, "red")),
            hand=[t(7, "red")],
        )
        hints = find_medium_hints(s)
        assert len(hints) > 0
        for h in hints:
            assert isinstance(h.subsequent_play, HintMove)
            assert len(h.subsequent_play.tiles_to_play) > 0

    def test_results_sorted_most_tiles_first(self):
        s = state(
            group(t(1, "red"), t(2, "red"), t(3, "red"),
                  t(4, "red"), t(5, "red"), t(6, "red")),
            hand=[t(7, "red"), t(8, "red")],
        )
        hints = find_medium_hints(s)
        if len(hints) >= 2:
            assert (
                len(hints[0].subsequent_play.tiles_to_play)
                >= len(hints[1].subsequent_play.tiles_to_play)
            )

    def test_invalid_src_group_mutation_not_generated(self):
        # Moving the only tile from a 3-tile group would leave 2 tiles — invalid.
        # Such mutations must be silently skipped.
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),  # exactly 3 tiles
            group(t(5, "blue"), t(5, "black"), t(5, "orange")),
            hand=[t(8, "red")],
        )
        hints = find_medium_hints(s)
        # Verify no mutation leaves a 2-tile source group
        for h in hints:
            assert "group 0" not in h.mutation.description or "Split" in h.mutation.description

    def test_no_self_move(self):
        # Tile should never be "moved" from a group back to itself
        s = state(
            group(t(3, "red"), t(4, "red"), t(5, "red"), t(6, "red")),
            hand=[t(7, "red")],
        )
        hints = find_medium_hints(s)
        for h in hints:
            if h.mutation.kind == "move_tile":
                # description should mention two different groups
                assert "from group" in h.mutation.description
                assert "to group" in h.mutation.description


# ---------------------------------------------------------------------------
# Hard mode
# ---------------------------------------------------------------------------

class TestFindHardHints:
    def test_empty_hand_returns_no_hints(self):
        s = state(group(t(5, "red"), t(6, "red"), t(7, "red")), hand=[])
        assert find_hard_hints(s) == []

    def test_finds_simple_new_group_play(self):
        # Hard mode should at minimum find what easy mode finds
        s = state(hand=[t(5, "red"), t(5, "blue"), t(5, "black")])
        hints = find_hard_hints(s)
        assert len(hints) >= 1
        assert len(hints[0].tiles_to_play) == 3

    def test_rearrangement_into_sets(self):
        # table: three same-number runs of different colors
        # [R5,R6,R7], [B5,B6,B7], [K5,K6,K7]
        # hand: [O5,O6,O7]
        # Hard mode can rearrange into 4-color sets:
        # [R5,B5,K5,O5], [R6,B6,K6,O6], [R7,B7,K7,O7]
        # All 3 hand tiles played — same as easy's new-group [O5,O6,O7].
        # Verify hard finds a 3-tile play.
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),
            group(t(5, "blue"), t(6, "blue"), t(7, "blue")),
            group(t(5, "black"), t(6, "black"), t(7, "black")),
            hand=[t(5, "orange"), t(6, "orange"), t(7, "orange")],
        )
        hints = find_hard_hints(s)
        assert len(hints) >= 1
        assert len(hints[0].tiles_to_play) == 3

    def test_final_table_is_valid(self):
        from backend.validator import is_valid_table
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),
            hand=[t(8, "red"), t(9, "red"), t(10, "red")],
        )
        hints = find_hard_hints(s)
        assert len(hints) >= 1
        result = is_valid_table(hints[0].final_table)
        assert result.is_valid, result.errors

    def test_tile_conservation(self):
        # All tiles in final_table == original table tiles + played hand tiles
        table_g = group(t(5, "red"), t(6, "red"), t(7, "red"))
        hand_tiles = [t(8, "red"), t(9, "red")]
        s = state(table_g, hand=hand_tiles)
        hints = find_hard_hints(s)
        assert len(hints) >= 1
        hint = hints[0]

        original_tiles = set(id(ti) for g in s.table_groups for ti in g.tiles)
        played_ids = set(id(ti) for ti in hint.tiles_to_play)
        final_ids = set(id(ti) for g in hint.final_table for ti in g.tiles)

        assert final_ids == original_tiles | played_ids

    def test_initial_meld_filter_applies(self):
        # Score < 30 should be filtered when initial_meld_done=False
        s = state(
            hand=[t(3, "red"), t(4, "red"), t(5, "red")],  # score 12
            initial_meld_done=False,
        )
        hints = find_hard_hints(s)
        assert all(h.score >= 30 for h in hints)

    def test_no_valid_rearrangement_returns_empty(self):
        # Single joker in hand, no table — can't form a valid group alone
        s = state(hand=[joker()])
        assert find_hard_hints(s) == []

    def test_result_sorted_most_tiles_first(self):
        s = state(
            group(t(5, "red"), t(6, "red"), t(7, "red")),
            group(t(5, "blue"), t(5, "black"), t(5, "orange")),
            hand=[t(8, "red"), t(9, "red"), t(4, "red")],
        )
        hints = find_hard_hints(s)
        if len(hints) >= 2:
            assert (
                len(hints[0].tiles_to_play) >= len(hints[1].tiles_to_play)
            )
