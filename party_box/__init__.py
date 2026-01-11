"""
Party Box Framework
A reusable framework for building host/player party games with WebSocket communication.
"""

from .core.connection import ConnectionManager
from .core.room import Room, RoomManager
from .core.player import Player
from .game.base_engine import BaseGameEngine
from .game.phase import Phase
from .app import create_app

__version__ = "0.1.0"
__all__ = [
    "ConnectionManager",
    "Room",
    "RoomManager",
    "Player",
    "BaseGameEngine",
    "Phase",
    "create_app",
]
