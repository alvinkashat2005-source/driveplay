"""ANSI terminal renderer."""

from __future__ import annotations

from driveplay.render.base import Renderer


class AnsiRenderer(Renderer):
    def present(self, buf: bytes) -> None:
        raise NotImplementedError

    def clear(self) -> None:
        raise NotImplementedError
