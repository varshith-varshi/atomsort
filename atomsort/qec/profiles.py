"""
Hardware profiles for the Q1 gate. Every number is cited; [derived] = our arithmetic from cited values.

SLOW  = Atom Computing toric-code apparatus (arXiv:2606.04079, Ext. Data Fig. S1 and Table S1, read verbatim from the
        PDF; refill software latency from arXiv:2506.09936 App. B, verbatim).
FAST  = Harvard-style round time (Bluvstein et al. arXiv:2506.20661: "each QEC round was 4.45 ms", verbatim) with
        refill-step durations from Sharma et al. arXiv:2609.10079 Table II (verbatim), because Bluvstein et al. give no
        duration for one reservoir refill step (only "one parallel step per row", verbatim).
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math


@dataclass
class Profile:
    name: str
    # --- Pauli noise (per gate / per round) ---
    cx_pauli: dict             # PAULI_CHANNEL_2 probabilities for (control, target) after each CX
    p1: float                  # single-qubit gate Pauli
    p_meas: float              # readout flip
    data_px_round: float       # per-round data X (MCM-induced)
    data_pz_round: float       # per-round data Z (MCM-induced)
    idle_z_rate: float         # s^-1, idle dephasing (Pauli Z)
    # --- loss ---
    p_loss_gate: float         # per atom per CX
    data_loss_round: float     # per data atom per round (MCM-induced)
    anc_loss_reset: float      # per measured atom per round (loss at reset after MCM)
    idle_loss_rate: float      # s^-1
    refill_fail: float         # probability one refill move fails
    # --- timing (seconds) ---
    t_core: object             # function d -> core cycle time (no refill)
    t_soft: float              # software/latency per refill event
    t_fixed: float             # fixed per-refill overhead other than software and moves
    t_pick: float              # one pick (or drop) transfer
    a_max: float               # m/s^2 for transit (bang-bang)
    site_um: float             # spacing of the code lattice (per Stim coordinate unit)
    reservoir_gap_um: float    # distance from the reservoir row to the first code row
    sz_reload_every: int = 0   # cycles between reservoir reloads (0 = never)
    sz_reload_time: float = 0.0
    sz_reload_dephase: float = 0.0   # Pauli Z probability applied to every atom in a reload cycle
    notes: list = field(default_factory=list)

    def t_transit(self, dist_um):
        return 2.0 * math.sqrt(max(dist_um, 0.0) * 1e-6 / self.a_max)


# per-atom loss from "at least one lost per gate" = 9.6e-3, each atom independent and equal [derived]:
_P_AC_ATOM = 1.0 - math.sqrt(1.0 - 9.6e-3)


def _slow_core(d):
    # [derived] SE circuit duration interpolated linearly in atom number between det8 (32 atoms, 80 ms) and det16
    # (64 atoms, 150 ms), Ext. Data Fig. S1 (verbatim), plus Move-to-MZ + Move-to-RZ (2.9 ms each for det8, 5.8 for
    # det16, scaled the same way) and the MCM block 33.7 ms (verbatim).
    n = 2 * d * d - 1
    se = 80e-3 + (n - 32) * (70e-3 / 32)
    mv = 2 * (2.9e-3 + (n - 32) * (2.9e-3 / 32))
    return max(se, 20e-3) + max(mv, 1e-3) + 33.7e-3


SLOW = Profile(
    name="slow (Atom Computing-like)",
    cx_pauli={"ZI": 1.9e-3, "IX": 1.9e-3, "ZX": 1.9e-4},   # pIZ = pZI = 10 pZZ, pZZ = 1.9e-4 (verbatim), CZ->CX frame
    p1=3.45e-4,                      # SX total Pauli per gate (Table S1)
    p_meas=2.0e-3,                   # readout < 2.0e-3 per image (Table S1, upper value)
    data_px_round=1.9e-3,            # MCM data qubit Pauli X per MCM (Table S1)
    data_pz_round=5.4e-3,            # MCM data qubit Pauli Z per MCM (Table S1)
    idle_z_rate=5.1e-3,              # idle Pauli Z s^-1 (Table S1)
    p_loss_gate=_P_AC_ATOM,          # [derived] 4.8e-3 per atom per gate from 9.6e-3 per gate (Table S1 + text)
    data_loss_round=3.5e-3,          # MCM data qubit loss per MCM (Table S1)
    anc_loss_reset=9.5e-3,           # MCM reset loss per MCM (Table S1)
    idle_loss_rate=2.3e-3,           # idle loss s^-1 (Table S1)
    refill_fail=0.004,               # SZ-to-MZ conditional moves efficiencies exceeding 99.6% (2506.09936, verbatim)
    t_core=_slow_core,
    t_soft=10e-3,                    # "consistently below 10 ms" (2506.09936 App. B, verbatim; upper bound used)
    t_fixed=None,                    # set below: 30 ms refill block (verbatim) minus software minus typical moves
    t_pick=1.0e-3,                   # "Handoff to tweezer 1.0 ms" (Ext. Data Fig. S1, verbatim)
    a_max=6400.0,                    # AtomSort spec (transit is a small part here; sensitivity only)
    site_um=4.0, reservoir_gap_um=20.0,   # [assumption] geometry; transit time is ~0.1-0.2 ms, negligible here
    sz_reload_every=10,              # "reloading the SZ every 10th cycle" (verbatim)
    sz_reload_time=60e-3,            # [derived] 90 ms full reload block vs 30 ms SZ-to-MZ (Ext. Data Fig. S1)
    sz_reload_dephase=0.008,         # [derived] Ramsey contrast loss 1.6(1)% per refilling cycle (verbatim) -> p_Z = c/2
    notes=["SLOW t_fixed is the unexplained remainder of the verbatim ~30 ms SZ-to-MZ block after software (<=10 ms) "
           "and one typical move; it is NOT addressable by better move scheduling, only by skipping the refill."],
)
# [derived] typical move time = pick + drop + transit; one move per cycle is typical at d ~ 3-5 (about 1 vacancy)
_t_move_slow = 2 * SLOW.t_pick + SLOW.t_transit(SLOW.reservoir_gap_um + 8.0)
SLOW.t_fixed = 30e-3 - SLOW.t_soft - _t_move_slow


def _fast_core(d):
    # 4.45 ms QEC round (Bluvstein et al., verbatim: 0.47 ms between gates + 2.57 ms ancilla transport + rest)
    # + measurement 500 us + reset 200 us (Sharma et al. Table II, verbatim), because replacement needs mid-circuit
    # measurement and reset of the measured atoms [derived].
    return 4.45e-3 + 0.5e-3 + 0.2e-3


FAST = Profile(
    name="fast (Harvard round time, Sharma et al. step times)",
    cx_pauli={"ZI": 0.5e-3 / 3, "IX": 0.5e-3 / 3, "ZX": 0.5e-3 / 3},   # Rydberg gate 0.05% Pauli (Sharma Table II)
    p1=1e-5,                         # single-qubit gates negligible (Sharma Table II)
    p_meas=1e-3,                     # 0.1% wrong readout (Sharma Table II)
    data_px_round=0.0, data_pz_round=0.0,
    idle_z_rate=5.1e-3,              # [assumption] same dephasing rate as SLOW (no verbatim value for this apparatus)
    p_loss_gate=1e-3,                # Rydberg gate loss 1e-3 (Sharma Table II)
    data_loss_round=0.0,
    anc_loss_reset=0.01 + 0.0024,    # "total loss from movement of roughly 1% on the ancilla atoms" + readout loss
                                     # 0.24(2)% (Bluvstein et al., verbatim)
    idle_loss_rate=2.3e-3,           # [assumption] same as SLOW
    refill_fail=2 * 2e-3,            # two transfers at 2e-3 (Sharma Table II) [derived]
    t_core=_fast_core,
    t_soft=0.18e-3 + 0.64e-3,        # problem solving 0.18 ms + waveform synthesis 0.64 ms (Dadpour et al., verbatim)
    t_fixed=0.0,
    t_pick=50e-6,                    # pickup 50 us (Sharma Table II, verbatim)
    a_max=6400.0, site_um=4.0, reservoir_gap_um=20.0,
    notes=["FAST: refill-step durations are Sharma et al.'s, not Bluvstein et al.'s (not given there).",
           "FAST: Dadpour et al.'s image streaming (8.5 ms) is assumed overlapped with the cycle; sensitivity in report."],
)

import dataclasses as _dc
# SCENARIO (not a cited platform): fast-cycle timing with Atom Computing's loss and Pauli rates, to probe where
# scheduling could matter on a future fast machine with today's loss levels.
FAST_ACLOSS = _dc.replace(FAST, name="fast timing + Atom Computing loss (scenario)", cx_pauli=SLOW.cx_pauli, p1=SLOW.p1,
                          p_meas=SLOW.p_meas, data_px_round=SLOW.data_px_round, data_pz_round=SLOW.data_pz_round,
                          p_loss_gate=SLOW.p_loss_gate, data_loss_round=SLOW.data_loss_round,
                          anc_loss_reset=SLOW.anc_loss_reset, refill_fail=SLOW.refill_fail,
                          notes=FAST.notes + ["SCENARIO: not a measured platform."])

PROFILES = {"slow": SLOW, "fast": FAST, "fast_acloss": FAST_ACLOSS}
