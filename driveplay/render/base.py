"""Base renderer."""

from __future__ import annotations

from abc import ABC, abstractmethod


class Renderer(ABC):
    @abstractmethod
    def present(self, buf: bytes) -> None:
        raise NotImplementedError

    @abstractmethod
    def clear(self) -> None:
        raise NotImplementedError
