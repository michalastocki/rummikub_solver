from __future__ import annotations
from backend.models import Tile, Group, ValidationResult


def _is_valid_run(tiles: list[Tile]) -> bool:
    """
    A run is 3+ consecutive numbers of the same color.
    Jokers can substitute any position in the run.

    Algorithm: given n = len(tiles), the run occupies n consecutive numbers
    [lo, lo+n-1] for some valid lo. We need all non-joker numbers to fit
    within some such window of size n (1 <= lo, lo+n-1 <= 13).
    """
    non_jokers = [t for t in tiles if not t.is_joker]

    # Need at least one real tile to establish the run's color
    if not non_jokers:
        return False

    # All non-jokers must share the same color
    if len({t.color for t in non_jokers}) != 1:
        return False

    # No duplicate numbers in a run
    numbers = sorted(t.number for t in non_jokers)  # type: ignore[arg-type]
    if len(numbers) != len(set(numbers)):
        return False

    n = len(tiles)
    lo_min = max(1, numbers[-1] - n + 1)
    lo_max = min(14 - n, numbers[0])
    return lo_min <= lo_max


def _is_valid_set(tiles: list[Tile]) -> bool:
    """
    A set is 3-4 tiles of the same number with different colors.
    Jokers can substitute any missing color.
    """
    # Sets have at most 4 tiles (one per color)
    if len(tiles) > 4:
        return False

    non_jokers = [t for t in tiles if not t.is_joker]

    # Need at least one real tile to establish the set's number
    if not non_jokers:
        return False

    # All non-jokers must share the same number
    numbers = {t.number for t in non_jokers}
    if len(numbers) > 1:
        return False

    # All non-joker colors must be distinct
    colors = [t.color for t in non_jokers]
    if len(colors) != len(set(colors)):
        return False

    return True


def is_valid_group(tiles: list[Tile]) -> bool:
    """Return True if tiles form a valid run or set (minimum 3 tiles)."""
    if len(tiles) < 3:
        return False
    return _is_valid_run(tiles) or _is_valid_set(tiles)


def _describe_group(tiles: list[Tile]) -> str:
    return "[" + ", ".join(repr(t) for t in tiles) + "]"


def is_valid_table(groups: list[Group]) -> ValidationResult:
    """Validate all groups on the table, returning a result with per-group errors."""
    errors: list[str] = []
    for i, group in enumerate(groups):
        if not is_valid_group(group.tiles):
            errors.append(
                f"Group {i} is invalid: {_describe_group(group.tiles)}"
            )
    return ValidationResult(is_valid=len(errors) == 0, errors=errors)
