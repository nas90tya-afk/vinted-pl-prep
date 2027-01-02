# Photo integrity for private previews

Originals are the source of truth. If the owner explicitly requests a private editing preview, preserve the product's color, dimensions, shape, material, text, labels, hardware, stains, damage, and signs of wear. Do not reconstruct hidden details or manufacture a new viewpoint. Brightness or crop corrections must not hide condition. Store edited previews separately, never overwrite originals, and clearly identify them as previews. Use the actual original photos for marketplace listings unless current platform rules clearly allow the proposed edited version and the owner explicitly approves it.

## EXIF, GPS, and embedded metadata
Original image metadata may include GPS coordinates, timestamps, camera identifiers, software tags, or personal names. Keep originals local and outside any public repository.

- `scripts/review_page.py` shows a read-only warning badge when it detects EXIF, GPS IFD tags (`0x8825`), or embedded PNG/XMP metadata in a local batch photo.
- That check is a best-effort warning only — never assume an image is clean just because no badge appeared.
- Before sharing any approved copy outside the device, check and remove sensitive metadata using a trusted local tool (for example on a separate copy, leaving originals untouched). Do not claim metadata was removed without verifying. Review the entire batch folder, not only `review.html`.
