"""
FastAPI application for the Rummikub Practice Tool.

Single in-memory session state — no database, single user, desktop-first.
"""
from __future__ import annotations
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.models import BoardState
from backend.schemas import (
    BoardStateSchema,
    HintRequest,
    HintResponse,
    HintMoveSchema,
    MediumHintMoveSchema,
    HardHintMoveSchema,
    ExplainRequest,
    ValidationRequest,
    ValidationResponse,
    board_state_to_schema,
    schema_to_board_state,
    tile_to_schema,
    group_to_schema,
)
from backend.solver import (
    HintMove,
    MediumHintMove,
    HardHintMove,
    find_easy_hints,
    find_medium_hints,
    find_hard_hints,
)
from backend.validator import is_valid_table
from backend.explainer import explain_move, describe_board_state

app = FastAPI(title="Rummikub Practice Tool", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# In-memory session state
# ---------------------------------------------------------------------------

_state: BoardState = BoardState()


# ---------------------------------------------------------------------------
# Schema conversion helpers
# ---------------------------------------------------------------------------

def _hint_move_to_schema(m: HintMove) -> HintMoveSchema:
    return HintMoveSchema(
        tiles_to_play=[tile_to_schema(t) for t in m.tiles_to_play],
        target_group_index=m.target_group_index,
        resulting_group=group_to_schema(m.resulting_group),
        score=m.score,
        description=m.description,
    )


def _medium_hint_to_schema(m: MediumHintMove) -> MediumHintMoveSchema:
    return MediumHintMoveSchema(
        mutation_description=m.mutation.description,
        play=_hint_move_to_schema(m.subsequent_play),
        score=m.score,
        description=m.description,
    )


def _hard_hint_to_schema(m: HardHintMove) -> HardHintMoveSchema:
    return HardHintMoveSchema(
        tiles_to_play=[tile_to_schema(t) for t in m.tiles_to_play],
        final_table=[group_to_schema(g) for g in m.final_table],
        score=m.score,
        description=m.description,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/state", response_model=BoardStateSchema)
def get_state() -> BoardStateSchema:
    """Return the current board state."""
    return board_state_to_schema(_state)


@app.post("/api/state", response_model=BoardStateSchema)
def set_state(body: BoardStateSchema) -> BoardStateSchema:
    """Replace the entire board state (used by the Board Editor)."""
    global _state
    _state = schema_to_board_state(body)
    return board_state_to_schema(_state)


@app.post("/api/state/reset", response_model=BoardStateSchema)
def reset_state() -> BoardStateSchema:
    """Reset the board state to an empty session."""
    global _state
    _state = BoardState()
    return board_state_to_schema(_state)


@app.post("/api/hint", response_model=HintResponse)
def get_hint(body: HintRequest) -> HintResponse:
    """Return ranked hints for the current board state at the requested difficulty."""
    difficulty = body.difficulty

    if difficulty == "easy":
        moves = [_hint_move_to_schema(m) for m in find_easy_hints(_state)]
    elif difficulty == "medium":
        moves = [_medium_hint_to_schema(m) for m in find_medium_hints(_state)]
    elif difficulty == "hard":
        moves = [_hard_hint_to_schema(m) for m in find_hard_hints(_state)]
    else:
        raise HTTPException(status_code=422, detail=f"Unknown difficulty: {difficulty!r}")

    return HintResponse(difficulty=difficulty, moves=moves)


@app.post("/api/validate", response_model=ValidationResponse)
def validate_table(body: ValidationRequest) -> ValidationResponse:
    """Validate a list of groups (used during move execution in F2)."""
    from backend.models import Group
    from backend.schemas import schema_to_tile
    groups = [Group(tiles=[schema_to_tile(t) for t in g.tiles]) for g in body.groups]
    result = is_valid_table(groups)
    return ValidationResponse(is_valid=result.is_valid, errors=result.errors)


@app.post("/api/explain")
def get_explanation(body: ExplainRequest) -> dict[str, str]:
    """Return a natural-language explanation of why a hint move is good."""
    state = schema_to_board_state(body.state)
    state_desc = describe_board_state(state.table_groups, state.hand)
    explanation = explain_move(body.move.description, state_desc)
    return {"explanation": explanation}
