# Wandering Tortuga Studio

Source for [wanderingtortuga.github.io](https://wanderingtortuga.github.io) — a
plain static site (no build tooling required to host it) with one small
Python script that generates the HTML from a single inventory file.

## How the site is put together

- `_data/specimens.json` — every specimen: name, catalog number, category,
  location, price, status, size, weight, description, and photo list. This
  is the only file you need to touch to add, edit, price, or sell a piece.
- `_content/*.html` — the hand-written prose for the pages that aren't
  inventory (home intro, About, Contact, Memorials, 404). Edit these
  directly any time; they're plain HTML snippets, not templates.
- `build.py` — reads the two above and writes every actual `.html` file,
  plus `sitemap.xml`. Pure Python standard library, nothing to install.
- `images/<CATALOG-NUMBER>/1.jpg`, `2.jpg`, ... — photos for a specimen,
  one folder per piece. `images/pm-0001.jpg`, `queso.jpg` etc. are the
  Memorials page's example photos and aren't part of the JSON.

**Do not hand-edit** `index.html`, `stones.html`, `cabochons.html`,
`jewelry.html`, `sold.html`, `about.html`, `contact.html`, `memorials.html`,
`404.html`, anything under `specimens/`, or `sitemap.xml` — `build.py`
overwrites all of these every time it runs.

## Adding a new piece

1. Make a folder `images/WT-0002/` (or whatever the next catalog number
   is) and drop the photo(s) in as `1.jpg`, `2.jpg`, `3.jpg` ... `1.jpg`
   is used as the cover photo everywhere.
2. Copy an existing entry in `_data/specimens.json` and fill in the new
   one's details. Leave `"price"`, `"size"`, or `"weight"` as `null` if
   you don't have them yet — the site will just say "Inquire" / leave
   that row off rather than showing a placeholder.
3. Run:
   ```
   python3 build.py
   ```
4. Commit and push. The category page, the specimen's own page, the
   homepage "recently added" strip, and `sitemap.xml` all update from
   that one JSON entry — nothing else to touch.

## Marking something sold

Change that specimen's `"status"` to `"hold"` (spoken for, payment being
arranged) or `"sold"` in `_data/specimens.json`, then run `python3
build.py` again. Sold pieces automatically move to `sold.html` and drop
out of the regular category grids; their own page stays live (so old
links still work) with a "Sold" status instead of a price.

## Local preview

Any static file server works, e.g.:
```
python3 -m http.server 8000
```
then open `http://localhost:8000`.
