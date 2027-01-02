# Changelog

## 0.1.2 (2027-01-02)
- Fix: no crash after rendering when the batch path contains characters (for example Cyrillic or emoji) that redirected Windows console output cannot encode.
- Fix: unencodable text (lone Unicode surrogates) in `item.json` now gives the normal validation error and no longer leaves an empty `review.html`.
- Privacy: detect PNG metadata stored after many pixel chunks (typical for images over about 2 MB), and flag JPEG IPTC/Photoshop blocks and comments.
- Security: also reject the reserved Windows names `COM¹`–`COM³`, `LPT¹`–`LPT³`, `CONIN$` and `CONOUT$` before calling the filesystem.
- Docs: clarify the README install steps and the folder to run commands from; note that the preview image is from v0.1.0.

## 0.1.1 (2027-01-02, internal candidate, not published)
- Security: reject absolute, UNC (`\\host\share`, `//host/share`), rooted, parent-traversal (`..`), and reserved Windows device photo paths lexically before calling the filesystem; confine resolved photos to each item's own subfolder.
- Privacy: add read-only header detection for EXIF/GPS and embedded image metadata in `scripts/review_page.py` with inline warning badges (originals remain unmodified).
- Validation & formatting: reject negative prices/costs/revisions and whitespace/DEL characters in links; prevent scientific notation in PLN formatting; show the failing item folder name on schema errors; fix photo list numbering CSS and add `Tytuł (PL)` / `Opis (PL)` labels.
- Packaging & docs: normalize `LICENSE` header so GitHub detects `MIT` while preserving Anna Denisova's original copyright verbatim; update Codex/Agent Skills paths to `.agents/skills` (plus Claude Code & Windows PowerShell instructions); remove ambiguous "by default" wording; fix photo rules link; add `references/vinted-pl.md`, a 2-item synthetic Polish demo, CI workflow, and privacy-aware issue template.

## 0.1.0 (2027-01-01)
- Initial Windows-focused Polish listing preparation skill.
- Local review page, exclusive output creation, validation and privacy guidance.
- Synthetic demo and standard-library tests.
- No marketplace account automation.
