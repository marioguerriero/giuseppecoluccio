#!/usr/bin/env python3
"""One-off extractor: reads the legacy opere.html and writes src/works.json.

The title/alt text are copied verbatim from the legacy markup so that no
content is retyped or lost. IDs are stable slugs derived from the original
file names (which carry the technique / year information).
"""
import html
import json
import os
import re
import subprocess
import sys
import unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEGACY = os.path.join(ROOT, "opere.html")
OUT = os.path.join(ROOT, "src", "works.json")


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return re.sub(r"-{2,}", "-", value)


def probe(path: str) -> tuple[int, int]:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height", "-of", "csv=p=0", path,
        ],
        text=True,
    ).strip()
    w, h = out.split(",")[:2]
    return int(w), int(h)


def main() -> int:
    markup = open(LEGACY, encoding="utf-8").read()
    pattern = re.compile(
        r'<a class="opere-gallery" href="img/opere/(?:wide|thumb)/([^"]*)"'
        r' title="([^"]*)"><img [^>]*src="[^"]*" alt="([^"]*)"',
        re.S,
    )
    works, seen = [], {}
    for filename, title, alt in pattern.findall(markup):
        filename, title, alt = (html.unescape(x) for x in (filename, title, alt))
        source = os.path.join("img/opere/wide", filename)
        if not os.path.isfile(os.path.join(ROOT, source)):
            print("MISSING", source, file=sys.stderr)
            continue
        base = os.path.splitext(filename)[0]
        slug = slugify(base) or "opera"
        if slug in seen:
            seen[slug] += 1
            slug = f"{slug}-{seen[slug]}"
        else:
            seen[slug] = 0
        year_match = re.search(r"(?<!\d)(19\d{2}|20\d{2})(?!\d)", base)
        width, height = probe(os.path.join(ROOT, source))
        works.append(
            {
                "id": slug,
                "title": title,
                "alt": alt,
                "source": source,
                "width": width,
                "height": height,
                "year": int(year_match.group(1)) if year_match else None,
                "technique": re.sub(r"\s+", " ", base.replace(".", " ")).strip(),
            }
        )

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(works, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print(f"wrote {len(works)} works -> {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
