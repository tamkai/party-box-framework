"""
Player model and management.
"""

from pydantic import BaseModel
from typing import Dict, Any, Optional


class Player(BaseModel):
    """Base player model for all games."""

    player_id: str
    name: str
    score: int = 0
    has_answered: bool = False
    is_connected: bool = True

    # Game-specific data storage
    metadata: Dict[str, Any] = {}

    def reset_for_round(self):
        """Reset player state for a new round."""
        self.has_answered = False

    def reset_for_game(self):
        """Reset player state for a new game."""
        self.score = 0
        self.has_answered = False
        self.metadata = {}


class PlayerManager:
    """Manages player lifecycle within a room."""

    @staticmethod
    def add_player(players: Dict[str, Player], player_id: str, name: str) -> Player:
        """
        Add a player or update existing player on reconnection.

        Args:
            players: The players dictionary to modify
            player_id: Unique player identifier
            name: Display name

        Returns:
            The added or updated Player
        """
        if player_id in players:
            # Reconnection - update name and mark connected
            players[player_id].name = name
            players[player_id].is_connected = True
        else:
            # New player
            players[player_id] = Player(player_id=player_id, name=name)

        return players[player_id]

    @staticmethod
    def remove_player(players: Dict[str, Player], player_id: str):
        """
        Mark a player as disconnected (soft delete).

        Args:
            players: The players dictionary to modify
            player_id: Player to remove
        """
        if player_id in players:
            players[player_id].is_connected = False

    @staticmethod
    def get_active_players(players: Dict[str, Player]) -> Dict[str, Player]:
        """
        Get only connected players.

        Args:
            players: The players dictionary

        Returns:
            Dictionary of connected players only
        """
        return {pid: p for pid, p in players.items() if p.is_connected}

    @staticmethod
    def get_player_count(players: Dict[str, Player], active_only: bool = True) -> int:
        """
        Count players.

        Args:
            players: The players dictionary
            active_only: If True, count only connected players

        Returns:
            Number of players
        """
        if active_only:
            return len([p for p in players.values() if p.is_connected])
        return len(players)
