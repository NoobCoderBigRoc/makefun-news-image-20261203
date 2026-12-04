"""Build the contest entry PNG from the layered assets.

Reads assets/layout.json, paints each compressed layer onto a
palette-indexed canvas and writes a palette PNG. Standard library only.
"""
import argparse
import json
import struct
import zlib
from pathlib import Path

BASE = Path(__file__).resolve().parent
MAX_BYTES = 1048576


def png_chunk(tag, data):
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def build_png():
    assets_dir = BASE / "assets"
    layout = json.loads((assets_dir / "layout.json").read_text(encoding="utf-8"))
    width, height = layout["size"]
    paper = layout["paper"]

    # Canvas rows initialised to the paper colour index.
    canvas = [bytearray([paper]) * width for _ in range(height)]

    for layer in layout["layers"]:
        x, y, w, h = layer["box"]
        raw = zlib.decompress((assets_dir / layer["file"]).read_bytes())
        if len(raw) != w * h:
            raise ValueError("layer size mismatch: %s" % layer["file"])
        if x < 0 or y < 0 or x + w > width or y + h > height:
            raise ValueError("layer out of bounds: %s" % layer["file"])
        for r in range(h):
            canvas[y + r][x:x + w] = raw[r * w:(r + 1) * w]

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 3, 0, 0, 0)
    raw_scan = b"".join(b"\x00" + bytes(row) for row in canvas)
    palette = (assets_dir / "palette.rgb").read_bytes()

    png = bytearray()
    png += b"\x89PNG\r\n\x1a\n"
    png += png_chunk(b"IHDR", ihdr)
    png += png_chunk(b"PLTE", palette)
    png += png_chunk(b"IDAT", zlib.compress(raw_scan, 9))
    png += png_chunk(b"IEND", b"")
    return bytes(png)


def main():
    parser = argparse.ArgumentParser(description="Assemble entry.png from assets")
    parser.add_argument("--output", type=Path, default=Path("/output/entry.png"))
    args = parser.parse_args()

    png = build_png()
    # Contest limit: the finished PNG must fit in 1 MiB. Check the
    # exact byte count before touching the output path, so an
    # oversized build fails loudly and never leaves a file behind.
    if len(png) > MAX_BYTES:
        raise SystemExit(
            "error: assembled PNG is %d bytes, which exceeds the "
            "1 MiB limit (%d bytes); refusing to write %s"
            % (len(png), MAX_BYTES, args.output)
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(png)


if __name__ == "__main__":
    main()
