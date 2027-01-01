#!/usr/bin/env python3
"""Build one static HTML page with every card of a batch for the owner to review.

Usage: python review_page.py <batch_dir> [--open]
Reads <batch_dir>/*/item.json and writes <batch_dir>/review.html (local files only).
Adapted for Windows and Vinted PL from vinted-assistant by Anna Denisova (MIT).
"""
import argparse
import html
import json
import math
import webbrowser
from pathlib import Path
from urllib.parse import quote, urlsplit

CONDITION = {'new_with_tags': 'Nowy z metką', 'new_without_tags': 'Nowy bez metki',
             'very_good': 'Bardzo dobry', 'good': 'Dobry', 'satisfactory': 'Zadowalający'}
PREVIEW_FORMATS = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.avif'}

CSS = """
body{font:15px/1.45 -apple-system,system-ui,sans-serif;margin:0;background:#f6f5f2;color:#1d1d1f}
header{padding:20px 24px;position:sticky;top:0;background:#f6f5f2ee;border-bottom:1px solid #e3e1dc}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,340px),1fr));gap:18px;padding:24px}
.card{background:#fff;border-radius:14px;padding:14px;box-shadow:0 1px 3px #0001;min-width:0}
.photos{display:flex;gap:28px;overflow-x:auto}.photos img{height:180px;border-radius:8px}
.photos li{padding:4px;overflow-wrap:anywhere;flex:0 0 auto;max-width:100%}
.copy{white-space:pre-wrap;overflow-wrap:anywhere}
h2{font-size:17px;margin:10px 0 2px}.owner{color:#6e6e73;margin:0 0 8px}
.price{font-size:20px;font-weight:600}.muted{color:#6e6e73;font-size:13px}
.q{background:#fff6dd;border-radius:8px;padding:6px 8px;margin-top:8px}
.ok{color:#1a7f37;font-weight:600}
"""


def esc(value):
    return html.escape('' if value is None else str(value))


def photo(source, item_dir, batch_dir):
    if not isinstance(source, str) or not source or ":" in source or "\x00" in source:
        return "<li>Unavailable image</li>"
    requested = Path(source)
    try:
        path = (item_dir / requested).resolve()
    except (OSError, RuntimeError, ValueError):
        return "<li>Unavailable image</li>"
    if requested.is_absolute() or not path.is_relative_to(batch_dir.resolve()):
        return f'<li>{esc(requested.name)}</li>'
    if path.suffix.lower() not in PREVIEW_FORMATS or not path.is_file():
        return f'<li>{esc(requested.name)}</li>'
    url = quote(path.relative_to(batch_dir.resolve()).as_posix())
    return (f'<li><img src="{esc(url)}" alt="{esc(path.name)}" loading="lazy">'
            f'<br>{esc(path.name)}</li>')


def money(value):
    return '—' if type(value) not in (int,float) or not math.isfinite(value) else esc(f'{value:g}'.replace('.', ',')) + ' zł'


def allowed_link(url):
    try:
        parts = urlsplit(url)
        return parts.scheme in {"http", "https"} and bool(parts.hostname) and parts.username is None and parts.password is None and not any(ord(c) < 32 for c in url)
    except (TypeError, ValueError):
        return False

def validate_item(item):
    if not isinstance(item, dict):
        raise ValueError("item must be an object")
    for section in ("fields", "listing", "research"):
        data = item.get(section, {})
        if not isinstance(data, dict):
            raise ValueError("invalid section")
        for key, value in data.items():
            if section == "research" and key == "links":
                if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                    raise ValueError("links must be strings")
            elif value is not None and not isinstance(value, str):
                raise ValueError("fields must be text or null")
    for field in ("photos", "questions"):
        value = item.get(field, [])
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ValueError("invalid list")
    for field in ("price_pln", "minimum_pln", "cost_pln", "profit_pln"):
        value = item.get(field)
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
            raise ValueError("invalid money")
    for field in ("id", "shipping"):
        if item.get(field) is not None and not isinstance(item[field], str):
            raise ValueError("invalid text")
    if item.get("revision") is not None and type(item["revision"]) is not int:
        raise ValueError("invalid revision")

def write_new_review(batch_dir, page):
    # Exclusive creation; never replaces a pre-existing file.
    for index in range(1, 1000):
        name = "review.html" if index == 1 else f"review-{index:03d}.html"
        out = batch_dir / name
        try:
            with out.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(page)
            return out
        except FileExistsError:
            continue
    raise OSError("No available review filename")

def card(item_path, item, batch_dir):
    validate_item(item)
    f, l, r = item.get('fields', {}), item.get('listing', {}), item.get('research', {})
    photos = ''.join(photo(source, item_path.parent, batch_dir) for source in item.get('photos', []))
    urls = (url for url in r.get('links', []) if allowed_link(url))
    links = ' · '.join(f'<a href="{esc(url)}" rel="noreferrer">Source {i}</a>'
                       for i, url in enumerate(urls, 1))
    facts = ', '.join(x for x in [f.get('brand'), f.get('size'), f.get('color'), f.get('material')] if x)
    questions = item.get('questions', [])
    qs = ''.join(f'<div class="q">{esc(q)}</div>' for q in questions)
    status = '<span class="q">Needs review</span>' if questions else '<span class="ok">Ready for manual review</span>'
    translation = ''
    if l.get('title_owner') or l.get('description_owner'):
        translation = (f'<div class="owner"><p>{esc(l.get("title_owner"))}</p>'
                       f'<p class="copy">{esc(l.get("description_owner"))}</p></div>')
    photos_html = f'<ol class="photos">{photos}</ol>' if photos else ''
    return f"""<section class="card">
<h2 lang="pl">{esc(l.get('title'))}</h2><p>{status}</p>{photos_html}
<p class="copy" lang="pl">{esc(l.get('description'))}</p>{translation}
<p class="muted">{esc(f.get('category'))} · {esc(CONDITION.get(f.get('condition'), f.get('condition')))}{' · ' + esc(facts) if facts else ''}</p>
<p><span class="price">{money(item.get('price_pln'))}</span> · minimum {money(item.get('minimum_pln'))}</p>
<p>Cost {money(item.get('cost_pln'))} · estimated profit {money(item.get('profit_pln'))}</p>
<p>{esc(r.get('rationale'))} {links}</p>
<p class="copy">{esc(item.get('shipping'))}</p>
<p class="muted">{esc(item.get('id'))} · revision {esc(item.get('revision'))}</p>{qs}</section>"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('batch_dir', type=Path)
    ap.add_argument('--open', action='store_true')
    args = ap.parse_args()
    batch_dir = args.batch_dir.resolve()
    items = sorted(p for p in batch_dir.glob('*/item.json') if p.resolve().is_relative_to(batch_dir))
    if not items:
        ap.error(f'No item.json files found under {batch_dir}')
    cards = []
    for path in items:
        try:
            if path.stat().st_size > 1_000_000:
                raise ValueError('item.json exceeds 1 MB')
            item = json.loads(path.read_text(encoding='utf-8-sig'))
            cards.append(card(path, item, batch_dir))
        except (OSError, ValueError, TypeError, RecursionError, OverflowError):
            ap.error(f'Invalid item.json in item {len(cards) + 1}; check the documented schema.')
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Batch {esc(batch_dir.name)}</title><style>{CSS}</style></head>
<body><header><b>Batch {esc(batch_dir.name)}</b> · Items: {len(items)}</header>
<main>{''.join(cards)}</main></body></html>"""
    try:
        out = write_new_review(batch_dir, page)
    except OSError:
        ap.error('Unable to create a new review file in the selected batch.')
    print(out)
    if args.open:
        if not webbrowser.open(out.as_uri()):
            ap.exit(1, f'Open the generated page manually: {out}\n')


if __name__ == '__main__':
    main()
