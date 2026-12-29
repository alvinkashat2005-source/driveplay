"""Mock state provider for testing."""

from __future__ import annotations

import random
from collections.abc import Callable

from driveplay.state.base import Gear, StateProvider


class MockStateProvider(StateProvider):
    def __init__(self, gear: Gear = Gear.D, speed: float = 0.0) -> None:
        self._gear = gear
        self._speed = speed
        self._subscribers: list[Callable[[Gear], None]] = []

    def gear(self) -> Gear:
        return self._gear

    def speed(self) -> float:
        return self._speed

    def subscribe(self, callback: Callable[[Gear], None]) -> None:
        self._subscribers.append(callback)

    def set_gear(self, gear: Gear) -> None:
        self._gear = gear
        for cb in self._subscribers:
            cb(gear)

    def simulate_tick(self) -> None:
        if self._gear == Gear.P:
            self._speed = 0.0
        elif self._gear == Gear.R:
            self._speed = max(0.0, min(15.0, self._speed + random.uniform(-2, 1)))
        elif self._gear == Gear.D:
            self._speed = max(0.0, min(120.0, self._speed + random.uniform(-3, 5)))
        else:
            self._speed = max(0.0, self._speed - 1.0)
