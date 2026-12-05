# Rubric Change Report

Review what changed between two versions of a point-based assessment rubric. The report matches criteria by ID and shows point changes, mandatory flags, wording edits and each criterion's share of the total available points.

A change to one criterion can alter the weight of another. In the included example, Handover increases from four to six points. Evidence selection stays at six points, but its share falls from 60% to 50%. Both effects appear in the report.

## Try it

From the repository root, run with Python 3.10 or later.

```console
python rubric_change_report.py example-before.json example-after.json
python rubric_change_report.py example-before.json example-after.json --json
python rubric_change_report.py example-before.json example-after.json --fail-on scoring
```

The last example returns exit code 1 because the scoring structure changed.

## Describe a rubric

Use a JSON object with `"version": 1` and a `criteria` array. Each criterion needs a stable string `id`, a `title`, and nonnegative integer `points`. Optional fields are `required` (a boolean, default false) and `description` (a string, default empty). At least one criterion must carry points. A mandatory unscored step can carry zero.

Keep an ID when editing or renaming a criterion. Reordering rows has no effect. A changed ID appears as a removal and an addition. The report uses exact fractions for shares in JSON and prints percentages alongside them in text.

## Use during review

The default exit code is 0 after a successful comparison. Set `--fail-on any` to flag every edit, including wording. Set `--fail-on scoring` to flag changes to membership, points, relative weights or mandatory flags. Matching differences return 1. Invalid documents return 2. Wording can change the meaning of an assessment even when its scoring structure stays the same, so use the full report during moderation.

Install from a checkout with `python -m pip install .` for the `rubric-change-report` command. There are no runtime dependencies. Run `python -m unittest discover -v` to test changes. For a proposed new comparison, contribute a small fictional pair of rubrics and the result an assessor should see.

Released under the [MIT license](LICENSE).
