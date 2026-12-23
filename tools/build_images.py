#!/usr/bin/env python3
"""Generate the optimized WebP asset tree in dist/img from the originals.

Originals are never touched. Everything is idempotent: an output file is
regenerated only when the source is newer.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
WORKS = os.path.join(ROOT, "src", "works.json")

# name -> quality
VARIANTS = {"thumb": 400, "800": 800, "1600": 1600}


def ffmpeg(src: str, dst: str, size: int, quality: int, alpha: bool = False) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return
    vf = f"scale=w={size}:h={size}:force_original_aspect_ratio=decrease:flags=lanczos"
    cmd = [
        "ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf,
        "-c:v", "libwebp", "-quality", str(quality), "-compression_level", "6",
        "-preset", "photo", "-pix_fmt", "yuva420p" if alpha else "yuv420p",
        dst,
    ]
    subprocess.run(cmd, check=True)
    print(f"  {os.path.relpath(dst, ROOT):55s} {os.path.getsize(dst) // 1024:5d} KB")


def main() -> int:
    works = json.load(open(WORKS, encoding="utf-8"))
    print(f"opere ({len(works)}):")
    for work in works:
        src = os.path.join(ROOT, work["source"])
        for name, size in VARIANTS.items():
            dst = os.path.join(DIST, "img", "opere", f'{work["id"]}-{name}.webp')
            ffmpeg(src, dst, size, 78 if name == "thumb" else 82)

    print("home slides:")
    for n in (1, 2, 3):
        src = os.path.join(ROOT, "img", f"opera{n}.jpg")
        for size in (500, 1000):
            ffmpeg(src, os.path.join(DIST, "img", "home", f"opera{n}-{size}.webp"), size, 82)

    print("identity / portrait:")
    ffmpeg(os.path.join(ROOT, "img", "firma.png"),
           os.path.join(DIST, "img", "firma.webp"), 640, 90, alpha=True)
    for size in (500, 1000):
        ffmpeg(os.path.join(ROOT, "img", "main.png"),
               os.path.join(DIST, "img", f"ritratto-{size}.webp"), size, 84)

    print("icons:")
    for size, name in ((16, "favicon-16.png"), (32, "favicon-32.png"), (180, "apple-touch-icon.png")):
        dst = os.path.join(DIST, "img", name)
        if not os.path.exists(dst):
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", os.path.join(ROOT, "img", "firma.png"),
                 "-vf", f"scale={size}:{size}:force_original_aspect_ratio=decrease,"
                        f"pad={size}:{size}:(ow-iw)/2:(oh-ih)/2:color=0x191A19",
                 "-frames:v", "1", dst],
                check=True,
            )


    print("social preview:")
    dst = os.path.join(DIST, "img", "og.jpg")
    if not os.path.exists(dst):
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", os.path.join(ROOT, "img", "opera2.jpg"),
             "-vf", "scale=1200:630:force_original_aspect_ratio=increase,"
                    "crop=1200:630,eq=brightness=-0.06",
             "-frames:v", "1", "-q:v", "3", dst],
            check=True,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
