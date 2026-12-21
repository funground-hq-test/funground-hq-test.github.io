"""Puts the learner pages of solids, physics and circuits into the website before it is built (S-507, learning content for
solids, physics and circuits on the test site).

    python add_learn_pages.py <the website's docs folder> <the website's mkdocs.yml> \
        --solids <funground checkout> <ref> --physics <checkout> <ref> --circuits <checkout> <ref>

The pages are copied as they are to docs/new/solids/, docs/new/physics/ and docs/new/circuits/, which only the test site has.
Then one group, "New: solids, physics, circuits", is added to the Learn menu of the copy of mkdocs.yml that is being built.
Nothing is written to a checkout: give it the copies the workflow made.

* A link to a page that was copied becomes a link between the copies. A picture the pages use is copied too.
* Any other link (a sketch, a developer note, a folder) becomes a link to that file on GitHub, at the ref that is shown.
  assemble.py of the website does the same for the guide, but it only knows funground's folders, so its idea is copied
  here, not imported.
* The sketches Play can run (every solids example, since S-451; physics' 01_falling_ball, 05_bridge and 08_pinball;
  circuits' 04_night_light) get an "Open in Play" link wherever a page names them. Play opens a shared sketch from #code=<the sketch, deflated, in base64url>, so the sketch is carried
  in the link. Play's own examples come from funground only, so ?example= cannot name these.
* A page or picture that is gone is left out with a warning, and the build goes on.

Standard library only, Python 3.11 or newer.
"""
from __future__ import annotations

import argparse
import base64
import json
import posixpath
import re
import shutil
import sys
import zlib
from dataclasses import dataclass, field
from pathlib import Path

GROUP = "New: solids, physics, circuits"
PICTURES = (".png", ".gif", ".jpg", ".jpeg", ".svg")
# module: (title, GitHub repository, [(folder in the checkout, folder inside new/<module>/)], the sketches Play runs)
MODULES = {
    "solids": ("Solids", "funground-hq/funground", [("docs/solid", "")], ("examples/make/solid/*.py",)),
    "physics": ("Physics", "funground-hq/funground-physics", [("docs/learn", ""), ("docs/images", "images")],
                ("examples/01_falling_ball.py", "examples/05_bridge.py", "examples/08_pinball.py")),
    "circuits": ("Circuits", "funground-hq/funground-circuits",
                 [("docs/learn", ""), ("docs/reference", "reference"), ("docs/images", "images")],
                 ("examples/04_night_light.py",)),
}

HAS_SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
TOKEN = re.compile(r"(?P<link>(?P<bang>!?)\[(?P<text>[^\]]*)\]\((?P<target>[^)\s]+)(?P<rest>[^)]*)\))"
                   r"|(?P<code>`[^`]+`)|(?P<img><img\b[^>]*>)")
IMG_SRC = re.compile(r'src="([^"]*)"')


@dataclass
class Result:
    pages: dict[str, int] = field(default_factory=dict)      # module: pages copied
    rewritten: int = 0                                        # links that now point at GitHub
    play: int = 0                                             # "Open in Play" links added
    warnings: list[str] = field(default_factory=list)


def title_of(path: Path) -> str:
    """The page's first # heading, as plain text; the file name if it has none."""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            return re.sub(r"[`*]", "", line[2:]).strip()
    return path.stem.replace("_", " ")


def plan_pages(root: Path, areas: list[tuple[str, str]]) -> dict[str, str]:
    """{page in the checkout: its place inside new/<module>/} for every .md file; a README becomes index.md."""
    pages = {}
    for folder, target in areas:
        for file in sorted((root / folder).rglob("*.md")):
            relative = file.relative_to(root / folder).as_posix()
            place = posixpath.join(target, relative)
            if file.name == "README.md":
                place = posixpath.join(posixpath.dirname(place), "index.md")
            pages[f"{folder}/{relative}"] = place
    return pages


def picture_places(root: Path, areas: list[tuple[str, str]]) -> dict[str, str]:
    """{picture in the checkout: its place inside new/<module>/} for every picture the areas hold."""
    found = {}
    for folder, target in areas:
        for file in sorted((root / folder).rglob("*")):
            if file.suffix.lower() in PICTURES:
                found[f"{folder}/{file.relative_to(root / folder).as_posix()}"] = posixpath.join(
                    target, file.relative_to(root / folder).as_posix())
    return found


def encode_sketch(text: str) -> str:
    """The sketch as Play reads #code=: deflate (raw), then base64url without the = at the end."""
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)
    data = packer.compress(text.encode("utf-8")) + packer.flush()
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


class Module:
    """One module being copied: what to copy, and the links of its pages."""

    def __init__(self, name: str, root: Path, ref: str, docs: Path, result: Result):
        self.name, self.root, self.ref, self.docs, self.result = name, root, ref, docs, result
        self.title, self.repository, self.areas, patterns = MODULES[name]
        self.sketches = sorted(file.relative_to(root).as_posix() for pattern in patterns for file in root.glob(pattern))
        self.pages = plan_pages(root, self.areas)
        self.pictures = picture_places(root, self.areas)
        self.used: set[str] = set()                                   # pictures to copy
        self.base = f"new/{name}"

    def shown_at(self, place: str) -> str:
        """The folder a page is shown at on the site (with directory URLs), from the docs folder."""
        full = posixpath.join(self.base, place)
        return posixpath.dirname(full) if posixpath.basename(full) == "index.md" else posixpath.splitext(full)[0]

    def play_link(self, sketch: str, place: str) -> str:
        path = self.root / sketch
        if not path.is_file():
            self.result.warnings.append(f"{self.name}: the sketch {sketch} is gone, so it has no Open in Play link")
            return ""
        self.result.play += 1
        play = posixpath.relpath("play", self.shown_at(place))
        return f' (<a href="{play}/#code={encode_sketch(path.read_text(encoding="utf-8"))}">Open in Play</a>)'

    def fix_target(self, target: str, source: str, place: str, picture: bool) -> str | None:
        """One link target of ``source``; None for a picture that is gone."""
        if HAS_SCHEME.match(target) or target.startswith("#"):
            return target
        path, hash_, anchor = target.partition("#")
        dest = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
        here = posixpath.dirname(place) or "."
        if dest in self.pages:
            return posixpath.relpath(self.pages[dest], here) + hash_ + anchor
        if dest in self.pictures:
            self.used.add(dest)
            return posixpath.relpath(self.pictures[dest], here) + hash_ + anchor
        if picture:
            self.result.warnings.append(f"{self.name}: the picture {dest} is gone, so {source} leaves it out")
            return None
        if dest.startswith(".."):
            self.result.warnings.append(f"{self.name}: {source} links to {target}, outside the checkout")
            return target
        kind = "tree" if (self.root / dest).is_dir() else "blob"
        if not (self.root / dest).exists():
            self.result.warnings.append(f"{self.name}: {source} links to {dest}, which is gone")
        self.result.rewritten += 1
        return f"https://github.com/{self.repository}/{kind}/{self.ref}/{dest}{hash_}{anchor}"

    def fix_line(self, line: str, source: str, place: str) -> str:
        def one(found: re.Match) -> str:
            if found["link"]:
                picture = bool(found["bang"])
                target = self.fix_target(found["target"], source, place, picture)
                if target is None:
                    return ""
                text = f'{found["bang"]}[{found["text"]}]({target}{found["rest"]})'
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(source), found["target"].partition("#")[0]))
                if not picture and dest in self.sketches and not HAS_SCHEME.match(found["target"]):
                    text += self.play_link(dest, place)
                return text
            if found["code"]:
                words = found["code"].strip("`").split()
                name = words[-1].rpartition("/")[2] if words else ""
                for sketch in self.sketches:
                    if name == posixpath.basename(sketch) and found["code"].count(".py") == 1:
                        return found["code"] + self.play_link(sketch, place)
                return found["code"]
            source_match = IMG_SRC.search(found["img"])
            if not source_match:
                return found["img"]
            target = self.fix_target(source_match.group(1), source, place, True)
            return "" if target is None else found["img"].replace(source_match.group(0), f'src="{target}"')
        return TOKEN.sub(one, line)

    def fix_markdown(self, text: str, source: str, place: str) -> str:
        lines, in_code = [], False
        for line in text.splitlines():
            if line.lstrip().startswith("```"):
                in_code = not in_code
            elif not in_code:
                line = self.fix_line(line, source, place)
            lines.append(line)
        return "\n".join(lines) + "\n"

    def copy(self) -> None:
        for source, place in self.pages.items():
            target = self.docs / self.base / place
            target.parent.mkdir(parents=True, exist_ok=True)
            text = (self.root / source).read_text(encoding="utf-8")
            target.write_text(self.fix_markdown(text, source, place), encoding="utf-8", newline="\n")
        for source in sorted(self.used):
            target = self.docs / self.base / self.pictures[source]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.root / source, target)
        self.result.pages[self.name] = len(self.pages)

    def nav(self) -> list[str]:
        """The module's menu lines (without the indent of the group), its README first, then the files, then the folders."""
        tree: dict = {}
        for source, place in self.pages.items():
            node = tree
            for part in place.split("/")[:-1]:
                node = node.setdefault(part, {})
            node[place.split("/")[-1]] = source
        return [f"- {json.dumps(self.title)}:"] + ["    " + line for line in self.nav_folder(tree, "")]

    def nav_folder(self, node: dict, folder: str) -> list[str]:
        files = sorted((name for name, value in node.items() if isinstance(value, str)),
                       key=lambda name: (name != "index.md", name))
        lines = []
        for name in files:
            title = title_of(self.root / node[name])
            lines.append(f"- {json.dumps(title)}: {json.dumps(posixpath.join(self.base, folder, name))}")
        for name in sorted(name for name, value in node.items() if isinstance(value, dict)):
            lines.append(f"- {json.dumps(name.replace('_', ' ').capitalize())}:")
            lines += ["    " + line for line in self.nav_folder(node[name], posixpath.join(folder, name))]
        return lines


def add_to_menu(mkdocs: Path, modules: list[Module]) -> str | None:
    """Add the group as the last item of Learn in ``mkdocs``; a warning if the menu has no Learn."""
    with open(mkdocs, encoding="utf-8", newline="") as file:      # keep the file's own line endings
        lines = file.read().splitlines(keepends=True)
    ending = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    start = next((i for i, line in enumerate(lines) if re.match(r"^  - Learn:\s*$", line)), None)
    if start is None:
        return "the menu has no Learn, so the new pages are not in it"
    end = next((i for i in range(start + 1, len(lines)) if re.match(r"^  - ", lines[i])), len(lines))
    while end > start + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith("#")):
        end -= 1                                                       # keep blank lines and comments after Learn where they are
    group = [f"    - {json.dumps(GROUP)}:{ending}"]
    for module in modules:
        group += ["        " + line + ending for line in module.nav()]
    lines[end:end] = group
    mkdocs.write_text("".join(lines), encoding="utf-8", newline="")
    return None


def add(docs: Path, mkdocs: Path, given: dict[str, tuple[Path, str]]) -> Result:
    """Copy the pages of each module in ``given`` ({name: (checkout, ref)}) and add them to the menu."""
    result = Result()
    modules = []
    for name in MODULES:
        if name not in given:
            continue
        root, ref = given[name]
        if not root.is_dir():
            result.warnings.append(f"{name}: there is no checkout at {root}, so its pages are left out")
            continue
        module = Module(name, root, ref, docs, result)
        if not module.pages:
            result.warnings.append(f"{name}: no pages found in {root}")
            continue
        module.copy()
        modules.append(module)
    if modules:
        warning = add_to_menu(mkdocs, modules)
        if warning:
            result.warnings.append(warning)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("docs", type=Path)
    parser.add_argument("mkdocs", type=Path)
    for name in MODULES:
        parser.add_argument(f"--{name}", nargs=2, metavar=("CHECKOUT", "REF"))
    args = parser.parse_args()
    chosen = {name: (Path(value[0]), value[1]) for name in MODULES if (value := getattr(args, name))}
    done = add(args.docs, args.mkdocs, chosen)
    for warning in done.warnings:
        print(f"::warning::Learn pages: {warning}")
    print(f"pages {done.pages}; {done.rewritten} links to GitHub; {done.play} Open in Play links", file=sys.stderr)
