"""Double-buffered rendering."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Rect:
    x: int
    y: int
    w: int
    h: int


class DoubleBuffer:
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.back: bytearray = bytearray(width * height * 4)
        self.front: bytearray = bytearray(width * height * 4)
        self._dirty: list[Rect] = []

    def swap(self) -> None:
        raise NotImplementedError

    def dirty_rects(self) -> list[Rect]:
        raise NotImplementedError
