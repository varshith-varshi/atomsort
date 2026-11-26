"""Target geometries for v4: rectangles, zoned layouts, arbitrary masks."""
from __future__ import annotations
import numpy as np


def centered_rect(n, m, h, w):
    t = np.zeros((n, m), bool)
    r0, c0 = (n - h) // 2, (m - w) // 2
    t[r0:r0 + h, c0:c0 + w] = True
    return t


def rect(n, m, r0, c0, h, w):
    t = np.zeros((n, m), bool)
    t[r0:r0 + h, c0:c0 + w] = True
    return t


def zones(n, m, rects):
    """Zoned layout: union of rectangles [(r0, c0, h, w), ...] (e.g. a compute zone + a storage zone)."""
    t = np.zeros((n, m), bool)
    for r0, c0, h, w in rects:
        t[r0:r0 + h, c0:c0 + w] = True
    return t


def ring(n, m, outer, inner):
    return centered_rect(n, m, outer, outer) & ~centered_rect(n, m, inner, inner)


def checkerboard(n, m, h, w):
    t = centered_rect(n, m, h, w)
    rr, cc = np.indices((n, m))
    return t & ((rr + cc) % 2 == 0)


def from_ascii(s):
    """'#' or 'X' or '1' = target site, anything else = not."""
    rows = [r for r in s.strip("\n").split("\n")]
    w = max(len(r) for r in rows)
    return np.array([[ch in "#X1" for ch in r.ljust(w)] for r in rows], bool)


def _fit(n, m, r0, c0, h, w, spec):
    if h <= 0 or w <= 0 or r0 < 0 or c0 < 0 or r0 + h > n or c0 + w > m:
        raise ValueError(f"target spec {spec!r}: rectangle (r0={r0}, c0={c0}, h={h}, w={w}) does not fit "
                         f"in the {n}x{m} grid")


def parse_target(spec, shape):
    """CLI/API helper.  spec: 'center:H' | 'center:HxW' | 'rect:r0,c0,h,w' |
    'zones:r0,c0,h,w;r0,c0,h,w' | 'ring:OUTER,INNER' | 'checker:HxW' | path to .npy/.txt"""
    n, m = shape
    if isinstance(spec, np.ndarray):
        return spec.astype(bool)
    kind, _, arg = str(spec).partition(":")
    try:
        if kind in ("center", "checker"):
            h, _, w = arg.partition("x")
            h, w = int(h), int(w or h)
            _fit(n, m, (n - h) // 2, (m - w) // 2, h, w, spec)
            return centered_rect(n, m, h, w) if kind == "center" else checkerboard(n, m, h, w)
        if kind == "rect":
            r0, c0, h, w = map(int, arg.split(","))
            _fit(n, m, r0, c0, h, w, spec)
            return rect(n, m, r0, c0, h, w)
        if kind == "zones":
            zs = [tuple(map(int, z.split(","))) for z in arg.split(";")]
            for z in zs:
                _fit(n, m, *z, spec)
            return zones(n, m, zs)
        if kind == "ring":
            o, i = map(int, arg.split(","))
            if not (0 <= i < o):
                raise ValueError(f"target spec {spec!r}: need 0 <= inner < outer")
            _fit(n, m, (n - o) // 2, (m - o) // 2, o, o, spec)
            return ring(n, m, o, i)
    except (ValueError, TypeError) as e:
        raise ValueError(f"bad target spec {spec!r}: {e}") from None
    import os
    if os.path.exists(str(spec)):
        if str(spec).endswith(".npy"):
            return np.load(spec).astype(bool)
        with open(spec) as f:
            return from_ascii(f.read())
    raise ValueError(f"unknown target spec {spec!r} (use center:H[xW], rect:r0,c0,h,w, zones:..., ring:O,I, "
                     f"checker:HxW, or a .npy / ASCII file)")
