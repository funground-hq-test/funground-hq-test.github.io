import re
import tempfile
import unittest
from pathlib import Path

from add_learn_pages import GROUP, add, encode_sketch

MKDOCS = """site_name: x
nav:
  - Home: index.md
  - Learn:
    - learn/index.md
    - Guide:
        - guide/index.md
  # Play comes next
  - Play: play/index.md
"""
LESSON = """# Lesson one

![The ball](../images/ball.png "A ball")
![Gone](../images/gone.png)
<img src="../images/ball.png" width="20%">
<img src="../images/gone.png" width="20%">
Run `examples/01_falling_ball.py` and read [the next lesson](02_two.md#top).
See [the sketch](../../examples/01_falling_ball.py) and [the notes](../developer/Notes.md) and [the folder](../../examples/).
Link to [a site](https://example.com/x) and [here](#there).
Also `05_bridge.py` and `python examples/08_pinball.py`.

```
python examples/01_falling_ball.py
```
"""


def make_physics(root: Path) -> None:
    for name, text in {
        "docs/learn/README.md": "# Physics\n\n[One](01_one.md) [Glossary](glossary.md)\n",
        "docs/learn/01_one.md": LESSON,
        "docs/learn/02_two.md": "# Two\n",
        "docs/learn/glossary.md": "# Words\n",
        "docs/learn/ladder/README.md": "# Ladder\n\n[Back](../README.md)\n",
        "docs/learn/ladder/30_minutes.md": "# Thirty minutes\n",
        "docs/developer/Notes.md": "notes",
        "examples/01_falling_ball.py": "import funground as f\nf.run()\n",
        "examples/05_bridge.py": "print('bridge')\n",
        "examples/08_pinball.py": "print('pinball')\n",
    }.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    (root / "docs" / "images").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "images" / "ball.png").write_bytes(b"ball")
    (root / "docs" / "images" / "unused.png").write_bytes(b"unused")


class AddLearnPages(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        base = Path(self.folder.name)
        self.physics, self.docs, self.mkdocs = base / "physics", base / "docs", base / "mkdocs.yml"
        make_physics(self.physics)
        self.mkdocs.write_text(MKDOCS, encoding="utf-8")
        self.result = add(self.docs, self.mkdocs, {"physics": (self.physics, "v1")})
        self.page = (self.docs / "new" / "physics" / "01_one.md").read_text(encoding="utf-8")

    def test_pages_and_the_used_picture_are_copied(self):
        copied = self.docs / "new" / "physics"
        self.assertEqual(self.result.pages, {"physics": 6})
        self.assertTrue((copied / "index.md").is_file())
        self.assertTrue((copied / "ladder" / "index.md").is_file())
        self.assertEqual((copied / "images" / "ball.png").read_bytes(), b"ball")
        self.assertFalse((copied / "images" / "unused.png").exists())

    def test_links_between_copies_stay_relative_and_resolve(self):
        self.assertIn("[the next lesson](02_two.md#top)", self.page)
        self.assertIn("![The ball](images/ball.png \"A ball\")", self.page)
        self.assertIn('<img src="images/ball.png" width="20%">', self.page)
        ladder = (self.docs / "new" / "physics" / "ladder" / "index.md").read_text(encoding="utf-8")
        self.assertIn("[Back](../index.md)", ladder)
        for page in (self.docs / "new").rglob("*.md"):
            for target in re.findall(r"\]\(([^)\s]+)", page.read_text(encoding="utf-8")):
                if not target.startswith(("http", "#")):
                    self.assertTrue((page.parent / target.partition("#")[0]).exists(), f"{page}: {target}")

    def test_links_that_leave_go_to_github_at_the_ref(self):
        self.assertIn("(https://github.com/funground-hq/funground-physics/blob/v1/examples/01_falling_ball.py)", self.page)
        self.assertIn("(https://github.com/funground-hq/funground-physics/blob/v1/docs/developer/Notes.md)", self.page)
        self.assertIn("(https://github.com/funground-hq/funground-physics/tree/v1/examples)", self.page)
        self.assertIn("[a site](https://example.com/x) and [here](#there)", self.page)
        self.assertEqual(self.result.rewritten, 3)

    def test_missing_pictures_are_left_out_with_a_warning(self):
        self.assertNotIn("gone.png", self.page)
        self.assertEqual(sum("gone.png" in warning for warning in self.result.warnings), 2)

    def test_play_links_follow_a_link_or_a_mention_but_not_a_code_block(self):
        code = encode_sketch("import funground as f\nf.run()\n")
        play = f'<a href="../../../play/#code={code}">Open in Play</a>'
        self.assertIn(f"examples/01_falling_ball.py`" + f" ({play})", self.page)
        self.assertIn(f"01_falling_ball.py)" + f" ({play})", self.page)
        self.assertEqual(self.page.count("Open in Play"), 4)       # two for the falling ball, bridge, pinball
        self.assertEqual(self.result.play, 4)
        self.assertIn("```\npython examples/01_falling_ball.py\n```", self.page)

    def test_the_sketch_in_the_link_can_be_read_back(self):
        import base64
        import zlib
        text = "x = 'é'\n" * 50
        data = encode_sketch(text)
        self.assertEqual(zlib.decompress(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4)), -15).decode(), text)

    def test_the_menu_gets_the_group_at_the_end_of_learn(self):
        menu = self.mkdocs.read_text(encoding="utf-8")
        self.assertIn(f'    - "{GROUP}":\n        - "Physics":\n            - "Physics": "new/physics/index.md"\n', menu)
        self.assertIn('"Words": "new/physics/glossary.md"', menu)
        self.assertIn('            - "Ladder":\n                - "Ladder": "new/physics/ladder/index.md"\n', menu)
        self.assertLess(menu.index("guide/index.md"), menu.index(GROUP))
        self.assertLess(menu.index(GROUP), menu.index("# Play comes next"))
        self.assertLess(menu.index("new/physics/index.md"), menu.index("new/physics/01_one.md"))

    def test_a_missing_checkout_is_a_warning_and_the_menu_is_untouched(self):
        mkdocs = Path(self.folder.name) / "other.yml"
        mkdocs.write_text(MKDOCS, encoding="utf-8")
        result = add(self.docs, mkdocs, {"circuits": (Path(self.folder.name) / "nope", "v1")})
        self.assertEqual(len(result.warnings), 1)
        self.assertEqual(mkdocs.read_text(encoding="utf-8"), MKDOCS)

    def test_a_menu_without_learn_is_a_warning(self):
        mkdocs = Path(self.folder.name) / "other.yml"
        mkdocs.write_text("nav:\n  - Home: index.md\n", encoding="utf-8")
        result = add(self.docs, mkdocs, {"physics": (self.physics, "v1")})
        self.assertTrue(any("no Learn" in warning for warning in result.warnings))
        self.assertEqual(mkdocs.read_text(encoding="utf-8"), "nav:\n  - Home: index.md\n")

    def test_every_solids_example_gets_open_in_play(self):
        solids = Path(self.folder.name) / "funground"
        for name, text in {"docs/solid/README.md": "# Solids\n\nTry [the tag](../../examples/make/solid/name_tag.py).\n",
                           "examples/make/solid/name_tag.py": "from funground import solid\n"}.items():
            (solids / name).parent.mkdir(parents=True, exist_ok=True)
            (solids / name).write_text(text, encoding="utf-8")
        result = add(self.docs, self.mkdocs, {"solids": (solids, "v2")})
        page = (self.docs / "new" / "solids" / "index.md").read_text(encoding="utf-8")
        code = encode_sketch("from funground import solid\n")
        self.assertIn(f'#code={code}">Open in Play', page)
        self.assertEqual(result.play, 1)


if __name__ == "__main__":
    unittest.main()
