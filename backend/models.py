from __future__ import annotations
from dataclasses import dataclass, field

COLORS = {"red", "blue", "black", "orange"}


@dataclass
class Tile:
    number: int | None  # 1-13; None for joker
    color: str | None   # "red"|"blue"|"black"|"orange"; None for joker
    is_joker: bool = False

    def __post_init__(self) -> None:
        if self.is_joker:
            if self.number is not None or self.color is not None:
                raise ValueError("Joker tile must have number=None and color=None")
        else:
            if self.number is None or not (1 <= self.number <= 13):
                raise ValueError(f"Tile number must be 1-13, got {self.number!r}")
            if self.color not in COLORS:
                raise ValueError(f"Tile color must be one of {COLORS}, got {self.color!r}")

    def point_value(self) -> int:
        """Face value of tile. Joker returns 0 (value depends on substituted tile)."""
        return self.number if self.number is not None else 0

    def __repr__(self) -> str:
        if self.is_joker:
            return "JOKER"
        color_abbrev = {"red": "R", "blue": "B", "black": "K", "orange": "O"}
        return f"{color_abbrev[self.color]}{self.number}"


@dataclass
class Group:
    """A set of tiles placed together on the table (run or set)."""
    tiles: list[Tile] = field(default_factory=list)

    def __repr__(self) -> str:
        return f"Group({self.tiles!r})"


@dataclass
class BoardState:
    """Full state of the practice session."""
    table_groups: list[Group] = field(default_factory=list)
    hand: list[Tile] = field(default_factory=list)
    pool_size: int = 106
    initial_meld_done: bool = False


@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[str] = field(default_factory=list)
