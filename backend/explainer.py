"""
Natural-language move explanation using the Claude API.

Called from the /api/explain endpoint. Requires ANTHROPIC_API_KEY in the
environment. If the key is absent or the API call fails, returns a
graceful fallback string so the rest of the tool keeps working.
"""
from __future__ import annotations
import os


def explain_move(move_description: str, state_description: str) -> str:
    """
    Ask Claude to explain why a given move is good in 2-3 sentences.

    Args:
        move_description: Human-readable description of the move (from HintMove.description).
        state_description: Summary of the current board/hand state.

    Returns:
        Natural-language explanation string.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return "Explanation unavailable (ANTHROPIC_API_KEY not set)."

    try:
        from anthropic import Anthropic
        client = Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=256,
            messages=[{
                "role": "user",
                "content": (
                    "You are a Rummikub coach helping a player improve. "
                    "Explain in 2-3 concise sentences why the following move is good "
                    "and what it sets up for future turns.\n\n"
                    f"Current board and hand:\n{state_description}\n\n"
                    f"Move: {move_description}"
                ),
            }],
        )
        return message.content[0].text
    except Exception as e:
        return f"Explanation unavailable ({type(e).__name__})."


def describe_board_state(table_groups: list, hand: list) -> str:
    """Build a compact human-readable board description for the prompt."""
    table_str = "; ".join(
        f"Group {i}: [{', '.join(repr(t) for t in g.tiles)}]"
        for i, g in enumerate(table_groups)
    ) or "empty table"
    hand_str = f"[{', '.join(repr(t) for t in hand)}]" if hand else "empty hand"
    return f"Table: {table_str}. Hand: {hand_str}."
