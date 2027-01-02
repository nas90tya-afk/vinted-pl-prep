import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import review_page as r


def _make_synthetic_jpeg(with_exif=False, with_gps=False):
    """Build a tiny synthetic JPEG header with optional EXIF and TIFF GPS tag 0x8825."""
    if not with_exif:
        return b"\xff\xd8\xff\xd9"
    # Little-endian TIFF header: II, 42, IFD0 at offset 8
    entries = []
    # Tag 0x010F (Make), ASCII, count 4, value 'TEST'
    entries.append(struct.pack("<HHII", 0x010F, 2, 4, 0x54534554))
    if with_gps:
        # Tag 0x8825 (GPSInfo IFD pointer), LONG, count 1, offset 0
        entries.append(struct.pack("<HHII", 0x8825, 4, 1, 0))
    tiff = b"II" + struct.pack("<HIH", 42, 8, len(entries)) + b"".join(entries) + struct.pack("<I", 0)
    payload = b"Exif\x00\x00" + tiff
    app1 = b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload
    return b"\xff\xd8" + app1 + b"\xff\xd9"


def _make_synthetic_png(extra_chunk=None):
    """Build a minimal valid 1x1 PNG with optional metadata chunk."""
    import zlib

    def chunk(ctype, data):
        return (
            struct.pack(">I", len(data))
            + ctype
            + data
            + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
        )

    ihdr = chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    idat = chunk(b"IDAT", zlib.compress(b"\x00\xee\xee\xee"))
    iend = chunk(b"IEND", b"")
    parts = [b"\x89PNG\r\n\x1a\n", ihdr]
    if extra_chunk is not None:
        parts.append(chunk(*extra_chunk))
    parts.extend([idat, iend])
    return b"".join(parts)


class ReviewTests(unittest.TestCase):
    def test_escape(self):
        self.assertEqual(r.esc("<script>"), "&lt;script&gt;")

    def test_outside_photo(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "batch"
            root.mkdir()
            item = root / "item"
            item.mkdir()
            other = Path(d) / "outside.jpg"
            other.write_bytes(b"synthetic")
            output = r.photo(str(other), item, root)
            self.assertNotIn("<img", output)
            self.assertNotIn(str(other), output)

    def test_relative_photo(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "batch"
            root.mkdir()
            item = root / "item"
            item.mkdir()
            (item / "photo.jpg").write_bytes(b"\xff\xd8\xff\xd9")
            self.assertIn('src="item/photo.jpg"', r.photo("photo.jpg", item, root))

    def test_traversal_and_cross_item_rejected_before_fs(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "batch"
            item1 = root / "item-001"
            item2 = root / "item-002"
            item1.mkdir(parents=True)
            item2.mkdir(parents=True)
            (item2 / "sibling.jpg").write_bytes(b"\xff\xd8\xff\xd9")
            (Path(d) / "outside.jpg").write_bytes(b"\xff\xd8\xff\xd9")
            forbidden = [
                r"\\synthetic.invalid\share\photo.jpg",
                "//synthetic.invalid/share/photo.jpg",
                r"\Windows\System32\photo.jpg",
                "/etc/passwd.jpg",
                r"Z:\synthetic\photo.jpg",
                "photo.jpg:Zone.Identifier",
                "photo\x00.jpg",
                "../../outside.jpg",
                "../item-002/sibling.jpg",
                "CON.png",
                "nul.jpg",
                "COM1.webp",
                "LPT1.png",
                "COM\u00b9.png",
                "lpt\u00b3.jpg",
                "CONIN$.png",
                "conout$.jpg",
                "photo.svg",
                " page.jpg ",
            ]
            with mock.patch.object(Path, "resolve", side_effect=AssertionError("resolve must not be called")):
                for src in forbidden:
                    with self.subTest(src=src):
                        out = r.photo(src, item1, root)
                        self.assertNotIn("<img", out)

    def test_link_filter_and_html(self):
        item = {
            "listing": {"title": "<script>bad</script>"},
            "research": {"links": ["javascript:alert(1)", "https://example.com/item"]},
        }
        out = r.card(Path("item/item.json"), item, Path.cwd())
        self.assertNotIn("<script>", out)
        self.assertNotIn("javascript:", out)
        self.assertIn("https://example.com/item", out)
        self.assertIn('rel="noopener noreferrer"', out)

    def test_existing_review_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            old = root / "review.html"
            old.write_text("existing", encoding="utf-8")
            out = r.write_new_review(root, "new")
            self.assertNotEqual(out, old)
            self.assertEqual(old.read_text(encoding="utf-8"), "existing")
            self.assertEqual(out.read_text(encoding="utf-8"), "new")

    def test_existing_link_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "batch"
            root.mkdir()
            existing = Path(d) / "synthetic.txt"
            existing.write_text("unchanged", encoding="utf-8")
            try:
                (root / "review.html").symlink_to(existing)
            except OSError:
                self.skipTest("Symbolic link creation is not supported on this Windows account")
            out = r.write_new_review(root, "new")
            self.assertNotEqual(out, root / "review.html")
            self.assertEqual(existing.read_text(encoding="utf-8"), "unchanged")

    def test_invalid_item_types_and_bounds(self):
        invalid = [
            [],
            {"fields": []},
            {"photos": [2]},
            {"price_pln": "45"},
            {"price_pln": True},
            {"price_pln": -10},
            {"minimum_pln": -1},
            {"cost_pln": -5},
            {"price_pln": float("nan")},
            {"price_pln": float("inf")},
            {"revision": 0},
            {"revision": -2},
            {"revision": True},
            {"research": {"links": [None]}},
        ]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                r.validate_item(value)
        # Negative profit (selling below cost) is valid
        r.validate_item({"profit_pln": -15.5, "revision": 1})

    def test_money_formatting(self):
        self.assertEqual(r.money(None), "—")
        self.assertEqual(r.money(True), "—")
        self.assertEqual(r.money(45), "45 zł")
        self.assertEqual(r.money(45.5), "45,50 zł")
        self.assertEqual(r.money(1000000), "1 000 000 zł")
        self.assertEqual(r.money(-25.5), "-25,50 zł")

    def test_no_remote_images(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertNotIn("<img", r.photo("https://example.com/image.jpg", root, root))

    def test_safe_link_policy(self):
        self.assertFalse(r.allowed_link("javascript:alert(1)"))
        self.assertFalse(r.allowed_link("https://user@example.com/"))
        self.assertFalse(r.allowed_link(" https://example.com/"))
        self.assertFalse(r.allowed_link("https://example.com/a b"))
        self.assertFalse(r.allowed_link("https://example.com/\x7f"))
        self.assertTrue(r.allowed_link("https://example.com/item"))

    def test_exif_and_gps_readonly_warnings(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "batch"
            item = root / "item-001"
            item.mkdir(parents=True)

            clean_jpg = item / "clean.jpg"
            clean_jpg.write_bytes(_make_synthetic_jpeg(with_exif=False))
            out_clean = r.photo("clean.jpg", item, root)
            self.assertIn('src="item-001/clean.jpg"', out_clean)
            self.assertNotIn("meta-warn", out_clean)

            exif_bytes = _make_synthetic_jpeg(with_exif=True, with_gps=False)
            exif_jpg = item / "exif.jpg"
            exif_jpg.write_bytes(exif_bytes)
            out_exif = r.photo("exif.jpg", item, root)
            self.assertIn("EXIF metadata detected", out_exif)
            self.assertEqual(exif_jpg.read_bytes(), exif_bytes)

            gps_bytes = _make_synthetic_jpeg(with_exif=True, with_gps=True)
            gps_jpg = item / "gps.jpg"
            gps_jpg.write_bytes(gps_bytes)
            out_gps = r.photo("gps.jpg", item, root)
            self.assertIn("EXIF + GPS tag detected", out_gps)
            self.assertEqual(gps_jpg.read_bytes(), gps_bytes)

            png_meta = item / "meta.png"
            png_meta.write_bytes(_make_synthetic_png((b"tEXt", b"Software\x00Synthetic")))
            out_png = r.photo("meta.png", item, root)
            self.assertIn("Embedded metadata detected", out_png)

    def test_metadata_after_many_png_chunks_and_jpeg_iptc(self):
        with tempfile.TemporaryDirectory() as d:
            png = Path(d) / "large.png"
            base = _make_synthetic_png()
            idat = struct.pack(">I", 1) + b"IDAT" + b"x" + b"\x00" * 4
            exif = struct.pack(">I", 8) + b"eXIf" + b"II*\x00\x08\x00\x00\x00" + b"\x00" * 4
            png.write_bytes(base[:-12] + idat * 400 + exif + base[-12:])
            self.assertEqual(r.inspect_image_metadata(png), {"exif"})
            jpg = Path(d) / "iptc.jpg"
            for marker in (b"\xff\xed", b"\xff\xfe"):
                jpg.write_bytes(b"\xff\xd8" + marker + struct.pack(">H", 11) + b"synthetic" + b"\xff\xd9")
                self.assertEqual(r.inspect_image_metadata(jpg), {"meta"})

    def test_cli_demo_and_error_reporting(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "review_page.py"
        with tempfile.TemporaryDirectory() as d:
            bad_batch = Path(d) / "bad-batch"
            bad_item = bad_batch / "kurtka-broken"
            bad_item.mkdir(parents=True)
            (bad_item / "item.json").write_text('{"price_pln": -5}', encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(script), str(bad_batch)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(proc.returncode, 2)
            self.assertIn("kurtka-broken", proc.stderr)

    def test_cli_unencodable_text_leaves_no_file(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "review_page.py"
        with tempfile.TemporaryDirectory() as d:
            item = Path(d) / "item-001"
            item.mkdir()
            (item / "item.json").write_text('{"listing": {"title": "\\ud800"}}', encoding="utf-8")
            proc = subprocess.run([sys.executable, str(script), d], capture_output=True, check=False)
            self.assertEqual(proc.returncode, 2)
            self.assertIn(b"item-001", proc.stderr)
            self.assertNotIn(b"Traceback", proc.stderr)
            self.assertEqual(list(Path(d).glob("review*.html")), [])

    def test_cli_non_latin_batch_path_with_legacy_output_encoding(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "review_page.py"
        with tempfile.TemporaryDirectory() as d:
            batch = Path(d) / "\u041a\u0443\u0440\u0442\u043a\u0438"
            (batch / "item-001").mkdir(parents=True)
            (batch / "item-001" / "item.json").write_text("{}", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(script), str(batch)],
                capture_output=True, check=False, env={**os.environ, "PYTHONIOENCODING": "cp1252"},
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertIn(b"review.html", proc.stdout)
            self.assertTrue((batch / "review.html").is_file())


if __name__ == "__main__":
    unittest.main()
