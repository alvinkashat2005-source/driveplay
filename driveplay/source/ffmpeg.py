"""FFmpeg-based frame source.

Reads from any ffmpeg-compatible input: local files, RTSP streams,
HTTP streams, v4l2 devices, or piped scrcpy output. Outputs JPEG
frames via subprocess.
"""

from __future__ import annotations

import subprocess
import struct
from pathlib import Path

from driveplay.source.base import Frame, FrameSource


class FFmpegSource(FrameSource):
    def __init__(
        self,
        path: Path,
        width: int = 640,
        height: int = 360,
        fps: int = 30,
    ) -> None:
        super().__init__(path)
        self.width = width
        self.height = height
        self.fps = fps
        self._proc: subprocess.Popen | None = None
        self._index = 0

    def open(self) -> None:
        source = str(self.path)
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel", "error",
        ]

        if source.startswith("rtsp://") or source.startswith("http://") or source.startswith("https://"):
            cmd += ["-fflags", "nobuffer", "-flags", "low_delay"]

        cmd += [
            "-i", source,
            "-vf", f"scale={self.width}:{self.height}:force_original_aspect_ratio=decrease,pad={self.width}:{self.height}:(ow-iw)/2:(oh-ih)/2",
            "-r", str(self.fps),
            "-f", "image2pipe",
            "-vcodec", "mjpeg",
            "-q:v", "5",
            "pipe:1",
        ]

        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self._index = 0

    def read(self) -> Frame | None:
        if self._proc is None or self._proc.stdout is None:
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
        stdout = self._proc.stdout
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
        if self._proc is not None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait()
            self._proc = None

    @property
    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None
