"""ANSI terminal renderer."""

from __future__ import annotations

import sys
from io import TextIOBase

from driveplay.render.base import Renderer


class AnsiRenderer(Renderer):
    def __init__(
        self,
        width: int = 80,
        height: int = 24,
        stream: TextIOBase | None = None,
    ) -> None:
        self.width = width
        self.height = height
        self._stream = stream or sys.stdout

    @classmethod
    def from_size_str(cls, size: str) -> AnsiRenderer:
        w, h = size.split("x", 1)
        return cls(width=int(w), height=int(h))

    def present(self, buf: bytes) -> None:
        out = self._stream
        bpp = 3
        for y in range(self.height):
            out.write(f"\033[{y + 1};1H")
            for x in range(self.width):
                off = (y * self.width + x) * bpp
                r, g, b = buf[off], buf[off + 1], buf[off + 2]
                out.write(f"\033[48;2;{r};{g};{b}m ")
            out.write("\033[0m")
        out.flush()

    def clear(self) -> None:
        self._stream.write("\033[2J\033[H")
        self._stream.flush()
