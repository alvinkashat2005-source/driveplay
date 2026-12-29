"""Double-buffered rendering."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Rect:
    x: int
    y: int
    w: int
    h: int


class DoubleBuffer:
    def __init__(self, width: int, height: int, bpp: int = 4) -> None:
        self.width = width
        self.height = height
        self.bpp = bpp
        self.stride = width * bpp
        size = width * height * bpp
        self.back: bytearray = bytearray(size)
        self.front: bytearray = bytearray(size)

    def swap(self) -> None:
        self.front, self.back = self.back, self.front

    def dirty_rects(self) -> list[Rect]:
        rects: list[Rect] = []
        stride = self.stride
        for y in range(self.height):
            row_off = y * stride
            front_row = self.front[row_off : row_off + stride]
            back_row = self.back[row_off : row_off + stride]
            if front_row == back_row:
                continue
            x_min: int | None = None
            x_max = 0
            for x in range(self.width):
                px = x * self.bpp
                if front_row[px : px + self.bpp] != back_row[px : px + self.bpp]:
                    if x_min is None:
                        x_min = x
                    x_max = x
            if x_min is not None:
                rects.append(Rect(x=x_min, y=y, w=x_max - x_min + 1, h=1))
        return rects
