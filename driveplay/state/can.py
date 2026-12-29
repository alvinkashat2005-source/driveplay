"""CAN bus state provider."""

from __future__ import annotations

from collections.abc import Callable

from driveplay.state.base import Gear, StateProvider


class CanStateProvider(StateProvider):
    def __init__(self, interface: str = "can0") -> None:
        self.interface = interface

    def gear(self) -> Gear:
        raise NotImplementedError

    def speed(self) -> float:
        raise NotImplementedError

    def subscribe(self, callback: Callable[[Gear], None]) -> None:
        raise NotImplementedError
