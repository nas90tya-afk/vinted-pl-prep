# Security and privacy

This package has no network operations in its renderer and no marketplace credentials or automation. The generated review page is a private local artifact; inspect it before sharing.

## Threat model and protections
- **Untrusted local JSON input:** `scripts/review_page.py` rejects absolute, UNC (`\\host\share`, `//host/share`), rooted, parent-traversal (`..`), colon/ADS, control-character, and reserved Windows device photo paths lexically **before** calling the filesystem. Allowed images must resolve strictly inside their own item folder.
- **No overwrites:** The renderer creates new review files exclusively (`open("x")`) and never overwrites existing files or symlinks.
- **HTML & link safety:** All rendered text is HTML-escaped, links are restricted to `http`/`https` without credentials or whitespace/control characters (`rel="noopener noreferrer"`), and the HTML includes a strict `Content-Security-Policy` (`default-src 'none'`).
- **EXIF/GPS privacy:** Original photo bytes are never modified. The renderer performs a read-only header check for EXIF/GPS or embedded metadata and displays a warning badge if detected. Absence of a badge does **not** prove a file has no metadata; always inspect and clean a separate copy with a trusted local tool before external sharing.
- **Scope:** Run only against a trusted, explicitly selected local batch outside the repository; do not run against concurrently modified or untrusted shared folders. This skill never automates Vinted; check current official platform rules.

## Reporting issues
Report bugs or security issues through the repository's issue tracker **only after** removing personal data, tokens, private filenames, real buyer messages, account details, and real photos.
