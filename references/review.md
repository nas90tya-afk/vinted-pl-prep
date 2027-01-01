# Local review format

Requires Python 3.9+ and the standard library. Run from the repository root:

```powershell
py -3 scripts/review_page.py examples/demo-batch
```

Reads each immediate item folder's item.json and creates a new review.html (or numbered review-002.html, etc.) at the batch root, never overwriting existing files. It does not read remote images, does not fetch links, and does not send data anywhere. Relative photo paths must resolve inside the selected batch; inaccessible, outside or unsupported images are shown as filenames only. Copy selected originals into the batch before generation. The page and all batch files may contain seller data and photo EXIF/GPS; keep them private and outside the repository. Invalid item schemas produce a brief validation error instead of a traceback.

Example: see examples/demo-batch/item-001/item.json. Use null for unknown amounts. Add actual comparable links, not invented ones; mark how the price was derived. Use `questions` for missing details. Increase revision when editing. The optional title_owner and description_owner fields contain a requested translation.
