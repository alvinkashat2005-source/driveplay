"""Linux framebuffer renderer."""

from __future__ import annotations

from driveplay.render.base import Renderer


class FramebufferRenderer(Renderer):
    def __init__(self, device: str = "/dev/fb0") -> None:
        self.device = device

    def present(self, buf: bytes) -> None:
        raise NotImplementedError

    def clear(self) -> None:
        raise NotImplementedError
