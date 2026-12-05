"""Entry point for the news-image-20261205 competition.

Copies the committed entry.png (the one-page newspaper for Saturday
5 December 2026, rendered ahead of time by draw.py) into the output
directory, after validating the PNG byte stream end to end, and
verifies the written file by reading it back and comparing bytes.

Python standard library only. Nothing is rendered at run time, so
this runs in any plain Python environment.
"""

import os
import struct
import sys
import zlib

MAX_BYTES = 1_048_576  # 1 MiB
MAX_DIM = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def validate_png(data):
    """Check signature, chunk CRCs, IHDR bounds and total size."""
    if len(data) > MAX_BYTES:
        raise ValueError("PNG too large: %d bytes > %d" % (len(data),
                                                           MAX_BYTES))
    if not data.startswith(PNG_SIGNATURE):
        raise ValueError("missing PNG signature")
    pos = len(PNG_SIGNATURE)
    width = height = None
    seen_iend = False
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("truncated chunk header at %d" % pos)
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        end = pos + 8 + length + 4
        if end > len(data):
            raise ValueError("truncated chunk %r" % ctype)
        payload = data[pos + 8:pos + 8 + length]
        (crc_stored,) = struct.unpack(">I", data[pos + 8 + length:end])
        crc_actual = zlib.crc32(ctype + payload) & 0xFFFFFFFF
        if crc_actual != crc_stored:
            raise ValueError("CRC mismatch in chunk %r" % ctype)
        if ctype == b"IHDR":
            width, height = struct.unpack(">II", payload[:8])
            if width > MAX_DIM or height > MAX_DIM:
                raise ValueError("image too big: %dx%d" % (width, height))
            if width == 0 or height == 0:
                raise ValueError("zero dimension in IHDR")
        if ctype == b"IEND":
            seen_iend = True
            pos = end
            break
        pos = end
    if width is None:
        raise ValueError("no IHDR chunk")
    if not seen_iend:
        raise ValueError("no IEND chunk")
    if pos != len(data):
        raise ValueError("trailing bytes after IEND")
    return width, height


def main():
    repo_dir = os.path.dirname(os.path.abspath(__file__))
    src_path = os.path.join(repo_dir, "entry.png")
    with open(src_path, "rb") as f:
        data = f.read()

    width, height = validate_png(data)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    with open(out_path, "wb") as f:
        f.write(data)
    with open(out_path, "rb") as f:
        back = f.read()
    if back != data:
        raise ValueError("read-back mismatch for %s" % out_path)

    print("wrote %s: %dx%d, %d bytes, verified" %
          (out_path, width, height, len(data)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
