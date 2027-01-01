import unittest
import tempfile
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import review_page as r

class ReviewTests(unittest.TestCase):
    def test_escape(self):
        self.assertEqual(r.esc("<script>"), "&lt;script&gt;")
    def test_outside_photo(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"batch"; root.mkdir()
            item=root/"item"; item.mkdir()
            other=Path(d)/"outside.jpg"; other.write_bytes(b"synthetic")
            output=r.photo(str(other), item, root)
            self.assertNotIn("<img", output)
            self.assertNotIn(str(other), output)
    def test_relative_photo(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"batch"; root.mkdir()
            item=root/"item"; item.mkdir()
            (item/"photo.jpg").write_bytes(b"synthetic")
            self.assertIn('src="item/photo.jpg"', r.photo("photo.jpg", item, root))
    def test_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"batch"; root.mkdir()
            item=root/"item"; item.mkdir()
            (Path(d)/"outside.jpg").write_bytes(b"synthetic")
            self.assertNotIn("<img", r.photo("../../outside.jpg", item, root))
    def test_link_filter_and_html(self):
        item={"listing":{"title":"<script>bad</script>"}, "research":{"links":["javascript:alert(1)","https://example.com/item"]}}
        out=r.card(Path("item/item.json"), item, Path.cwd())
        self.assertNotIn("<script>",out)
        self.assertNotIn("javascript:",out)
        self.assertIn("https://example.com/item",out)
    def test_existing_review_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            old=root/"review.html"
            old.write_text("existing", encoding="utf-8")
            out=r.write_new_review(root,"new")
            self.assertNotEqual(out,old)
            self.assertEqual(old.read_text(encoding="utf-8"),"existing")
            self.assertEqual(out.read_text(encoding="utf-8"),"new")
    def test_existing_link_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"batch"; root.mkdir()
            existing=Path(d)/"synthetic.txt"
            existing.write_text("unchanged", encoding="utf-8")
            try:
                (root/"review.html").symlink_to(existing)
            except OSError:
                self.skipTest("Symbolic link creation is not supported on this Windows account")
            out=r.write_new_review(root,"new")
            self.assertNotEqual(out,root/"review.html")
            self.assertEqual(existing.read_text(encoding="utf-8"),"unchanged")
    def test_invalid_item_types(self):
        for value in ([], {"fields": []}, {"photos": [2]}, {"price_pln": "45"}, {"research": {"links": [None]}}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                r.validate_item(value)
    def test_no_remote_images(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            self.assertNotIn("<img",r.photo("https://example.com/image.jpg",root,root))
    def test_safe_link_policy(self):
        self.assertFalse(r.allowed_link("javascript:alert(1)"))
        self.assertFalse(r.allowed_link("https://user@example.com/"))
        self.assertTrue(r.allowed_link("https://example.com/item"))
if __name__=="__main__":
    unittest.main()
