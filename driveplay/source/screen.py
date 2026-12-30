"""Android self-capture source for Termux.

Captures the device's own screen. Tries methods in order:

1. termux-screenshot (Termux:API) - works without root, shows
   Android permission dialog on first use. Best option.
   Requires: pkg install termux-api + Termux:API app from F-Droid.

2. screenrecord (system) - pipes H264 to ffmpeg. Needs root or
   Android < 10. Auto-restarts before the 180s limit.

3. screencap (system) - PNG screenshots in a loop. ~3-5 FPS.
   Needs root or Android < 10.

Usage:
    driveplay run --source screen://
    driveplay run --source screen://termux
    driveplay run --source screen://screencap
    driveplay run --source screen://screenrecord
"""

from __future__ import annotations

import os
import subprocess
import shutil
import tempfile
import threading
import time
from pathlib import Path

from driveplay.source.base import Frame, FrameSource

SCREENRECORD = "/system/bin/screenrecord"
SCREENCAP = "/system/bin/screencap"


def _has_termux_api() -> bool:
    return shutil.which("termux-screenshot") is not None


def _has_screenrecord() -> bool:
    return os.path.isfile(SCREENRECORD) and os.access(SCREENRECORD, os.X_OK)


def _has_screencap() -> bool:
    return os.path.isfile(SCREENCAP) and os.access(SCREENCAP, os.X_OK)


def _test_screencap() -> bool:
    """Check if screencap actually produces output (fails without root on Android 10+)."""
    try:
        r = subprocess.run([SCREENCAP, "-p"], capture_output=True, timeout=5)
        return r.returncode == 0 and len(r.stdout) > 100
    except (subprocess.TimeoutExpired, FileNotFoundError, OSError):
        return False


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
        if self._mode == "termux":
            self._delegate = _TermuxScreenshotSource(
                width=self.width, height=self.height, fps=self.fps
            )
        elif self._mode == "screenrecord":
            self._delegate = _ScreenrecordSource(
                width=self.width, height=self.height, fps=self.fps
            )
        elif self._mode == "screencap":
            self._delegate = _ScreencapSource(
                width=self.width, height=self.height, fps=self.fps
            )
        elif self._mode == "auto":
            self._delegate = self._auto_select()
        else:
            self._delegate = self._auto_select()

        print(f"Screen capture method: {type(self._delegate).__name__}")
        self._delegate.open()

    def _auto_select(self) -> FrameSource:
        if _has_termux_api():
            return _TermuxScreenshotSource(
                width=self.width, height=self.height, fps=self.fps
            )

        if _has_screenrecord() and shutil.which("ffmpeg"):
            return _ScreenrecordSource(
                width=self.width, height=self.height, fps=self.fps
            )

        if _has_screencap():
            return _ScreencapSource(
                width=self.width, height=self.height, fps=self.fps
            )

        raise RuntimeError(
            "No screen capture method available.\n"
            "Install Termux:API for screen capture without root:\n"
            "  1. Install Termux:API app from F-Droid\n"
            "  2. In Termux: pkg install termux-api\n"
            "  3. Try again: python -m driveplay run"
        )

    def read(self) -> Frame | None:
        if self._delegate is None:
            return None
        return self._delegate.read()

    def close(self) -> None:
        if self._delegate is not None:
            self._delegate.close()
            self._delegate = None


class _TermuxScreenshotSource(FrameSource):
    """Uses Termux:API termux-screenshot. Works without root.

    Shows Android's screen capture permission dialog on first use.
    """

    def __init__(self, width: int, height: int, fps: int) -> None:
        super().__init__(Path("."))
        self.width = width
        self.height = height
        self.fps = fps
        self._index = 0
        self._tmpdir: tempfile.TemporaryDirectory | None = None
        self._tmppath: str = ""

    def open(self) -> None:
        self._index = 0
        self._tmpdir = tempfile.TemporaryDirectory(prefix="driveplay_")
        self._tmppath = os.path.join(self._tmpdir.name, "frame.png")

    def read(self) -> Frame | None:
        try:
            result = subprocess.run(
                ["termux-screenshot", "-f", self._tmppath],
                capture_output=True,
                timeout=10,
            )
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return None

        if result.returncode != 0:
            stderr = result.stderr.decode(errors="replace")
            if "permission" in stderr.lower() or "denied" in stderr.lower():
                print("Screen capture permission denied.")
                print("Android should show a permission dialog - please allow it.")
                time.sleep(2)
            return None

        try:
            with open(self._tmppath, "rb") as f:
                data = f.read()
        except FileNotFoundError:
            return None

        if len(data) < 100:
            return None

        if shutil.which("ffmpeg"):
            try:
                scaled = subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-hide_banner", "-loglevel", "error",
                        "-i", self._tmppath,
                        "-vf", f"scale={self.width}:{self.height}",
                        "-f", "image2pipe",
                        "-vcodec", "mjpeg",
                        "-q:v", "8",
                        "pipe:1",
                    ],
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
        if self._tmpdir is not None:
            self._tmpdir.cleanup()
            self._tmpdir = None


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
