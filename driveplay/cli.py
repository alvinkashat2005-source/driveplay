"""Command-line interface."""

from __future__ import annotations

import argparse

from driveplay.config import Config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="driveplay",
        description="Render video while gear != P",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", help="Start the renderer")
    run_p.add_argument("--source", help="Path to video or image source")
    run_p.add_argument("--fps", type=int, help="Target frames per second")
    run_p.add_argument("--host", help="Bind address for transport")
    run_p.add_argument("--port", type=int, help="Bind port for transport")
    run_p.add_argument(
        "--output",
        choices=["ansi", "framebuffer"],
        help="Output mode",
    )
    run_p.add_argument(
        "--transport",
        choices=["http", "ws"],
        help="Transport protocol",
    )
    run_p.add_argument(
        "--state",
        choices=["mock", "http", "can"],
        help="State backend",
    )

    sub.add_parser("probe", help="Probe source and print info")

    return parser


def cmd_run(cfg: Config) -> None:
    raise NotImplementedError


def cmd_probe(cfg: Config) -> None:
    raise NotImplementedError


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = Config.from_args(args)

    if args.command == "run":
        cmd_run(cfg)
    elif args.command == "probe":
        cmd_probe(cfg)
