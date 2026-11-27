"""
Co-simulator for repeated surface-code memory with atom loss and replacement.

Truth: a Stim circuit with Pauli noise (profile), run in a FlipSimulator; atom loss is sampled outside Stim and
injected as Pauli-frame effects (see code.py): data loss -> erasure at the gate where it happens and at the start of
every later round while missing; fresh data atom -> erasure; missing ancilla -> random measurement; ancilla lost after
k gates -> the correlated partial-stabiliser ("hook") error with probability 1/2.

Decoder knowledge (offline, after all rounds, as in the experiments):
- ancilla missing in a round: known (image) -> its measurement is marked as erased;
- ancilla lost during a round at an unknown gate: hook marks with posterior weights over the gate (Atom Computing's
  decoder adds "a new Pauli Z error mechanism on the partner qubit ... likelihood eps = L_t / 2");
- data loss: detected at the end of round r_d. Detection model 'immediate' (LDU every round, Perrin et al.): the loss
  happened in round r_d. 'roleswap' (Atom Computing: each atom is measured within two cycles): it happened in round
  r_d - 1 or r_d. The decoder spreads the loss over the candidate gates with the hazard posterior (Perrin et al.);
- data site known empty in a round (after detection, before refill), fresh atom inserted: erasure (probability 1).

Policies see only detected vacancies, at the end of each round, and return which sites to refill and the time it takes.
"""
from __future__ import annotations
import math
from collections import defaultdict
import numpy as np
import stim
import pymatching

from .code import QecCode, Noise


def _xor(p, x):
    return p * (1 - x) + x * (1 - p)


class Simulator:
    def __init__(self, d, rounds, profile, detection="roleswap", ldu_exposures=0, structural=1e-10):
        self.d, self.R, self.prof, self.detection = d, rounds, profile, detection
        self.ldu = ldu_exposures
        self.exact_slot = False      # diagnostic: decoder knows the exact gate of each data loss
        self.no_hooks = False        # diagnostic: ancillas lost mid-round cause no partial-stabiliser error
        noise = Noise(cx_pauli=profile.cx_pauli, p1=profile.p1, p_meas=profile.p_meas,
                      data_px=profile.data_px_round, data_pz=profile.data_pz_round, structural=structural)
        self.code = c = QecCode(d, rounds, noise)
        self.eff = c.effects()
        self.data, self.anc = c.data, c.anc
        self.nd, self.na = len(c.data), len(c.anc)
        self.di = {q: i for i, q in enumerate(c.data)}
        self.ai = {a: i for i, a in enumerate(c.anc)}
        self.dlayers = [c.data_layers(q) for q in c.data]
        self.apart = [c.anc_partners(a) for a in c.anc]
        self.ax = [a in c.x_anc for a in c.anc]
        self.coords = {q: tuple(c.coords[q]) for q in c.data + c.anc}
        dem = c.circuit.detector_error_model(decompose_errors=True, approximate_disjoint_errors=True)
        self.matching = pymatching.Matching.from_detector_error_model(dem)
        self.base = {}
        for u, v, dd in self.matching.edges():
            key = (u, v) if v is not None else (u, None)
            self.base[tuple(sorted(key, key=lambda x: (x is None, x)))] = dd
        self.n_obs = c.circuit.num_observables
        # combined effect of each hook P_k (partial stabiliser left by an ancilla lost after layer k), per round:
        # the symmetric difference of the single-qubit effects; used as ONE decoder mark when it is graph-like
        self.hook_eff = {}
        for ai, a in enumerate(self.anc):
            parts = self.apart[ai]
            for j, (l, q) in enumerate(parts):
                for rr in range(rounds):
                    dets, ob = set(), False
                    for (l2, q2) in parts[:j + 1]:
                        e = self.eff[("X" if self.ax[ai] else "Z", ("data", rr, l), q2)]
                        dets ^= set(e[0]); ob ^= e[1]
                    self.hook_eff[(ai, rr, l)] = (tuple(sorted(dets)), ob)

    # ------------------------------------------------------------------------------------------------ helpers
    def _edge(self, dets):
        if len(dets) == 1:
            return (dets[0], None)
        return (min(dets), max(dets))

    def gate_hazards(self, which, idx, dt):
        """Per-slot loss probability for a data atom (which='data') in one round: slot 0 gets the start-of-round loss,
        slots k get the gate losses; LDU exposures at slot 4."""
        p = self.prof
        h = np.zeros(5)
        h[0] = 1 - (1 - p.data_loss_round) * math.exp(-p.idle_loss_rate * dt)
        for k in self.dlayers[idx]:
            h[k] = 1 - (1 - h[k]) * (1 - p.p_loss_gate)
        if self.ldu:
            h[4] = 1 - (1 - h[4]) * (1 - p.p_loss_gate) ** self.ldu
        return h

    # ------------------------------------------------------------------------------------------------ run
    def run(self, policy, shots, seed, oracle_detection=False):
        rng = np.random.default_rng(seed)
        # Policy-side randomness (random priorities) gets its own stream, and every coin that depends on the policy's
        # choices (refill failure, state-transfer noise) is drawn as a fixed-shape array each round. The main stream
        # therefore consumes the same numbers in the same order for every policy, so losses, Pauli noise and refill
        # failures stay aligned site by site across policies (common random numbers, paired tests).
        rng_pol = np.random.default_rng([seed, 1])
        S, R, c, p = shots, self.R, self.code, self.prof
        nq = c.circuit.num_qubits
        dmiss = np.zeros((S, self.nd), bool)
        amiss = np.zeros((S, self.na), bool)
        dt = np.zeros(S)                     # time since the previous round (idle time this round)
        # logs for the decoder
        data_loss_ev = [[] for _ in range(S)]        # (q_idx, r0, k0)
        data_detect = {}                              # (s, q_idx, r0) -> r_d
        data_known_missing = [defaultdict(list) for _ in range(S)]   # q_idx -> rounds known empty at slot 0
        fresh = [[] for _ in range(S)]                # (q_idx, round)
        anc_flip = [[] for _ in range(S)]             # (a_idx, round, lost_layer or -1)
        anc_hook_truth = []
        T_total = np.zeros(S)
        refill_atoms = np.zeros(S)
        refill_events = np.zeros(S)
        refill_time = np.zeros(S)
        pending = [dict() for _ in range(S)]          # q_idx -> (r0, detect_round) for undetected data losses
        known_vac_d = [set() for _ in range(S)]       # detected, not refilled
        known_vac_a = [set() for _ in range(S)]
        st_x = np.zeros((S, self.nd), bool)           # Pauli errors left by a state transfer (AOYAMA-ST), next round
        st_z = np.zeros((S, self.nd), bool)
        # seeded: Stim's own Pauli-noise sampling must be reproducible and shared across policies (common random numbers)
        sim = stim.FlipSimulator(batch_size=S, disable_stabilizer_randomization=True, num_qubits=nq,
                                 seed=int(np.random.default_rng(seed).integers(2 ** 62)))
        seg = c.segments
        pidx = 0

        def inject(pauli, qubits_mask):        # qubits_mask: (nq, S) bool
            if qubits_mask.any():
                sim.broadcast_pauli_errors(pauli=pauli, mask=qubits_mask)

        reload_prev = False
        for r in range(R):
            # ---- sample this round's losses (data) ----
            h0 = 1 - (1 - p.data_loss_round) * np.exp(-p.idle_loss_rate * dt)
            start_loss = (~dmiss) & (rng.random((S, self.nd)) < h0[:, None])
            lost_slot = np.full((S, self.nd), -1)
            lost_slot[start_loss] = 0
            present = ~dmiss & ~start_loss
            for qi in range(self.nd):
                for k in self.dlayers[qi]:
                    hit = present[:, qi] & (lost_slot[:, qi] < 0) & (rng.random(S) < p.p_loss_gate)
                    lost_slot[hit, qi] = k
                if self.ldu:
                    pl = 1 - (1 - p.p_loss_gate) ** self.ldu
                    hit = present[:, qi] & (lost_slot[:, qi] < 0) & (rng.random(S) < pl)
                    lost_slot[hit, qi] = 4
            # ---- ancillas ----
            a_start = amiss.copy()
            idle_a = (~a_start) & (rng.random((S, self.na)) < (1 - np.exp(-p.idle_loss_rate * dt))[:, None])
            a_lost_layer = np.full((S, self.na), -1)
            a_lost_layer[idle_a] = 0
            for ai in range(self.na):
                for (l, q) in self.apart[ai]:
                    hit = (~a_start[:, ai]) & (a_lost_layer[:, ai] < 0) & (rng.random(S) < p.p_loss_gate)
                    a_lost_layer[hit, ai] = l
            hook_coin = (rng.random((S, self.na)) < 0.5) & (not self.no_hooks)
            meas_coin = rng.random((S, self.na)) < 0.5
            # ---- run the round segment by segment ----
            while pidx < len(c.points) and c.points[pidx][0] in ("data", "anc") and c.points[pidx][1] == r:
                sim.do(seg[pidx])
                pt = c.points[pidx]
                if pt[0] == "data":
                    k = pt[2]
                    er = np.zeros((S, self.nd), bool)
                    if k == 0:
                        er |= dmiss            # empty sites: erased every round
                        er |= start_loss
                        # fresh atoms inserted for this round
                    er |= (lost_slot == k) & (k > 0)
                    if k == 0:
                        for s in range(S):
                            for (qi, rr) in fresh[s]:
                                if rr == r:
                                    er[s, qi] = True
                    xm = np.zeros((nq, S), bool); zm = np.zeros((nq, S), bool)
                    ex = er & (rng.random(er.shape) < 0.5)
                    ez = er & (rng.random(er.shape) < 0.5)
                    for qi, q in enumerate(self.data):
                        xm[q] |= ex[:, qi]; zm[q] |= ez[:, qi]
                    if k == 0 and (st_x.any() or st_z.any()):   # state-transfer errors (AOYAMA-ST only)
                        for qi, q in enumerate(self.data):
                            xm[q] ^= st_x[:, qi]; zm[q] ^= st_z[:, qi]
                        st_x[:] = False; st_z[:] = False
                    if k == 0:   # idle dephasing (+ reservoir-reload dephasing) on present data
                        pz = p.idle_z_rate * dt + (p.sz_reload_dephase if reload_prev else 0.0)
                        idle = rng.random((S, self.nd)) < pz[:, None]
                        for qi, q in enumerate(self.data):
                            zm[q] ^= idle[:, qi]
                    # hooks of ancillas lost after layer k (k >= 1): partial stabiliser on partners in layers <= k
                    if k >= 1:
                        for ai in range(self.na):
                            m = (a_lost_layer[:, ai] == k) & hook_coin[:, ai]
                            if not m.any():
                                continue
                            for (l, q) in self.apart[ai]:
                                if l <= k:
                                    (xm if self.ax[ai] else zm)[q] ^= m
                    inject("X", xm); inject("Z", zm)
                else:   # ancilla measurement
                    bad = a_start | (a_lost_layer >= 0)
                    fm = np.zeros((nq, S), bool)
                    for ai, a in enumerate(self.anc):
                        fm[a] = bad[:, ai] & meas_coin[:, ai]
                    inject("X", fm)
                pidx += 1
            # ---- end of round bookkeeping ----
            newly = lost_slot >= 0
            for s, qi in zip(*np.nonzero(newly)):
                k0 = int(lost_slot[s, qi])
                data_loss_ev[s].append((qi, r, k0))
                rd = r if (self.detection == "immediate" or oracle_detection) else r + 1
                pending[s][qi] = (r, rd)
            dmiss |= newly
            reset_loss = (~a_start) & (a_lost_layer < 0) & (rng.random((S, self.na)) < p.anc_loss_reset)
            bad = a_start | (a_lost_layer >= 0)
            for s, ai in zip(*np.nonzero(bad)):
                anc_flip[s].append((ai, r, int(a_lost_layer[s, ai]) if not a_start[s, ai] else -1))
            amiss = a_start | (a_lost_layer >= 0) | reset_loss
            # detection
            for s in range(S):
                for qi, (r0, rd) in list(pending[s].items()):
                    if rd <= r:
                        data_detect[(s, qi, r0)] = rd
                        known_vac_d[s].add(qi)
                        del pending[s][qi]
                known_vac_a[s] = set(np.flatnonzero(amiss[s]).tolist())
            # ---- policy ----
            T_round = np.full(S, p.t_core(self.d))
            reload_prev = bool(p.sz_reload_every and (r + 1) % p.sz_reload_every == 0)
            if reload_prev:
                T_round += p.sz_reload_time
            u_fail_d = rng.random((S, self.nd))          # refill-failure coin of a move INTO data site qi
            u_fail_a = rng.random((S, self.na))
            u_repl_d = rng.random((S, self.nd))          # failure coin of re-placing an occupied site (block refill)
            u_repl_a = rng.random((S, self.na))
            u_st = rng.random((S, self.nd, 3))           # state-transfer coins: loss, X, Z
            for s in range(S):
                res = policy.decide(self, s, r, sorted(known_vac_d[s]), sorted(known_vac_a[s]), rng_pol)
                fd, fa, t = res[0], res[1], res[2]
                T_round[s] += t
                if t > 0:
                    refill_events[s] += 1; refill_time[s] += t
                for q in (res[3] if len(res) > 3 else []):     # occupied sites re-placed by a block refill
                    refill_atoms[s] += 1
                    ufail = u_repl_d[s, self.di[q]] if q in self.di else u_repl_a[s, self.ai[q]]
                    if ufail < p.refill_fail:
                        if q in self.di:
                            dmiss[s, self.di[q]] = True; known_vac_d[s].add(self.di[q])
                        else:
                            amiss[s, self.ai[q]] = True; known_vac_a[s].add(self.ai[q])
                if len(res) > 4:                                 # state transfer old -> fresh atom (AOYAMA-ST)
                    pst_loss, pst_x, pst_z = policy.st_noise(self)
                    for qi in res[4]:
                        if dmiss[s, qi]:
                            continue
                        if u_st[s, qi, 0] < pst_loss:             # an atom lost during the CZ-H-CZ transfer
                            dmiss[s, qi] = True; known_vac_d[s].add(qi)
                            continue
                        st_x[s, qi] ^= u_st[s, qi, 1] < pst_x
                        st_z[s, qi] ^= u_st[s, qi, 2] < pst_z
                for qi in fd:
                    refill_atoms[s] += 1
                    if (not policy.free) and u_fail_d[s, qi] < p.refill_fail:
                        continue                 # failed move: still empty, detected next image as a loss
                    dmiss[s, qi] = False
                    known_vac_d[s].discard(qi)
                    fresh[s].append((qi, r + 1))
                for ai in fa:
                    refill_atoms[s] += 1
                    if (not policy.free) and u_fail_a[s, ai] < p.refill_fail:
                        continue
                    amiss[s, ai] = False
                    known_vac_a[s].discard(ai)
                # a failed move leaves the site empty and still known (the next image shows it): it stays in the
                # known-vacancy set and is marked as erased in the following rounds
            # known-empty data sites (detected, not refilled) are erased at the start of the next round
            for s in range(S):
                for qi in known_vac_d[s]:
                    data_known_missing[s][qi].append(r + 1)
            dt = T_round.copy()
            T_total += T_round
        # ---- final data measurement ----
        while pidx < len(c.points):
            sim.do(seg[pidx])
            pt = c.points[pidx]
            if pt[0] == "final":
                xm = np.zeros((nq, S), bool)
                ex = dmiss & (rng.random(dmiss.shape) < 0.5)
                for qi, q in enumerate(self.data):
                    xm[q] = ex[:, qi]
                inject("X", xm)
            pidx += 1
        sim.do(seg[-1])
        det = sim.get_detector_flips().T
        obs = sim.get_observable_flips().T
        log = dict(data_loss_ev=data_loss_ev, data_detect=data_detect, data_known_missing=data_known_missing,
                   fresh=fresh, anc_flip=anc_flip, dmiss_end=dmiss,
                   refill_events=refill_events / R, refill_time=refill_time / R,
                   empty_sites=None)
        return det, obs, log, T_total / R, refill_atoms / R

    # ------------------------------------------------------------------------------------------------ decoder marks
    def marks(self, s, log, mean_dt):
        """Edge probability updates for shot s from the decoder's knowledge."""
        R, c = self.R, self.code
        comp = defaultdict(list)     # effect key -> list of extra flip probabilities

        def erase(point, qi, prob):
            if prob <= 0:
                return
            q = self.data[qi]
            comp[("X", point, q)].append(prob / 2)
            comp[("Z", point, q)].append(prob / 2)

        # data losses: candidate window
        for (qi, r0, k0) in log["data_loss_ev"][s]:
            rd = log["data_detect"].get((s, qi, r0), R - 1)
            if self.exact_slot:
                erase(("data", r0, k0), qi, 1.0)
                for rr in range(r0 + 1, rd + 1):
                    erase(("data", rr, 0), qi, 1.0)
                continue
            first = rd if self.detection == "immediate" else max(rd - 1, 0)
            cand, w, surv = [], [], 1.0
            for rr in range(first, rd + 1):
                h = self.gate_hazards("data", qi, mean_dt if rr > 0 else 0.0)
                for k in range(5):
                    if h[k] <= 0:
                        continue
                    cand.append((rr, k)); w.append(surv * h[k]); surv *= (1 - h[k])
            w = np.asarray(w); w = w / w.sum() if w.sum() > 0 else w
            for (rr, k), pi in zip(cand, w):
                erase(("data", rr, k), qi, pi)
            # slot-0 marks of later window rounds: lost in an earlier window round
            acc = 0.0
            for rr in range(first, rd + 1):
                if acc > 0:
                    erase(("data", rr, 0), qi, acc)
                acc += sum(pi for (r2, k), pi in zip(cand, w) if r2 == rr)
        for qi, rounds in log["data_known_missing"][s].items():
            for rr in rounds:
                if rr < R:
                    erase(("data", rr, 0), qi, 1.0)
        for (qi, rr) in log["fresh"][s]:
            if rr < R:
                erase(("data", rr, 0), qi, 1.0)
        for qi in np.flatnonzero(log["dmiss_end"][s]):
            erase(("final",), int(qi), 1.0)
        # ancillas
        for (ai, rr, layer) in log["anc_flip"][s]:
            a = self.anc[ai]
            comp[("M", ("anc", rr), a)].append(0.5)
            if layer > 0 and not self.no_hooks and self.exact_slot:   # diagnostic: exact hook known
                parts = self.apart[ai]
                for (l2, q2) in [pq for pq in parts if pq[0] <= layer]:
                    pass
                he = self.hook_eff.get((ai, rr, layer))
                if he is not None and len(he[0]) <= 2:
                    comp[("H", ai, rr, layer)].append(0.5)
                else:
                    for (l2, q2) in [pq for pq in parts if pq[0] <= layer]:
                        comp[("X" if self.ax[ai] else "Z", ("data", rr, layer), q2)].append(0.5)
                continue
            if layer != -1 and not self.no_hooks:   # lost during the round at an unknown gate: hook marks
                parts = self.apart[ai]
                hz = [1 - math.exp(-self.prof.idle_loss_rate * mean_dt)] + [self.prof.p_loss_gate] * len(parts)
                ww, surv = [], 1.0
                for h in hz:
                    ww.append(surv * h); surv *= (1 - h)
                ww = np.asarray(ww) / sum(ww)
                for j, (l, q) in enumerate(parts):
                    # lost after layer l (index j+1 in ww) -> P_l contains partners with layer <= l
                    pl = ww[j + 1] / 2
                    he = self.hook_eff[(ai, rr, l)]
                    if len(he[0]) <= 2:
                        comp[("H", ai, rr, l)].append(pl)        # one correlated mark (graph-like)
                    else:
                        for (l2, q2) in parts[:j + 1]:
                            comp[("X" if self.ax[ai] else "Z", ("data", rr, l), q2)].append(pl)
        return comp

    def decode(self, det, obs, log, mean_dt):
        S = det.shape[0]
        fails = np.zeros(S, bool)
        m = self.matching
        for s in range(S):
            comp = self.marks(s, log, mean_dt)
            upd = {}
            for key, probs in comp.items():
                e = self.hook_eff.get(key[1:]) if key[0] == "H" else self.eff.get(key)
                if e is None or len(e[0]) == 0:
                    continue
                edge = self._edge(e[0])
                if edge not in upd:
                    b = self.base.get(edge)
                    upd[edge] = [b["error_probability"] if b else 0.0, e[1], b]
                for x in probs:
                    upd[edge][0] = _xor(upd[edge][0], x)
            for (u, v), (pp, ob, b) in upd.items():
                pp = min(max(pp, 1e-15), 0.5)
                w = math.log((1 - pp) / pp)
                fid = set(b["fault_ids"]) if b else ({0} if ob else set())
                if v is None:
                    m.add_boundary_edge(u, fault_ids=fid, weight=w, error_probability=pp, merge_strategy="replace")
                else:
                    m.add_edge(u, v, fault_ids=fid, weight=w, error_probability=pp, merge_strategy="replace")
            pred = m.decode(det[s])
            fails[s] = bool(pred[0] != obs[s, 0])
            for (u, v), (pp, ob, b) in upd.items():   # restore
                if b is None:     # edge absent from the base graph: park it at a negligible probability
                    fid = {0} if ob else set()
                    w0 = math.log((1 - 1e-12) / 1e-12)
                    if v is None:
                        m.add_boundary_edge(u, fault_ids=fid, weight=w0, error_probability=1e-12, merge_strategy="replace")
                    else:
                        m.add_edge(u, v, fault_ids=fid, weight=w0, error_probability=1e-12, merge_strategy="replace")
                    continue
                if v is None:
                    m.add_boundary_edge(u, fault_ids=set(b["fault_ids"]), weight=b["weight"],
                                        error_probability=b["error_probability"], merge_strategy="replace")
                else:
                    m.add_edge(u, v, fault_ids=set(b["fault_ids"]), weight=b["weight"],
                               error_probability=b["error_probability"], merge_strategy="replace")
        return fails
