import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from record_passed import record


def version(site="c" * 40):
    commits = {"funground": "a" * 40, "web": "b" * 40, "site": site}
    return {"built": "2026-12-17T13:00:00Z", "commits": {name: {"ref": "main", "commit": commit} for name, commit in commits.items()}}


class RecordPassed(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.list = Path(folder.name) / "passed.jsonl"
        self.list.write_text("", encoding="utf-8")

    def test_a_set_is_added_once(self):
        self.assertTrue(record(self.list, version(), "d" * 40, "check 1"))
        self.assertFalse(record(self.list, version(), "d" * 40, "check 2"))
        entry, = map(json.loads, self.list.read_text(encoding="utf-8").splitlines())
        self.assertEqual((entry["funground"], entry["run"], entry["check"]), ("a" * 40, "d" * 40, "check 1"))

    def test_a_change_to_any_part_is_a_new_set_at_the_end(self):
        record(self.list, version(), "d" * 40, "check 1")
        self.assertTrue(record(self.list, version(), "e" * 40, "check 2"))
        self.assertTrue(record(self.list, version(site="f" * 40), "e" * 40, "check 3"))
        self.assertEqual([json.loads(line)["check"] for line in self.list.read_text(encoding="utf-8").splitlines()], ["check 1", "check 2", "check 3"])


if __name__ == "__main__":
    unittest.main()
