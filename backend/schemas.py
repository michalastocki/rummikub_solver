"""
Pydantic request/response schemas for the FastAPI layer.

Kept separate from backend/models.py (pure dataclasses) so the API boundary
is explicit and models.py has no Pydantic dependency.
"""
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel, model_validator
from backend.models import Tile, Group, BoardState, COLORS


# ---------------------------------------------------------------------------
# Core tile / group / board schemas
# ---------------------------------------------------------------------------

class TileSchema(BaseModel):
    number: int | None
    color: str | None
    is_joker: bool = False

    @model_validator(mode="after")
    def validate_tile(self) -> "TileSchema":
        if self.is_joker:
            if self.number is not None or self.color is not None:
                raise ValueError("Joker tile must have number=None and color=None")
        else:
            if self.number is None or not (1 <= self.number <= 13):
                raise ValueError(f"Tile number must be 1-13, got {self.number!r}")
            if self.color not in COLORS:
                raise ValueError(f"Tile color must be one of {COLORS}, got {self.color!r}")
        return self


class GroupSchema(BaseModel):
    tiles: list[TileSchema]


class BoardStateSchema(BaseModel):
    table_groups: list[GroupSchema] = []
    hand: list[TileSchema] = []
    pool_size: int = 106
    initial_meld_done: bool = False


# ---------------------------------------------------------------------------
# Hint move schemas (one per solver mode)
# ---------------------------------------------------------------------------

class HintMoveSchema(BaseModel):
    """Easy-mode move."""
    tiles_to_play: list[TileSchema]
    target_group_index: int | None
    resulting_group: GroupSchema
    score: int
    description: str


class MediumHintMoveSchema(BaseModel):
    """Medium-mode move: one table mutation then an easy play."""
    mutation_description: str
    play: HintMoveSchema
    score: int
    description: str


class HardHintMoveSchema(BaseModel):
    """Hard-mode move: full table rearrangement + hand tiles played."""
    tiles_to_play: list[TileSchema]
    final_table: list[GroupSchema]
    score: int
    description: str


# ---------------------------------------------------------------------------
# Request / Response schemas
# ---------------------------------------------------------------------------

class HintRequest(BaseModel):
    difficulty: Literal["easy", "medium", "hard"]


class HintResponse(BaseModel):
    difficulty: str
    moves: list[HintMoveSchema | MediumHintMoveSchema | HardHintMoveSchema]


class ExplainRequest(BaseModel):
    move: HintMoveSchema
    state: BoardStateSchema


class ValidationRequest(BaseModel):
    groups: list[GroupSchema]


class ValidationResponse(BaseModel):
    is_valid: bool
    errors: list[str]


# ---------------------------------------------------------------------------
# Conversion helpers: domain model ↔ schema
# ---------------------------------------------------------------------------

def tile_to_schema(t: Tile) -> TileSchema:
    return TileSchema(number=t.number, color=t.color, is_joker=t.is_joker)


def schema_to_tile(s: TileSchema) -> Tile:
    return Tile(number=s.number, color=s.color, is_joker=s.is_joker)


def group_to_schema(g: Group) -> GroupSchema:
    return GroupSchema(tiles=[tile_to_schema(t) for t in g.tiles])


def schema_to_group(s: GroupSchema) -> Group:
    return Group(tiles=[schema_to_tile(t) for t in s.tiles])


def board_state_to_schema(state: BoardState) -> BoardStateSchema:
    return BoardStateSchema(
        table_groups=[group_to_schema(g) for g in state.table_groups],
        hand=[tile_to_schema(t) for t in state.hand],
        pool_size=state.pool_size,
        initial_meld_done=state.initial_meld_done,
    )


def schema_to_board_state(s: BoardStateSchema) -> BoardState:
    return BoardState(
        table_groups=[schema_to_group(g) for g in s.table_groups],
        hand=[schema_to_tile(t) for t in s.hand],
        pool_size=s.pool_size,
        initial_meld_done=s.initial_meld_done,
    )
