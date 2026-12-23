#!/usr/bin/env python3
"""Remove embedded metadata (EXIF / GPS / XMP / camera, date, software) from
the original images, without touching a single pixel.

JPEG: drops APP1 segments (Exif, XMP, extended XMP) and keeps APP0/JFIF.
PNG:  drops eXIf / tEXt / zTXt / iTXt / tIME chunks, keeps everything else.

Both rewrites are pure container work: the compressed image data is copied
byte for byte, so the decoded pixels are identical (checked per file with
`ffmpeg -f framemd5` before replacing it).

    python3 tools/strip_metadata.py --dry-run
    python3 tools/strip_metadata.py
"""
import os
import struct
import subprocess
import sys
import tempfile
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = ("img",)


def jpeg_strip(data: bytes) -> bytes:
    out = bytearray(data[:2])  # SOI
    i = 2
    while i < len(data) - 1:
        if data[i] != 0xFF:
            out += data[i:]
            break
        marker = data[i + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            out += data[i:i + 2]
            i += 2
            continue
        if marker == 0xDA:  # start of scan: copy the rest verbatim
            out += data[i:]
            break
        length = struct.unpack(">H", data[i + 2:i + 4])[0]
        payload = data[i + 4:i + 2 + length]
        drop = marker == 0xE1 and (
            payload.startswith(b"Exif\x00\x00")
            or payload.startswith(b"http://ns.adobe.com/xap/1.0/\x00")
            or payload.startswith(b"http://ns.adobe.com/xmp/extension/\x00")
        )
        if not drop:
            out += data[i:i + 2 + length]
        i += 2 + length
    return bytes(out)


SKIP_PNG = {b"eXIf", b"tEXt", b"zTXt", b"iTXt", b"tIME"}


def png_strip(data: bytes) -> bytes:
    out = bytearray(data[:8])
    i = 8
    while i < len(data):
        length = struct.unpack(">I", data[i:i + 4])[0]
        kind = data[i + 4:i + 8]
        end = i + 12 + length
        if kind not in SKIP_PNG:
            out += data[i:end]
        i = end
    return bytes(out)


def decode_md5(path: str) -> str:
    return subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", path, "-map", "0:v:0", "-f", "framemd5", "-"],
        text=True,
    ).strip()


def strip_file(path: str, dry: bool) -> tuple[bool, int]:
    data = open(path, "rb").read()
    if data[:2] == b"\xff\xd8":
        new = jpeg_strip(data)
    elif data[:8] == b"\x89PNG\r\n\x1a\n":
        new = png_strip(data)
    else:
        return False, 0
    if new == data:
        return False, 0

    before = decode_md5(path)
    with tempfile.NamedTemporaryFile(
        dir=os.path.dirname(path), suffix=os.path.splitext(path)[1], delete=False
    ) as fh:
        fh.write(new)
        tmp = fh.name
    try:
        after = decode_md5(tmp)
        if before != after:
            print(f"REFUSING {path}: decoded pixels would change", file=sys.stderr)
            return False, 0
        if not dry:
            os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return True, len(data) - len(new)


def main() -> int:
    dry = "--dry-run" in sys.argv
    stripped = saved = 0
    for root_name in TARGETS:
        for dirpath, _, files in os.walk(os.path.join(ROOT, root_name)):
            for name in sorted(files):
                if not name.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                path = os.path.join(dirpath, name)
                changed, delta = strip_file(path, dry)
                if changed:
                    stripped += 1
                    saved += delta
                    print(f"{'would strip' if dry else 'stripped'} {os.path.relpath(path, ROOT)} (-{delta} B)")
    print(f"{'dry run: ' if dry else ''}{stripped} files, {saved / 1024:.0f} KB of metadata")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
