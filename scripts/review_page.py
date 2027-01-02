#!/usr/bin/env python3
"""Build one static HTML page with every card of a batch for the owner to review.

Usage: py -3 scripts/review_page.py <batch_dir> [--open]
Reads <batch_dir>/*/item.json and writes <batch_dir>/review.html (local files only).
Adapted for Windows and Vinted PL from vinted-assistant by Anna Denisova (MIT).
"""
import argparse
import html
import json
import math
import struct
import sys
import webbrowser
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import quote, urlsplit

CONDITION = {
    'new_with_tags': 'Nowy z metką',
    'new_without_tags': 'Nowy bez metki',
    'very_good': 'Bardzo dobry',
    'good': 'Dobry',
    'satisfactory': 'Zadowalający',
}
PREVIEW_FORMATS = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.avif'}
WINDOWS_RESERVED = {
    'con', 'prn', 'aux', 'nul', 'conin$', 'conout$',
    # Windows also reserves the superscript digits (COM\u00b9, LPT\u00b2, ...)
    *(f'com{i}' for i in '123456789\u00b9\u00b2\u00b3'),
    *(f'lpt{i}' for i in '123456789\u00b9\u00b2\u00b3'),
}
MAX_MONEY = 1e12
MAX_JSON_BYTES = 1_000_000
MAX_PNG_CHUNKS = 65_536  # encoders often split pixels into 8 KB IDAT chunks

CSS = """
body{font:15px/1.45 -apple-system,system-ui,sans-serif;margin:0;background:#f6f5f2;color:#1d1d1f}
header{padding:18px 24px;position:sticky;top:0;background:#f6f5f2ee;border-bottom:1px solid #e3e1dc}
.banner{margin-top:4px;font-size:13px;color:#5c5c60}
main{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,360px),1fr));gap:18px;padding:24px}
.card{background:#fff;border-radius:14px;padding:16px;box-shadow:0 1px 3px #0001;min-width:0}
.photos{display:flex;gap:16px;overflow-x:auto;padding:4px 0;margin:10px 0;list-style:none;counter-reset:photo}
.photos li{padding:6px;background:#faf9f7;border:1px solid #eceae4;border-radius:10px;overflow-wrap:anywhere;flex:0 0 auto;max-width:240px;font-size:13px}
.photos li::before{counter-increment:photo;content:counter(photo) ". ";font-weight:600;color:#5c5c60}
.photos img{display:block;height:180px;max-width:220px;object-fit:contain;border-radius:6px;margin:6px 0}
.meta-warn{display:inline-block;margin-top:4px;padding:3px 6px;border-radius:6px;background:#fff3cd;color:#664d03;font-size:12px}
.label{font-size:11px;text-transform:uppercase;letter-spacing:.04em;color:#6e6e73;margin:10px 0 2px}
.copy{white-space:pre-wrap;overflow-wrap:anywhere;margin:4px 0 8px}
h2{font-size:17px;margin:4px 0 6px}
.owner{color:#5c5c60;border-left:3px solid #e3e1dc;padding-left:10px;margin:10px 0}
.price{font-size:20px;font-weight:600}
.muted{color:#6e6e73;font-size:13px}
.q{background:#fff6dd;border-radius:8px;padding:6px 8px;margin-top:8px}
.ok{display:inline-block;color:#1a7f37;background:#eaf7ee;border-radius:6px;padding:2px 8px;font-weight:600;font-size:13px}
.warn-pill{display:inline-block;color:#7a4f01;background:#fff6dd;border-radius:6px;padding:2px 8px;font-weight:600;font-size:13px}
"""


def esc(value):
    return html.escape('' if value is None else str(value))


def _tiff_has_gps_tag(data):
    """Read-only check whether a TIFF/EXIF payload references GPSInfo IFD (0x8825)."""
    if len(data) < 8:
        return False
    endian = data[:2]
    if endian == b'II':
        fmt_u16, fmt_u32 = '<H', '<I'
    elif endian == b'MM':
        fmt_u16, fmt_u32 = '>H', '>I'
    else:
        return False
    magic = struct.unpack(fmt_u16, data[2:4])[0]
    if magic != 42:
        return False
    ifd_offset = struct.unpack(fmt_u32, data[4:8])[0]
    if ifd_offset < 8 or ifd_offset + 2 > len(data):
        return False
    count = struct.unpack(fmt_u16, data[ifd_offset:ifd_offset + 2])[0]
    pos = ifd_offset + 2
    for _ in range(min(count, 256)):
        if pos + 12 > len(data):
            break
        tag = struct.unpack(fmt_u16, data[pos:pos + 2])[0]
        if tag == 0x8825:
            return True
        pos += 12
    return False


def inspect_image_metadata(path):
    """Read-only header check for EXIF, GPS tag, or embedded text/XMP metadata.

    Never modifies the file. Returning empty findings does NOT guarantee a file is
    metadata-free; always verify with a dedicated tool before external sharing.
    """
    findings = set()
    try:
        with path.open('rb') as stream:
            head = stream.read(12)
            if len(head) < 4:
                return findings

            # JPEG: walk marker segments up to SOS/EOI
            if head[:2] == b'\xff\xd8':
                stream.seek(2)
                for _ in range(64):
                    marker_prefix = stream.read(1)
                    if not marker_prefix:
                        break
                    if marker_prefix != b'\xff':
                        break
                    marker = stream.read(1)
                    while marker == b'\xff':
                        marker = stream.read(1)
                    if not marker:
                        break
                    code = marker[0]
                    if code in (0xDA, 0xD9):  # SOS or EOI
                        break
                    if 0xD0 <= code <= 0xD7 or code == 0x01:  # standalone
                        continue
                    size_raw = stream.read(2)
                    if len(size_raw) < 2:
                        break
                    seg_len = struct.unpack('>H', size_raw)[0]
                    if seg_len < 2:
                        break
                    payload_len = seg_len - 2
                    if code == 0xE1:  # APP1 (EXIF / XMP)
                        sample = stream.read(min(payload_len, 65536))
                        if payload_len > len(sample):
                            stream.seek(payload_len - len(sample), 1)
                        if sample.startswith(b'Exif\x00\x00'):
                            findings.add('exif')
                            if _tiff_has_gps_tag(sample[6:]):
                                findings.add('gps')
                        elif sample.startswith(b'http://ns.adobe.com/xap/'):
                            findings.add('meta')
                    else:
                        if code in (0xED, 0xFE):  # APP13 (Photoshop/IPTC) or comment
                            findings.add('meta')
                        stream.seek(payload_len, 1)

            # PNG: walk chunk headers without reading pixel IDAT payload
            elif head[:8] == b'\x89PNG\r\n\x1a\n':
                stream.seek(8)
                for _ in range(MAX_PNG_CHUNKS):
                    hdr = stream.read(8)
                    if len(hdr) < 8:
                        break
                    chunk_len = struct.unpack('>I', hdr[:4])[0]
                    ctype = hdr[4:8]
                    if ctype == b'eXIf':
                        findings.add('exif')
                        sample = stream.read(min(chunk_len, 65536))
                        if _tiff_has_gps_tag(sample):
                            findings.add('gps')
                        if chunk_len > len(sample):
                            stream.seek(chunk_len - len(sample), 1)
                        stream.seek(4, 1)  # CRC
                    elif ctype in (b'tEXt', b'iTXt', b'zTXt'):
                        findings.add('meta')
                        stream.seek(chunk_len + 4, 1)
                    else:
                        if ctype == b'IEND':
                            break
                        stream.seek(chunk_len + 4, 1)

            # WebP (RIFF): walk subchunk headers
            elif head[:4] == b'RIFF' and head[8:12] == b'WEBP':
                stream.seek(12)
                for _ in range(64):
                    hdr = stream.read(8)
                    if len(hdr) < 8:
                        break
                    fourcc = hdr[:4]
                    chunk_len = struct.unpack('<I', hdr[4:8])[0]
                    padded = chunk_len + (chunk_len & 1)
                    if fourcc == b'EXIF':
                        findings.add('exif')
                        sample = stream.read(min(chunk_len, 65536))
                        payload = sample[6:] if sample.startswith(b'Exif\x00\x00') else sample
                        if _tiff_has_gps_tag(payload):
                            findings.add('gps')
                        if padded > len(sample):
                            stream.seek(padded - len(sample), 1)
                    elif fourcc == b'XMP ':
                        findings.add('meta')
                        stream.seek(padded, 1)
                    else:
                        stream.seek(padded, 1)
    except (OSError, ValueError, struct.error):
        return findings
    return findings


def _parse_safe_relative_photo(source):
    """Lexically validate a photo path BEFORE any filesystem or OS call.

    Returns (parts, name, suffix) if safe and relative, or None if rejected.
    """
    if not isinstance(source, str) or not source or not source.strip():
        return None
    if source != source.strip():
        return None
    if ':' in source or '\x00' in source:
        return None
    if any(ord(c) < 32 or ord(c) == 127 for c in source):
        return None
    # Reject UNC paths (\\host\share, //host/share) and rooted paths (\dir, /dir)
    if source.startswith(('/', '\\')):
        return None

    win_path = PureWindowsPath(source)
    posix_path = PurePosixPath(source)
    if (win_path.is_absolute() or win_path.drive or win_path.root
            or posix_path.is_absolute() or posix_path.root):
        return None

    parts = win_path.parts
    if not parts:
        return None
    for part in parts:
        if part in ('', '.', '..'):
            return None
        if part.endswith((' ', '.')):
            return None
        stem = part.split('.', 1)[0].rstrip(' ').lower()
        if stem in WINDOWS_RESERVED:
            return None
    if any(part in ('', '.', '..') for part in posix_path.parts):
        return None

    return parts, win_path.name, win_path.suffix.lower()


def photo(source, item_dir, batch_dir):
    parsed = _parse_safe_relative_photo(source)
    if parsed is None:
        return '<li>Unavailable image</li>'
    parts, name, suffix = parsed
    if suffix not in PREVIEW_FORMATS:
        return f'<li>{esc(name)}</li>'

    try:
        batch_root = batch_dir.resolve()
        item_root = item_dir.resolve()
        if not item_root.is_relative_to(batch_root):
            return '<li>Unavailable image</li>'
        path = (item_root / Path(*parts)).resolve()
    except (OSError, RuntimeError, ValueError):
        return '<li>Unavailable image</li>'

    if not path.is_relative_to(item_root) or not path.is_relative_to(batch_root):
        return '<li>Unavailable image</li>'
    if path.suffix.lower() not in PREVIEW_FORMATS or not path.is_file():
        return f'<li>{esc(name)}</li>'

    url = quote(path.relative_to(batch_root).as_posix())
    meta = inspect_image_metadata(path)
    badge = ''
    if 'gps' in meta:
        badge = '<br><span class="meta-warn">EXIF + GPS tag detected — check/strip copy before sharing</span>'
    elif 'exif' in meta:
        badge = '<br><span class="meta-warn">EXIF metadata detected — check/strip copy before sharing</span>'
    elif 'meta' in meta:
        badge = '<br><span class="meta-warn">Embedded metadata detected — check before sharing</span>'
    return (
        f'<li><img src="{esc(url)}" alt="{esc(path.name)}" loading="lazy">'
        f'{esc(path.name)}{badge}</li>'
    )


def money(value):
    if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > MAX_MONEY:
        return '—'
    rounded = round(float(value), 2)
    if rounded == 0:
        rounded = 0.0
    if rounded.is_integer():
        formatted = f'{int(rounded):,}'.replace(',', ' ')
    else:
        formatted = f'{rounded:,.2f}'.replace(',', ' ').replace('.', ',')
    return esc(formatted) + ' zł'


def allowed_link(url):
    if not isinstance(url, str) or not url or url != url.strip():
        return False
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url):
        return False
    try:
        parts = urlsplit(url)
        return (
            parts.scheme in {'http', 'https'}
            and bool(parts.hostname)
            and parts.username is None
            and parts.password is None
        )
    except (TypeError, ValueError):
        return False


def validate_item(item):
    if not isinstance(item, dict):
        raise ValueError('item must be an object')
    for section in ('fields', 'listing', 'research'):
        data = item.get(section, {})
        if not isinstance(data, dict):
            raise ValueError('invalid section')
        for key, value in data.items():
            if section == 'research' and key == 'links':
                if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
                    raise ValueError('links must be strings')
            elif value is not None and not isinstance(value, str):
                raise ValueError('fields must be text or null')
    for field in ('photos', 'questions'):
        value = item.get(field, [])
        if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
            raise ValueError('invalid list')
    for field in ('price_pln', 'minimum_pln', 'cost_pln', 'profit_pln'):
        value = item.get(field)
        if value is not None:
            if type(value) not in (int, float) or not math.isfinite(value) or abs(value) > MAX_MONEY:
                raise ValueError('invalid money')
            if field != 'profit_pln' and value < 0:
                raise ValueError('negative money')
    for field in ('id', 'shipping'):
        if item.get(field) is not None and not isinstance(item[field], str):
            raise ValueError('invalid text')
    if item.get('revision') is not None:
        if type(item['revision']) is not int or item['revision'] < 1:
            raise ValueError('invalid revision')


def write_new_review(batch_dir, page):
    """Exclusive creation; never replaces a pre-existing file."""
    data = page.encode('utf-8')  # fail before creating a file if text is not encodable
    for index in range(1, 1000):
        name = 'review.html' if index == 1 else f'review-{index:03d}.html'
        out = batch_dir / name
        try:
            with out.open('xb') as stream:
                stream.write(data)
            return out
        except FileExistsError:
            continue
    raise OSError('No available review filename')


def card(item_path, item, batch_dir):
    validate_item(item)
    f, l, r = item.get('fields', {}), item.get('listing', {}), item.get('research', {})
    photos = ''.join(photo(source, item_path.parent, batch_dir) for source in item.get('photos', []))
    urls = (url for url in r.get('links', []) if allowed_link(url))
    links = ' · '.join(
        f'<a href="{esc(url)}" rel="noopener noreferrer">Source {i}</a>'
        for i, url in enumerate(urls, 1)
    )
    facts = ', '.join(x for x in [f.get('brand'), f.get('size'), f.get('color'), f.get('material')] if x)
    meta_parts = [
        x for x in [
            f.get('category'),
            CONDITION.get(f.get('condition'), f.get('condition')),
            facts,
        ]
        if x
    ]
    meta_line = ' · '.join(esc(part) for part in meta_parts)
    questions = item.get('questions', [])
    qs = ''.join(f'<div class="q">{esc(q)}</div>' for q in questions)
    status = '<span class="warn-pill">Needs review</span>' if questions else '<span class="ok">Ready for manual review</span>'
    translation = ''
    if l.get('title_owner') or l.get('description_owner'):
        translation = (
            f'<div class="owner"><p class="label">Owner translation</p>'
            f'<p>{esc(l.get("title_owner"))}</p>'
            f'<p class="copy">{esc(l.get("description_owner"))}</p></div>'
        )
    photos_html = f'<ol class="photos">{photos}</ol>' if photos else ''
    footer_parts = []
    if item.get('id'):
        footer_parts.append(esc(item.get('id')))
    if item.get('revision') is not None:
        footer_parts.append(f'revision {esc(item.get("revision"))}')
    footer_line = ' · '.join(footer_parts)
    return f"""<section class="card">
<p class="label">Tytuł (PL)</p>
<h2 lang="pl">{esc(l.get('title'))}</h2><p>{status}</p>{photos_html}
<p class="label">Opis (PL)</p>
<p class="copy" lang="pl">{esc(l.get('description'))}</p>{translation}
{f'<p class="muted">{meta_line}</p>' if meta_line else ''}
<p><span class="price">{money(item.get('price_pln'))}</span> · minimum {money(item.get('minimum_pln'))}</p>
<p>Cost {money(item.get('cost_pln'))} · estimated profit {money(item.get('profit_pln'))}</p>
<p>{esc(r.get('rationale'))}{(' ' + links) if links else ''}</p>
<p class="copy">{esc(item.get('shipping'))}</p>
{f'<p class="muted">{footer_line}</p>' if footer_line else ''}{qs}</section>"""


def main():
    ap = argparse.ArgumentParser(
        description='Render a private local HTML review page for a Vinted PL draft batch.'
    )
    ap.add_argument('batch_dir', type=Path)
    ap.add_argument('--open', action='store_true')
    args = ap.parse_args()
    try:
        batch_dir = args.batch_dir.resolve()
    except (OSError, RuntimeError, ValueError):
        ap.error('Invalid batch directory.')
    if not batch_dir.is_dir():
        ap.error(f'Batch directory not found: {batch_dir}')
    items = sorted(p for p in batch_dir.glob('*/item.json') if p.resolve().is_relative_to(batch_dir))
    if not items:
        ap.error(f'No item.json files found under {batch_dir}')
    cards = []
    for path in items:
        try:
            if not path.is_file() or path.stat().st_size > MAX_JSON_BYTES:
                raise ValueError('item.json exceeds 1 MB or is not a file')
            item = json.loads(path.read_text(encoding='utf-8-sig'))
            rendered = card(path, item, batch_dir)
            rendered.encode('utf-8')  # reject lone surrogates with the normal item error
            cards.append(rendered)
        except (OSError, ValueError, TypeError, RecursionError, OverflowError):
            folder_label = path.parent.name
            ap.error(f"Invalid item.json in '{folder_label}' (item {len(cards) + 1}); check the documented schema.")
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'self' file:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Batch {esc(batch_dir.name)}</title><style>{CSS}</style></head>
<body><header><b>Batch {esc(batch_dir.name)}</b> · Items: {len(items)}<div class="banner">Private local review draft only · Check EXIF/GPS before sharing any photo externally · Publish manually on Vinted.</div></header>
<main>{''.join(cards)}</main></body></html>"""
    try:
        out = write_new_review(batch_dir, page)
    except (OSError, ValueError):
        ap.error('Unable to create a new review file in the selected batch.')
    # Redirected Windows output may use a legacy code page that cannot encode the path
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='backslashreplace')
    print(out)
    if args.open:
        if not webbrowser.open(out.as_uri()):
            ap.exit(1, f'Open the generated page manually: {out}\n')


if __name__ == '__main__':
    main()
