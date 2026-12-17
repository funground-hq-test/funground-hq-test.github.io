"""Puts the page "New things we're making" (new/index.md) into the website before it is built, with the pictures it names.

    python add_new_page.py <page.md> <the website's docs folder> solids=<folder> circuits=<folder> physics=<folder>

The page names a picture as ![what it shows](solids/phone_stand.png "caption"); it is copied from the folder given for `solids`. These
parts are still changing, so a picture that is gone is left out with a warning, and the test site is still built.
"""
import html
import re
import shutil
import sys
from pathlib import Path

PICTURE = re.compile(r'^!\[(?P<alt>[^\]]*)\]\((?P<part>\w+)/(?P<name>[\w.-]+) "(?P<caption>[^"]*)"\)\n', re.M)


def add(page: Path, docs: Path, folders: dict[str, Path]) -> list[str]:
    """Write <docs>/new/index.md and its pictures; the pictures that were not found."""
    missing = []

    def picture(found: re.Match) -> str:
        part, name = found["part"], found["name"]
        source = folders[part] / name
        if not source.is_file():
            missing.append(f"{part}/{name}")
            return ""
        target = docs / "new" / part / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        return (f'<figure><img src="{part}/{name}" alt="{html.escape(found["alt"])}" loading="lazy">'
                f'<figcaption>{html.escape(found["caption"])}</figcaption></figure>\n')

    text = PICTURE.sub(picture, page.read_text(encoding="utf-8"))
    (docs / "new").mkdir(parents=True, exist_ok=True)
    (docs / "new" / "index.md").write_text(text, encoding="utf-8", newline="\n")
    return missing


if __name__ == "__main__":
    given = dict(part.split("=", 1) for part in sys.argv[3:])
    for name in add(Path(sys.argv[1]), Path(sys.argv[2]), {part: Path(folder) for part, folder in given.items()}):
        print(f"::warning::New things: the picture {name} is gone, so the page leaves it out")
