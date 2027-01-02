# Local review format

Requires Python 3.9+ and the standard library. Run from the extracted `vinted-pl-prep` directory:

```powershell
py -3 scripts\review_page.py examples\demo-batch
```

Reads each immediate item folder's `item.json` and creates a new `review.html` (or numbered `review-002.html`, etc.) at the batch root, never overwriting existing files. It does not read remote images, does not fetch links, and does not send data anywhere.

## Photo path and metadata rules
- Photo paths must be safe relative paths inside that item's own subfolder. Absolute, UNC (`\\host\share`, `//host/share`), rooted, parent-traversal (`..`), and reserved Windows device paths are rejected before touching the filesystem.
- Missing or unsupported image types are shown as filenames only, never rendered as `<img>`.
- The renderer inspects JPEG/PNG/WebP headers in read-only mode (without modifying original bytes) and shows a warning badge if EXIF/GPS or embedded metadata (including PNG text, XMP, JPEG IPTC/Photoshop blocks and comments) is detected. Absence of a badge does not guarantee a file is metadata-free — always check before sharing externally.

## Schema notes
- Examples: see `examples/demo-batch/item-001/item.json` (`Needs review`) and `examples/demo-batch/item-002/item.json` (`Ready for manual review`).
- Use `null` for unknown amounts (`price_pln`, `minimum_pln`, `cost_pln`, `profit_pln`). `price_pln`, `minimum_pln`, and `cost_pln` cannot be negative (`profit_pln` may be negative).
- Add real owner-supplied or manually verified comparable links in `research.links`, never invented URLs; explain how the price was derived in `research.rationale`.
- Use `questions` for missing details. Increment `revision` (positive integer >= 1) when editing.
- Optional `listing.title_owner` and `listing.description_owner` hold a requested translation for the seller.
- Invalid item schemas produce a brief validation error naming the failing item folder instead of a Python traceback.
