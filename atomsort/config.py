"""
Single source of truth for every physical / algorithmic parameter.

Every number here is a DEFAULT ASSUMPTION (see DECISION_LOG.md, entries D1-D12),
not a measured hardware value.  Override any of them with
``Config(**overrides)`` or ``cfg.replace(field=value)``.

Units: SI everywhere (metres, seconds, m/s^2).  Distances that are
naturally "in sites" are named ``*_sites``.
"""
from __future__ import annotations

from dataclasses import dataclass, replace, asdict
import math


@dataclass(frozen=True)
class Config:
    # ---------------- geometry -------------------------------------------
    spacing: float = 4e-6            # [m] SLM site pitch (ASSUMPTION D1)

    # ---------------- AOD / move legality --------------------------------
    # Move model (DECISION_LOG D2): True = "U" model of the problem spec, one
    # common displacement per move.  False = "P" model: every AOD tone may
    # ramp by its own displacement (as in Endres 2016 / Tetris / PSCA), with
    # tone order and separation preserved.
    uniform_displacement: bool = True
    min_tone_sep_sites: int = 1      # min separation between neighbouring AOD tones (sites)
    max_row_tones: int | None = None  # AOD tone budget per axis (None = unlimited / N)
    max_col_tones: int | None = None
    # A tweezer path (straight segment) must stay at least this far (in sites)
    # from every STATIONARY occupied trap, including its endpoint.  0.5 means
    # that axis-aligned moves may not fly over occupied sites, while a (1,1)
    # diagonal move (which passes 0.707 sites from its neighbours) is legal.
    clearance_sites: float = 0.5     # (ASSUMPTION D4)
    # Conservative: empty AOD tweezers (row x column intersections that hold
    # no atom) are also forbidden from sweeping over / landing on stationary
    # atoms, because a deep moving tweezer can drag or heat them. (D3)
    empty_tweezer_clearance: bool = True

    # ---------------- time model -----------------------------------------
    t_pick: float = 15e-6            # [s] AOD ramp-up / transfer SLM->AOD
    t_drop: float = 15e-6            # [s] AOD ramp-down / transfer AOD->SLM
    # bang-bang (bounded acceleration) profile: t_transport = 2 sqrt(d / a_max).
    # Chosen so that a ONE-site transport (4 um) takes 50 us (D5):
    #   a_max = 4 d / t^2 = 4 * 4e-6 / (50e-6)^2 = 6400 m/s^2
    a_max: float = 6400.0            # [m/s^2]
    t_image: float = 20e-3           # [s] one imaging / feedback round

    # ---------------- loss model -----------------------------------------
    s_handoff: float = 0.995         # survival per pick-up AND per drop (D6)
    s_transport_per_site: float = 0.999  # survival per site of transport distance
    tau_vacuum: float = 30.0         # [s] vacuum-limited lifetime

    # ---------------- simulation -----------------------------------------
    max_feedback_rounds: int = 3     # rearrangement rounds incl. the first one

    def replace(self, **kw) -> "Config":
        return replace(self, **kw)

    def as_dict(self) -> dict:
        return asdict(self)

    # convenience --------------------------------------------------------
    def one_site_move_time(self) -> float:
        return self.t_pick + self.t_drop + 2 * math.sqrt(self.spacing / self.a_max)


DEFAULT = Config()
