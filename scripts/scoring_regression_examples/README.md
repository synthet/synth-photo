---
type: Reference
title: Scoring regression CLI examples
description: Synthetic run files for scripts/scoring_regression.py, used by its tests and the report's walkthrough.
resource: ../../scripts/scoring_regression_examples/README.md
tags: [scoring, regression, fixtures]
timestamp: 2026-12-15T00:00:00Z
okf_version: 0.1
---

# Scoring regression CLI examples

Synthetic values only: no real images, paths or decisions. Two samples, two metrics. `focus` is null for `frame-1` in every run, so it shows up under `not_checked`.

From `scripts/`:

```text
python scoring_regression.py calibrate scoring_regression_examples/repeat1.json scoring_regression_examples/repeat2.json scoring_regression_examples/repeat3.json --floor 0.001 > tolerances.json
python scoring_regression.py check scoring_regression_examples/repeat1.json scoring_regression_examples/holdout.json tolerances.json
python scoring_regression.py check scoring_regression_examples/repeat1.json scoring_regression_examples/candidate.json tolerances.json
```

In Windows PowerShell 5.1, `>` writes UTF-16 and the next `check` exits 2; use PowerShell 7, Git Bash, or `| Out-File -Encoding utf8 tolerances.json`.

A floor of 0 demands bit-exact repeats, so set it at the metric's reporting precision.

The hold-out exits 0 (parity). The candidate, with different weights, exits 1 because `eye` on `frame-1` moves by 0.08.
