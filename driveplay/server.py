"""Main server loop that ties source, transport, and state together."""

from __future__ import annotations

import asyncio
import os
import signal

from driveplay.config import Config
from driveplay.source.base import FrameSource
from driveplay.state.mock import MockStateProvider
from driveplay.state.base import Gear
from driveplay.transport.http import HttpTransport


def create_source(cfg: Config) -> FrameSource:
    source_str = str(cfg.source_path)

    if source_str.startswith("screen://"):
        from driveplay.source.screen import ScreenSource
        mode = source_str[9:] or "auto"
        return ScreenSource(
            mode=mode,
            width=cfg.width,
            height=cfg.height,
            fps=cfg.fps,
        )

    if source_str.startswith("adb://"):
        from driveplay.source.adb import AdbSource
        serial = source_str[6:] or None
        return AdbSource(
            serial=serial,
            width=cfg.width,
            height=cfg.height,
            fps=cfg.fps,
        )

    if source_str.startswith("http://") or source_str.startswith("https://"):
        if any(ext in source_str for ext in (".mjpeg", ".mjpg", "/video", "/mjpeg")):
            from driveplay.source.mjpeg import MjpegSource
            return MjpegSource(url=source_str)

        from driveplay.source.ffmpeg import FFmpegSource
        return FFmpegSource(
            path=cfg.source_path,
            width=cfg.width,
            height=cfg.height,
            fps=cfg.fps,
        )

    if source_str.startswith("rtsp://"):
        from driveplay.source.ffmpeg import FFmpegSource
        return FFmpegSource(
            path=cfg.source_path,
            width=cfg.width,
            height=cfg.height,
            fps=cfg.fps,
        )

    if source_str != "." and cfg.source_path.exists():
        from driveplay.source.ffmpeg import FFmpegSource
        return FFmpegSource(
            path=cfg.source_path,
            width=cfg.width,
            height=cfg.height,
            fps=cfg.fps,
        )

    if _is_android():
        from driveplay.source.screen import ScreenSource
        return ScreenSource(width=cfg.width, height=cfg.height, fps=cfg.fps)

    from driveplay.source.pattern import PatternSource
    return PatternSource(width=cfg.width, height=cfg.height)


def _is_android() -> bool:
    return (
        os.path.isdir("/data/data/com.termux")
        or "TERMUX_VERSION" in os.environ
        or "ANDROID_ROOT" in os.environ
        or os.path.isfile("/system/bin/screenrecord")
    )


async def run_server(cfg: Config) -> None:
    transport = HttpTransport(host=cfg.host, port=cfg.port)
    state = MockStateProvider(gear=Gear.D, speed=25.0)
    source = create_source(cfg)

    source_name = type(source).__name__
    source.open()

    await transport.start()
    print(f"driveplay serving on http://{cfg.host}:{cfg.port}")
    print(f"Source: {source_name}")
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
        consecutive_failures = 0
        while not stop.is_set():
            frame = await loop.run_in_executor(None, source.read)
            if frame is None:
                consecutive_failures += 1
                if consecutive_failures > 30:
                    print("Source not producing frames. Stopping.")
                    stop.set()
                    break
                await asyncio.sleep(1.0)
                continue
            consecutive_failures = 0
            if transport.client_count > 0:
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
