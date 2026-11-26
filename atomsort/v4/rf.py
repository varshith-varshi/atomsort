"""
Plan -> AOD RF tone schedule (DECISION_LOG V4-6).

Two crossed AODs: the ROW AOD's tones select grid rows (y), the COLUMN AOD's
tones select columns (x).  Site index s maps to frequency

    f(s) = f_center + (s - s_center) * pitch_um / um_per_MHz

(linear deflection; um_per_MHz and f_center come from the hardware profile and
MUST be calibrated on the machine -- the built-in values are assumptions).

Each move becomes one segment with three phases, absolute times in us:
    ramp-up   [t0, t0+t_pick]              tones at start frequencies, amplitude 0 -> 1
    transport [.., +t_move]                every tone sweeps f_start -> f_end with the
                                           bang-bang profile x(u) = 2u^2 (u<1/2),
                                           1-2(1-u)^2 (u>=1/2), u = time fraction
    ramp-down [.., +t_drop]                amplitude 1 -> 0 at end frequencies
All tones of a move share one time profile (so tone order/separation is
preserved throughout, as the legality checker assumes).

validate_schedule() re-derives the moves from the frequencies alone and replays
them through the frozen strict checker (model/legality.py), and checks the
frequency window, tone separation and timing.  Nothing here is hardware-
tested: it is a simulation-validated interchange format.
"""
from __future__ import annotations
import csv
import json
import math
import numpy as np

from ..model.move import Move
from ..model.legality import validate_plan

FORMAT_VERSION = "atomsort-rf/1"


def _f(s, s_c, pitch_um, um_per_MHz, fc):
    return fc + (s - s_c) * pitch_um / um_per_MHz


def plan_to_schedule(moves, shape, cfg, rf, t_start_us=0.0):
    n, m = shape
    pitch = cfg.spacing * 1e6
    upm, fc = rf["um_per_MHz"], rf["f_center_MHz"]
    rc, cc = (n - 1) / 2.0, (m - 1) / 2.0
    t = t_start_us
    segs = []
    for k, mv in enumerate(moves):
        t_move = 2 * math.sqrt(mv.dist_sites * cfg.spacing / cfg.a_max) * 1e6
        seg = dict(k=k, t0_us=round(t, 6), t_pick_us=cfg.t_pick * 1e6, t_move_us=round(t_move, 6),
                   t_drop_us=cfg.t_drop * 1e6, profile="bang-bang",
                   row_tones=[dict(site=int(r), f_start_MHz=_f(r, rc, pitch, upm, fc),
                                   f_end_MHz=_f(r + d, rc, pitch, upm, fc)) for r, d in zip(mv.rows, mv.dr)],
                   col_tones=[dict(site=int(c), f_start_MHz=_f(c, cc, pitch, upm, fc),
                                   f_end_MHz=_f(c + d, cc, pitch, upm, fc)) for c, d in zip(mv.cols, mv.dc)])
        t += cfg.t_pick * 1e6 + t_move + cfg.t_drop * 1e6
        segs.append(seg)
    return dict(format=FORMAT_VERSION, grid=[n, m], pitch_um=pitch, um_per_MHz=upm, f_center_MHz=fc,
                f_min_MHz=rf["f_min_MHz"], f_max_MHz=rf["f_max_MHz"], site_center=[rc, cc],
                total_time_us=round(t - t_start_us, 6), n_moves=len(segs), moves=segs,
                note="simulation-validated only; frequency calibration is machine-specific")


def tone_frequencies(seg, t_us):
    """Instantaneous (row_freqs, col_freqs, amplitude) of a segment at absolute time t_us."""
    t0, tp, tm, td = seg["t0_us"], seg["t_pick_us"], seg["t_move_us"], seg["t_drop_us"]
    if t_us < t0 + tp:
        u, amp = 0.0, max(0.0, (t_us - t0) / tp) if tp > 0 else 1.0
    elif t_us < t0 + tp + tm:
        u, amp = (t_us - t0 - tp) / tm, 1.0
    else:
        u, amp = 1.0, max(0.0, 1 - (t_us - t0 - tp - tm) / td) if td > 0 else 0.0
    x = 2 * u * u if u < 0.5 else 1 - 2 * (1 - u) ** 2
    rf_ = [a["f_start_MHz"] + x * (a["f_end_MHz"] - a["f_start_MHz"]) for a in seg["row_tones"]]
    cf_ = [a["f_start_MHz"] + x * (a["f_end_MHz"] - a["f_start_MHz"]) for a in seg["col_tones"]]
    return rf_, cf_, amp


def schedule_to_moves(sched):
    """Inverse map: frequencies -> lattice moves (rounding to the nearest site)."""
    upm, fc, pitch = sched["um_per_MHz"], sched["f_center_MHz"], sched["pitch_um"]
    rc, cc = sched["site_center"]

    def site(f, s_c):
        return int(round((f - fc) * upm / pitch + s_c))

    out = []
    for seg in sched["moves"]:
        R = [site(a["f_start_MHz"], rc) for a in seg["row_tones"]]
        C = [site(a["f_start_MHz"], cc) for a in seg["col_tones"]]
        dR = [site(a["f_end_MHz"], rc) - r for a, r in zip(seg["row_tones"], R)]
        dC = [site(a["f_end_MHz"], cc) - c for a, c in zip(seg["col_tones"], C)]
        out.append(Move(tuple(R), tuple(C), tuple(dR), tuple(dC)))
    return out


def validate_schedule(sched, occ, cfg, target=None, rf=None):
    """Returns dict(ok, problems, legal, filled).  Checks:
    frequency window (taken from the PROFILE's ``rf`` dict when given, not from
    the schedule itself), every tone on a lattice site (|residual| < 0.05 site),
    tone separation (in MHz) at start/end of every move, ramp times equal to the
    profile's, transport time >= the bang-bang minimum for a_max,
    non-overlapping monotone timing, and legality of the re-derived moves under
    the frozen strict checker."""
    probs = []
    lo, hi = (rf["f_min_MHz"], rf["f_max_MHz"]) if rf else (sched["f_min_MHz"], sched["f_max_MHz"])
    if lo <= 0:
        probs.append(f"frequency window starts at {lo} MHz (must be > 0)")
    if rf and (abs(sched["um_per_MHz"] - rf["um_per_MHz"]) > 1e-9 or abs(sched["f_center_MHz"] - rf["f_center_MHz"]) > 1e-9):
        probs.append("schedule calibration (um_per_MHz / f_center) differs from the profile")
    if abs(sched["pitch_um"] - cfg.spacing * 1e6) > 1e-9:
        probs.append("schedule pitch differs from the profile")
    upm, fc, pitch = sched["um_per_MHz"], sched["f_center_MHz"], sched["pitch_um"]
    rc, cc = sched["site_center"]
    sep_MHz = cfg.min_tone_sep_sites * sched["pitch_um"] / sched["um_per_MHz"] - 1e-9
    t_prev = -1e-9
    for seg in sched["moves"]:
        for key in ("row_tones", "col_tones"):
            fs = [a["f_start_MHz"] for a in seg[key]]
            fe = [a["f_end_MHz"] for a in seg[key]]
            sc = rc if key == "row_tones" else cc
            for f in fs + fe:
                if not (lo <= f <= hi):
                    probs.append(f"move {seg['k']}: {key} frequency {f:.4f} MHz outside [{lo}, {hi}]")
                    break
                x = (f - fc) * upm / pitch + sc
                if abs(x - round(x)) > 0.05:
                    probs.append(f"move {seg['k']}: {key} frequency {f:.4f} MHz is {x - round(x):+.2f} site off the lattice")
                    break
            for arr in (fs, fe):
                if any(b - a < sep_MHz for a, b in zip(arr, arr[1:])):
                    probs.append(f"move {seg['k']}: {key} tones closer than {sep_MHz:.4f} MHz or out of order")
                    break
        if abs(seg["t_pick_us"] - cfg.t_pick * 1e6) > 1e-6 or abs(seg["t_drop_us"] - cfg.t_drop * 1e6) > 1e-6:
            probs.append(f"move {seg['k']}: ramp times differ from the profile")
        dmax = max([abs(a["f_end_MHz"] - a["f_start_MHz"]) * upm / pitch for a in seg["row_tones"]] or [0])
        dmaxc = max([abs(a["f_end_MHz"] - a["f_start_MHz"]) * upm / pitch for a in seg["col_tones"]] or [0])
        tmin = 2 * math.sqrt(math.hypot(dmax, dmaxc) * cfg.spacing / cfg.a_max) * 1e6
        if seg["t_move_us"] < tmin * (1 - 1e-6) - 1e-6:
            probs.append(f"move {seg['k']}: t_move {seg['t_move_us']:.3f} us < bang-bang minimum {tmin:.3f} us (a_max)")
        if seg["t0_us"] < t_prev - 1e-3:
            probs.append(f"move {seg['k']}: starts before the previous move ends")
        t_prev = seg["t0_us"] + seg["t_pick_us"] + seg["t_move_us"] + seg["t_drop_us"]
    v = validate_plan(occ, schedule_to_moves(sched), cfg, target)
    if not v["legal"]:
        probs.append(f"re-derived move {v['first_illegal']} illegal: {v['reason']}")
    return dict(ok=not probs, problems=probs[:20], n_problems=len(probs), legal=v["legal"], filled=v["filled"])


def write_json(sched, path):
    with open(path, "w") as f:
        json.dump(sched, f, indent=1)


def write_csv(sched, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["move", "axis", "tone", "site", "t_start_us", "t_ramp_up_us", "t_move_us", "t_ramp_down_us",
                    "f_start_MHz", "f_end_MHz", "profile"])
        for seg in sched["moves"]:
            for axis, key in (("row", "row_tones"), ("col", "col_tones")):
                for i, a in enumerate(seg[key]):
                    w.writerow([seg["k"], axis, i, a["site"], seg["t0_us"], seg["t_pick_us"], seg["t_move_us"],
                                seg["t_drop_us"], f"{a['f_start_MHz']:.6f}", f"{a['f_end_MHz']:.6f}", seg["profile"]])
