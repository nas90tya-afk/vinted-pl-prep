# Vinted PL Prep — Windows
A local-first AI skill that prepares Polish-language listing drafts for second-hand items. It groups original photos, derives item facts only from evidence, compares prices in PLN, and generates a local HTML review page. It does not publish listings or interact with buyer accounts by default.

## Why this fork?
Adapted from [vinted-assistant by Anna Denisova](https://github.com/ankadenisova/vinted-assistant) (MIT). This adaptation focuses on Windows folders, optional user-selected Drive files, Polish listings and PLN, evidence-based pricing, owner review and privacy. The original copyright and MIT license are retained.

## Quick start
1. Download the release ZIP, extract it, and inspect its contents. For Codex, copy the folder containing SKILL.md to `$HOME/.codex/skills/vinted-pl-prep` on Windows. For Claude Code, use the supported skills directory (usually `$HOME/.claude/skills/vinted-pl-prep`). For other agents, supply SKILL.md and the references folder explicitly. Restart the agent if it does not detect the skill.
2. Select a folder of your **own** original item photos, optionally grouped by item. No account connection is necessary.
3. Ask the agent: “Prepare three Polish Vinted drafts from this folder; give me a local review page.” Check the facts, photos, price and shipping yourself.
4. To render saved cards: `py -3 scripts/review_page.py "path/to/batch"` (Python 3.9+). See `references/review.md` and the synthetic example. Add `--open` only if you want to open the result in your default browser.
5. Copy approved drafts manually into the marketplace, using the original photos. Check current marketplace rules and your available shipping options.

## Safety and privacy
- No scraping, automated account action, buyer messages, account credentials, background monitoring, or payment.
- An optional approved official integration is outside this package; do not assume normal browser access authorizes marketplace automation.
- Original photos are never modified. The HTML renderer accepts only local relative image paths inside the selected batch and escapes data in HTML. Its output includes item details; review it locally and don't share it without checking.
- Price comparables are user-provided or manually verified public listings. Do not invent sold prices, item conditions, or seller costs.
- This is an independent community project, not affiliated with Vinted or OpenAI.

License: MIT, see LICENSE. Version 0.1.0; initial public release, no claims about production usage.

## Demo and tests (Windows PowerShell)

```powershell
py -3 --version
py -3 -m unittest discover -s tests -v
py -3 scripts/review_page.py examples/demo-batch --open
```

![Synthetic local review page](docs/demo-preview.png)

The demo contains one synthetic illustration and fictional listing, not a real product. A new numbered review file is created if one already exists. Store real batches outside the repository. Never share a batch folder or original photos without checking metadata including EXIF/GPS. Python 3.9+; on systems without the Windows launcher use `python3`.

See [CHANGELOG](CHANGELOG.md) and [SECURITY](SECURITY.md).

## Marketplace rules
This package prepares local drafts only. Vinted restricts unauthorized software and commercial sales on ordinary accounts; use only your own accurate product photos and the permitted manual workflow. See [Vinted terms](https://www.vinted.pl/terms_and_conditions), [photo rules](https://www.vinted.pl/help/4/48-wat-voor-fotos-kies-je) and [commercial-sale rules](https://www.vinted.pl/help/1120). The synthetic demo is not listing media.
