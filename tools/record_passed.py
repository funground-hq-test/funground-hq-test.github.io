"""Adds the set of commits a test build showed to the list of sets that passed, one JSON object on each line.

    python record_passed.py <passed.jsonl> <the site's version.json> <the runner's commit> <address of the check>

A set that is there already is not added again.
"""
import json
import sys
from pathlib import Path

PARTS = ("funground", "web", "site", "run")


def record(passed: Path, version: dict, run_commit: str, check: str) -> bool:
    entry = {name: version["commits"][name]["commit"] for name in PARTS[:3]} | {"run": run_commit}
    lines = passed.read_text(encoding="utf-8").splitlines()
    if any(all(old[name] == entry[name] for name in PARTS) for old in map(json.loads, lines)):
        return False
    entry |= {"built": version["built"], "check": check}
    passed.write_text("".join(f"{line}\n" for line in [*lines, json.dumps(entry)]), encoding="utf-8", newline="\n")
    return True


if __name__ == "__main__":
    added = record(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), sys.argv[3], sys.argv[4])
    print("added" if added else "there already")
