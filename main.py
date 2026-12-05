#!/usr/bin/env python3
"""Entry point for the news-image-20261205 submission.

The front-page artwork is rendered ahead of time by draw.py and committed
to this repository as entry.png.  At run time this program only has to
prove that the committed picture is a well-formed PNG inside the size
limits of the competition and then deliver it, untouched, to the output
directory the harness points at.  Everything here is standard library.
"""

import os
import struct
import sys
import zlib

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
MAX_EDGE = 1024
MAX_BYTES = 1_048_576


class PictureProblem(Exception):
    """Raised when the committed picture fails any structural check."""


def scan_chunks(blob):
    """Walk the PNG chunk stream, verifying CRCs; return the IHDR fields."""
    if not blob.startswith(PNG_MAGIC):
        raise PictureProblem("missing PNG signature")
    cursor = len(PNG_MAGIC)
    header = None
    saw_end = False
    while cursor < len(blob):
        if cursor + 8 > len(blob):
            raise PictureProblem("chunk header runs past end of file")
        (span,) = struct.unpack(">I", blob[cursor : cursor + 4])
        kind = blob[cursor + 4 : cursor + 8]
        payload = blob[cursor + 8 : cursor + 8 + span]
        if len(payload) != span:
            raise PictureProblem("chunk payload is truncated")
        (stored_crc,) = struct.unpack(
            ">I", blob[cursor + 8 + span : cursor + 12 + span]
        )
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != stored_crc:
            raise PictureProblem("CRC mismatch in chunk %r" % kind)
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", payload)
        if kind == b"IEND":
            saw_end = True
            cursor += 12 + span
            break
        cursor += 12 + span
    if header is None:
        raise PictureProblem("no IHDR chunk found")
    if not saw_end:
        raise PictureProblem("no IEND chunk found")
    if cursor != len(blob):
        raise PictureProblem("trailing bytes after IEND")
    return header


def inspect_picture(path):
    """Load the picture at *path* and enforce the competition limits."""
    with open(path, "rb") as handle:
        blob = handle.read()
    if len(blob) > MAX_BYTES:
        raise PictureProblem("picture is %d bytes, limit is %d" % (len(blob), MAX_BYTES))
    width, height = scan_chunks(blob)[:2]
    if width > MAX_EDGE or height > MAX_EDGE:
        raise PictureProblem("picture is %dx%d, limit is %dx%d" % (width, height, MAX_EDGE, MAX_EDGE))
    return blob, width, height


def output_target():
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return folder, os.path.join(folder, "entry.png")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "entry.png")
    try:
        blob, width, height = inspect_picture(source)
    except (OSError, PictureProblem) as problem:
        print("entry.png rejected: %s" % problem, file=sys.stderr)
        return 1
    folder, target = output_target()
    os.makedirs(folder, exist_ok=True)
    with open(target, "wb") as handle:
        handle.write(blob)
    with open(target, "rb") as handle:
        delivered = handle.read()
    if delivered != blob:
        print("delivered file differs from the committed picture", file=sys.stderr)
        return 1
    print("delivered %s: %dx%d, %d bytes, verified" % (target, width, height, len(blob)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
