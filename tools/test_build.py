import json, tempfile, unittest
from pathlib import Path
import build as b

PAGE = "---\ntitle: A\nserver: survival\nsummary: s\ntags: [x, y]\nfacts:\n  - Health: 5\n---\nSee [[items/b|the B]] and [[items/none]].\n<!-- secret note -->\n"


class T(unittest.TestCase):
    def make(self, pages):
        root = Path(tempfile.mkdtemp())
        for name, text in pages.items():
            (root / "pages" / name).parent.mkdir(parents=True, exist_ok=True)
            (root / "pages" / name).write_text(text, "utf-8")
        return root

    def test_links_hidden_comments(self):
        root = self.make({"items/a.md": PAGE,
                          "items/b.md": "---\ntitle: B\nserver: oneblock\nsummary: s\nhidden: true\n---\nx\n"})
        self.assertEqual(b.build(root), 0)
        d = json.loads((root / "dist/wiki.json").read_text("utf-8"))
        self.assertEqual([p["id"] for p in d["pages"]], ["items/a"])
        self.assertEqual(d["bodies"]["items/a"], "See the B and None.")
        self.assertEqual(d["pages"][0]["facts"], ["Health: 5"])

    def test_bad_page_fails(self):
        for bad in ["no front matter", "---\ntitle: A\n---\n", PAGE.replace("survival", "moon"),
                    PAGE + "![x](https://evil.example/a.png)\n"]:
            self.assertEqual(b.build(self.make({"items/a.md": bad}), write=False), 1, bad)


if __name__ == "__main__":
    unittest.main()
