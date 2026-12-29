"""Frame pacing and drop policy."""

from __future__ import annotations

from enum import Enum


class DropPolicy(Enum):
    NONE = "none"
    OLDEST = "oldest"
    NEWEST = "newest"


class FrameClock:
    def __init__(self, fps: int = 30, drop_policy: DropPolicy = DropPolicy.OLDEST) -> None:
        self.fps = fps
        self.drop_policy = drop_policy

    def tick(self) -> float:
        raise NotImplementedError

    def should_drop(self, frame_pts: float) -> bool:
        raise NotImplementedError

    def reset(self) -> None:
        raise NotImplementedError
