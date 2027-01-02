# Windows and optional Drive

Use only the selected source. Example local folder: `$HOME\Pictures\VINTED`. This is illustrative, not a preconfigured path. If multiple batches might match, ask which batch. When using PowerShell, quote paths and use `-LiteralPath` where supported.

## Skill installation paths on Windows
- **Codex / Agent Skills standard (user scope):** `$HOME\.agents\skills\vinted-pl-prep`
- **Codex / Agent Skills standard (project scope):** `.\.agents\skills\vinted-pl-prep`
- **Legacy Codex compatibility path (only if used by an older setup):** `$HOME\.codex\skills\vinted-pl-prep`
- **Claude Code (user scope):** `$HOME\.claude\skills\vinted-pl-prep`

## Optional Drive source
If the owner chooses a Drive folder, use the authorized connector or regular download workflow for the chosen files only. Never assume a shared folder ID, sign in without permission, or scan unrelated data. Confirm downloaded filenames and counts; do not overwrite originals.

## Private batch layout and Python on Windows
Create an output batch in a user-approved writable folder **outside** this repository, e.g. `$HOME\Documents\vinted-batches\batch-001\`. Copy the selected original photo bytes into the relevant item subfolder (`batch-001\item-001\`) and list only relative photo filenames inside that item's `item.json`. Preserve names and originals. For repeat work, update the card, increment `revision`, and do not duplicate or modify unrelated files.

Install Python 3.9+ from python.org if necessary. Verify `py -3 --version` (or `python --version` if the `py` launcher is not installed; avoid `python3` on Windows if it points to the Microsoft Store stub). Run from the extracted `vinted-pl-prep` directory using quoted paths.

The review page is local and is not a marketplace listing. The seller reviews each card and manually uses Vinted's own website/app. Original photo copies can retain EXIF/GPS and personal filenames; never place them in a public Git repository or share a batch folder without verifying and stripping metadata on a separate copy.
