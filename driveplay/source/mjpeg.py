"""MJPEG HTTP stream source.

Reads from Android screen-sharing apps that serve MJPEG over HTTP,
such as IP Webcam (http://<phone-ip>:8080/video) or Screen Stream
(http://<phone-ip>:8080/stream.mjpeg).
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

from driveplay.source.base import Frame, FrameSource


class MjpegSource(FrameSource):
    def __init__(self, url: str, path: Path | None = None) -> None:
        super().__init__(path or Path("."))
        self.url = url
        self._response = None
        self._index = 0
        self._boundary: bytes = b""

    def open(self) -> None:
        req = urllib.request.Request(self.url)
        self._response = urllib.request.urlopen(req, timeout=10)
        content_type = self._response.headers.get("Content-Type", "")
        for part in content_type.split(";"):
            part = part.strip()
            if part.startswith("boundary="):
                self._boundary = part.split("=", 1)[1].strip().encode()
                break
        self._index = 0

    def read(self) -> Frame | None:
        if self._response is None:
            return None

        jpeg_data = self._read_next_jpeg()
        if jpeg_data is None:
            return None

        frame = Frame(
            data=jpeg_data,
            width=0,
            height=0,
            pts=self._index / 30.0,
            index=self._index,
        )
        self._index += 1
        return frame

    def _read_next_jpeg(self) -> bytes | None:
        buf = bytearray()
        in_jpeg = False

        while True:
            chunk = self._response.read(4096)
            if not chunk:
                return None
            buf.extend(chunk)

            if not in_jpeg:
                soi = buf.find(b"\xff\xd8")
                if soi == -1:
                    buf = buf[-1:]
                    continue
                buf = buf[soi:]
                in_jpeg = True

            eoi = buf.find(b"\xff\xd9")
            if eoi != -1:
                return bytes(buf[: eoi + 2])

    def close(self) -> None:
        if self._response is not None:
            self._response.close()
            self._response = None
