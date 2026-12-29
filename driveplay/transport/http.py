"""HTTP + WebSocket transport using aiohttp."""

from __future__ import annotations

import asyncio
import importlib.resources
import json
from pathlib import Path

from aiohttp import web

from driveplay.transport.base import Transport


class HttpTransport(Transport):
    def __init__(self, host: str = "0.0.0.0", port: int = 8080) -> None:
        self.host = host
        self.port = port
        self._app: web.Application | None = None
        self._runner: web.AppRunner | None = None
        self._clients: set[web.WebSocketResponse] = set()
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        self._app = web.Application()
        self._app.router.add_get("/", self._handle_index)
        self._app.router.add_get("/ws", self._handle_ws)
        self._app.router.add_get("/api/health", self._handle_health)
        self._runner = web.AppRunner(self._app)
        await self._runner.setup()
        site = web.TCPSite(self._runner, self.host, self.port)
        await site.start()

    async def stop(self) -> None:
        for ws in list(self._clients):
            await ws.close()
        self._clients.clear()
        if self._runner:
            await self._runner.cleanup()

    async def broadcast(self, data: bytes) -> None:
        dead: list[web.WebSocketResponse] = []
        for ws in list(self._clients):
            try:
                await ws.send_bytes(data)
            except (ConnectionResetError, ConnectionError):
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    async def send_state(self, gear: str, speed: float) -> None:
        msg = json.dumps({"type": "state", "gear": gear, "speed": speed})
        dead: list[web.WebSocketResponse] = []
        for ws in list(self._clients):
            try:
                await ws.send_str(msg)
            except (ConnectionResetError, ConnectionError):
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    async def _handle_index(self, request: web.Request) -> web.Response:
        ref = importlib.resources.files("driveplay.web").joinpath("index.html")
        html = ref.read_text(encoding="utf-8")
        return web.Response(text=html, content_type="text/html")

    async def _handle_ws(self, request: web.Request) -> web.WebSocketResponse:
        ws = web.WebSocketResponse()
        await ws.prepare(request)
        self._clients.add(ws)
        try:
            async for msg in ws:
                pass
        finally:
            self._clients.discard(ws)
        return ws

    async def _handle_health(self, request: web.Request) -> web.Response:
        return web.json_response({
            "status": "ok",
            "clients": len(self._clients),
        })

    @property
    def client_count(self) -> int:
        return len(self._clients)
