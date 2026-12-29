"""ADB screen capture source via scrcpy.

Captures an Android device's screen using scrcpy in raw-video mode
and decodes with ffmpeg. Requires scrcpy and adb on PATH.

Usage:
    driveplay run --source adb://
    driveplay run --source adb://SERIAL
"""

from __future__ import annotations

import subprocess
import shutil
from pathlib import Path

from driveplay.source.base import Frame, FrameSource


class AdbSource(FrameSource):
    def __init__(
        self,
        serial: str | None = None,
        width: int = 640,
        height: int = 360,
        fps: int = 30,
        max_size: int = 1024,
        path: Path | None = None,
    ) -> None:
        super().__init__(path or Path("."))
        self.serial = serial
        self.width = width
        self.height = height
        self.fps = fps
        self.max_size = max_size
        self._scrcpy: subprocess.Popen | None = None
        self._ffmpeg: subprocess.Popen | None = None
        self._index = 0

    def open(self) -> None:
        if not shutil.which("scrcpy"):
            raise RuntimeError("scrcpy not found on PATH. Install it: https://github.com/Genymobile/scrcpy")

        scrcpy_cmd = [
            "scrcpy",
            "--no-playback",
            "--no-control",
            "--video-codec=h264",
            f"--max-size={self.max_size}",
            f"--max-fps={self.fps}",
            "--record=-",
            "--record-format=mp4",
        ]
        if self.serial:
            scrcpy_cmd += ["--serial", self.serial]

        self._scrcpy = subprocess.Popen(
            scrcpy_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        ffmpeg_cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
            "-fflags", "nobuffer",
            "-flags", "low_delay",
            "-i", "pipe:0",
            "-vf", f"scale={self.width}:{self.height}:force_original_aspect_ratio=decrease,pad={self.width}:{self.height}:(ow-iw)/2:(oh-ih)/2",
            "-r", str(self.fps),
            "-f", "image2pipe",
            "-vcodec", "mjpeg",
            "-q:v", "5",
            "pipe:1",
        ]

        self._ffmpeg = subprocess.Popen(
            ffmpeg_cmd,
            stdin=self._scrcpy.stdout,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self._index = 0

    def read(self) -> Frame | None:
        if self._ffmpeg is None or self._ffmpeg.stdout is None:
            return None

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
        stdout = self._ffmpeg.stdout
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
        for proc in (self._ffmpeg, self._scrcpy):
            if proc is not None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        self._ffmpeg = None
        self._scrcpy = None

    @property
    def is_running(self) -> bool:
        return (
            self._scrcpy is not None
            and self._scrcpy.poll() is None
            and self._ffmpeg is not None
            and self._ffmpeg.poll() is None
        )
