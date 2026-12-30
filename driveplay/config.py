"""Application configuration."""

from __future__ import annotations

import argparse
import os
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
    source_url: str = ""
    output_mode: OutputMode = OutputMode.ANSI
    transport: TransportKind = TransportKind.HTTP
    state_backend: StateBackend = StateBackend.MOCK
    fps: int = 30
    width: int = 640
    height: int = 360
    host: str = "0.0.0.0"
    port: int = 8080

    @classmethod
    def from_env(cls) -> Config:
        cfg = cls()
        env_map: dict[str, tuple[str, type]] = {
            "DRIVEPLAY_SOURCE": ("source_path", Path),
            "DRIVEPLAY_OUTPUT": ("output_mode", OutputMode),
            "DRIVEPLAY_TRANSPORT": ("transport", TransportKind),
            "DRIVEPLAY_STATE": ("state_backend", StateBackend),
            "DRIVEPLAY_FPS": ("fps", int),
            "DRIVEPLAY_WIDTH": ("width", int),
            "DRIVEPLAY_HEIGHT": ("height", int),
            "DRIVEPLAY_HOST": ("host", str),
            "DRIVEPLAY_PORT": ("port", int),
        }
        for env_key, (attr, conv) in env_map.items():
            val = os.environ.get(env_key)
            if val is not None:
                setattr(cfg, attr, conv(val))
        return cfg

    @classmethod
    def from_args(cls, namespace: argparse.Namespace) -> Config:
        cfg = cls.from_env()
        if hasattr(namespace, "source") and namespace.source is not None:
            src = namespace.source
            if "://" in src:
                cfg.source_url = src
            else:
                cfg.source_path = Path(src)
        if hasattr(namespace, "fps") and namespace.fps is not None:
            cfg.fps = namespace.fps
        if hasattr(namespace, "host") and namespace.host is not None:
            cfg.host = namespace.host
        if hasattr(namespace, "port") and namespace.port is not None:
            cfg.port = namespace.port
        if hasattr(namespace, "output") and namespace.output is not None:
            cfg.output_mode = OutputMode(namespace.output)
        if hasattr(namespace, "transport") and namespace.transport is not None:
            cfg.transport = TransportKind(namespace.transport)
        if hasattr(namespace, "state") and namespace.state is not None:
            cfg.state_backend = StateBackend(namespace.state)
        if hasattr(namespace, "width_override") and namespace.width_override is not None:
            cfg.width = namespace.width_override
        if hasattr(namespace, "height_override") and namespace.height_override is not None:
            cfg.height = namespace.height_override
        return cfg

    @classmethod
    def from_file(cls, path: Path) -> Config:
        raise NotImplementedError
