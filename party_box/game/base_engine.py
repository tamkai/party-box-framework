"""
Base game engine that all games inherit from.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from ..core.room import Room
from .phase import Phase


class BaseGameEngine(ABC):
    """
    Abstract base class for game engines.

    Implement this class to create a new game. Required methods:
    - setup(): Initialize game state
    - process_message(): Handle game-specific messages

    Optional overrides:
    - on_player_join(): Called when a player joins
    - on_player_leave(): Called when a player leaves
    - on_phase_change(): Called when phase changes
    - get_view_filter(): Return filtered state for a player
    """

    def __init__(self):
        """Initialize the game engine."""
        self.name: str = "Base Game"
        self.min_players: int = 2
        self.max_players: int = 20

    @abstractmethod
    def setup(self, room: Room) -> None:
        """
        Initialize the game state when a game starts.

        This is called when the host clicks "Start Game".
        Set up initial game_state, assign roles, etc.

        Args:
            room: The room to set up
        """
        pass

    @abstractmethod
    def process_message(
        self,
        room: Room,
        client_id: str,
        msg_type: str,
        payload: dict
    ) -> bool:
        """
        Process a game-specific message.

        Args:
            room: The current room
            client_id: Who sent the message
            msg_type: Message type string
            payload: Message data

        Returns:
            True if state should be broadcast to all clients
        """
        pass

    def on_player_join(self, room: Room, player_id: str, name: str) -> bool:
        """
        Called when a player joins the room.

        Override to add custom join logic.

        Args:
            room: The room
            player_id: New player's ID
            name: Player's display name

        Returns:
            True if state should be broadcast
        """
        room.add_player(player_id, name)
        return True

    def on_player_leave(self, room: Room, player_id: str) -> bool:
        """
        Called when a player disconnects.

        Override to add custom leave logic.

        Args:
            room: The room
            player_id: Leaving player's ID

        Returns:
            True if state should be broadcast
        """
        room.remove_player(player_id)
        return True

    def on_phase_change(self, room: Room, old_phase: str, new_phase: str) -> None:
        """
        Called when the game phase changes.

        Override to add phase transition logic.

        Args:
            room: The room
            old_phase: Previous phase
            new_phase: New phase
        """
        pass

    def set_phase(self, room: Room, new_phase: str) -> None:
        """
        Change the game phase and trigger callbacks.

        Args:
            room: The room
            new_phase: New phase to set
        """
        old_phase = room.phase
        room.phase = new_phase
        self.on_phase_change(room, old_phase, new_phase)

    def get_filtered_view(self, room: Room, viewer_id: str) -> dict:
        """
        Get a filtered view of the room state for a specific viewer.

        Override to implement game-specific filtering.
        By default, uses room.get_view().

        Args:
            room: The room
            viewer_id: Who is viewing

        Returns:
            Filtered state dictionary
        """
        return room.get_view(viewer_id)

    def can_start(self, room: Room) -> tuple[bool, str]:
        """
        Check if the game can start.

        Args:
            room: The room to check

        Returns:
            Tuple of (can_start, reason_if_not)
        """
        player_count = room.get_player_count()

        if player_count < self.min_players:
            return False, f"最低{self.min_players}人必要です（現在{player_count}人）"

        if player_count > self.max_players:
            return False, f"最大{self.max_players}人までです（現在{player_count}人）"

        return True, ""

    def reset_game(self, room: Room) -> None:
        """
        Reset the game to initial state.

        Args:
            room: The room to reset
        """
        room.reset_game()
        room.phase = Phase.LOBBY.value

    def update_config(self, room: Room, key: str, value: Any) -> bool:
        """
        Update a game configuration value.

        Args:
            room: The room
            key: Config key
            value: New value

        Returns:
            True if state should be broadcast
        """
        room.set_config(key, value)
        return True

    def handle_common_message(
        self,
        room: Room,
        client_id: str,
        msg_type: str,
        payload: dict
    ) -> Optional[bool]:
        """
        Handle common messages that all games support.

        Returns:
            True/False if handled, None if not a common message
        """
        if msg_type == "JOIN":
            name = payload.get("name", "Unknown")
            return self.on_player_join(room, client_id, name)

        if msg_type == "START_GAME":
            # Only the host can start the game
            if not client_id.startswith("HOST"):
                return False
            can_start, reason = self.can_start(room)
            if can_start:
                self.setup(room)
                return True
            return False

        if msg_type == "RESET_GAME":
            self.reset_game(room)
            return True

        if msg_type == "UPDATE_CONFIG":
            key = payload.get("key") or payload.get("type")
            value = payload.get("value")
            if key is not None:
                return self.update_config(room, key, value)
            return False

        return None  # Not a common message
