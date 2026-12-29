"""FFmpeg-based frame source."""

from __future__ import annotations

from pathlib import Path

from driveplay.source.base import Frame, FrameSource


class FFmpegSource(FrameSource):
    def __init__(self, path: Path) -> None:
        super().__init__(path)

    def open(self) -> None:
        raise NotImplementedError

    def read(self) -> Frame | None:
        raise NotImplementedError

    def close(self) -> None:
        raise NotImplementedError
