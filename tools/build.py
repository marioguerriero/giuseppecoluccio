#!/usr/bin/env python3
"""Static site generator for giuseppecoluccio.

Reads src/{site,works,content}.json and src/templates/*.html, writes dist/.
No third-party dependencies: `python3 tools/build.py` is the whole build.

    python3 tools/extract_works.py      # once, from the legacy opere.html
    python3 tools/extract_content.py    # once, from the legacy text pages
    python3 tools/strip_metadata.py     # once, removes EXIF/GPS from originals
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
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
DIST = os.path.join(ROOT, "dist")
TPL = os.path.join(SRC, "templates")

NAV = [
    ("index.html", "Home"),
    ("biografia.html", "Biografia"),
    ("opere.html", "Opere"),
    ("contatti.html", "Contatti"),
]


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
    """Move the trailing year to its own column.

    Years may or may not be preceded by a comma ("... edizione 1992/1993",
    "... Lions Club 1997"), so match a year or year range at the very end.
    """
    match = re.search(r"((?:19|20)\d{2}(?:\s*/\s*(?:19|20)?\d{2})?)\s*$", entry)
    if not match:
        return f'\t\t\t<li><span class="award__text">{esc(entry)}</span></li>'
    year = match.group(1)
    text = entry[: match.start()].rstrip(" ,")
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
        if href.startswith("http"):
            rel = "me noopener" if "instagram" in href else "noopener"
            extra = f' target="_blank" rel="{rel}"'
        else:
            extra = ""
        value = f'<a href="{esc(href)}"{extra}>{value}</a>'
    return (
        f'\t\t<li><span class="contact__label">{label}</span>'
        f'<span class="contact__value">{value}</span></li>'
    )


def nav(active):
    items = []
    for href, label in NAV:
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
    for name in [href for href, _ in NAV] + [
        "home.html", "404.html", "sitemap.xml", "robots.txt",
    ]:
        path = os.path.join(DIST, name)
        if os.path.exists(path):
            os.remove(path)
    shutil.copytree(os.path.join(SRC, "static"), DIST, dirs_exist_ok=True)

    cssv = version(os.path.join(DIST, "css", "style.css"))
    jsv = version(os.path.join(DIST, "js", "site.js"))
    base_url = site.get("url", "").rstrip("/")
    base_path = urlparse(base_url).path.rstrip("/") if base_url else ""
    instagram = site.get("instagram", "")

    shared = {"cssv": cssv, "jsv": jsv, "siteName": site["name"]}
    lora_preload = (
        '<link rel="preload" href="fonts/lora.woff2" as="font" type="font/woff2" crossorigin>'
    )
    display_preload = lora_preload + (
        '\n<link rel="preload" href="fonts/cormorant-garamond.woff2" as="font" '
        'type="font/woff2" crossorigin>'
    )

    def absu(path):
        return f"{base_url}/{path}" if base_url else path

    person = {
        "@type": "Person",
        "@id": "#person",
        "name": "Giuseppe Coluccio",
        "jobTitle": "Scultore",
        "birthPlace": {"@type": "Place", "name": "Avellino"},
        "image": absu("img/og.jpg"),
        "sameAs": [instagram] if instagram else [],
    }

    def meta_block(name, title, description, og_type, jsonld):
        path = "" if name == "index.html" else name
        lines = [
            f'<meta property="og:type" content="{og_type}">',
            f'<meta property="og:site_name" content="{esc(site["name"])}">',
            f'<meta property="og:title" content="{esc(title)}">',
            f'<meta property="og:description" content="{esc(description)}">',
            f'<meta property="og:locale" content="{esc(site["locale"])}">',
            '<meta name="twitter:card" content="summary_large_image">',
        ]
        if instagram:
            lines.append(f'<link rel="me" href="{esc(instagram)}">')
        if base_url:
            canonical = f"{base_url}/{path}"
            lines += [
                f'<link rel="canonical" href="{canonical}">',
                f'<meta property="og:url" content="{canonical}">',
                f'<meta property="og:image" content="{base_url}/img/og.jpg">',
                f'<meta name="twitter:image" content="{base_url}/img/og.jpg">',
            ]
        if jsonld:
            lines.append(
                '<script type="application/ld+json">'
                + json.dumps(jsonld, ensure_ascii=False)
                + "</script>"
            )
        return "\n".join(lines)

    pages = {}

    # ---- home -------------------------------------------------------------
    quote_lines = "\n".join(f'\t\t\t<p>{esc(line)}</p>' for line in content["quote"]["lines"])
    home = render(
        "home.html",
        quoteLines=quote_lines,
        quoteAttribution=esc(content["quote"]["attribution"]),
    )
    home_title = "Giuseppe Coluccio — Scultore | Opere in marmo, legno e metallo"
    home_desc = (
        "Giuseppe Coluccio, scultore (Avellino, 1968): sculture in marmo, legno, "
        f"gesso e metallo. Biografia, galleria di {len(works)} opere e contatti."
    )
    site_ld = {
        "@context": "https://schema.org",
        "@graph": [
            person,
            {
                "@type": "WebSite",
                "@id": "#website",
                "name": site["name"],
                "inLanguage": "it",
                "publisher": {"@id": "#person"},
            },
        ],
    }
    pages["index.html"] = render(
        "base.html",
        title=esc(home_title),
        description=esc(home_desc),
        nav=nav("Home"),
        content=home,
        head=meta_block("index.html", home_title, home_desc, "website", site_ld),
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
    bio_title = "Biografia — Giuseppe Coluccio, scultore"
    bio_desc = (
        "Formazione all'Accademia di Belle Arti di Napoli con Augusto Perez e "
        "mostre e premi di scultura dal 1992 al 1998: San Luca, Mazzullo, Carrara."
    )
    bio_ld = {
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "mainEntity": person,
    }
    pages["biografia.html"] = render(
        "base.html",
        title=esc(bio_title),
        description=esc(bio_desc),
        nav=nav("Biografia"),
        content=bio,
        head=meta_block("biografia.html", bio_title, bio_desc, "profile", bio_ld),
        fontPreload=display_preload,
        scripts="",
        **shared,
    )

    # ---- opere ------------------------------------------------------------
    items = "\n".join(gallery_item(w, i) for i, w in enumerate(works))
    opere = render("opere.html", gallery=items, count=len(works))
    opere_title = f"Opere — {len(works)} sculture di Giuseppe Coluccio"
    opere_desc = (
        f"Galleria di {len(works)} sculture di Giuseppe Coluccio: marmo di Carrara, "
        "legno, gesso, bronzo e metallo. Immagini ad alta risoluzione."
    )
    opere_ld = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "Opere",
        "about": {"@id": "#person"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(works),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i + 1,
                    "item": {
                        "@type": "VisualArtwork",
                        "name": w["title"],
                        "image": absu(f"img/opere/{w['id']}-800.webp"),
                        "creator": {"@id": "#person"},
                    },
                }
                for i, w in enumerate(works)
            ],
        },
    }
    pages["opere.html"] = render(
        "base.html",
        title=esc(opere_title),
        description=esc(opere_desc),
        nav=nav("Opere"),
        content=opere,
        head=meta_block("opere.html", opere_title, opere_desc, "website", opere_ld),
        fontPreload=display_preload,
        scripts="",
        **shared,
    )

    # ---- contatti ---------------------------------------------------------
    contacts = "\n".join(contact_item(c) for c in content["contacts"])
    contatti = render("contatti.html", contacts=contacts)
    contatti_title = "Contatti — Giuseppe Coluccio, scultore"
    contatti_desc = (
        "Contatti di Giuseppe Coluccio, scultore: telefono, email e profilo "
        "Instagram con le opere e il lavoro in studio."
    )
    phone = next((c["value"] for c in content["contacts"] if c["label"] == "Telefono"), None)
    email = next((c["value"] for c in content["contacts"] if c["label"] == "Email"), None)
    contact_person = dict(person)
    if phone:
        contact_person["telephone"] = phone
    if email:
        contact_person["email"] = email
    contatti_ld = {
        "@context": "https://schema.org",
        "@type": "ContactPage",
        "mainEntity": contact_person,
    }
    pages["contatti.html"] = render(
        "base.html",
        title=esc(contatti_title),
        description=esc(contatti_desc),
        nav=nav("Contatti"),
        content=contatti,
        head=meta_block("contatti.html", contatti_title, contatti_desc, "website", contatti_ld),
        fontPreload=display_preload,
        scripts="",
        **shared,
    )

    # ---- 404 --------------------------------------------------------------
    pages["404.html"] = render(
        "base.html",
        title=esc("Pagina non trovata — Giuseppe Coluccio"),
        description=esc("La pagina richiesta non esiste."),
        nav=nav(""),
        content=render("404.html"),
        head='<meta name="robots" content="noindex">',
        fontPreload=lora_preload,
        scripts="",
        **shared,
    )

    for name, markup in pages.items():
        with open(os.path.join(DIST, name), "w", encoding="utf-8") as fh:
            fh.write(markup)

    # ---- legacy redirect --------------------------------------------------
    with open(os.path.join(DIST, "home.html"), "w", encoding="utf-8") as fh:
        fh.write(
            '<!DOCTYPE html><html lang="it"><head><meta charset="utf-8">'
            '<meta http-equiv="refresh" content="0; url=index.html">'
            '<link rel="canonical" href="index.html">'
            '<meta name="robots" content="noindex">'
            "<title>Giuseppe Coluccio</title></head><body>"
            '<p><a href="index.html">Giuseppe Coluccio</a></p></body></html>\n'
        )

    # ---- robots / sitemap -------------------------------------------------
    if base_url:
        with open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8") as fh:
            urls = "\n".join(
                f"  <url><loc>{base_url}/{'' if name == 'index.html' else name}</loc></url>"
                for name, _ in NAV
            )
            fh.write(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                f"{urls}\n</urlset>\n"
            )
        with open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8") as fh:
            fh.write(
                "User-agent: *\nAllow: /\n"
                f"Disallow: {base_path}/home.html\n"
                f"Sitemap: {base_url}/sitemap.xml\n"
            )

    total = sum(
        os.path.getsize(os.path.join(dirpath, f))
        for dirpath, _, files in os.walk(DIST)
        for f in files
    )
    print(f"built {len(pages)} pages, {len(works)} opere -> dist/ ({total / 1024 / 1024:.1f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
