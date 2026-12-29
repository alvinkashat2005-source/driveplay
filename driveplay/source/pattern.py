"""Test pattern frame source for demo/testing."""

from __future__ import annotations

import io
import math
import struct
import zlib
from pathlib import Path

from driveplay.source.base import Frame, FrameSource


class PatternSource(FrameSource):
    def __init__(self, width: int = 640, height: int = 360, path: Path | None = None) -> None:
        super().__init__(path or Path("."))
        self.width = width
        self.height = height
        self._index = 0

    def open(self) -> None:
        self._index = 0

    def read(self) -> Frame | None:
        pixels = self._generate(self._index)
        data = self._encode_png(pixels, self.width, self.height)
        frame = Frame(
            data=data,
            width=self.width,
            height=self.height,
            pts=self._index / 30.0,
            index=self._index,
        )
        self._index += 1
        return frame

    def close(self) -> None:
        pass

    def _generate(self, frame_idx: int) -> bytes:
        w, h = self.width, self.height
        t = frame_idx * 0.05
        buf = bytearray(w * h * 3)
        for y in range(h):
            for x in range(w):
                off = (y * w + x) * 3
                r = int((math.sin(x * 0.02 + t) * 0.5 + 0.5) * 255)
                g = int((math.sin(y * 0.02 + t * 1.3) * 0.5 + 0.5) * 255)
                b = int((math.sin((x + y) * 0.015 + t * 0.7) * 0.5 + 0.5) * 255)
                buf[off] = r
                buf[off + 1] = g
                buf[off + 2] = b
        return bytes(buf)

    @staticmethod
    def _encode_png(pixels: bytes, w: int, h: int) -> bytes:
        raw = bytearray()
        for y in range(h):
            raw.append(0)
            row_start = y * w * 3
            raw.extend(pixels[row_start : row_start + w * 3])

        def chunk(ctype: bytes, data: bytes) -> bytes:
            c = ctype + data
            crc = struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
            return struct.pack(">I", len(data)) + c + crc

        ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
        idat = zlib.compress(bytes(raw), 6)

        out = io.BytesIO()
        out.write(b"\x89PNG\r\n\x1a\n")
        out.write(chunk(b"IHDR", ihdr))
        out.write(chunk(b"IDAT", idat))
        out.write(chunk(b"IEND", b""))
        return out.getvalue()
