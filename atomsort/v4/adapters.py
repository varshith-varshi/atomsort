"""
Adapters to other neutral-atom software (v4; see INTEGRATION.md "Adapters").

What IS possible (and implemented):
  * Pulser (pulser-core 1.10.1): the SLM grid becomes a ``RegisterLayout`` (one
    trap per site, coordinates = site * pitch); the target (or the atoms that
    are actually present after a simulated closed loop) becomes a
    ``Register`` defined on that layout (``layout.define_register``), which
    is what Pulser devices with ``requires_layout=True`` expect.  Device limits
    (max atoms, min distance, radial extent) are checked by Pulser itself when
    a Sequence is built; ``to_pulser`` can optionally validate against a device.
  * Bloqade (bloqade-analog 0.16.9): the grid becomes a ``ListOfLocations``
    with a ``filling`` mask (vacant sites = defects left after rearrangement),
    so the downstream analog program sees the exact defect pattern.

What is NOT possible (documented, not faked):
  * neither package models AOD rearrangement moves: Pulser sequences act on a
    fixed register and Bloqade-analog programs on a fixed geometry.  The
    rearrangement itself is therefore exported as our own RF schedule
    (atomsort.v4.rf), not as a Pulser/Bloqade object.
  * no hardware submission is done or tested from here.
atommovr: see atomsort/external/atommovr_adapter.py (v1, unchanged).
"""
from __future__ import annotations
import numpy as np


def site_coords(shape, pitch_um):
    n, m = shape
    rr, cc = np.indices((n, m))
    return np.stack([cc.ravel() * pitch_um, rr.ravel() * pitch_um], 1).astype(float)   # (x, y) in um


def to_pulser(occupied, pitch_um, device=None, prefix="q"):
    """Returns (layout, register).  ``occupied``: bool grid of sites that hold
    an atom (e.g. the target, or the simulated final occupancy)."""
    from pulser.register import RegisterLayout
    occupied = np.asarray(occupied, bool)
    layout = RegisterLayout(site_coords(occupied.shape, pitch_um), slug="atomsort-slm-grid")
    ids = [int(i) for i in np.flatnonzero(occupied.ravel())]
    reg = layout.define_register(*ids, qubit_ids=[f"{prefix}{i}" for i in ids])
    if device is not None:
        device.validate_register(reg)        # raises ValueError if the device cannot hold it
    return layout, reg


def to_bloqade(occupied, pitch_um, region=None):
    """Bloqade-analog ListOfLocations; ``filling`` False = vacant (defect).
    region: optional bool mask of the sites to export (default: all)."""
    from bloqade.analog import start
    occupied = np.asarray(occupied, bool)
    sel = np.ones(occupied.shape, bool) if region is None else np.asarray(region, bool)
    xy = site_coords(occupied.shape, pitch_um)[sel.ravel()]
    return start.add_position([tuple(map(float, p)) for p in xy], filling=list(map(bool, occupied[sel])))
