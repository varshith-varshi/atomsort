"""
M5: render the demo video (MP4, 1920x1080, ~80 s) and a GIF (960 px) for projectors.

  .venv/bin/python demo/make_video.py            -> demo/atomsort_demo.mp4, demo/atomsort_demo.gif

Sections: title (4 s) -> AtomSort stage walkthrough (P model, Darmstadt-like timing, 32x32) -> AtomSort v6 vs Tetris on
the same loaded 46x46 array on a common hardware clock -> results card (numbers read from results/m3/heldout_grid.csv,
NEW held-out set) -> limits card. Plans are the real planners; losses are one seeded draw of the paper's loss model.
"""
from __future__ import annotations
import csv, math, os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter

from atomsort.config_v2 import V2Config
from atomsort.eval.benchmark import get_planner
from atomsort.v5.planner import plan_v5
from atomsort.v6.planner import plan_v6
from atomsort.v5.demo_trace import trace
from atomsort.v5.timemodel import digest, CompactDigest
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import instance

DEEP, TEAL, MINT, BG, LOSS, TGT = "#003134", "#007173", "#3CCB9A", "#F4FBF7", "#d6453d", "#cfeee0"
HERE = os.path.dirname(__file__)
FPS = 25
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 20})


class Board:
    def __init__(self, ax, occ, tgt, title):
        self.N = occ.shape[0]; self.grid = occ.astype(np.int8).copy(); self.tgt = tgt
        self.ax = ax; self.lost = 0; self.k = 0; self.flash = []
        ax.set_xlim(-0.5, self.N - 0.5); ax.set_ylim(self.N - 0.5, -0.5); ax.set_aspect("equal"); ax.axis("off")
        r, c = np.nonzero(tgt)
        ax.add_patch(plt.Rectangle((c.min() - .5, r.min() - .5), c.max() - c.min() + 1, r.max() - r.min() + 1,
                                   color=TGT, zorder=0))
        s = (560 / self.N) ** 2 * 0.35
        self.sc_a = ax.scatter([], [], s=s, color=DEEP, zorder=2)
        self.sc_m = ax.scatter([], [], s=s, color=MINT, zorder=3)
        self.sc_l = ax.scatter([], [], s=s * 1.6, color=LOSS, marker="x", linewidths=3, zorder=4)
        self.title = ax.set_title(title, color=DEEP, fontsize=26, fontweight="bold", pad=12)

    def apply(self, m):
        R, C, dR, dC = m["r"], m["c"], m["dr"], m["dc"]
        moved = []
        sub = [(i, j) for i, r in enumerate(R) for j, c in enumerate(C) if self.grid[r, c]]
        for i, j in sub:
            self.grid[R[i], C[j]] = 0
        for i, j in sub:
            moved.append((R[i] + dR[i], C[j] + dC[j]))
        for r, c in moved:
            self.grid[r, c] = 2
        for r, c in m["lost"]:
            self.grid[r, c] = 0; self.flash.append([r, c, 8]); self.lost += 1

    def lose_planning(self, cells):
        for r, c in cells:
            self.grid[r, c] = 0; self.flash.append([r, c, 8]); self.lost += 1

    def render(self):
        a = np.argwhere(self.grid == 1); m = np.argwhere(self.grid == 2)
        self.sc_a.set_offsets(a[:, ::-1] if len(a) else np.empty((0, 2)))
        self.sc_m.set_offsets(m[:, ::-1] if len(m) else np.empty((0, 2)))
        self.flash = [f for f in self.flash if f[2] > 0]
        for f in self.flash:
            f[2] -= 1
        self.sc_l.set_offsets(np.array([[f[1], f[0]] for f in self.flash]) if self.flash else np.empty((0, 2)))
        self.grid[self.grid == 2] = 1


def plan_pair(N, p, seed, prof_name, model="P"):
    _, named = profiles()
    prof = named[prof_name]
    occ, tgt = instance(p, seed, N, 0.6)
    cfg = V2Config(uniform_displacement=(model == "U"), **prof.planner_overrides())
    out = {}
    for name, f in (("AtomSort v6", lambda: plan_v6(occ, tgt, cfg, prof)), ("Tetris", lambda: get_planner("tetris")(occ, tgt, cfg))):
        import time
        f(); f()                                   # warm-up (numba compilation/cache load is not planning time)
        t0 = time.perf_counter(); pl = f(); tp = time.perf_counter() - t0
        tr = trace(occ, pl.moves, cfg, prof, rng=[seed, N, len(name)], t_plan_s=tp)
        ev = CompactDigest.of(digest(occ, pl.moves, tgt, cfg)).evaluate(prof, tp)
        out[name] = dict(tr=tr, ev=ev, chosen=pl.info.get("chosen", ""))
    return occ, tgt, out


def card(writer, fig, lines, secs, big=None):
    fig.clf(); fig.set_facecolor(DEEP)
    y = 0.72 if big else 0.62
    if big:
        fig.text(0.5, 0.82, big, ha="center", va="center", color="white", fontsize=54, fontweight="bold")
    for i, (txt, col, fs) in enumerate(lines):
        fig.text(0.5, y - i * 0.085, txt, ha="center", va="center", color=col, fontsize=fs)
    for _ in range(int(secs * FPS)):
        writer.grab_frame()


def headline_numbers(col="best17|rel"):
    """v6 vs the given reference column on test set 2 (results/m6/v6_heldout_grid.csv), min/max over loadings."""
    path = os.path.join(HERE, "..", "results", "m6", "v6_heldout_grid.csv")
    rows = [r for r in csv.DictReader(open(path)) if r["named"] == "True"]
    out = {}
    for nm in ("spec", "darmstadt", "barredo"):
        for m in "UP":
            v = [float(r[col]) for r in rows if r["profile"] == nm and r["model"] == m]
            out[(nm, m)] = (min(v), max(v))
    return out


def main():
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    writer = FFMpegWriter(fps=FPS, bitrate=6000)
    mp4 = os.path.join(HERE, "atomsort_demo.mp4")
    with writer.saving(fig, mp4, dpi=100):
        card(writer, fig, [("Rearranging single atoms into defect-free arrays", "#bfe5d6", 30),
                           ("for neutral-atom quantum computers", "#bfe5d6", 30),
                           ("simulation · real planners · paper loss model", MINT, 22)], 4.0, big="AtomSort")
        # --- stage walkthrough
        occ, tgt, pair = plan_pair(32, 0.5, 777, "spec")
        tr = pair["AtomSort v6"]["tr"]
        fig.clf(); fig.set_facecolor(BG)
        ax = fig.add_axes([0.03, 0.06, 0.5, 0.82]); b = Board(ax, occ, tgt, "AtomSort v6 · 32×32 · P model · fast (spec) timing")
        info = fig.text(0.58, 0.80, "", color=DEEP, fontsize=34, fontweight="bold")
        sub = fig.text(0.58, 0.72, "", color=TEAL, fontsize=24)
        cnt = fig.text(0.58, 0.45, "", color=DEEP, fontsize=26, family="DejaVu Sans Mono", linespacing=1.6)
        expl = {"planning": "The planner reads the camera image\nand computes the moves.",
                "reservoir supply": "Rows move atoms in from the reservoir\nwhere a column is short.",
                "column compression": "Columns slide atoms into the target.\nOne AOD move shifts many atoms at once.",
                "relay repair": "Remaining holes are filled by relays:\nneighbours shift one site each.",
                "relay repair (batched)": "Independent relays share one AOD move\n(fewer moves, less time)."}
        moves = tr["moves"]
        T_end = moves[-1]["t"] if moves else tr["t_plan_ms"]
        n_frames = int(26 * FPS)
        ms_per_frame = T_end / n_frames
        k, clock = 0, 0.0
        for f in range(n_frames + FPS * 2):
            clock += ms_per_frame
            if clock < tr["t_plan_ms"]:
                st = "planning"
            else:
                if f == 0 or (k == 0 and tr["lost_planning"] and b.lost == 0):
                    b.lose_planning(tr["lost_planning"])
                while k < len(moves) and moves[k]["t"] <= clock:
                    b.apply(moves[k]); k += 1
                st = moves[min(k, len(moves) - 1)]["stage"] if k < len(moves) else "done"
            b.render()
            info.set_text("Defect-free target" if st == "done" and b.grid[tgt].all() else st.capitalize())
            sub.set_text(expl.get(st, "Every target site is filled." if st == "done" else ""))
            cnt.set_text(f"atoms lost   {b.lost:4d}\nmoves        {k:4d} / {len(moves)}\n"
                         f"elapsed      {min(clock, T_end):6.1f} ms")
            writer.grab_frame()
        # --- side by side
        occ, tgt, pair = plan_pair(46, 0.5, 4242, "darmstadt")
        fig.clf(); fig.set_facecolor(BG)
        fig.text(0.5, 0.955, "Same loaded array, same hardware (Darmstadt-like, P model, 46×46, ~1060 atoms)",
                 ha="center", color=DEEP, fontsize=26, fontweight="bold")
        boards, txts = {}, {}
        for i, name in enumerate(("AtomSort v6", "Tetris")):
            ax = fig.add_axes([0.02 + 0.5 * i, 0.16, 0.46, 0.72])
            ch = pair[name]["chosen"]
            boards[name] = Board(ax, occ, tgt, name + (f" (selector chose {ch})" if ch not in ("", "core", "tetris") else ""))
            txts[name] = fig.text(0.25 + 0.5 * i, 0.07, "", ha="center", color=DEEP, fontsize=22,
                                  family="DejaVu Sans Mono")
        clock_t = fig.text(0.5, 0.02, "", ha="center", color=TEAL, fontsize=22)
        T_end = max(pair[n]["tr"]["moves"][-1]["t"] for n in pair)
        n_frames = int(32 * FPS); dt = T_end / n_frames
        ks = {n: 0 for n in pair}; clock = 0.0; plan_done = {n: False for n in pair}
        for f in range(n_frames + 3 * FPS):
            clock += dt
            for n, d in pair.items():
                tr, bd = d["tr"], boards[n]
                if not plan_done[n] and clock >= tr["t_plan_ms"]:
                    bd.lose_planning(tr["lost_planning"]); plan_done[n] = True
                if plan_done[n]:
                    while ks[n] < len(tr["moves"]) and tr["moves"][ks[n]]["t"] <= clock:
                        bd.apply(tr["moves"][ks[n]]); ks[n] += 1
                bd.render()
                done = ks[n] >= len(tr["moves"])
                txts[n].set_text(f"lost {bd.lost:3d}   moves {ks[n]:3d}/{len(tr['moves'])}   "
                                 f"{min(clock, tr['moves'][-1]['t']):6.1f} ms" + ("  ✓" if done else ""))
            clock_t.set_text(f"hardware clock {clock:6.1f} ms   ·   expected loss (analytic): AtomSort "
                             f"{pair['AtomSort v6']['ev']['exp_losses_plan']:.1f}, Tetris {pair['Tetris']['ev']['exp_losses_plan']:.1f} atoms")
            writer.grab_frame()
        # --- results + limits
        h = headline_numbers()
        card(writer, fig, [
            ("Charged atom loss vs the best of 17 reference planners (range over loading 0.5–0.6)", "white", 28),
            (f"fast hardware (spec):   U {h[('spec', 'U')][0]:+.0f}…{h[('spec', 'U')][1]:+.0f}%   P {h[('spec', 'P')][0]:+.0f}…{h[('spec', 'P')][1]:+.0f}%", MINT, 28),
            (f"Darmstadt-like:          U {h[('darmstadt', 'U')][0]:+.0f}…{h[('darmstadt', 'U')][1]:+.0f}%   P {h[('darmstadt', 'P')][0]:+.0f}…{h[('darmstadt', 'P')][1]:+.0f}%", MINT, 28),
            (f"slow (Barredo 2016):    U {h[('barredo', 'U')][0]:+.0f}…{h[('barredo', 'U')][1]:+.0f}%   P {h[('barredo', 'P')][0]:+.0f}…{h[('barredo', 'P')][1]:+.0f}%", MINT, 28),
            ("new held-out set, 1200 arrays of ~1000 atoms, simulation", "#bfe5d6", 22)], 7.0, big="Results")
        card(writer, fig, [("Simulation only — no hardware validation yet", "white", 30),
                           ("Gains depend on the hardware's move timing (shown above)", "#bfe5d6", 26),
                           ("Above a few thousand atoms the selector falls back to Tetris-style plans", "#bfe5d6", 26),
                           ("SLM parallel assembly can be better on some hardware (see paper)", "#bfe5d6", 26),
                           ("github.com/<your-repo> · open source (MIT)", MINT, 24)], 6.0, big="Honest limits")
    gif = os.path.join(HERE, "atomsort_demo.gif")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                    "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse",
                    gif], check=True)
    print("wrote", mp4, os.path.getsize(mp4) // 1024, "KB;", gif, os.path.getsize(gif) // 1024, "KB")


if __name__ == "__main__":
    main()
