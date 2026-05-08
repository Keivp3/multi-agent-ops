"""WebSocket handler for real-time status push."""

import json
from typing import Any, Set

from fastapi import WebSocket, WebSocketDisconnect


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""

    def __init__(self):
        self._connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self._connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        """Remove a WebSocket connection."""
        self._connections.discard(websocket)

    async def broadcast(self, event: str, data: dict[str, Any]) -> None:
        """Broadcast a message to all connected clients."""
        try:
            message = json.dumps({"event": event, "data": data}, default=str)
        except Exception:
            return
        stale = set()
        for conn in self._connections:
            try:
                await conn.send_text(message)
            except Exception:
                stale.add(conn)
        self._connections -= stale

    @property
    def active_connections(self) -> int:
        """Get number of active connections."""
        return len(self._connections)


# Global connection manager
ws_manager = ConnectionManager()


async def websocket_handler(websocket: WebSocket) -> None:
    """Handle WebSocket connections for real-time monitoring."""
    await ws_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Echo ping/pong for keepalive
            if data == "ping":
                await websocket.send_text(json.dumps({"event": "pong", "data": {}}))
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
