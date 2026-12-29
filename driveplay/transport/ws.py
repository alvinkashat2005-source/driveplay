"""Standalone WebSocket transport (delegates to HttpTransport)."""

from __future__ import annotations

from driveplay.transport.http import HttpTransport


class WebSocketTransport(HttpTransport):
    def __init__(self, host: str = "0.0.0.0", port: int = 8081) -> None:
        super().__init__(host=host, port=port)
