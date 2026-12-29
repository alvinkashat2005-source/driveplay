"""Main server loop that ties source, transport, and state together."""

from __future__ import annotations

import asyncio
import signal
import sys

from driveplay.config import Config
from driveplay.source.pattern import PatternSource
from driveplay.state.mock import MockStateProvider
from driveplay.state.base import Gear
from driveplay.transport.http import HttpTransport


async def run_server(cfg: Config) -> None:
    transport = HttpTransport(host=cfg.host, port=cfg.port)
    state = MockStateProvider(gear=Gear.D, speed=25.0)
    source = PatternSource(width=cfg.width, height=cfg.height)
    source.open()

    await transport.start()
    print(f"driveplay serving on http://{cfg.host}:{cfg.port}")
    print("Open in Tesla browser or any browser. Tap to fullscreen.")

    stop = asyncio.Event()

    def handle_signal() -> None:
        stop.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, handle_signal)
        except NotImplementedError:
            pass

    interval = 1.0 / cfg.fps
    state_interval = 0.5

    async def frame_loop() -> None:
        while not stop.is_set():
            frame = source.read()
            if frame is not None and transport.client_count > 0:
                await transport.broadcast(frame.data)
            await asyncio.sleep(interval)

    async def state_loop() -> None:
        while not stop.is_set():
            state.simulate_tick()
            await transport.send_state(state.gear().value, state.speed())
            await asyncio.sleep(state_interval)

    tasks = [
        asyncio.create_task(frame_loop()),
        asyncio.create_task(state_loop()),
    ]

    await stop.wait()

    for t in tasks:
        t.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)

    source.close()
    await transport.stop()
    print("\nStopped.")
