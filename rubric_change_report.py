"""Compare two point-based assessment rubrics by stable criterion ID."""

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path


FIELDS = {"id", "title", "description", "points", "required"}


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_rubric(path):
    with Path(path).open(encoding="utf-8-sig") as source:
        return json.load(source, object_pairs_hook=unique_keys)


def index(rubric):
    if (not isinstance(rubric, dict) or set(rubric) != {"version", "criteria"}
            or type(rubric["version"]) is not int or rubric["version"] != 1):
        raise ValueError("expected a version 1 rubric with a criteria array")
    rows = rubric["criteria"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("criteria must be a nonempty array")
    result = {}
    for n, item in enumerate(rows):
        if not isinstance(item, dict) or set(item) - FIELDS:
            raise ValueError(f"criterion {n + 1}: invalid or unknown fields")
        key, title = item.get("id"), item.get("title")
        if not isinstance(key, str) or not key.strip() or key.strip() != key:
            raise ValueError(f"criterion {n + 1}: expected a stable, nonblank ID")
        if key in result:
            raise ValueError(f"duplicate criterion ID: {key}")
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f"{key}: missing title")
        if type(item.get("points")) is not int or item["points"] < 0:
            raise ValueError(f"{key}: points must be a nonnegative whole number")
        required, description = item.get("required", False), item.get("description", "")
        if type(required) is not bool or not isinstance(description, str):
            raise ValueError(f"{key}: invalid required flag or description")
        result[key] = {"title": title, "points": item["points"],
                       "required": required, "description": description}
    if not any(row["points"] for row in result.values()):
        raise ValueError("rubric must have at least one available point")
    return result


def compare(before, after):
    old, new = index(before), index(after)
    old_total = sum(row["points"] for row in old.values())
    new_total = sum(row["points"] for row in new.values())
    changes = []
    for key in sorted(old.keys() | new.keys()):
        if key not in new or key not in old:
            added = key in new
            changes.append({"id": key, "change": "added" if added else "removed",
                            "before": old.get(key), "after": new.get(key), "scoring": True})
            continue
        for field in ("points", "required", "title", "description"):
            left, right = old[key][field], new[key][field]
            if left != right:
                changes.append({"id": key, "change": field, "before": left, "after": right,
                                "scoring": field in {"points", "required"}})
        left = Fraction(old[key]["points"], old_total)
        right = Fraction(new[key]["points"], new_total)
        if left != right:
            changes.append({"id": key, "change": "share_of_total", "before": str(left),
                            "after": str(right), "scoring": True})
    return {"before_total": old_total, "after_total": new_total, "changes": changes}


def display(change, value):
    if change == "share_of_total":
        return f"{float(Fraction(value)):.2%} ({value})"
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--fail-on", choices=["never", "scoring", "any"], default="never",
                        help="return exit code 1 when matching differences are present")
    args = parser.parse_args(argv)
    try:
        report = compare(read_rubric(args.before), read_rubric(args.after))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Input error: {exc}\n")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"Total points: {report['before_total']} -> {report['after_total']}")
        for item in report["changes"]:
            kind = item["change"]
            print(f"{item['id']} [{kind}]: {display(kind, item['before'])} -> {display(kind, item['after'])}")
        print(f"{len(report['changes'])} change(s)")
    if args.fail_on == "scoring":
        return int(any(item["scoring"] for item in report["changes"]))
    return int(args.fail_on == "any" and bool(report["changes"]))


if __name__ == "__main__":
    sys.exit(main())
