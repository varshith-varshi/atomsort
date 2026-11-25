"""Minimal table utilities (csv + numpy) so the project needs no pandas."""
from __future__ import annotations
import csv
import math
from collections import defaultdict
import numpy as np


def write_csv(path, rows):
    if not rows:
        return
    cols = list(rows[0].keys())
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _conv(v):
    if v in ("True", "False"):
        return v == "True"
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


def read_csv(path):
    with open(path) as f:
        return [{k: _conv(v) for k, v in r.items()} for r in csv.DictReader(f)]


def group_summary(rows, keys, skip=("seed", "chosen")):
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in keys)].append(r)
    out = []
    for gk, rs in groups.items():
        rec = dict(zip(keys, gk))
        rec["n_seeds"] = len(rs)
        for c in rs[0]:
            if c in keys or c in skip:
                continue
            vals = [r.get(c) for r in rs]
            vals = [float(v) for v in vals if isinstance(v, (int, float, bool, np.bool_)) and v != "" and v is not None]
            vals = [v for v in vals if not math.isnan(v)]
            if not vals:
                continue
            rec[c] = float(np.mean(vals))
            rec[c + "_std"] = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
        out.append(rec)
    out.sort(key=lambda r: tuple(r[k] for k in keys))
    return out
