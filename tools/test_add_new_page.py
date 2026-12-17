import tempfile
import unittest
from pathlib import Path

from add_new_page import PICTURE, add

PAGE = Path(__file__).resolve().parent.parent / "new" / "index.md"


class AddNewPage(unittest.TestCase):
    def test_pictures_are_copied_and_a_missing_one_is_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / "pictures").mkdir()
            (folder / "pictures" / "vase.png").write_bytes(b"vase")
            page = folder / "page.md"
            page.write_text('# New\n![A "tall" vase](solids/vase.png "Vase")\n![Gone](solids/gone.png "Gone")\nEnd\n', encoding="utf-8")
            self.assertEqual(add(page, folder / "docs", {"solids": folder / "pictures"}), ["solids/gone.png"])
            text = (folder / "docs" / "new" / "index.md").read_text(encoding="utf-8")
            self.assertIn('src="solids/vase.png" alt="A &quot;tall&quot; vase"', text)
            self.assertNotIn("one.png", text)
            self.assertEqual((folder / "docs" / "new" / "solids" / "vase.png").read_bytes(), b"vase")

    def test_every_picture_on_the_page_is_written_the_way_the_script_reads(self):
        text = PAGE.read_text(encoding="utf-8")
        found = list(PICTURE.finditer(text))
        self.assertEqual(len(found), text.count("!["))
        self.assertEqual({picture["part"] for picture in found}, {"solids", "circuits", "physics"})


if __name__ == "__main__":
    unittest.main()
