import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rubric_change_report import compare, index, read_rubric


ROOT = Path(__file__).parent


def rubric(*rows):
    return {"version": 1, "criteria": list(rows)}


def criterion(key, points, **changes):
    return {"id": key, "title": key.upper(), "points": points, **changes}


class RubricTests(unittest.TestCase):
    def test_reordering_is_ignored(self):
        a, b = criterion("a", 3), criterion("b", 2)
        self.assertEqual(compare(rubric(a, b), rubric(b, a))["changes"], [])

    def test_reweight_detects_unchanged_points_with_new_share(self):
        before = rubric(criterion("a", 1), criterion("b", 2))
        after = rubric(criterion("a", 1), criterion("b", 3))
        changes = compare(before, after)["changes"]
        self.assertEqual(changes[0], {"id": "a", "change": "share_of_total", "before": "1/3",
                                      "after": "1/4", "scoring": True})

    def test_wording_change_retains_id(self):
        a = criterion("a", 4)
        report = compare(rubric(a), rubric(dict(a, title="Renamed", description="More detail")))
        self.assertEqual([x["change"] for x in report["changes"]], ["title", "description"])
        self.assertFalse(any(x["scoring"] for x in report["changes"]))

    def test_added_removed_and_mandatory(self):
        a, b, c = criterion("a", 1), criterion("b", 1), criterion("c", 1)
        changes = compare(rubric(a, b), rubric(dict(a, required=True), c))["changes"]
        self.assertEqual([v["change"] for v in changes], ["required", "removed", "added"])

    def test_duplicate_and_empty_ids(self):
        for doc in (rubric(criterion("a", 2), criterion("a", 3)), rubric(criterion(" ", 2))):
            with self.subTest(doc=doc), self.assertRaises(ValueError):
                index(doc)

    def test_zero_point_criterion_allowed_in_positive_total(self):
        self.assertIn("gate", index(rubric(criterion("a", 1), criterion("gate", 0, required=True))))

    def test_invalid_schema(self):
        for row in (criterion("a", True), criterion("a", -1), criterion("a", 1.5),
                    criterion("a", 0), criterion("a", 1, required="yes"), criterion("a", 2, weight=5)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                index(rubric(row))

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp) / "r.json"
            p.write_text('{"criteria":[],"criteria":[]}', encoding="utf-8")
            with self.assertRaises(ValueError):
                read_rubric(p)

    def test_cli_gates(self):
        with tempfile.TemporaryDirectory() as temp:
            old, new = Path(temp) / "old.json", Path(temp) / "new.json"
            old.write_text(json.dumps(rubric(criterion("q", 2))), encoding="utf-8")
            new.write_text(json.dumps(rubric(criterion("q", 2, title="Revised"))), encoding="utf-8")
            args = [sys.executable, str(ROOT / "rubric_change_report.py"), str(old), str(new)]
            for mode, expected in (("never", 0), ("scoring", 0), ("any", 1)):
                result = subprocess.run(args + ["--fail-on", mode, "--json"], capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertEqual(json.loads(result.stdout)["changes"][0]["id"], "q")
            new.write_text("[]", encoding="utf-8")
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
