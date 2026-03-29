"""
Unit tests for backend/validator.py

Edge cases covered:
- Runs with joker in middle, at start, at end
- Runs with too large a gap for available jokers
- Sets with joker, duplicate color, full 4-color set
- Minimum tile count enforcement
- All-joker groups
- is_valid_table with mixed valid/invalid groups
"""
import pytest
from backend.models import Tile, Group, ValidationResult
from backend.validator import is_valid_group, is_valid_table


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def t(number: int, color: str) -> Tile:
    return Tile(number=number, color=color)


def joker() -> Tile:
    return Tile(number=None, color=None, is_joker=True)


# ---------------------------------------------------------------------------
# Minimum tile count
# ---------------------------------------------------------------------------

class TestMinimumTileCount:
    def test_two_tiles_is_invalid(self):
        tiles = [t(5, "red"), t(6, "red")]
        assert is_valid_group(tiles) is False

    def test_one_tile_is_invalid(self):
        tiles = [t(5, "red")]
        assert is_valid_group(tiles) is False

    def test_empty_is_invalid(self):
        assert is_valid_group([]) is False


# ---------------------------------------------------------------------------
# Valid basic runs (no jokers)
# ---------------------------------------------------------------------------

class TestBasicRuns:
    def test_minimum_three_tile_run(self):
        assert is_valid_group([t(1, "red"), t(2, "red"), t(3, "red")]) is True

    def test_four_tile_run(self):
        tiles = [t(5, "red"), t(6, "red"), t(7, "red"), t(8, "red")]
        assert is_valid_group(tiles) is True

    def test_run_crossing_high_numbers(self):
        tiles = [t(11, "blue"), t(12, "blue"), t(13, "blue")]
        assert is_valid_group(tiles) is True

    def test_run_mixed_colors_invalid(self):
        # Mixed colors cannot be a run
        tiles = [t(5, "red"), t(6, "blue"), t(7, "red")]
        assert is_valid_group(tiles) is False

    def test_run_non_consecutive_invalid(self):
        tiles = [t(1, "red"), t(2, "red"), t(4, "red")]  # gap without joker
        assert is_valid_group(tiles) is False

    def test_run_duplicate_number_invalid(self):
        tiles = [t(5, "red"), t(5, "red"), t(6, "red")]
        assert is_valid_group(tiles) is False


# ---------------------------------------------------------------------------
# Runs with jokers
# ---------------------------------------------------------------------------

class TestRunsWithJokers:
    def test_joker_in_middle(self):
        tiles = [t(5, "red"), joker(), t(7, "red")]
        assert is_valid_group(tiles) is True

    def test_joker_at_start(self):
        tiles = [joker(), t(6, "red"), t(7, "red")]
        assert is_valid_group(tiles) is True

    def test_joker_at_end(self):
        tiles = [t(5, "red"), t(6, "red"), joker()]
        assert is_valid_group(tiles) is True

    def test_joker_extends_low_end(self):
        # Joker can be 1 before R2,R3
        tiles = [joker(), t(2, "black"), t(3, "black")]
        assert is_valid_group(tiles) is True

    def test_joker_extends_high_end(self):
        # Joker can be 13 after R11,R12
        tiles = [t(11, "orange"), t(12, "orange"), joker()]
        assert is_valid_group(tiles) is True

    def test_two_jokers_fill_gap(self):
        # R4, J, J, R7 → span 4, numbers=[4,7], lo_min=max(1,7-4+1)=4, lo_max=min(10,4)=4 ✓
        tiles = [t(4, "blue"), joker(), joker(), t(7, "blue")]
        assert is_valid_group(tiles) is True

    def test_gap_too_large_for_one_joker(self):
        # R1, J, R5 → span 3, numbers=[1,5], lo_min=max(1,5-3+1)=3, lo_max=min(11,1)=1 → invalid
        tiles = [t(1, "red"), joker(), t(5, "red")]
        assert is_valid_group(tiles) is False

    def test_all_jokers_invalid(self):
        # Cannot determine color — not a valid run
        tiles = [joker(), joker(), joker()]
        assert is_valid_group(tiles) is False

    def test_joker_with_mixed_color_non_jokers_invalid(self):
        # Non-jokers have different colors → can't be a run; numbers differ → can't be a set
        tiles = [t(5, "red"), joker(), t(7, "blue")]
        assert is_valid_group(tiles) is False


# ---------------------------------------------------------------------------
# Valid basic sets (no jokers)
# ---------------------------------------------------------------------------

class TestBasicSets:
    def test_three_color_set(self):
        tiles = [t(5, "red"), t(5, "blue"), t(5, "black")]
        assert is_valid_group(tiles) is True

    def test_full_four_color_set(self):
        tiles = [t(5, "red"), t(5, "blue"), t(5, "black"), t(5, "orange")]
        assert is_valid_group(tiles) is True

    def test_set_duplicate_color_invalid(self):
        tiles = [t(5, "red"), t(5, "blue"), t(5, "red")]
        assert is_valid_group(tiles) is False

    def test_set_five_tiles_invalid(self):
        tiles = [t(5, "red"), t(5, "blue"), t(5, "black"), t(5, "orange"), joker()]
        assert is_valid_group(tiles) is False

    def test_set_mixed_numbers_invalid(self):
        # Not a valid set (numbers differ) and not a valid run (colors differ)
        tiles = [t(5, "red"), t(5, "blue"), t(6, "black")]
        assert is_valid_group(tiles) is False


# ---------------------------------------------------------------------------
# Sets with jokers
# ---------------------------------------------------------------------------

class TestSetsWithJokers:
    def test_set_joker_fills_third_color(self):
        tiles = [t(5, "red"), t(5, "blue"), joker()]
        assert is_valid_group(tiles) is True

    def test_set_two_jokers(self):
        tiles = [t(9, "orange"), joker(), joker()]
        assert is_valid_group(tiles) is True

    def test_set_joker_does_not_enable_duplicate_color(self):
        # Two reds already present — joker can't fix this (it would be a 4th tile,
        # but two tiles already share a color, making the set invalid regardless)
        tiles = [t(5, "red"), t(5, "red"), joker()]
        assert is_valid_group(tiles) is False


# ---------------------------------------------------------------------------
# is_valid_table
# ---------------------------------------------------------------------------

class TestValidTable:
    def test_empty_table_is_valid(self):
        result = is_valid_table([])
        assert result.is_valid is True
        assert result.errors == []

    def test_single_valid_group(self):
        groups = [Group([t(1, "red"), t(2, "red"), t(3, "red")])]
        result = is_valid_table(groups)
        assert result.is_valid is True

    def test_all_valid_groups(self):
        groups = [
            Group([t(5, "red"), t(6, "red"), t(7, "red")]),
            Group([t(9, "blue"), t(9, "black"), t(9, "orange")]),
        ]
        result = is_valid_table(groups)
        assert result.is_valid is True
        assert result.errors == []

    def test_one_invalid_group_reported(self):
        groups = [
            Group([t(5, "red"), t(6, "red"), t(7, "red")]),   # valid
            Group([t(5, "blue"), t(5, "blue")]),                # invalid: only 2 tiles
        ]
        result = is_valid_table(groups)
        assert result.is_valid is False
        assert len(result.errors) == 1
        assert "Group 1" in result.errors[0]

    def test_multiple_invalid_groups_all_reported(self):
        groups = [
            Group([t(5, "red"), t(5, "blue")]),         # invalid: 2 tiles
            Group([t(1, "red"), joker(), t(5, "red")]),  # invalid: gap too large
        ]
        result = is_valid_table(groups)
        assert result.is_valid is False
        assert len(result.errors) == 2
