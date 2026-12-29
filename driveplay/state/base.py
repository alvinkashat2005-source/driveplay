"""Base state provider."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import Enum


class Gear(Enum):
    P = "P"
    R = "R"
    N = "N"
    D = "D"


class StateProvider(ABC):
    @abstractmethod
    def gear(self) -> Gear:
        raise NotImplementedError

    @abstractmethod
    def speed(self) -> float:
        raise NotImplementedError

    @abstractmethod
    def subscribe(self, callback: Callable[[Gear], None]) -> None:
        raise NotImplementedError
