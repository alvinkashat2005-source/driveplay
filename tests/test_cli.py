"""CLI smoke tests."""

from driveplay.cli import build_parser


def test_help_includes_subcommands():
    parser = build_parser()
    assert "run" in parser.format_help()
    assert "probe" in parser.format_help()


def test_parse_run():
    parser = build_parser()
    args = parser.parse_args(["run", "--source", "video.mp4", "--fps", "60"])
    assert args.command == "run"
    assert args.source == "video.mp4"
    assert args.fps == 60


def test_parse_probe():
    parser = build_parser()
    args = parser.parse_args(["probe"])
    assert args.command == "probe"
