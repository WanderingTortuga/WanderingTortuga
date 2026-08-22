#!/usr/bin/env python3
"""
Wandering Tortuga Studio — site builder.

Regenerates every HTML page and sitemap.xml from _data/specimens.json and
the hand-written fragments in _content/. Plain Python standard library only
— no install step required.

USAGE
  python3 build.py

WHEN YOU HAVE A NEW STONE TO ADD
  1. Make a folder images/<CATALOG-NUMBER>/ and put the photo(s) in it as
     1.jpg, 2.jpg, 3.jpg ... (1.jpg is used as the main / thumbnail photo).
  2. Add an entry for it to _data/specimens.json (copy an existing one as
     a starting point).
  3. Run: python3 build.py
  4. Commit and push. That's it — the category page, the specimen page,
     the homepage "recently added" strip, and sitemap.xml all update
     automatically from that one JSON entry.

Nothing in stones.html, cabochons.html, jewelry.html, sold.html, the
specimens/ folder, or sitemap.xml should be hand-edited — this script
owns and overwrites those. index.html, about.html, contact.html,
memorials.html and 404.html are also generated, but their prose content
comes from the matching file in _content/, which is safe (and meant) to
hand-edit any time.
"""

import json
import html
import os
import shutil
from datetime import datetime
from urllib.parse import quote

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(ROOT_DIR, "_data", "specimens.json")
CONTENT_DIR = os.path.join(ROOT_DIR, "_content")

SITE_NAME = "Wandering Tortuga Studio"
BASE_URL = "https://wanderingtortuga.github.io"
EMAIL = "wanderingtortugastudio@gmail.com"
DEFAULT_DESCRIPTION = ("Hand-gathered stones from a wandering life across the American West. "
                        "Raw specimens, cabochons, handcrafted pieces, and custom pet memorial stones.")

NAV_ITEMS = [
    ("index.html", "Home"),
    ("stones.html", "Raw Stones"),
    ("cabochons.html", "Cabochons"),
    ("jewelry.html", "Jewelry"),
    ("memorials.html", "Memorials"),
    ("about.html", "About"),
    ("contact.html", "Contact"),
]

FONTS_LINK = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400;'
    '0,9..144,600;0,9..144,700;1,9..144,500&family=Archivo:wght@400;500;600;700&'
    'family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">'
)


def esc(s):
    return html.escape(s or "", quote=True)


def read_content(name):
    path = os.path.join(CONTENT_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()


def write_file(rel_path, text):
    path = os.path.join(ROOT_DIR, rel_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


# ---------------------------------------------------------------------------
# Shared chrome: head / header / nav / footer
# ---------------------------------------------------------------------------

def render_head(root, title, description, og_image, canonical):
    return f'''<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="icon" type="image/svg+xml" href="{root}favicon.svg">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:type" content="website">
<link rel="canonical" href="{esc(canonical)}">
{FONTS_LINK}
<link rel="stylesheet" href="{root}css/style.css">'''


def render_header(root, page_title, tagline, home=False):
    if home:
        heading = f'<h1><a class="wordmark" href="{root}index.html">Wandering <em>Tortuga</em> Studio</a></h1>'
    else:
        heading = f'<h1>{esc(page_title)}</h1>'
    return f'''<header class="site-header grain">
  {heading}
  <p class="tagline">{esc(tagline)}</p>
</header>'''


def render_nav(root, active_file):
    links = []
    for file, label in NAV_ITEMS:
        cls = ' class="active"' if file == active_file else ""
        links.append(f'  <a href="{root}{file}"{cls}>{label}</a>')
    return "<nav class=\"site-nav\">\n" + "\n".join(links) + "\n</nav>"


def render_footer(root):
    return f'''<footer class="site-footer">
  <p>&copy; {SITE_NAME}</p>
  <p class="footer-links"><a href="{root}sold.html">Sold Pieces</a> &middot; <a href="mailto:{EMAIL}">Email</a></p>
</footer>'''


def page(root, active_file, title, description, og_image, canonical,
         page_title, tagline, content_html, home=False, extra_body=""):
    head = render_head(root, title, description, og_image, canonical)
    header = render_header(root, page_title, tagline, home=home)
    nav = render_nav(root, active_file)
    footer = render_footer(root)
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
{head}
</head>
<body>

{header}

{nav}

<main>
  <div class="container">
{content_html}
  </div>
</main>

{footer}
{extra_body}
</body>
</html>
'''


# ---------------------------------------------------------------------------
# Specimen helpers
# ---------------------------------------------------------------------------

def status_label(spec):
    """Returns (label, css_class) for the specimen's current status."""
    status = spec.get("status", "available")
    if status == "sold":
        return "Sold", "status-sold"
    if status == "hold":
        return "On Hold", "status-hold"
    return "Available", "status-available"


def price_label(spec):
    price = spec.get("price")
    if price is None:
        return "Inquire"
    if float(price).is_integer():
        return f"${price:,.0f}"
    return f"${price:,.2f}"


def specimen_image_path(root, spec, filename):
    return f"{root}images/{spec['id']}/{filename}"


def render_card(root, spec, categories):
    status = spec.get("status", "available")
    status_class = f"is-{status}" if status in ("sold", "hold") else ""
    sold_stamp = '<div class="sold-stamp">Sold</div>' if status == "sold" else ""

    if status == "sold":
        tag_value = '<span class="status-sold">Sold</span>'
    elif status == "hold":
        tag_value = '<span class="status-hold">On Hold</span>'
    else:
        tag_value = f'<span class="price">{esc(price_label(spec))}</span>'

    img = specimen_image_path(root, spec, spec["images"][0])
    detail_href = f"{root}specimens/{spec['id']}.html"

    return f'''<div class="card {status_class}">
  <a class="card-link" href="{detail_href}" aria-label="View {esc(spec['name'])}"></a>
  <div class="card-photo">
    <img src="{img}" alt="{esc(spec['name'])}" loading="lazy">
    {sold_stamp}
  </div>
  <div class="card-body">
    <h3>{esc(spec['name'])}</h3>
    <p class="location">{esc(spec['location'])}</p>
    <div class="tag">{esc(spec['id'])} &middot; {tag_value}</div>
  </div>
</div>'''


def render_grid(root, specimens, categories, empty_message):
    if not specimens:
        return f'<div class="empty-state"><p>{esc(empty_message)}</p></div>'
    cards = "\n".join(render_card(root, s, categories) for s in specimens)
    return f'<section class="grid">\n{cards}\n</section>'


# ---------------------------------------------------------------------------
# Page builders
# ---------------------------------------------------------------------------

def build_category_pages(data):
    specimens = data["specimens"]
    categories = data["categories"]
    for cat_id, cat in categories.items():
        items = [s for s in specimens if s["category"] == cat_id and s.get("status") != "sold"]
        items.sort(key=lambda s: s.get("date_added", ""), reverse=True)
        grid_html = render_grid(
            "", items, categories,
            empty_message=f"Nothing listed here yet — {cat['label'].lower()} are on the way. Check back soon."
        )
        content = f'''<section class="details">
  <h2>{esc(cat['label'])} Collection</h2>
  <p>{esc(cat['description'])}</p>
</section>

{grid_html}'''
        og_image = f"images/{items[0]['id']}/{items[0]['images'][0]}" if items else "images/WT-0001/1.jpg"
        html_out = page(
            root="", active_file=cat["file"],
            title=f"{cat['label']} | {SITE_NAME}",
            description=cat["tagline"], og_image=og_image,
            canonical=f"{BASE_URL}/{cat['file']}",
            page_title=cat["h1"], tagline=cat["tagline"],
            content_html=content,
        )
        write_file(cat["file"], html_out)


def build_sold_page(data):
    specimens = [s for s in data["specimens"] if s.get("status") == "sold"]
    specimens.sort(key=lambda s: s.get("date_added", ""), reverse=True)
    grid_html = render_grid(
        "", specimens, data["categories"],
        empty_message="Nothing's sold yet — check back as pieces find new homes."
    )
    content = f'''<section class="details">
  <h2>Sold Pieces</h2>
  <p>An archive of stones that have already found a home. Shown here so you can see the kind of material that moves through the shop.</p>
</section>

{grid_html}'''
    html_out = page(
        root="", active_file="",
        title=f"Sold Pieces | {SITE_NAME}",
        description="An archive of previously sold specimens from Wandering Tortuga Studio.",
        og_image="images/WT-0001/1.jpg",
        canonical=f"{BASE_URL}/sold.html",
        page_title="Sold Pieces", tagline="Stones that have already found a home.",
        content_html=content,
    )
    write_file("sold.html", html_out)


def render_tag_row(label, value_html):
    return f'''  <div class="tag-row">
    <span class="label">{esc(label)}</span>
    <span class="value">{value_html}</span>
  </div>'''


def build_specimen_pages(data):
    specimens = data["specimens"]
    categories = data["categories"]

    # clear out any stale generated specimen pages first
    spec_dir = os.path.join(ROOT_DIR, "specimens")
    if os.path.isdir(spec_dir):
        for f in os.listdir(spec_dir):
            if f.startswith("WT-") or f.startswith("PM-") or f.startswith("CB-") or f.startswith("JW-"):
                os.remove(os.path.join(spec_dir, f))

    for spec in specimens:
        cat = categories[spec["category"]]
        root = "../"
        images = spec["images"]
        main_img = specimen_image_path(root, spec, images[0])

        thumbs_html = ""
        if len(images) > 1:
            buttons = []
            for i, fname in enumerate(images):
                src = specimen_image_path(root, spec, fname)
                active = " active" if i == 0 else ""
                buttons.append(
                    f'    <button class="{active.strip()}" data-full="{src}" '
                    f'data-alt="{esc(spec["name"])}"><img src="{src}" alt="" loading="lazy"></button>'
                )
            thumbs_html = f'<div class="thumb-strip">\n' + "\n".join(buttons) + "\n</div>"

        rows = [render_tag_row("Catalog No.", esc(spec["id"]))]
        rows.append(render_tag_row("Location", esc(spec["location"])))
        if spec.get("size"):
            rows.append(render_tag_row("Size", esc(spec["size"])))
        if spec.get("weight"):
            rows.append(render_tag_row("Weight", esc(spec["weight"])))

        status = spec.get("status", "available")
        label, cls = status_label(spec)
        rows.append(render_tag_row("Status", f'<span class="{cls}">{esc(label)}</span>'))
        if status != "sold":
            rows.append(render_tag_row("Price", f'<span class="price">{esc(price_label(spec))}</span>'))

        tag_block = '<div class="tag-block">\n' + "\n".join(rows) + "\n</div>"

        desc_html = "\n".join(f"<p>{esc(p)}</p>" for p in spec.get("description", []))
        if not desc_html:
            desc_html = "<p>Details on this piece are still being written up — reach out with any questions.</p>"

        subject = f"Inquiry about {spec['id']} \u2014 {spec['name']}"
        mailto = f"mailto:{EMAIL}?subject={quote(subject)}"

        cta = "" if status == "sold" else f'<a class="button" href="{mailto}">Ask About This Piece</a>'

        content = f'''<a class="back-link" href="{root}{cat['file']}">&larr; Back to {esc(cat['label'])}</a>
<div class="specimen">
  <div class="specimen-layout">
    <div class="specimen-media">
      <div class="specimen-main-photo">
        <img src="{main_img}" alt="{esc(spec['name'])}">
        <span class="zoom-hint">Click to zoom</span>
      </div>
      {thumbs_html}
    </div>
    <div class="specimen-info">
      {tag_block}
      <div class="description">
        {desc_html}
      </div>
      <div class="cta-row">
        {cta}
        <a class="button secondary" href="{root}{cat['file']}">Back to {esc(cat['label'])}</a>
      </div>
    </div>
  </div>
</div>

<div class="lightbox">
  <button class="lightbox-close" aria-label="Close">&times;</button>
  <div class="lightbox-scroll">
    <img src="" alt="">
  </div>
</div>'''

        extra_body = f'<script src="{root}js/lightbox.js"></script>'

        html_out = page(
            root=root, active_file=cat["file"],
            title=f"{spec['id']} \u2014 {spec['name']} | {SITE_NAME}",
            description=f"{spec['name']}, catalog no. {spec['id']}, collected in {spec['location']}. "
                         f"Hand-gathered by {SITE_NAME}.",
            og_image=f"images/{spec['id']}/{images[0]}",
            canonical=f"{BASE_URL}/specimens/{spec['id']}.html",
            page_title=spec["name"], tagline=f"Catalog No. {spec['id']}",
            content_html=content,
            extra_body=extra_body,
        )
        write_file(f"specimens/{spec['id']}.html", html_out)


def build_index(data):
    specimens = data["specimens"]
    categories = data["categories"]

    def first_photo(cat_id):
        for s in sorted(specimens, key=lambda s: s.get("date_added", ""), reverse=True):
            if s["category"] == cat_id and s.get("status") != "sold":
                return f"images/{s['id']}/{s['images'][0]}"
        return None

    tiles = []
    tile_copy = {
        "stones": "Natural specimens picked up along the way.",
        "cabochons": "Cut and polished by hand. First pieces coming soon.",
        "jewelry": "Stone set in simple metalwork. In progress.",
    }
    for cat_id, cat in categories.items():
        photo = first_photo(cat_id)
        photo_html = f'<div class="card-photo"><img src="{photo}" alt="{esc(cat["label"])}" loading="lazy"></div>' if photo else ""
        tiles.append(f'''  <div class="card">
    <a class="card-link" href="{cat['file']}" aria-label="View {esc(cat['label'])}"></a>
    {photo_html}
    <div class="card-body">
      <h3>{esc(cat['label'])}</h3>
      <p class="location">{esc(tile_copy.get(cat_id, cat['tagline']))}</p>
      <span class="button secondary" style="pointer-events:none;">View Collection</span>
    </div>
  </div>''')

    memorial_photo = "images/queso.jpg"
    tiles.append(f'''  <div class="card">
    <a class="card-link" href="memorials.html" aria-label="View Memorials"></a>
    <div class="card-photo"><img src="{memorial_photo}" alt="Pet memorial stone" loading="lazy"></div>
    <div class="card-body">
      <h3>Pet Memorials</h3>
      <p class="location">A lasting piece made from stone, for a companion who mattered.</p>
      <span class="button secondary" style="pointer-events:none;">Learn More</span>
    </div>
  </div>''')

    grid_section = "<section class=\"grid\">\n" + "\n".join(tiles) + "\n</section>"

    recent = [s for s in specimens if s.get("status") == "available"]
    recent.sort(key=lambda s: s.get("date_added", ""), reverse=True)
    recent = recent[:3]
    recent_section = ""
    if recent:
        cards = "\n".join(render_card("", s, categories) for s in recent)
        recent_section = f'''<section class="details" style="margin-top:60px;">
  <span class="eyebrow">Recently Added</span>
  <h2>New to the Collection</h2>
</section>
<section class="grid" style="margin-top:26px;">
{cards}
</section>'''

    home_extra = read_content("home.html")

    content = f'''{grid_section}

{recent_section}

<section class="details" style="margin-top:60px;">
{home_extra}
</section>''' if not recent_section else f'''{grid_section}

{recent_section}

{home_extra}'''

    hero = f'''<section class="hero grain">
  <div class="hero-photo"><img src="images/WT-0001/1.jpg" alt="" loading="eager"></div>
  <div class="hero-inner">
    <span class="eyebrow">Field-collected, one at a time</span>
    <h2>Every stone was found before it was sold.</h2>
    <p>Raw specimens, cut cabochons, and custom pet memorials &mdash; gathered and shaped by hand, one trip at a time.</p>
  </div>
</section>'''

    full_content = hero + "\n\n<div class=\"container\">\n" + content + "\n</div>"

    # index.html uses a custom top-level layout (hero sits outside .container),
    # so we assemble it directly rather than going through page().
    head = render_head("", f"{SITE_NAME}", DEFAULT_DESCRIPTION, "images/WT-0001/1.jpg", f"{BASE_URL}/index.html")
    header = render_header("", None, "Hand-gathered stones from a wandering life across the American West.", home=True)
    nav = render_nav("", "index.html")
    footer = render_footer("")
    html_out = f'''<!DOCTYPE html>
<html lang="en">
<head>
{head}
</head>
<body>

{header}

{nav}

<main>
{hero}
  <div class="container">
{content}
  </div>
</main>

{footer}

</body>
</html>
'''
    write_file("index.html", html_out)


def build_static_page(filename, active_file, title, description, og_image, page_title, tagline, content_name):
    content = read_content(content_name)
    html_out = page(
        root="", active_file=active_file,
        title=f"{title} | {SITE_NAME}", description=description, og_image=og_image,
        canonical=f"{BASE_URL}/{filename}",
        page_title=page_title, tagline=tagline,
        content_html=content,
    )
    write_file(filename, html_out)


def build_404():
    content = read_content("404.html")
    head = render_head("", f"Page Not Found | {SITE_NAME}", "Page not found.", "images/WT-0001/1.jpg", f"{BASE_URL}/404.html")
    header = render_header("", None, "", home=True)
    nav = render_nav("", "")
    footer = render_footer("")
    html_out = f'''<!DOCTYPE html>
<html lang="en">
<head>
{head}
</head>
<body>

{header}

{nav}

<main>
  <div class="container">
{content}
  </div>
</main>

{footer}

</body>
</html>
'''
    write_file("404.html", html_out)


def build_sitemap(data):
    urls = ["index.html", "stones.html", "cabochons.html", "jewelry.html",
            "memorials.html", "about.html", "contact.html", "sold.html"]
    for spec in data["specimens"]:
        urls.append(f"specimens/{spec['id']}.html")
    body = "\n".join(f"  <url><loc>{BASE_URL}/{u}</loc></url>" for u in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'
    write_file("sitemap.xml", xml)


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    build_category_pages(data)
    build_sold_page(data)
    build_specimen_pages(data)
    build_index(data)
    build_static_page("about.html", "about.html", "The Journey",
                       "The story behind Wandering Tortuga Studio \u2014 a life of travel, rockhounding, "
                       "and ethically sourced stones from across the American West.",
                       "images/WT-0001/1.jpg", "The Journey", "The story behind the stones.", "about.html")
    build_static_page("contact.html", "contact.html", "Contact",
                       "Get in touch about a piece from the Wandering Tortuga Studio collection.",
                       "images/WT-0001/1.jpg", "Contact", "Interested in a piece from the collection?", "contact.html")
    build_static_page("memorials.html", "memorials.html", "Pet Memorials",
                       "Hand-carved pet memorial stones made from personally collected obsidian, agate, "
                       "basalt, and other natural materials.",
                       "images/pm-0001.jpg", "Pet Memorials",
                       "Lasting tributes crafted from stone, for the companions who shaped our lives.",
                       "memorials.html")
    build_404()
    build_sitemap(data)
    print("Site built.")


if __name__ == "__main__":
    main()
