"""
FastAPI application factory for Party Box games.
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
import socket
from pathlib import Path
from typing import Optional

from .core.connection import ConnectionManager
from .core.room import RoomManager, Room
from .game.base_engine import BaseGameEngine


def get_local_ip() -> str:
    """Get the local IP address for network access."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def create_app(
    game_engine: BaseGameEngine,
    title: str = "Party Box Game",
    templates_dir: Optional[str] = None,
    static_dir: Optional[str] = None,
    room_class: type = Room,
) -> FastAPI:
    """
    Create a FastAPI application for a Party Box game.

    Args:
        game_engine: The game engine instance
        title: Application title
        templates_dir: Path to game-specific templates (optional)
        static_dir: Path to game-specific static files (optional)
        room_class: Custom Room class to use (optional)

    Returns:
        Configured FastAPI application
    """

    # Managers
    connection_manager = ConnectionManager()
    room_manager = RoomManager()

    # Paths
    framework_dir = Path(__file__).parent
    framework_templates = framework_dir / "ui" / "templates"
    framework_static = framework_dir / "ui" / "static"

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Startup
        local_ip = get_local_ip()
        print("\n" + "=" * 50)
        print(f"  {title}")
        print("=" * 50)
        print(f"  Local:   http://127.0.0.1:8000")
        print(f"  Network: http://{local_ip}:8000")
        print("=" * 50 + "\n")
        yield
        # Shutdown
        pass

    app = FastAPI(title=title, lifespan=lifespan)

    # Mount static files
    app.mount("/static/framework", StaticFiles(directory=framework_static), name="framework_static")
    if static_dir:
        app.mount("/static/game", StaticFiles(directory=static_dir), name="game_static")

    # Templates - combine framework and game templates
    template_dirs = [str(framework_templates)]
    if templates_dir:
        template_dirs.insert(0, templates_dir)  # Game templates take priority
    templates = Jinja2Templates(directory=template_dirs[0])
    if len(template_dirs) > 1:
        for td in template_dirs[1:]:
            templates.env.loader.searchpath.append(td)

    # Store references for routes
    app.state.connection_manager = connection_manager
    app.state.room_manager = room_manager
    app.state.game_engine = game_engine
    app.state.templates = templates
    app.state.room_class = room_class
    app.state.title = title
    app.state.local_ip = get_local_ip()

    # Register routes
    register_routes(app)

    return app


def register_routes(app: FastAPI):
    """Register all routes for the application."""

    @app.get("/", response_class=HTMLResponse)
    async def index(request: Request):
        """Landing page."""
        return app.state.templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "title": app.state.title,
            }
        )

    @app.get("/host/{room_id}", response_class=HTMLResponse)
    async def host_page(request: Request, room_id: str):
        """Host view page."""
        return app.state.templates.TemplateResponse(
            "host.html",
            {
                "request": request,
                "room_id": room_id,
                "title": app.state.title,
                "local_ip": app.state.local_ip,
            }
        )

    @app.get("/play/{room_id}", response_class=HTMLResponse)
    async def player_page(request: Request, room_id: str):
        """Player view page."""
        return app.state.templates.TemplateResponse(
            "player.html",
            {
                "request": request,
                "room_id": room_id,
                "title": app.state.title,
            }
        )

    @app.websocket("/ws/{room_id}/{client_id}")
    async def websocket_endpoint(websocket: WebSocket, room_id: str, client_id: str):
        """WebSocket endpoint for real-time communication."""
        manager: ConnectionManager = app.state.connection_manager
        room_manager: RoomManager = app.state.room_manager
        engine: BaseGameEngine = app.state.game_engine

        await manager.connect(websocket, room_id, client_id)

        # Get or create room
        room = room_manager.get_or_create_room(room_id, app.state.room_class)

        # Track host
        if manager.is_host(client_id):
            room.host_client_id = client_id

        # Reconnect existing player
        if client_id in room.players:
            room.players[client_id].is_connected = True

        # Send initial state
        print(f"[DEBUG] Sending initial state to {client_id}, room has {len(room.players)} players", file=__import__('sys').stderr)
        await manager.broadcast_state(
            room_id,
            lambda cid: engine.get_filtered_view(room, cid)
        )

        try:
            while True:
                data = await websocket.receive_text()
                message = __import__("json").loads(data)

                msg_type = message.get("type", "")
                payload = message.get("data", {})
                print(f"[DEBUG] Received from {client_id}: {msg_type} {payload}")

                # Try common message handling first
                result = engine.handle_common_message(room, client_id, msg_type, payload)

                # If not a common message, let game handle it
                if result is None:
                    result = engine.process_message(room, client_id, msg_type, payload)

                print(f"[DEBUG] Result: {result}, Players: {list(room.players.keys())}")

                # Broadcast state if needed
                if result:
                    await manager.broadcast_state(
                        room_id,
                        lambda cid: engine.get_filtered_view(room, cid)
                    )

        except WebSocketDisconnect:
            manager.disconnect(websocket, room_id)
            # A reconnected client may already have a newer connection open
            if not manager.has_connection(room_id, client_id):
                engine.on_player_leave(room, client_id)
            await manager.broadcast_state(
                room_id,
                lambda cid: engine.get_filtered_view(room, cid)
            )
