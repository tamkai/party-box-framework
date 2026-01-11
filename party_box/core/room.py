"""
Room model and management.
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, TYPE_CHECKING
import random
import string

from .player import Player, PlayerManager

if TYPE_CHECKING:
    from ..game.phase import Phase


class Room(BaseModel):
    """
    Base room model that holds game state.

    This class can be extended to add game-specific state.
    """

    room_id: str
    phase: str = "LOBBY"  # Will be set to Phase enum value
    players: Dict[str, Player] = Field(default_factory=dict)

    # Configuration (common settings)
    config: Dict[str, Any] = Field(default_factory=dict)

    # Game-specific state (to be set by game engine)
    game_state: Optional[Any] = None

    # Host info
    host_client_id: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True

    def add_player(self, player_id: str, name: str) -> Player:
        """Add a player to the room."""
        return PlayerManager.add_player(self.players, player_id, name)

    def remove_player(self, player_id: str):
        """Remove a player from the room."""
        PlayerManager.remove_player(self.players, player_id)

    def get_active_players(self) -> Dict[str, Player]:
        """Get connected players only."""
        return PlayerManager.get_active_players(self.players)

    def get_player_count(self, active_only: bool = True) -> int:
        """Get number of players."""
        return PlayerManager.get_player_count(self.players, active_only)

    def reset_for_round(self):
        """Reset state for a new round."""
        for player in self.players.values():
            player.reset_for_round()

    def reset_game(self):
        """Full game reset - clears players and state."""
        self.players = {}
        self.game_state = None
        self.phase = "LOBBY"

    def get_view(self, viewer_id: str) -> dict:
        """
        Get a view of the room state for a specific viewer.

        Override this in subclasses to implement game-specific filtering.

        Args:
            viewer_id: The client ID requesting the view

        Returns:
            Filtered state dictionary
        """
        is_host = viewer_id.startswith("HOST")

        data = self.model_dump()

        # Base filtering - can be extended by subclasses
        if not is_host:
            # Players can't see other players' metadata by default
            for pid, player_data in data.get("players", {}).items():
                if pid != viewer_id:
                    player_data["metadata"] = {}

        return data

    def set_config(self, key: str, value: Any):
        """Set a configuration value."""
        self.config[key] = value

    def get_config(self, key: str, default: Any = None) -> Any:
        """Get a configuration value."""
        return self.config.get(key, default)


class RoomManager:
    """Manages room creation and storage."""

    def __init__(self):
        self.rooms: Dict[str, Room] = {}

    def generate_room_id(self, length: int = 6) -> str:
        """Generate a random room ID."""
        chars = string.ascii_uppercase + string.digits
        while True:
            room_id = ''.join(random.choices(chars, k=length))
            if room_id not in self.rooms:
                return room_id

    def create_room(self, room_id: Optional[str] = None, room_class: type = Room) -> Room:
        """
        Create a new room.

        Args:
            room_id: Optional specific room ID, auto-generated if not provided
            room_class: Room class to instantiate (allows custom Room subclasses)

        Returns:
            The created Room
        """
        if room_id is None:
            room_id = self.generate_room_id()

        room = room_class(room_id=room_id)
        self.rooms[room_id] = room
        return room

    def get_room(self, room_id: str) -> Optional[Room]:
        """Get a room by ID."""
        return self.rooms.get(room_id)

    def get_or_create_room(self, room_id: str, room_class: type = Room) -> Room:
        """Get existing room or create new one."""
        if room_id not in self.rooms:
            return self.create_room(room_id, room_class)
        return self.rooms[room_id]

    def delete_room(self, room_id: str):
        """Delete a room."""
        if room_id in self.rooms:
            del self.rooms[room_id]

    def get_all_rooms(self) -> Dict[str, Room]:
        """Get all rooms."""
        return self.rooms

    def cleanup_empty_rooms(self):
        """Remove rooms with no connected players."""
        empty_rooms = [
            room_id for room_id, room in self.rooms.items()
            if room.get_player_count() == 0
        ]
        for room_id in empty_rooms:
            del self.rooms[room_id]
