# Vinted PL Prep — Windows

A local-first AI skill that prepares Polish-language listing drafts for second-hand items. It groups original photos, derives item facts only from evidence, compares prices in PLN, and generates a local HTML review page. It never publishes listings, logs into Vinted accounts, scrapes the marketplace, or messages buyers.

## Why this fork?
Adapted from [vinted-assistant by Anna Denisova](https://github.com/ankadenisova/vinted-assistant) (MIT). This adaptation focuses on Windows folders, optional user-selected Drive files, Polish listings and PLN pricing, owner review, EXIF/GPS privacy warnings, and manual-only publishing. The original copyright and MIT license are preserved verbatim in [LICENSE](LICENSE).

## Quick start (Windows PowerShell)

1. **Download the release ZIP** from [GitHub Releases](https://github.com/nas90tya-afk/vinted-pl-prep/releases/latest) (verify its hash against `SHA256SUMS.txt` if desired). Keep it in `Downloads`; the commands in step 2 extract it. You can open the ZIP in Explorer first to inspect it — it contains a single `vinted-pl-prep\` folder.
2. **Install the skill for your agent** (run only the command for the agent you use; `-Force` overwrites files of a previously installed version):
   - **Codex / Agent Skills standard (recommended, user scope):**
     ```powershell
     Expand-Archive -LiteralPath "$HOME\Downloads\vinted-pl-prep-0.1.2.zip" -DestinationPath "$HOME\.agents\skills" -Force
     ```
     *(For project-scoped discovery, extract into `.\.agents\skills\`. If your older Codex setup still reads `.codex\skills`, copy `vinted-pl-prep\` into `$HOME\.codex\skills\vinted-pl-prep` instead.)*
   - **Claude Code (user scope):**
     ```powershell
     Expand-Archive -LiteralPath "$HOME\Downloads\vinted-pl-prep-0.1.2.zip" -DestinationPath "$HOME\.claude\skills" -Force
     ```
   - **Other agents:** supply `SKILL.md`, `references\`, and `scripts\review_page.py` explicitly.
   - Restart the agent if it does not detect the new skill automatically.
3. **Select a folder of your own original item photos** (stored **outside** this skill repository), optionally grouped by item. No Vinted account connection is needed.
4. **Ask the agent:**
   > “Prepare Polish Vinted drafts from this folder and generate a local review page.”

   Verify every fact, photo, price, and shipping detail yourself.
5. **Render saved cards manually** (Python 3.9+, standard library only). First go to the folder where you installed the skill (for Claude Code, use `.claude` instead of `.agents`):
   ```powershell
   cd "$HOME\.agents\skills\vinted-pl-prep"
   py -3 scripts\review_page.py "C:\path\to\your-private-batch"
   ```
   Add `--open` only if you want to open the generated HTML file in your default browser. On Windows systems without the `py` launcher, use `python` (avoid `python3` on Windows unless it points to your real Python install rather than the Microsoft Store stub). On macOS/Linux, use `python3`.
6. **Publish manually on Vinted:** copy approved Polish titles, descriptions, and your original photos into Vinted yourself. Check current Vinted rules and available shipping options before posting.

## Safety and privacy
- No scraping, automated account actions, buyer messages, credentials, background monitoring, or payments.
- An optional approved official integration is outside this package; normal browser access never authorizes marketplace automation.
- Original photos are never modified. The local HTML renderer rejects absolute, UNC, rooted, parent-traversal (`..`), and reserved Windows device paths **before** touching the filesystem, restricts photos to each item's own subfolder, escapes all text in HTML, and enforces a strict `Content-Security-Policy` (`default-src 'none'`).
- The renderer performs a read-only header check for EXIF/GPS or embedded image metadata and displays a warning badge when detected. Absence of a badge does **not** guarantee a file is metadata-free — always verify and strip a separate copy with a trusted local tool before sharing externally.
- Price comparables must be owner-supplied or manually verified public listings. Never invent sold prices, conditions, or seller costs.
- This is an independent community project, not affiliated with Vinted, OpenAI, or Anthropic.

License: MIT, see [LICENSE](LICENSE). Version `0.1.2`.

## Demo and tests (Windows PowerShell)

Run from the extracted or installed `vinted-pl-prep` folder (see step 5):

```powershell
py -3 --version
py -3 -m unittest discover -s tests -v
py -3 scripts\review_page.py examples\demo-batch --open
```

![Synthetic local review page preview](docs/demo-preview.png)

*Preview of the first demo card from v0.1.0; the current page also shows field labels, a privacy banner and a second card.*

`examples\demo-batch` contains two completely synthetic, fictional Polish listing drafts (`item-001` needing review and `item-002` ready for manual review) with synthetic geometric illustrations — not real products or listing media. Running the script again creates a new numbered `review-002.html` file without overwriting existing reviews.

Keep real batches and original photos **outside** this repository. Never share a batch folder or original photos without checking metadata including EXIF/GPS.

See [CHANGELOG](CHANGELOG.md), [SECURITY](SECURITY.md), and [references/vinted-pl.md](references/vinted-pl.md).

## Marketplace rules
This package prepares local drafts only. Vinted restricts unauthorized software/bots and commercial sales on ordinary accounts; use only your own accurate product photos and the permitted manual workflow. See [Vinted terms](https://www.vinted.pl/terms_and_conditions), [photo rules](https://www.vinted.pl/help/48), and [commercial-sale rules](https://www.vinted.pl/help/1120). The synthetic demo graphics are not listing media.
