"""Application configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class OutputMode(Enum):
    ANSI = "ansi"
    FRAMEBUFFER = "framebuffer"


class TransportKind(Enum):
    HTTP = "http"
    WS = "ws"


class StateBackend(Enum):
    MOCK = "mock"
    HTTP = "http"
    CAN = "can"


@dataclass
class Config:
    source_path: Path = field(default_factory=lambda: Path("."))
    output_mode: OutputMode = OutputMode.ANSI
    transport: TransportKind = TransportKind.HTTP
    state_backend: StateBackend = StateBackend.MOCK
    fps: int = 30
    width: int = 80
    height: int = 24
    host: str = "0.0.0.0"
    port: int = 8080

    @classmethod
    def from_file(cls, path: Path) -> Config:
        raise NotImplementedError

    @classmethod
    def from_args(cls, namespace: object) -> Config:
        raise NotImplementedError
