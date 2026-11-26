"""
Hardware profiles (v4): JSON files in atomsort/v4/profiles/ mapping a machine
description to a planner Config plus the extra numbers the closed loop and
the RF exporter need.  Every value carries a ``source`` string: either a
citation (paper + quantity as recorded in LITERATURE.md) or the word
ASSUMPTION.  ``load_profile`` refuses profiles with missing keys, wrong units
or physically impossible values and says exactly which key is wrong.

    prof = load_profile("cryo_pasqal_2026")      # or a path to a .json file
    prof.cfg            -> V2Config used by every planner / checker
    prof.imaging        -> dict(p_false_pos, p_false_neg, p_loss_image)
    prof.rf             -> dict(um_per_MHz, f_center_MHz, f_min_MHz, f_max_MHz)
"""
from __future__ import annotations
import json
import os
from dataclasses import dataclass, field

from ..config_v2 import V2Config

PROFILE_DIR = os.path.join(os.path.dirname(__file__), "profiles")


class ProfileError(ValueError):
    pass


# key -> (Config field or None, unit conversion, (lo, hi) valid range, required)
_SPEC = {
    "spacing_um": ("spacing", 1e-6, (0.5, 50.0), True),
    "t_pick_us": ("t_pick", 1e-6, (0.0, 1e5), True),
    "t_drop_us": ("t_drop", 1e-6, (0.0, 1e5), True),
    "a_max_m_s2": ("a_max", 1.0, (1.0, 1e7), True),
    "s_handoff": ("s_handoff", 1.0, (0.5, 1.0), True),
    "s_transport_per_site": ("s_transport_per_site", 1.0, (0.5, 1.0), True),
    "tau_vacuum_s": ("tau_vacuum", 1.0, (0.01, 1e6), True),
    "t_image_ms": ("t_image", 1e-3, (0.0, 1e4), True),
    "uniform_displacement": ("uniform_displacement", None, None, True),
    "min_tone_sep_sites": ("min_tone_sep_sites", None, (1, 100), False),
    "max_row_tones": ("max_row_tones", None, (1, 10000), False),
    "max_col_tones": ("max_col_tones", None, (1, 10000), False),
    "clearance_sites": ("clearance_sites", 1.0, (0.0, 0.999), False),
    "img_false_pos": (None, 1.0, (0.0, 0.5), False),
    "img_false_neg": (None, 1.0, (0.0, 0.5), False),
    "img_loss": (None, 1.0, (0.0, 0.5), False),
    "um_per_MHz": (None, 1.0, (0.01, 1000.0), False),
    "f_center_MHz": (None, 1.0, (1.0, 10000.0), False),
    "f_bandwidth_MHz": (None, 1.0, (0.1, 10000.0), False),
}


@dataclass
class Profile:
    name: str
    description: str
    cfg: V2Config
    imaging: dict
    rf: dict
    sources: dict = field(default_factory=dict)

    def summary(self) -> str:
        c = self.cfg
        return (f"{self.name}: pitch {c.spacing * 1e6:.2f} um, pick/drop {c.t_pick * 1e6:.0f}/{c.t_drop * 1e6:.0f} us, "
                f"a_max {c.a_max:.0f} m/s^2, s_handoff {c.s_handoff}, s_site {c.s_transport_per_site}, "
                f"tau {c.tau_vacuum:g} s, t_image {c.t_image * 1e3:g} ms, model {'U' if c.uniform_displacement else 'P'}, "
                f"tones {c.max_row_tones}x{c.max_col_tones}")


def list_profiles():
    return sorted(f[:-5] for f in os.listdir(PROFILE_DIR) if f.endswith(".json") and not f.endswith(".priors.json"))


def _num(key, v, lo_hi):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ProfileError(f"profile key '{key}': expected a number, got {v!r}")
    if lo_hi is not None and not (lo_hi[0] <= v <= lo_hi[1]):
        raise ProfileError(f"profile key '{key}' = {v} outside the physically sensible range {lo_hi}")
    return v


def profile_from_dict(d: dict) -> Profile:
    if not isinstance(d, dict) or "params" not in d:
        raise ProfileError("profile must be a JSON object with a 'params' object")
    P = d["params"]
    unknown = set(P) - set(_SPEC)
    if unknown:
        raise ProfileError(f"unknown profile keys: {sorted(unknown)} (allowed: {sorted(_SPEC)})")
    kw, extra, sources = {}, {}, {}
    for key, (fld, conv, rng, req) in _SPEC.items():
        if key not in P:
            if req:
                raise ProfileError(f"profile '{d.get('name', '?')}' is missing required key '{key}'")
            continue
        ent = P[key]
        if not isinstance(ent, dict) or "value" not in ent:
            raise ProfileError(f"profile key '{key}' must be an object {{'value': ..., 'source': ...}}")
        if not str(ent.get("source", "")).strip():
            raise ProfileError(f"profile key '{key}' has no 'source' (cite a paper or write ASSUMPTION)")
        v = ent["value"]
        sources[key] = ent["source"]
        if key == "uniform_displacement":
            if not isinstance(v, bool):
                raise ProfileError("profile key 'uniform_displacement' must be true or false")
            kw[fld] = v
            continue
        if v is None:
            if key in ("max_row_tones", "max_col_tones"):
                kw[fld] = None
                continue
            raise ProfileError(f"profile key '{key}' may not be null")
        v = _num(key, v, rng)
        if key in ("min_tone_sep_sites", "max_row_tones", "max_col_tones"):
            if int(v) != v:
                raise ProfileError(f"profile key '{key}' must be an integer")
            v = int(v)
        if fld is None:
            extra[key] = float(v)
        else:
            kw[fld] = v * conv if conv not in (None, 1.0) else v
    cfg = V2Config(**kw)
    imaging = dict(p_false_pos=extra.get("img_false_pos", 0.0), p_false_neg=extra.get("img_false_neg", 0.0),
                   p_loss_image=extra.get("img_loss", 0.0))
    fc = extra.get("f_center_MHz", 75.0)
    bw = extra.get("f_bandwidth_MHz", 50.0)
    if fc - bw / 2 <= 0:
        raise ProfileError(f"RF window f_center - bandwidth/2 = {fc - bw / 2} MHz must be > 0 (audit M4)")
    rf = dict(um_per_MHz=extra.get("um_per_MHz", 3.0), f_center_MHz=fc, f_min_MHz=fc - bw / 2, f_max_MHz=fc + bw / 2)
    return Profile(d.get("name", "custom"), d.get("description", ""), cfg, imaging, rf, sources)


def load_profile(name_or_path) -> Profile:
    if isinstance(name_or_path, Profile):
        return name_or_path
    if isinstance(name_or_path, dict):
        return profile_from_dict(name_or_path)
    path = name_or_path
    if not os.path.exists(path):
        path = os.path.join(PROFILE_DIR, f"{name_or_path}.json")
    if not os.path.exists(path):
        raise ProfileError(f"no profile '{name_or_path}' (built-in: {list_profiles()})")
    with open(path) as f:
        try:
            d = json.load(f)
        except json.JSONDecodeError as e:
            raise ProfileError(f"{path}: invalid JSON ({e})") from None
    return profile_from_dict(d)
