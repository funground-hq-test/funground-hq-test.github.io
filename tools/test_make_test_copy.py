"""python -m unittest discover tools"""
import tempfile
import unittest
from pathlib import Path

from make_test_copy import SIGN_IN, make

PAGE = ('<html><head></head><body class="x"><a href="https://funground-hq.github.io/play/">Play</a>'
        '<a href="https://github.com/funground-hq/funground-hq.github.io">code</a></body></html>')


class MakeTestCopy(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def write(self, name, text):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode())

    def read(self, name):
        return (self.folder / name).read_bytes().decode()

    def website(self):
        self.write("index.html", PAGE)
        self.write("play/play.js", 'const PREVIEW_URL = "https://funground-run.github.io/preview.html";\r\n')
        self.write("play/sketchbook.js", SIGN_IN + "  }\n")
        self.write("sitemap.xml", "<urlset/>")

    def test_website(self):
        self.website()
        make(self.folder, "website", {"commits": {}})
        page = self.read("index.html")
        self.assertIn('href="https://funground-hq-test.github.io/play/"', page)
        self.assertIn("https://github.com/funground-hq/funground-hq.github.io", page)
        self.assertIn('content="noindex"', page)
        self.assertIn("fg-test-strip", page)
        self.assertEqual(self.read("play/play.js"), 'const PREVIEW_URL = "https://funground-test-run.github.io/preview.html";\r\n')
        self.assertIn("does not work on the test site", self.read("play/sketchbook.js"))
        self.assertFalse((self.folder / "sitemap.xml").exists())

    def test_stops_when_play_has_no_runner_address(self):
        self.website()
        self.write("play/play.js", "nothing here")
        with self.assertRaises(SystemExit):
            make(self.folder, "website", {})

    def test_stops_when_sign_in_moved(self):
        self.website()
        self.write("play/sketchbook.js", "renamed")
        with self.assertRaises(SystemExit):
            make(self.folder, "website", {})

    def test_runner_has_no_strip(self):
        self.write("preview.html", PAGE)
        self.write("preview.js", 'editorOrigin: "https://funground-hq.github.io"')
        make(self.folder, "runner", {})
        self.assertIn("https://funground-hq-test.github.io", self.read("preview.js"))
        self.assertNotIn("fg-test-strip", self.read("preview.html"))


if __name__ == "__main__":
    unittest.main()
