from abc import ABC, abstractmethod
from typing import Any


class ArchetypeActionError(ValueError):
    """Raised when a player submits an invalid or disallowed archetype action."""

    pass


class BaseArchetypeEngine(ABC):
    """Documented interface that all five ZRXPLAY game archetypes implement."""

    archetype_id: str
    display_name: str
    scoring_formula_doc: str

    @abstractmethod
    def initialize_player_state(self, config: dict[str, Any]) -> dict[str, Any]:
        """Return initial server-managed state for a newly joined player."""

    @abstractmethod
    def on_question_answered(
        self,
        state: dict[str, Any],
        *,
        is_correct: bool,
        base_points: int,
        speed_bonus: int,
        round_index: int,
        config: dict[str, Any],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Update state after a question submission. Returns (new_state, reward_events)."""

    @abstractmethod
    def handle_player_action(
        self,
        state: dict[str, Any],
        *,
        action: str,
        payload: dict[str, Any],
        context: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
        """Handle an archetype-specific player action.

        Returns (updated_own_state, action_result_for_caller, side_effects).
        """

    def on_round_end(
        self,
        state: dict[str, Any],
        *,
        round_index: int,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        """Optional hook executed when a question round ends."""
        return state

    @abstractmethod
    def compute_game_score(
        self,
        state: dict[str, Any],
        *,
        educational_score: int,
        config: dict[str, Any],
    ) -> int:
        """Compute the game-specific score component (separate from educational_score)."""

    def sanitize_for_player(self, state: dict[str, Any]) -> dict[str, Any]:
        """Return only the authorized personal state for the owning player."""
        return dict(state)
