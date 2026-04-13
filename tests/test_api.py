"""
FastAPI integration tests using TestClient.

Each test resets the board state before running to prevent cross-test pollution.
"""
import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

EMPTY_STATE = {
    "table_groups": [],
    "hand": [],
    "pool_size": 106,
    "initial_meld_done": False,
}

RUN_GROUP = {
    "tiles": [
        {"number": 5, "color": "red",   "is_joker": False},
        {"number": 6, "color": "red",   "is_joker": False},
        {"number": 7, "color": "red",   "is_joker": False},
    ]
}

SET_GROUP = {
    "tiles": [
        {"number": 9, "color": "red",    "is_joker": False},
        {"number": 9, "color": "blue",   "is_joker": False},
        {"number": 9, "color": "black",  "is_joker": False},
    ]
}


@pytest.fixture(autouse=True)
def reset_state():
    """Reset server state before every test."""
    client.post("/api/state", json=EMPTY_STATE)
    yield


# ---------------------------------------------------------------------------
# GET /api/state
# ---------------------------------------------------------------------------

class TestGetState:
    def test_returns_empty_default(self):
        r = client.get("/api/state")
        assert r.status_code == 200
        data = r.json()
        assert data["table_groups"] == []
        assert data["hand"] == []
        assert data["initial_meld_done"] is False

    def test_after_set_state_reflects_update(self):
        payload = {**EMPTY_STATE, "hand": [{"number": 8, "color": "red", "is_joker": False}]}
        client.post("/api/state", json=payload)
        r = client.get("/api/state")
        assert r.json()["hand"][0]["number"] == 8


# ---------------------------------------------------------------------------
# POST /api/state
# ---------------------------------------------------------------------------

class TestSetState:
    def test_stores_and_returns_state(self):
        payload = {
            "table_groups": [RUN_GROUP],
            "hand": [{"number": 8, "color": "red", "is_joker": False}],
            "pool_size": 90,
            "initial_meld_done": True,
        }
        r = client.post("/api/state", json=payload)
        assert r.status_code == 200
        data = r.json()
        assert len(data["table_groups"]) == 1
        assert data["pool_size"] == 90
        assert data["initial_meld_done"] is True

    def test_invalid_tile_color_rejected(self):
        payload = {
            **EMPTY_STATE,
            "hand": [{"number": 5, "color": "purple", "is_joker": False}],
        }
        r = client.post("/api/state", json=payload)
        assert r.status_code == 422

    def test_invalid_tile_number_rejected(self):
        payload = {
            **EMPTY_STATE,
            "hand": [{"number": 0, "color": "red", "is_joker": False}],
        }
        r = client.post("/api/state", json=payload)
        assert r.status_code == 422

    def test_joker_tile_accepted(self):
        payload = {
            **EMPTY_STATE,
            "hand": [{"number": None, "color": None, "is_joker": True}],
        }
        r = client.post("/api/state", json=payload)
        assert r.status_code == 200
        assert r.json()["hand"][0]["is_joker"] is True


# ---------------------------------------------------------------------------
# POST /api/state/reset
# ---------------------------------------------------------------------------

class TestResetState:
    def test_clears_state(self):
        # Set some state first
        client.post("/api/state", json={
            **EMPTY_STATE,
            "hand": [{"number": 5, "color": "red", "is_joker": False}],
        })
        r = client.post("/api/state/reset")
        assert r.status_code == 200
        assert r.json()["hand"] == []
        assert r.json()["table_groups"] == []


# ---------------------------------------------------------------------------
# POST /api/hint
# ---------------------------------------------------------------------------

class TestHintEndpoint:
    def _set_state_with_run_and_extension(self):
        client.post("/api/state", json={
            "table_groups": [RUN_GROUP],
            "hand": [{"number": 8, "color": "red", "is_joker": False}],
            "pool_size": 80,
            "initial_meld_done": True,
        })

    def test_easy_hint_returns_200(self):
        self._set_state_with_run_and_extension()
        r = client.post("/api/hint", json={"difficulty": "easy"})
        assert r.status_code == 200
        data = r.json()
        assert data["difficulty"] == "easy"
        assert isinstance(data["moves"], list)

    def test_easy_hint_finds_extension(self):
        self._set_state_with_run_and_extension()
        r = client.post("/api/hint", json={"difficulty": "easy"})
        moves = r.json()["moves"]
        assert len(moves) >= 1
        assert any(m["tiles_to_play"][0]["number"] == 8 for m in moves)

    def test_medium_hint_returns_200(self):
        self._set_state_with_run_and_extension()
        r = client.post("/api/hint", json={"difficulty": "medium"})
        assert r.status_code == 200
        assert r.json()["difficulty"] == "medium"

    def test_hard_hint_returns_200(self):
        self._set_state_with_run_and_extension()
        r = client.post("/api/hint", json={"difficulty": "hard"})
        assert r.status_code == 200
        assert r.json()["difficulty"] == "hard"

    def test_invalid_difficulty_returns_422(self):
        r = client.post("/api/hint", json={"difficulty": "impossible"})
        assert r.status_code == 422

    def test_empty_hand_returns_empty_moves(self):
        client.post("/api/state", json={
            "table_groups": [RUN_GROUP],
            "hand": [],
            "pool_size": 80,
            "initial_meld_done": True,
        })
        r = client.post("/api/hint", json={"difficulty": "easy"})
        assert r.json()["moves"] == []

    def test_medium_move_has_mutation_description(self):
        # 6-tile run + hand tile that extends it
        client.post("/api/state", json={
            "table_groups": [{"tiles": [
                {"number": n, "color": "red", "is_joker": False}
                for n in [1, 2, 3, 4, 5, 6]
            ]}],
            "hand": [{"number": 7, "color": "red", "is_joker": False}],
            "pool_size": 80,
            "initial_meld_done": True,
        })
        r = client.post("/api/hint", json={"difficulty": "medium"})
        moves = r.json()["moves"]
        if moves:
            assert "mutation_description" in moves[0]

    def test_hard_move_has_final_table(self):
        self._set_state_with_run_and_extension()
        r = client.post("/api/hint", json={"difficulty": "hard"})
        moves = r.json()["moves"]
        if moves:
            assert "final_table" in moves[0]


# ---------------------------------------------------------------------------
# POST /api/validate
# ---------------------------------------------------------------------------

class TestValidateEndpoint:
    def test_valid_groups_returns_true(self):
        r = client.post("/api/validate", json={"groups": [RUN_GROUP, SET_GROUP]})
        assert r.status_code == 200
        data = r.json()
        assert data["is_valid"] is True
        assert data["errors"] == []

    def test_invalid_group_returns_false_with_errors(self):
        bad_group = {"tiles": [
            {"number": 5, "color": "red",  "is_joker": False},
            {"number": 5, "color": "blue", "is_joker": False},
        ]}  # only 2 tiles
        r = client.post("/api/validate", json={"groups": [bad_group]})
        assert r.status_code == 200
        data = r.json()
        assert data["is_valid"] is False
        assert len(data["errors"]) == 1

    def test_empty_groups_is_valid(self):
        r = client.post("/api/validate", json={"groups": []})
        assert r.status_code == 200
        assert r.json()["is_valid"] is True

    def test_mixed_valid_invalid_reports_invalid_only(self):
        bad_group = {"tiles": [
            {"number": 5, "color": "red",  "is_joker": False},
            {"number": 6, "color": "blue", "is_joker": False},
            {"number": 7, "color": "black", "is_joker": False},
        ]}  # mixed colors, mixed numbers → invalid
        r = client.post("/api/validate", json={"groups": [RUN_GROUP, bad_group]})
        data = r.json()
        assert data["is_valid"] is False
        assert len(data["errors"]) == 1
        assert "Group 1" in data["errors"][0]


# ---------------------------------------------------------------------------
# POST /api/explain
# ---------------------------------------------------------------------------

class TestExplainEndpoint:
    def _explain_payload(self):
        return {
            "move": {
                "tiles_to_play": [{"number": 8, "color": "red", "is_joker": False}],
                "target_group_index": 0,
                "resulting_group": {"tiles": [
                    {"number": 5, "color": "red", "is_joker": False},
                    {"number": 6, "color": "red", "is_joker": False},
                    {"number": 7, "color": "red", "is_joker": False},
                    {"number": 8, "color": "red", "is_joker": False},
                ]},
                "score": 8,
                "description": "Add R8 to group 0 [R5, R6, R7]",
            },
            "state": {
                "table_groups": [RUN_GROUP],
                "hand": [{"number": 8, "color": "red", "is_joker": False}],
                "pool_size": 80,
                "initial_meld_done": True,
            },
        }

    def test_missing_api_key_returns_fallback_message(self, monkeypatch):
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        r = client.post("/api/explain", json=self._explain_payload())
        assert r.status_code == 200
        data = r.json()
        assert "explanation" in data
        assert "unavailable" in data["explanation"].lower()

    def test_returns_explanation_field(self, monkeypatch):
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        r = client.post("/api/explain", json=self._explain_payload())
        assert r.status_code == 200
        assert isinstance(r.json()["explanation"], str)
