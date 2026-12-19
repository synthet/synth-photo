"""Compare fixed-corpus scorer runs. Exit 0 for parity, 1 for drift, 2 for invalid evidence."""

import argparse
import json
import math
import statistics
import sys
from pathlib import Path

PROVENANCE = ("manifest", "profile", "model", "preprocessing")


def _number(x):
    return type(x) in (float, int) and math.isfinite(x)


def _index(run):
    for field in PROVENANCE:
        if not isinstance(run.get(field), str) or not run[field].strip():
            raise ValueError(f"Missing {field}")
    indexed = {}
    for row in run["rows"]:
        key = row["id"]
        if not isinstance(key, str) or not key or key in indexed:
            raise ValueError("Invalid or duplicate sample ID")
        if not row["scores"] or not all(
            v is None or _number(v) for v in row["scores"].values()
        ):
            raise ValueError(f"Bad scores for {key}")
        if row["rating"] is not None and (
            type(row["rating"]) is not int or not -1 <= row["rating"] <= 5
        ):
            raise ValueError(f"Bad rating for {key}")
        if row["label"] is not None and not isinstance(row["label"], str):
            raise ValueError(f"Bad label for {key}")
        indexed[key] = row
    if not indexed:
        raise ValueError("Empty reference set")
    return indexed


def compare(reference, candidate, tolerance):
    before, after = _index(reference), _index(candidate)
    if before.keys() != after.keys() or any(
        reference[k] != candidate[k] for k in ("manifest", "profile")
    ):
        raise ValueError("Different sample sets or profiles")
    failures, maxima, compared, not_checked = [], {}, {}, {}
    for key, a in before.items():
        b = after[key]
        if a["scores"].keys() != b["scores"].keys():
            raise ValueError(f"Different score columns for {key}")
        for field in ("rating", "label"):
            if a[field] != b[field]:
                failures.append([key, field, a[field], b[field]])
        for name, x in a["scores"].items():
            y = b["scores"][name]
            limit = tolerance.get(name)
            if not _number(limit) or limit < 0:
                raise ValueError(f"Invalid tolerance for {name}")
            maxima.setdefault(name, 0.0)
            if x is None and y is None:
                not_checked[name] = not_checked.get(name, 0) + 1
                continue
            compared[name] = compared.get(name, 0) + 1
            if x is None or y is None:
                failures.append([key, name, x, y])
                continue
            delta = abs(y - x)
            maxima[name] = max(maxima[name], delta)
            if delta > limit:
                failures.append([key, name, x, y])
    unmeasured = sorted(set(maxima) - set(compared))
    if unmeasured:
        raise ValueError(f"No compared values for {', '.join(unmeasured)}")
    return {
        "passed": not failures,
        "count": len(before),
        "not_checked": not_checked,
        "drift": failures,
        "maxima": maxima,
        "models": [reference["model"], candidate["model"]],
        "preprocessing": [reference["preprocessing"], candidate["preprocessing"]],
    }


def calibrate(runs, floor):
    """Limit per metric = max(3 x worst per-sample run-to-run stdev, floor)."""
    if len(runs) < 2:
        raise ValueError("Need at least two independent runs of the same model")
    if not _number(floor) or floor < 0:
        raise ValueError("Invalid floor")
    if any(run.get(k) != runs[0].get(k) for run in runs for k in PROVENANCE):
        raise ValueError(
            "Calibration must use one manifest, profile, model and preprocessing"
        )
    for i, a in enumerate(runs):
        for b in runs[i + 1 :]:
            result = compare(a, b, {k: sys.float_info.max for k in _columns(a)})
            if result["drift"]:
                raise ValueError(
                    "Unstable discrete outputs or measurement availability"
                )
    indexed = [_index(run) for run in runs]
    worst = {k: 0.0 for k in _columns(runs[0])}
    for key, row in indexed[0].items():
        for name, value in row["scores"].items():
            if value is not None:
                spread = statistics.stdev(rows[key]["scores"][name] for rows in indexed)
                worst[name] = max(worst[name], spread)
    return {
        "provenance": dict(
            {k: runs[0][k] for k in PROVENANCE},
            runs=len(runs),
            rule="max(3 x worst per-sample stdev, floor)",
            floor=floor,
        ),
        "limits": {k: max(3 * v, floor) for k, v in worst.items()},
        "worst_stdev": worst,
    }


def _columns(run):
    return {k for row in _index(run).values() for k in row["scores"]}


def check(reference, candidate, tolerances):
    """Compare a candidate with a reference run under calibrated tolerances."""
    source = tolerances["provenance"]
    if any(source[k] != reference[k] for k in PROVENANCE):
        raise ValueError(
            "Tolerances were calibrated on a different manifest, profile, model or preprocessing"
        )
    result = compare(reference, candidate, tolerances["limits"])
    result["tolerances"] = source
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("calibrate", "check"))
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument(
        "--floor",
        type=float,
        help="calibrate: smallest limit per metric, at the metric's reporting precision",
    )
    args = parser.parse_args()
    try:
        inputs = [json.loads(p.read_text(encoding="utf-8-sig")) for p in args.files]
        if args.mode == "calibrate":
            if args.floor is None:
                raise ValueError("calibrate needs --floor")
            print(json.dumps(calibrate(inputs, args.floor), sort_keys=True))
            return 0
        if len(inputs) != 3:
            raise ValueError("check needs reference, candidate and tolerances files")
        result = check(*inputs)
        print(json.dumps(result, sort_keys=True))
        return int(not result["passed"])
    except (OSError, KeyError, ValueError, AttributeError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    raise SystemExit(main())
