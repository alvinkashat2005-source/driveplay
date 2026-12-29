"""Mock state provider for testing."""

from __future__ import annotations

from collections.abc import Callable

from driveplay.state.base import Gear, StateProvider


class MockStateProvider(StateProvider):
    def __init__(self, gear: Gear = Gear.P, speed: float = 0.0) -> None:
        self._gear = gear
        self._speed = speed

    def gear(self) -> Gear:
        raise NotImplementedError

    def speed(self) -> float:
        raise NotImplementedError

    def subscribe(self, callback: Callable[[Gear], None]) -> None:
        raise NotImplementedError
