"""
HiPARS (authors' code, external/resorting @ 6322030) on v6 TEST SET 2 (no tuning; same arrays, timings and metric as
results/m6/V6_BENCHMARK.md).  HiPARS needs per-tone displacements AND transport in the gaps between rows/columns of
static traps, i.e. a different hardware model from ours: its plans are evaluated with OUR loss and time models
(one pick-up + drop per carried atom per composite move, s_t per site of the atom's own path, each sub-step a motion
segment timed by its largest displacement; all atoms decay over sorting + planning time), but NOT with our legality
checker (their code enforces their own AOD rules). P model only (the U model has one shared displacement).
Reproduction caveat (results/m7/HIPARS_REPRODUCTION.md): our runs of their code give sequences 29 % slower than the
paper's reported time at n_t = 400, f = 0.75.

  python -m experiments.m7.hipars_bench gen --procs 8     -> results/m7/test2_hipars_{heldout,targets,scaling}.pkl
  python -m experiments.m7.hipars_bench time              -> results/m7/idle_test2_hipars.csv   (idle machine)
  python -m experiments.m7.hipars_bench report            -> results/m7/HIPARS_BENCHMARK.md, hipars_grid.csv
"""
from __future__ import annotations
import csv, math, os, pickle, sys, time
from multiprocessing import Pool
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "results", "m7")
LABEL = "HiPARS (reproduction 29% slower than the paper's reported time; different hardware model: gap transport)"


def _lib():
    sys.path.insert(0, os.path.join(ROOT, "external", "resorting", "resorting_pip", "hipars"))
    import resorting_cpp
    from experiments.m7.hipars_repro import configure
    configure()
    return resorting_cpp


def plan(lib, occ, tgt):
    rr, cc = np.nonzero(tgt)
    r0, r1, c0, c1 = rr.min(), rr.max() + 1, cc.min(), cc.max() + 1
    return lib.sortParallel(occ.copy(), int(r0), int(r1), int(c0), int(c1), tgt[r0:r1, c0:c1].copy())


def digest(occ, tgt, moves, cfg):
    """CompactDigest of a HiPARS plan under our loss/time model + replay checks."""
    from atomsort.v5.timemodel import PlanDigest, CompactDigest
    ids = np.full(occ.shape, -1, int); ids[occ] = np.arange(int(occ.sum()))
    n = int(occ.sum())
    H = np.zeros(n); nmv = np.zeros(n, int); dist = np.zeros(n)
    lsh, lst = math.log(cfg.s_handoff), math.log(cfg.s_transport_per_site)
    seg_d, seg_m = [], []
    ok = True
    for k, mv in enumerate(moves):
        st = mv.steps
        R0 = np.array(st[0].rowSelection); C0 = np.array(st[0].colSelection)
        R1 = np.array(st[-1].rowSelection); C1 = np.array(st[-1].colSelection)
        if not (np.allclose(R0, np.round(R0)) and np.allclose(C0, np.round(C0)) and np.allclose(R1, np.round(R1))
                and np.allclose(C1, np.round(C1))):
            ok = False
        R0i, C0i, R1i, C1i = (np.round(x).astype(int) for x in (R0, C0, R1, C1))
        # per tone path length per sub-step
        dr = [np.abs(np.array(b.rowSelection) - np.array(a.rowSelection)) for a, b in zip(st[:-1], st[1:])]
        dc = [np.abs(np.array(b.colSelection) - np.array(a.colSelection)) for a, b in zip(st[:-1], st[1:])]
        for s_r, s_c in zip(dr, dc):
            seg_d.append(math.hypot(s_r.max(initial=0.0), s_c.max(initial=0.0))); seg_m.append(k)
        who = ids[np.ix_(R0i, C0i)]
        moved = []
        for i in range(len(R0i)):
            for j in range(len(C0i)):
                a = who[i, j]
                if a < 0:
                    continue
                d = sum(math.hypot(s_r[i], s_c[j]) for s_r, s_c in zip(dr, dc))
                H[a] += 2 * lsh + d * lst; nmv[a] += 1; dist[a] += d
                moved.append((a, R1i[i], C1i[j]))
        ids[np.ix_(R0i, C0i)] = -1
        for a, r, c in moved:
            if ids[r, c] >= 0:
                ok = False                                  # two atoms in one trap (cannot happen in their model)
            ids[r, c] = a
    tid = ids[tgt]; tid = tid[tid >= 0]
    filled = bool((ids[tgt] >= 0).all())
    dg = PlanDigest(H=H, seg_d=np.asarray(seg_d, float), seg_move=np.asarray(seg_m, int), n_moves=len(moves),
                    n_handoffs=int(nmv.sum()), target_handoffs=int(nmv[tid].sum()), atom_distance=float(dist.sum()),
                    filled=filled, in_target=tid)
    return CompactDigest.of(dg), dict(ok=ok, conserved=int((ids >= 0).sum()) == n, filled=filled)


def _gen(job):
    what, m, N, p, seed, shape = job
    os.environ["OMP_NUM_THREADS"] = "1"
    from experiments.m6.sets import make_instance
    from atomsort.config_v2 import V2Config
    lib = _lib()
    occ, tgt = make_instance(what, m, N, p, seed, shape)
    res = plan(lib, occ, tgt)
    out = dict(model=m, N=N, p=p, seed=seed, shape=shape, atoms=int(occ.sum()), target=int(tgt.sum()))
    if res is None:
        out.update(cd=None, check=dict(ok=False, conserved=False, filled=False), n_moves=0)
        return out
    cd, chk = digest(occ, tgt, res, V2Config(uniform_displacement=False))
    out.update(cd=cd, check=chk, n_moves=len(res))
    return out


def gen(procs):
    from experiments.m6.sets import jobs
    for what in ("heldout", "targets", "scaling"):
        js = [j for j in jobs("test2", what) if j[1] == "P"]
        t0 = time.time()
        with Pool(procs) as pool:
            res = pool.map(_gen, js, chunksize=4)
        pickle.dump(dict(results=res), open(os.path.join(OUT, f"test2_hipars_{what}.pkl"), "wb"))
        bad = sum(1 for r in res if not (r["check"]["ok"] and r["check"]["conserved"]))
        print(f"{what}: {len(res)} arrays, {sum(r['check']['filled'] for r in res)} filled, {bad} replay problems "
              f"({time.time() - t0:.0f}s)", flush=True)


def idle_time(which="test2"):
    """Idle-machine planning time (median of 3): one thread (headline, as all other planners) and all threads."""
    from experiments.m6.sets import jobs, make_instance
    from experiments.m3.idle_timing import loadavg
    rows = []
    for threads in (1, 16):
        os.environ["OMP_NUM_THREADS"] = str(threads)
        import importlib
        lib = _lib()
        try:
            import ctypes
            ctypes.CDLL("libgomp.so.1").omp_set_num_threads(threads)
        except OSError:
            pass
        for what in ("heldout", "targets", "scaling"):
            for job in [j for j in jobs(which, what) if j[1] == "P"]:
                _, m, N, p, seed, shape = job
                occ, tgt = make_instance(what, m, N, p, seed, shape)
                plan(lib, occ, tgt)
                ts = []
                for _ in range(3):
                    t0 = time.perf_counter(); plan(lib, occ, tgt); ts.append((time.perf_counter() - t0) * 1e3)
                rows.append(dict(set=what, N=N, p=p, seed=seed, shape=shape or "", threads=threads, ms=float(np.median(ts))))
            print(f"  threads={threads} {what} done, load {loadavg()}", flush=True)
    with open(os.path.join(OUT, f"idle_{which}_hipars.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "gen":
        gen(int(sys.argv[3]) if len(sys.argv) > 3 else 8)
    elif a == "time":
        idle_time(sys.argv[2] if len(sys.argv) > 2 else "test2")
    elif a == "report":
        from experiments.m7.hipars_report import main as rep
        rep()
