#!/usr/bin/env python3
"""One-off extractor for the textual content of the legacy pages.

Everything the site says comes from here, copied out of the old markup so
that nothing is retyped (and nothing can drift). Output: src/content.json.
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def text(fragment: str) -> str:
    fragment = re.sub(r"(?:\s*</?br\s*/?>\s*){2,}", "\n\n", fragment, flags=re.I)
    fragment = re.sub(r"</?br\s*/?>", "\n", fragment, flags=re.I)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    return html.unescape(fragment).strip()


def main() -> None:
    home = open(os.path.join(ROOT, "home.html"), encoding="utf-8").read()
    bio = open(os.path.join(ROOT, "biografia.html"), encoding="utf-8").read()
    contatti = open(os.path.join(ROOT, "contatti.html"), encoding="utf-8").read()

    quote_html = re.search(r'<p class="mainText"[^>]*>(.*?)</p>', home, re.S).group(1)
    quote_lines = [
        " ".join(line.split())
        for line in re.split(r"\n\s*\n", text(quote_html))
        if line.strip()
    ]

    bio_html = re.search(r'<p class="biographyText"[^>]*>(.*?)<ul>', bio, re.S).group(1).strip()
    bio_intro = text(bio_html)
    biografia, _, rest = bio_intro.partition("Mostre e rassegne")
    awards_heading = "Mostre e rassegne" + rest
    awards = [text(x) for x in re.findall(r'<li><p class="biographyText">(.*?)</p></li>', bio, re.S)]

    contact_items = []
    for row in re.findall(r"<li>(.*?)</li>", contatti, re.S):
        row = row.strip()
        link = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', row, re.S)
        clean = text(row)
        label, _, value = clean.partition(":")
        contact_items.append(
            {
                "label": label.strip(),
                "value": value.strip(),
                "href": html.unescape(link.group(1)) if link else None,
            }
        )

    data = {
        "quote": {"lines": quote_lines, "attribution": "Giuseppe Coluccio"},
        "bio": {
            "intro": " ".join(biografia.split()),
            "awardsHeading": awards_heading,
            "awards": awards,
        },
        "contacts": [c for c in contact_items if c["label"] in {"Telefono", "Email", "Instagram"}],
    }
    out = os.path.join(ROOT, "src", "content.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("wrote", out)
    print(json.dumps(data, ensure_ascii=False, indent=1)[:1200])


if __name__ == "__main__":
    main()
