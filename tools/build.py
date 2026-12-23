#!/usr/bin/env python3
"""Static site generator for giuseppecoluccio.

Reads src/{site,works,content}.json and src/templates/*.html, writes dist/.
No third-party dependencies: `python3 tools/build.py` is the whole build.

    python3 tools/extract_works.py      # once, from the legacy opere.html
    python3 tools/extract_content.py    # once, from the legacy text pages
    python3 tools/build_images.py       # webp derivatives (ffmpeg)
    python3 tools/build.py              # render dist/
"""
import hashlib
import html
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
DIST = os.path.join(ROOT, "dist")
TPL = os.path.join(SRC, "templates")

PAGES = {
    "index.html": ("Giuseppe Coluccio &mdash; Scultura", "home.html", "Home"),
    "biografia.html": ("Giuseppe Coluccio &mdash; Biografia", "biografia.html", "Biografia"),
    "opere.html": ("Giuseppe Coluccio &mdash; Opere", "opere.html", "Opere"),
    "contatti.html": ("Giuseppe Coluccio &mdash; Contatti", "contatti.html", "Contatti"),
}


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load(name):
    return json.loads(read(os.path.join(SRC, name)))


def render(template, **ctx):
    out = read(os.path.join(TPL, template))
    for key, value in ctx.items():
        out = out.replace("{{%s}}" % key, str(value))
    leftovers = re.findall(r"\{\{\w+\}\}", out)
    if leftovers:
        sys.exit(f"{template}: unresolved placeholders {sorted(set(leftovers))}")
    return out


def version(path):
    return hashlib.sha256(read(path).encode()).hexdigest()[:10]


def esc(value):
    return html.escape(value, quote=True)


def scaled(width, height, box):
    ratio = min(1.0, box / max(width, height))
    return round(width * ratio), round(height * ratio)


def gallery_item(work, index):
    tw, th = scaled(work["width"], work["height"], 400)
    eager = index < 5
    return f"""	<li class="tile">
		<a class="tile__link" href="img/opere/{work['id']}-1600.webp"
			data-title="{esc(work['title'])}"
			data-w="{work['width']}" data-h="{work['height']}"
			data-800="img/opere/{work['id']}-800.webp"
			data-1600="img/opere/{work['id']}-1600.webp"
			aria-label="{esc(work['title'])}: ingrandisci">
			<img src="img/opere/{work['id']}-thumb.webp"
				srcset="img/opere/{work['id']}-thumb.webp 400w, img/opere/{work['id']}-800.webp 800w"
				sizes="(max-width: 520px) 46vw, (max-width: 900px) 30vw, 240px"
				width="{tw}" height="{th}" alt="{esc(work['alt'])}"
				{'fetchpriority="high"' if index == 0 else ''}
				{'loading="lazy"' if not eager else ''} decoding="async">
			<span class="tile__caption" aria-hidden="true">{esc(work['title'])}</span>
		</a>
	</li>"""


def award_item(entry):
    match = re.search(r",\s*((?:19|20)\d{2}(?:/(?:19|20)?\d{2})?)$", entry)
    if not match:
        return f'\t\t\t<li><span class="award__text">{esc(entry)}</span></li>'
    year = match.group(1)
    text = entry[: match.start()].rstrip(", ")
    return (
        f'\t\t\t<li><span class="award__text">{esc(text)}</span>'
        f'<span class="award__year">{esc(year)}</span></li>'
    )


def contact_item(item):
    label = esc(item["label"])
    value = esc(item["value"])
    if item["label"] == "Telefono":
        value = value.replace(" ", "&nbsp;")
    href = item.get("href")
    if not href and item["label"] == "Telefono":
        href = "tel:" + re.sub(r"[^\d+]", "", item["value"])
    if href:
        extra = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
        value = f'<a href="{esc(href)}"{extra}>{value}</a>'
    return (
        f'\t\t<li><span class="contact__label">{label}</span>'
        f'<span class="contact__value">{value}</span></li>'
    )


def nav(active):
    items = []
    for href, (_, _, label) in PAGES.items():
        current = ' aria-current="page"' if label == active else ""
        items.append(f'\t\t\t<li><a href="{href}"{current}>{label}</a></li>')
    return "\n".join(items)


def main() -> int:
    site = load("site.json")
    works = load("works.json")
    content = load("content.json")

    # Clean generated text/static files but keep the generated img/ tree.
    os.makedirs(DIST, exist_ok=True)
    for name in ("css", "js", "fonts"):
        shutil.rmtree(os.path.join(DIST, name), ignore_errors=True)
    for name in list(PAGES) + ["home.html", "sitemap.xml", "robots.txt"]:
        path = os.path.join(DIST, name)
        if os.path.exists(path):
            os.remove(path)
    shutil.copytree(os.path.join(SRC, "static"), DIST, dirs_exist_ok=True)

    cssv = version(os.path.join(DIST, "css", "style.css"))
    jsv = version(os.path.join(DIST, "js", "site.js"))
    base_url = site.get("url", "").rstrip("/")

    shared = {
        "cssv": cssv,
        "jsv": jsv,
        "siteName": site["name"],
    }
    lora_preload = (
        '<link rel="preload" href="fonts/lora.woff2" as="font" type="font/woff2" crossorigin>'
    )
    display_preload = lora_preload + (
        '\n<link rel="preload" href="fonts/cormorant-garamond.woff2" as="font" '
        'type="font/woff2" crossorigin>'
    )

    # ---- home -------------------------------------------------------------
    quote_lines = "\n".join(f'\t\t\t<p>{esc(line)}</p>' for line in content["quote"]["lines"])
    home = render(
        "home.html",
        quoteLines=quote_lines,
        quoteAttribution=esc(content["quote"]["attribution"]),
    )
    head = '<meta property="og:type" content="website">'
    if base_url:
        head += (
            f'\n<meta property="og:url" content="{base_url}/">'
            f'\n<link rel="canonical" href="{base_url}/">'
            f'\n<meta property="og:image" content="{base_url}/img/og.jpg">'
        )
    jsonld = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": "Giuseppe Coluccio",
        "jobTitle": "Scultore",
        "sameAs": ["https://www.instagram.com/coluccio.giuseppe68/"],
    }
    head += (
        '\n<meta property="og:title" content="Giuseppe Coluccio — Scultura">'
        '\n<meta property="og:description" content="' + esc(site["description"]) + '">'
        "\n<script type=\"application/ld+json\">" + json.dumps(jsonld, ensure_ascii=False) + "</script>"
    )

    pages = {}
    pages["index.html"] = render(
        "base.html",
        title=PAGES["index.html"][0],
        description=esc(site["description"]),
        nav=nav("Home"),
        content=home,
        head=head,
        fontPreload=lora_preload,
        scripts="",
        **shared,
    )

    # ---- biografia --------------------------------------------------------
    awards = "\n".join(award_item(a) for a in content["bio"]["awards"])
    bio = render(
        "biografia.html",
        bioIntro=esc(content["bio"]["intro"]),
        awardsHeading=esc(content["bio"]["awardsHeading"]),
        awards=awards,
    )
    pages["biografia.html"] = render(
        "base.html",
        title=PAGES["biografia.html"][0],
        description=esc(
            "Biografia di Giuseppe Coluccio: formazione all'Accademia di Belle Arti "
            "di Napoli e mostre e premi dal 1992 al 1998."
        ),
        nav=nav("Biografia"),
        content=bio,
        head="",
        fontPreload=display_preload,
        scripts="",
        **shared,
    )

    # ---- opere ------------------------------------------------------------
    items = "\n".join(gallery_item(w, i) for i, w in enumerate(works))
    opere = render("opere.html", gallery=items, count=len(works))
    pages["opere.html"] = render(
        "base.html",
        title=PAGES["opere.html"][0],
        description=esc(f"Galleria di {len(works)} sculture di Giuseppe Coluccio: marmo, legno, gesso e metallo."),
        nav=nav("Opere"),
        content=opere,
        head="",
        fontPreload=display_preload,
        scripts="",
        **shared,
    )

    # ---- contatti ---------------------------------------------------------
    contacts = "\n".join(contact_item(c) for c in content["contacts"])
    contatti = render("contatti.html", contacts=contacts)
    pages["contatti.html"] = render(
        "base.html",
        title=PAGES["contatti.html"][0],
        description=esc("Contatti di Giuseppe Coluccio: telefono, email e Instagram."),
        nav=nav("Contatti"),
        content=contatti,
        head="",
        fontPreload=display_preload,
        scripts="",
        **shared,
    )

    for name, markup in pages.items():
        with open(os.path.join(DIST, name), "w", encoding="utf-8") as fh:
            fh.write(markup)

    # ---- legacy redirects -------------------------------------------------
    with open(os.path.join(DIST, "home.html"), "w", encoding="utf-8") as fh:
        fh.write(
            '<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">'
            '<meta http-equiv="refresh" content="0; url=index.html">'
            '<link rel="canonical" href="index.html">'
            "<title>Giuseppe Coluccio</title></head><body>"
            '<p><a href="index.html">Giuseppe Coluccio</a></p></body></html>\n'
        )

    # ---- robots / sitemap -------------------------------------------------
    if base_url:
        with open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8") as fh:
            urls = "\n".join(
                f"  <url><loc>{base_url}/{'' if n == 'index.html' else n}</loc></url>"
                for n in pages
            )
            fh.write(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                f"{urls}\n</urlset>\n"
            )
        with open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8") as fh:
            fh.write(f"User-agent: *\nAllow: /\nSitemap: {base_url}/sitemap.xml\n")

    total = sum(
        os.path.getsize(os.path.join(dirpath, f))
        for dirpath, _, files in os.walk(DIST)
        for f in files
    )
    print(f"built {len(pages)} pages, {len(works)} opere -> dist/ ({total / 1024 / 1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
