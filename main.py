#!/usr/bin/env python3
"""news-image-20261206-house entry (Python 3.13, standard library only).

The entry image was drawn in this session with a PIL build script and is
shipped next to this program as ``entry.png``: a one-page newspaper front
page summing up the world news of Sunday 6 December 2026. This program
checks the shipped image against the competition gate (PNG magic, IHDR
dimensions, every chunk CRC, size limits) and then copies it, byte for
byte, to the output directory, so both runs write identical bytes.

Run locally with:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import binascii
import os
import shutil
import struct
import sys

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
MAX_SIDE = 1024
HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")


class GateError(Exception):
    """Raised when the shipped image fails a competition gate check."""


class EntryImage:
    """A PNG file validated against the news-image gate, then copied."""

    def __init__(self, path):
        self.path = path
        with open(path, "rb") as handle:
            self.data = handle.read()
        self.width = 0
        self.height = 0

    def check_magic(self):
        if self.data[:8] != PNG_MAGIC:
            raise GateError("not a PNG file (bad magic bytes)")

    def check_chunks(self):
        """Walk every chunk, verify its CRC, read the IHDR dimensions."""
        pos = 8
        saw_ihdr = False
        saw_iend = False
        while pos + 8 <= len(self.data):
            length = struct.unpack(">I", self.data[pos:pos + 4])[0]
            kind = self.data[pos + 4:pos + 8]
            body = self.data[pos + 8:pos + 8 + length]
            stored_crc = struct.unpack(
                ">I", self.data[pos + 8 + length:pos + 12 + length])[0]
            if len(body) != length:
                raise GateError(f"truncated {kind!r} chunk")
            actual_crc = binascii.crc32(kind + body) & 0xFFFFFFFF
            if actual_crc != stored_crc:
                raise GateError(f"bad CRC in {kind!r} chunk")
            if kind == b"IHDR":
                self.width, self.height = struct.unpack(">II", body[:8])
                saw_ihdr = True
            if kind == b"IEND":
                saw_iend = True
                pos += 12 + length
                break
            pos += 12 + length
        if not saw_ihdr:
            raise GateError("no IHDR chunk")
        if not saw_iend:
            raise GateError("no IEND chunk")
        if pos != len(self.data):
            raise GateError("trailing bytes after IEND")

    def check_limits(self):
        if self.width > MAX_SIDE or self.height > MAX_SIDE:
            raise GateError(
                f"image is {self.width}x{self.height} "
                f"(max {MAX_SIDE}x{MAX_SIDE})")
        if len(self.data) > MAX_BYTES:
            raise GateError(
                f"image is {len(self.data)} bytes (max {MAX_BYTES})")

    def validate(self):
        self.check_magic()
        self.check_chunks()
        self.check_limits()
        return self.width, self.height

    def publish(self, out_dir):
        os.makedirs(out_dir, exist_ok=True)
        dest = os.path.join(out_dir, "entry.png")
        shutil.copyfile(self.path, dest)
        return dest


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        image = EntryImage(SOURCE)
        width, height = image.validate()
    except (OSError, GateError) as exc:
        print(f"entry.png failed the gate: {exc}", file=sys.stderr)
        return 1
    dest = image.publish(out_dir)
    print(f"wrote {dest} ({width}x{height}, "
          f"{os.path.getsize(dest)} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
