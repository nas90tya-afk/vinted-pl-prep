# Windows and optional Drive

Use only the selected source. Example local folder: `$HOME\Pictures\VINTED`. This is illustrative, not a preconfigured path. If multiple batches might match, ask which batch. When using PowerShell, quote paths and use -LiteralPath where supported.

If the owner chooses a Drive folder, use the authorized connector or regular download workflow for the chosen files only. Never assume a shared folder ID, sign in without permission, or scan unrelated data. Confirm downloaded filenames and counts; do not overwrite originals.

Create an output batch in a user-approved writable workspace, e.g. `output\vinted\batch-001\`. Copy the selected original photo bytes into the relevant item subfolder; give photos relative paths in item.json. Preserve names and originals. For repeat work, update the card, increment revision, and do not duplicate or modify unrelated files.

The review page is local and is not a marketplace listing. The seller reviews each card and manually uses Vinted's own website/app. Consult current official marketplace requirements, especially rules for photos, categories and delivery.

Use a separate private folder outside the repository for real batches. Original copies can retain EXIF/GPS and personal filenames. Do not place such files in a public Git repository or share a batch folder. Install Python 3.9+ from python.org if necessary; verify `py -3 --version`; run from the extracted skill directory using quoted paths.
