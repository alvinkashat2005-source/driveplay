"""WebSocket transport."""

from __future__ import annotations

from driveplay.transport.base import Transport


class WebSocketTransport(Transport):
    def __init__(self, host: str = "0.0.0.0", port: int = 8081) -> None:
        self.host = host
        self.port = port

    async def start(self) -> None:
        raise NotImplementedError

    async def stop(self) -> None:
        raise NotImplementedError

    async def broadcast(self, data: bytes) -> None:
        raise NotImplementedError
