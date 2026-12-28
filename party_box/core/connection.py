"""
WebSocket connection management.
"""

from fastapi import WebSocket
from typing import Dict, List, Callable, Any, Optional
import json


class ConnectionManager:
    """
    Manages WebSocket connections for real-time communication.

    Handles:
    - Connection/disconnection lifecycle
    - Room-based connection grouping
    - Broadcasting to rooms or individuals
    - State synchronization with per-client filtering
    """

    def __init__(self):
        # room_id -> list of WebSocket connections
        self.active_connections: Dict[str, List[WebSocket]] = {}

        # WebSocket -> client_id mapping
        self.socket_to_client: Dict[WebSocket, str] = {}

        # client_id -> WebSocket mapping (for personal messages)
        self.client_to_socket: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket, room_id: str, client_id: str):
        """
        Accept a WebSocket connection and register it.

        Args:
            websocket: The WebSocket connection
            room_id: Room to join
            client_id: Unique client identifier
        """
        await websocket.accept()

        # Add to room's connection list
        if room_id not in self.active_connections:
            self.active_connections[room_id] = []
        self.active_connections[room_id].append(websocket)

        # Track mappings
        self.socket_to_client[websocket] = client_id
        self.client_to_socket[client_id] = websocket

    def disconnect(self, websocket: WebSocket, room_id: str):
        """
        Remove a WebSocket connection.

        Args:
            websocket: The WebSocket to remove
            room_id: Room to remove from
        """
        # Remove from room's connection list
        if room_id in self.active_connections:
            if websocket in self.active_connections[room_id]:
                self.active_connections[room_id].remove(websocket)

            # Clean up empty room list
            if not self.active_connections[room_id]:
                del self.active_connections[room_id]

        # Remove from mappings
        client_id = self.socket_to_client.pop(websocket, None)
        if client_id and self.client_to_socket.get(client_id) is websocket:
            # Fall back to another open connection of the same client, if any
            remaining = [ws for ws, cid in self.socket_to_client.items() if cid == client_id]
            if remaining:
                self.client_to_socket[client_id] = remaining[-1]
            else:
                del self.client_to_socket[client_id]

    def has_connection(self, room_id: str, client_id: str) -> bool:
        """Check if a client still has an open connection in a room."""
        return any(
            self.socket_to_client.get(ws) == client_id
            for ws in self.active_connections.get(room_id, [])
        )

    def get_client_id(self, websocket: WebSocket) -> Optional[str]:
        """Get the client ID for a WebSocket."""
        return self.socket_to_client.get(websocket)

    async def send_personal_message(self, websocket: WebSocket, message: dict):
        """
        Send a message to a specific WebSocket.

        Args:
            websocket: Target WebSocket
            message: Message dictionary to send
        """
        try:
            await websocket.send_text(json.dumps(message, default=str))
        except Exception:
            pass  # Connection may be closed

    async def send_to_client(self, client_id: str, message: dict):
        """
        Send a message to a specific client by their ID.

        Args:
            client_id: Target client ID
            message: Message dictionary to send
        """
        websocket = self.client_to_socket.get(client_id)
        if websocket:
            await self.send_personal_message(websocket, message)

    async def broadcast_to_room(self, room_id: str, message: dict):
        """
        Broadcast a message to all connections in a room.

        Args:
            room_id: Target room
            message: Message dictionary to send
        """
        if room_id not in self.active_connections:
            return

        disconnected = []
        for websocket in self.active_connections[room_id]:
            try:
                await websocket.send_text(json.dumps(message, default=str))
            except Exception:
                disconnected.append(websocket)

        # Clean up disconnected sockets
        for ws in disconnected:
            self.disconnect(ws, room_id)

    async def broadcast_state(
        self,
        room_id: str,
        state_provider: Callable[[str], dict]
    ):
        """
        Broadcast filtered state to all connections in a room.

        Each client receives a potentially different view of the state,
        filtered by the state_provider function.

        Args:
            room_id: Target room
            state_provider: Function that takes client_id and returns filtered state
        """
        if room_id not in self.active_connections:
            return

        disconnected = []
        for websocket in self.active_connections[room_id]:
            client_id = self.socket_to_client.get(websocket)
            if not client_id:
                continue

            try:
                # Get filtered state for this specific client
                view_data = state_provider(client_id)
                message = {
                    "type": "STATE_UPDATE",
                    "data": view_data
                }
                await websocket.send_text(json.dumps(message, default=str))
            except Exception:
                disconnected.append(websocket)

        # Clean up disconnected sockets
        for ws in disconnected:
            self.disconnect(ws, room_id)

    def get_room_connection_count(self, room_id: str) -> int:
        """Get number of connections in a room."""
        return len(self.active_connections.get(room_id, []))

    def is_host(self, client_id: str) -> bool:
        """Check if a client ID is a host."""
        return client_id.startswith("HOST")

    def is_player(self, client_id: str) -> bool:
        """Check if a client ID is a player."""
        return client_id.startswith("P-")
