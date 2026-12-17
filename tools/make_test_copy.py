"""Turns a built copy of a live funground site into the test copy. Standard library only.

    python make_test_copy.py <folder> --version <version.json> --part website|runner

It changes the built files in <folder>, never a repository:
- the two live addresses become the two test addresses (links to github.com are left alone);
- every page asks search engines to leave it out, and the sitemap goes;
- website: every page gets a "Test site" strip, and Play's GitHub sign-in says it does not work here;
- version.json, the commits the copy was built from, is added.
It stops with an error when something it should change is not there, so a change on live is noticed, not missed.
"""
import argparse
import json
from pathlib import Path

ADDRESSES = {
    "https://funground-hq.github.io": "https://funground-hq-test.github.io",
    "https://funground-run.github.io": "https://funground-test-run.github.io",
}
TEXT = {".html", ".js", ".css", ".json", ".xml", ".md", ".txt"}
# Files that must name a live address before the change: the ones that join Play to its runner.
MUST_CHANGE = {"website": ["play/play.js"], "runner": ["preview.js"]}

NOINDEX = '<meta name="robots" content="noindex">'
STRIP = """
<style>
#fg-test-strip { background: #ffd84d; color: #1b1b1b; font: 13px/1.4 sans-serif; padding: 4px 10px; text-align: center; }
#fg-test-strip a { color: inherit; }
#fg-test-short { display: none; }
/* On a phone Play covers the whole screen, so there the strip is a small label on top of it that lets taps through. */
body:has(.fg-phone) #fg-test-strip { position: fixed; z-index: 2147483647; top: 0; left: 50%; transform: translateX(-50%);
  padding: 0 8px; border-radius: 0 0 6px 6px; font-size: 11px; white-space: nowrap; pointer-events: none; }
body:has(.fg-phone) #fg-test-strip .fg-test-more { display: none; }
body:has(.fg-phone) #fg-test-short { display: inline; }
</style>
<div id="fg-test-strip"><strong>Test site</strong> <span id="fg-test-short"></span><span class="fg-test-more"><a href="/new/">New things we're making</a> · <span id="fg-test-version"></span> · <a href="https://funground-hq.github.io/">Go to the real site</a></span></div>
<script>
(function () {
  if (new URLSearchParams(location.search).get("embed") === "1") { document.getElementById("fg-test-strip").remove(); return; }
  function read(url) { return fetch(url, { cache: "no-store" }).then(function (r) { return r.json(); }).catch(function () { return {}; }); }
  Promise.all([read("/version.json"), read("https://funground-test-run.github.io/version.json")]).then(function (both) {
    var commits = Object.assign({}, both[1].commits, both[0].commits);
    if (commits.funground) document.getElementById("fg-test-short").textContent = commits.funground.commit.slice(0, 7) + " ";
    document.getElementById("fg-test-version").textContent = Object.keys(commits).map(function (name) {
      return name + " " + commits[name].ref + "@" + commits[name].commit.slice(0, 7);
    }).join(" · ");
  });
})();
</script>
"""
SIGN_IN = "async function startSignIn() {\n"
NO_SIGN_IN = SIGN_IN + '    hooks.say("Signing in to GitHub does not work on the test site.");\n    return;\n'


def once(text: str, old: str, new: str, where: str) -> str:
    if text.count(old) != 1:
        raise SystemExit(f"{where}: expected {old.strip()!r} once, found it {text.count(old)} times")
    return text.replace(old, new)


def after_body_tag(text: str, extra: str, where: str) -> str:
    start = text.find("<body")
    end = text.find(">", start)
    if start < 0 or end < 0:
        raise SystemExit(f"{where}: no <body>")
    return text[: end + 1] + extra + text[end + 1 :]


def make(folder: Path, part: str, version: dict) -> int:
    changed = set()
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix not in TEXT:
            continue
        name = path.relative_to(folder).as_posix()
        before = path.read_bytes().decode("utf-8")      # bytes, so the line endings stay as they are
        text = before
        for live, test in ADDRESSES.items():
            text = text.replace(live, test)
        if text != before:
            changed.add(name)
        if path.suffix == ".html":
            text = once(text, "<head>", "<head>" + NOINDEX, name)
            if part == "website":
                text = after_body_tag(text, STRIP, name)
        if name == "play/sketchbook.js":
            text = once(text, SIGN_IN, NO_SIGN_IN, name)
        if text != before:
            path.write_bytes(text.encode("utf-8"))
    for name in MUST_CHANGE[part]:
        if name not in changed:
            raise SystemExit(f"{name}: no live address found in it, so test Play would not reach the test runner")
    if part == "website" and not (folder / "play/sketchbook.js").is_file():
        raise SystemExit("play/sketchbook.js is missing, so sign-in was not turned off")
    for name in ("sitemap.xml", "sitemap.xml.gz"):
        (folder / name).unlink(missing_ok=True)
    (folder / ".nojekyll").touch()
    (folder / "version.json").write_text(json.dumps(version, indent=1) + "\n", encoding="utf-8")
    return len(changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--version", type=Path, required=True)
    parser.add_argument("--part", choices=sorted(MUST_CHANGE), required=True)
    args = parser.parse_args()
    count = make(args.folder, args.part, json.loads(args.version.read_text(encoding="utf-8")))
    print(f"test copy made: {count} files had a live address")
