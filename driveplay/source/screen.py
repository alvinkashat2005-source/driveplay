"""Android self-capture source for Termux.

Captures the device's own screen using Android's built-in tools.
Two strategies:

1. screenrecord (default): pipes H264 to ffmpeg for JPEG output.
   Auto-restarts every 170s to dodge the 180s hard limit.
   Requires ffmpeg in Termux (pkg install ffmpeg).

2. screencap fallback: takes PNG screenshots in a loop.
   Slower (~3-5 FPS) but works without ffmpeg.

Usage:
    driveplay run --source screen://
    driveplay run --source screen://screencap   # force screenshot mode
"""

from __future__ import annotations

import os
import subprocess
import shutil
import threading
import time
from pathlib import Path

from driveplay.source.base import Frame, FrameSource

SCREENRECORD = "/system/bin/screenrecord"
SCREENCAP = "/system/bin/screencap"


def _has_screenrecord() -> bool:
    return os.path.isfile(SCREENRECORD) and os.access(SCREENRECORD, os.X_OK)


def _has_screencap() -> bool:
    return os.path.isfile(SCREENCAP) and os.access(SCREENCAP, os.X_OK)


class ScreenSource(FrameSource):
    def __init__(
        self,
        mode: str = "auto",
        width: int = 640,
        height: int = 360,
        fps: int = 15,
        path: Path | None = None,
    ) -> None:
        super().__init__(path or Path("."))
        self.width = width
        self.height = height
        self.fps = fps
        self._mode = mode
        self._delegate: FrameSource | None = None

    def open(self) -> None:
        if self._mode == "screencap":
            self._delegate = _ScreencapSource(
                width=self.width, height=self.height, fps=self.fps
            )
        elif self._mode == "auto" and _has_screenrecord() and shutil.which("ffmpeg"):
            self._delegate = _ScreenrecordSource(
                width=self.width, height=self.height, fps=self.fps
            )
        elif _has_screencap():
            self._delegate = _ScreencapSource(
                width=self.width, height=self.height, fps=self.fps
            )
        else:
            raise RuntimeError(
                "No screen capture method available. "
                "Make sure you are running in Termux on Android."
            )
        self._delegate.open()

    def read(self) -> Frame | None:
        if self._delegate is None:
            return None
        return self._delegate.read()

    def close(self) -> None:
        if self._delegate is not None:
            self._delegate.close()
            self._delegate = None


class _ScreenrecordSource(FrameSource):
    """Uses screenrecord piped to ffmpeg. Auto-restarts before the 3-min limit."""

    RESTART_INTERVAL = 170

    def __init__(self, width: int, height: int, fps: int) -> None:
        super().__init__(Path("."))
        self.width = width
        self.height = height
        self.fps = fps
        self._recorder: subprocess.Popen | None = None
        self._decoder: subprocess.Popen | None = None
        self._index = 0
        self._start_time = 0.0
        self._lock = threading.Lock()
        self._closed = False

    def open(self) -> None:
        self._closed = False
        self._start_pipeline()

    def _start_pipeline(self) -> None:
        self._stop_pipeline()

        self._recorder = subprocess.Popen(
            [
                SCREENRECORD,
                "--output-format=h264",
                "--size", f"{min(self.width * 2, 1280)}x{min(self.height * 2, 720)}",
                "-",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

        self._decoder = subprocess.Popen(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel", "error",
                "-fflags", "nobuffer",
                "-flags", "low_delay",
                "-i", "pipe:0",
                "-vf", f"scale={self.width}:{self.height}",
                "-r", str(self.fps),
                "-f", "image2pipe",
                "-vcodec", "mjpeg",
                "-q:v", "8",
                "pipe:1",
            ],
            stdin=self._recorder.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

        self._start_time = time.monotonic()

    def _stop_pipeline(self) -> None:
        for proc in (self._decoder, self._recorder):
            if proc is not None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        self._decoder = None
        self._recorder = None

    def read(self) -> Frame | None:
        if self._closed:
            return None

        elapsed = time.monotonic() - self._start_time
        if elapsed > self.RESTART_INTERVAL:
            with self._lock:
                self._start_pipeline()

        if self._decoder is None or self._decoder.stdout is None:
            return None

        if self._decoder.poll() is not None:
            with self._lock:
                self._start_pipeline()
            if self._decoder is None:
                return None

        jpeg_data = self._read_jpeg()
        if jpeg_data is None:
            with self._lock:
                self._start_pipeline()
            jpeg_data = self._read_jpeg()
            if jpeg_data is None:
                return None

        frame = Frame(
            data=jpeg_data,
            width=self.width,
            height=self.height,
            pts=self._index / self.fps,
            index=self._index,
        )
        self._index += 1
        return frame

    def _read_jpeg(self) -> bytes | None:
        if self._decoder is None or self._decoder.stdout is None:
            return None
        stdout = self._decoder.stdout
        buf = bytearray()
        while True:
            byte = stdout.read(1)
            if not byte:
                return None
            buf.append(byte[0])
            if len(buf) >= 2 and buf[-2] == 0xFF and buf[-1] == 0xD8:
                jpeg = bytearray(b"\xff\xd8")
                while True:
                    chunk = stdout.read(4096)
                    if not chunk:
                        return None
                    jpeg.extend(chunk)
                    eoi = jpeg.find(b"\xff\xd9")
                    if eoi != -1:
                        return bytes(jpeg[: eoi + 2])

    def close(self) -> None:
        self._closed = True
        self._stop_pipeline()


class _ScreencapSource(FrameSource):
    """Uses screencap for PNG screenshots in a loop. No ffmpeg needed."""

    def __init__(self, width: int, height: int, fps: int) -> None:
        super().__init__(Path("."))
        self.width = width
        self.height = height
        self.fps = fps
        self._index = 0

    def open(self) -> None:
        self._index = 0

    def read(self) -> Frame | None:
        try:
            result = subprocess.run(
                [SCREENCAP, "-p"],
                capture_output=True,
                timeout=5,
            )
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return None

        if result.returncode != 0 or not result.stdout:
            return None

        data = result.stdout

        if shutil.which("ffmpeg"):
            try:
                scaled = subprocess.run(
                    [
                        "ffmpeg",
                        "-hide_banner", "-loglevel", "error",
                        "-i", "pipe:0",
                        "-vf", f"scale={self.width}:{self.height}",
                        "-f", "image2pipe",
                        "-vcodec", "mjpeg",
                        "-q:v", "8",
                        "pipe:1",
                    ],
                    input=data,
                    capture_output=True,
                    timeout=5,
                )
                if scaled.returncode == 0 and scaled.stdout:
                    data = scaled.stdout
            except subprocess.TimeoutExpired:
                pass

        frame = Frame(
            data=data,
            width=self.width,
            height=self.height,
            pts=self._index / self.fps,
            index=self._index,
        )
        self._index += 1
        return frame

    def close(self) -> None:
        pass
