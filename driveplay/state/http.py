"""HTTP-based state provider."""

from __future__ import annotations

from collections.abc import Callable

from driveplay.state.base import Gear, StateProvider


class HttpStateProvider(StateProvider):
    def __init__(self, url: str) -> None:
        self.url = url

    def gear(self) -> Gear:
        raise NotImplementedError

    def speed(self) -> float:
        raise NotImplementedError

    def subscribe(self, callback: Callable[[Gear], None]) -> None:
        raise NotImplementedError
