"""
Rotated surface-code memory (Stim's standard generated circuit) with an explicit map of where loss can act.

Loss model (standard "gate cancellation" picture, Perrin et al. Quantum 9, 1884; Baranes et al. PRX 16, 011002):
gates on a missing atom do nothing. In the Pauli frame this is equivalent to
  * a DATA atom lost after CX layer k of round r  ->  a random Pauli (erasure) on that data qubit right after layer k,
    and again at the start of every later round while the site stays empty (the stabilisers around an empty site
    then measure a random value, i.e. the site behaves as an erasure in every round = a "supercheck");
  * a fresh data atom inserted into an empty site (state |0>, uncorrelated with the code)  ->  one more erasure at the
    start of the round in which it is first used;
  * an ANCILLA that is missing in round r (lost during the round, or not refilled)  ->  its measurement result is
    random (an X flip with probability 1/2 before its measurement).
Every one of these effects is graph-like (flips <= 2 detectors per X or Z component); this is checked when the
effect table is built.

`QecCode` exposes the flattened circuit split into segments at every point where an erasure can be injected, and
`effects()` returns, for every (location, Pauli) pair, the detectors and observable it flips (computed exactly with a
noiseless Stim FlipSimulator run, one injected Pauli per shot).
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
import stim


@dataclass
class Noise:
    """Pauli noise built into the Stim circuit (time-independent parts). Loss is handled outside Stim."""
    p2: float = 0.0          # DEPOLARIZE2 after each CX (used only if cx_pauli is empty)
    cx_pauli: dict = None    # optional PAULI_CHANNEL_2 after each CX, keys like "ZI","IX","ZX" (control, target)
    p1: float = 0.0          # DEPOLARIZE1 after each H
    p_meas: float = 0.0      # flip before measurement (readout error)
    p_reset: float = 0.0     # flip after reset
    data_px: float = 0.0     # per-round data X error (e.g. MCM-induced), at the start of each round
    data_pz: float = 0.0     # per-round data Z error (MCM-induced + idle), at the start of each round
    structural: float = 1e-10  # tiny floor so every possible edge exists in the decoding graph


@dataclass
class QecCode:
    d: int
    rounds: int
    noise: Noise
    circuit: stim.Circuit = field(init=False)
    segments: list = field(init=False)      # list of stim.Circuit between injection points
    points: list = field(init=False)        # injection point descriptors, len(segments) - 1

    def __post_init__(self):
        n = self.noise
        f = max(n.structural, 0.0)
        c = stim.Circuit.generated("surface_code:rotated_memory_z", distance=self.d, rounds=self.rounds,
                                   after_clifford_depolarization=1e-6, before_measure_flip_probability=1e-6,
                                   after_reset_flip_probability=1e-6, before_round_data_depolarization=1e-6)
        flat = c.flattened()
        out = stim.Circuit()
        self.data = None
        anc = None
        coords = flat.get_final_qubit_coordinates()
        # rebuild with our noise model
        for ins in flat:
            name = ins.name
            if name == "DEPOLARIZE2":
                if n.cx_pauli:
                    order = ["IX", "IY", "IZ", "XI", "XX", "XY", "XZ", "YI", "YX", "YY", "YZ", "ZI", "ZX", "ZY", "ZZ"]
                    args = [max(n.cx_pauli.get(k, 0.0), f) for k in order]
                    out.append("PAULI_CHANNEL_2", ins.targets_copy(), args)
                else:
                    out.append("DEPOLARIZE2", ins.targets_copy(), max(n.p2, f))
            elif name == "DEPOLARIZE1":
                tq = [t.value for t in ins.targets_copy()]
                if anc is not None and set(tq) <= set(anc):
                    out.append("DEPOLARIZE1", ins.targets_copy(), max(n.p1, f))
                else:   # before-round data depolarization -> our per-round data channel
                    out.append("PAULI_CHANNEL_1", ins.targets_copy(), [max(n.data_px, f), 0.0, max(n.data_pz, f)])
            elif name == "X_ERROR":
                # the generated circuit puts X_ERROR after resets and before measurements
                out.append("X_ERROR", ins.targets_copy(), max(n.p_meas, f))
            else:
                out.append(ins)
            if name == "MR" and anc is None:
                anc = [t.value for t in ins.targets_copy()]
        self.anc = anc
        allq = sorted(coords)
        self.data = [q for q in allq if q not in anc]
        self.coords = coords
        self.circuit = out
        self._split()

    # ------------------------------------------------------------------------------------------------ structure
    def _split(self):
        """Injection points:
        ('data', r, k): before CX layer k+1 of round r for k = 0..3 (k = 0 is the start of the round), and k = 4 after
                        the last CX layer;
        ('anc', r):     immediately before the ancilla measurement of round r;
        ('final',):     before the final data measurement."""
        flat = self.circuit
        cut = []          # (instruction index to cut BEFORE, descriptor)
        self.layer_pairs = {}
        self.x_anc = set()
        for ins in flat:
            if ins.name == "H":
                self.x_anc |= {x.value for x in ins.targets_copy()}
            if ins.name == "MR":
                break
        r = 0
        layer = 0
        n = len(flat)
        idx_cx = []
        for i in range(n):
            ins = flat[i]
            if ins.name == "CX":
                if layer == 0:
                    cut.append((i, ("data", r, 0)))
                layer += 1
                # after this CX and its DEPOLARIZE2
                after = i + 2 if (i + 1 < n and flat[i + 1].name == "DEPOLARIZE2") else i + 1
                cut.append((after, ("data", r, layer)))
                # map which qubits take part in this layer, and the (control, target) pairs
                t = [x.value for x in ins.targets_copy()]
                idx_cx.append((r, layer, set(t)))
                if r == 0:
                    self.layer_pairs[layer] = list(zip(t[0::2], t[1::2]))
            elif ins.name == "MR":
                # measurement flips are inserted before the X_ERROR that precedes MR (equivalent)
                j = i - 1 if flat[i - 1].name == "X_ERROR" else i
                cut.append((j, ("anc", r)))
                r += 1
                layer = 0
            elif ins.name == "M":
                j = i - 1 if flat[i - 1].name == "X_ERROR" else i
                cut.append((j, ("final",)))
        cut.sort(key=lambda x: x[0])
        self.segments, self.points = [], []
        last = 0
        for pos, desc in cut:
            self.segments.append(flat[last:pos])
            self.points.append(desc)
            last = pos
        self.segments.append(flat[last:n])
        assert r == self.rounds, (r, self.rounds)
        # CX participation per (round, layer): set of qubits
        self.layer_members = {(rr, ll): s for rr, ll, s in idx_cx}
        self.point_index = {p: i for i, p in enumerate(self.points)}

    @property
    def n_det(self):
        return self.circuit.num_detectors

    def data_layers(self, q):
        """CX layers (1..4) in which data qubit q takes part (same every round)."""
        return [l for l in range(1, 5) if q in self.layer_members[(0, l)]]

    def anc_layers(self, a):
        return [l for l in range(1, 5) if a in self.layer_members[(0, l)]]

    def anc_partners(self, a):
        """[(layer, data_qubit)] in gate order for ancilla a."""
        out = []
        for l in range(1, 5):
            for c, t in self.layer_pairs[l]:
                if c == a:
                    out.append((l, t))
                elif t == a:
                    out.append((l, c))
        return out

    # ------------------------------------------------------------------------------------------------ effects
    def effects(self):
        """For every injection point and qubit: detector/observable flips of an X and of a Z there (data, final) or of
        a measurement flip (anc). Returns dict key -> (dets_tuple, obs_flip) with keys
        ('X'|'Z', point, qubit) and ('M', point, ancilla)."""
        jobs = []
        for pi, p in enumerate(self.points):
            if p[0] in ("data", "final"):
                for q in self.data:
                    jobs.append(("X", pi, q)); jobs.append(("Z", pi, q))
            else:
                for a in self.anc:
                    jobs.append(("M", pi, a))
        B = len(jobs)
        clean = [seg.without_noise() for seg in self.segments]
        sim = stim.FlipSimulator(batch_size=B, disable_stabilizer_randomization=True, num_qubits=self.circuit.num_qubits)
        by_point = {}
        for j, (kind, pi, q) in enumerate(jobs):
            by_point.setdefault(pi, []).append((j, kind, q))
        for pi in range(len(self.segments)):
            sim.do(clean[pi])
            if pi < len(self.points):
                # one broadcast per (kind, qubit): each job's shot gets exactly one injected Pauli
                groups = {}
                for j, kind, q in by_point.get(pi, []):
                    groups.setdefault((kind, q), []).append(j)
                for (kind, q), js in groups.items():
                    mask = np.zeros((self.circuit.num_qubits, B), bool)
                    mask[q, js] = True
                    sim.broadcast_pauli_errors(pauli="Z" if kind == "Z" else "X", mask=mask)
        det = sim.get_detector_flips()        # (n_det, B)
        obs = sim.get_observable_flips()      # (n_obs, B)
        eff = {}
        for j, (kind, pi, q) in enumerate(jobs):
            ds = tuple(np.flatnonzero(det[:, j]).tolist())
            if len(ds) > 2:
                raise RuntimeError(f"non-graphlike loss effect {kind} {self.points[pi]} q{q}: {ds}")
            eff[(kind, self.points[pi], q)] = (ds, bool(obs[0, j]))
        return eff
