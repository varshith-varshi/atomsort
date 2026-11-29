"""
Hackathon demo video for judges (Build 2036 submission): what the AtomSort simulation does, start to finish.

  .venv/bin/python demo/make_judges_video.py        -> demo/atomsort_judges_demo.mp4 (1920x1080, 25 fps, ~2.5 min)

Scenes: title -> the problem (random loading) -> AtomSort stage walkthrough (32x32, P model, fast timing) ->
AtomSort v6 vs Tetris on the same 46x46 array on a common hardware clock (Darmstadt-like timing) -> closed loop
(sort, re-image, repair until defect-free or 3 rounds) -> results -> honest limits -> how to try it.
Every scene is a real planner run; atom losses are one seeded draw of the paper's loss model (atomsort/v5/demo_trace.py),
so a scene shows one possible run, not an average. Averages come only from the benchmark (results card).
The seeds are fixed and were not chosen by outcome (walkthrough and closed loop reuse the original demo's seed 777).
"""
from __future__ import annotations
import os, sys, time
import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter

from make_video import Board, plan_pair, headline_numbers, DEEP, TEAL, MINT, BG, LOSS, FPS
from atomsort.config_v2 import V2Config
from atomsort.v5.planner import plan_v5
from atomsort.v6.planner import plan_v6
from atomsort.v5.demo_trace import trace
from atomsort.v4.closedloop import acquire
from experiments.m1.report_timemodel_check import profiles
from experiments.m3.gen_candidates import instance

PALE = "#bfe5d6"
TEAM = "Team AtomSort  ·  Sai Varshith Indluri  ·  BMSIT&M, Bengaluru"


def card(writer, fig, big, lines, secs, foot=None):
    fig.clf(); fig.set_facecolor(DEEP)
    fig.text(0.5, 0.80, big, ha="center", va="center", color="white", fontsize=58, fontweight="bold")
    y = 0.64
    for txt, col, fs in lines:
        fig.text(0.5, y, txt, ha="center", va="center", color=col, fontsize=fs)
        y -= 0.075 if fs >= 26 else 0.065
    if foot:
        fig.text(0.5, 0.06, foot, ha="center", va="center", color=MINT, fontsize=20)
    for _ in range(int(secs * FPS)):
        writer.grab_frame()


def chapter(fig, k, title):
    fig.text(0.985, 0.975, f"{k}/5  {title}", ha="right", va="top", color=TEAL, fontsize=18, fontweight="bold")


def legend(fig, y=0.012):
    items = [("●", DEEP, "atom"), ("●", MINT, "moved in this step"), ("×", LOSS, "atom lost"), ("■", "#cfeee0", "target area")]
    x = 0.27
    for sym, col, lab in items:
        fig.text(x, y, sym, color=col, fontsize=20, fontweight="bold", va="bottom")
        fig.text(x + 0.015, y, lab, color=DEEP, fontsize=17, va="bottom")
        x += 0.035 + 0.0075 * len(lab)


def scene_problem(writer, fig):
    occ, tgt = instance(0.5, 777, 32, 0.6)
    fig.clf(); fig.set_facecolor(BG); chapter(fig, 1, "The problem")
    ax = fig.add_axes([0.03, 0.06, 0.5, 0.82])
    b = Board(ax, np.zeros_like(occ), tgt, "Camera image after loading (32 × 32 traps)")
    lines = [("Atoms load into tweezers at random:", 0), ("only about half the traps fill.", 0),
             ("A quantum computer needs the green", 3), ("block completely filled (defect-free).", 3),
             ("Moving tweezers rearrange the atoms,", 6), ("but every pick-up, every micron and", 6),
             ("every millisecond loses atoms.", 6), ("Fewer losses = more successful runs.", 8)]
    txt = [fig.text(0.57, 0.80 - i * 0.075 - (0.03 if i >= 2 else 0) - (0.03 if i >= 4 else 0) - (0.03 if i >= 7 else 0),
                    "", color=DEEP, fontsize=26) for i in range(len(lines))]
    order = np.random.default_rng(1).permutation(np.argwhere(occ))
    n = int(11 * FPS)
    for f in range(n):
        k = int(len(order) * min(1.0, f / (2.5 * FPS)))
        g = np.zeros_like(occ, dtype=np.int8)
        if k:
            g[tuple(order[:k].T)] = 1
        b.grid = g; b.render()
        t = f / FPS
        for i, (s, t0) in enumerate(lines):
            txt[i].set_text(s if t >= t0 + 0.6 else "")
            txt[i].set_fontweight("bold" if i in (2, 3, 7) else "normal")
        writer.grab_frame()
    return occ, tgt


def scene_walkthrough(writer, fig):
    occ, tgt, pair = plan_pair(32, 0.5, 777, "spec")
    tr = pair["AtomSort v6"]["tr"]
    fig.clf(); fig.set_facecolor(BG); chapter(fig, 2, "How AtomSort sorts")
    ax = fig.add_axes([0.03, 0.08, 0.5, 0.8]); b = Board(ax, occ, tgt, "AtomSort v6 · same array · fast hardware timing")
    info = fig.text(0.58, 0.80, "", color=DEEP, fontsize=36, fontweight="bold")
    sub = fig.text(0.58, 0.70, "", color=TEAL, fontsize=25, linespacing=1.4)
    cnt = fig.text(0.58, 0.40, "", color=DEEP, fontsize=27, family="DejaVu Sans Mono", linespacing=1.6)
    legend(fig)
    expl = {"planning": "Reads the camera image and computes\nthe whole move sequence (milliseconds).",
            "reservoir supply": "Rows bring atoms in from the reservoir\nwhere a column is short.",
            "column compression": "Columns slide atoms into the target.\nOne AOD move shifts many atoms at once.",
            "relay repair": "Remaining holes are filled by relays:\nneighbours shift one site each.",
            "relay repair (batched)": "Independent relays share one AOD move:\nfewer moves, less time, fewer losses."}
    moves = tr["moves"]; T_end = moves[-1]["t"]
    n_frames = int(28 * FPS); per = T_end / n_frames
    k, clock = 0, 0.0
    for f in range(n_frames + 2 * FPS):
        clock += per
        if clock < tr["t_plan_ms"]:
            st = "planning"
        else:
            if k == 0 and tr["lost_planning"] and b.lost == 0:
                b.lose_planning(tr["lost_planning"])
            while k < len(moves) and moves[k]["t"] <= clock:
                b.apply(moves[k]); k += 1
            st = moves[min(k, len(moves) - 1)]["stage"] if k < len(moves) else "done"
        b.render()
        done = st == "done"
        info.set_text("Defect-free target" if done and b.grid[tgt].all() else ("Done" if done else st.capitalize()))
        sub.set_text(expl.get(st, "Every target site is filled." if done and b.grid[tgt].all() else
                              "Some target sites lost their atom:\nthe closed loop (scene 4) repairs them."))
        cnt.set_text(f"atoms lost   {b.lost:4d}\nAOD moves    {k:4d} / {len(moves)}\nhardware     {min(clock, T_end):6.1f} ms")
        writer.grab_frame()


def scene_versus(writer, fig):
    occ, tgt, pair = plan_pair(46, 0.5, 4242, "darmstadt")
    fig.clf(); fig.set_facecolor(BG); chapter(fig, 3, "Head to head")
    fig.text(0.47, 0.918, "Same loaded array (46 × 46, ~1060 atoms), same hardware clock (Darmstadt-like timing)",
             ha="center", color=DEEP, fontsize=22, fontweight="bold")
    boards, txts = {}, {}
    for i, name in enumerate(("AtomSort v6", "Tetris (strongest published reference)")):
        key = "AtomSort v6" if i == 0 else "Tetris"
        ax = fig.add_axes([0.02 + 0.5 * i, 0.17, 0.46, 0.68])
        ch = pair[key]["chosen"]
        boards[key] = Board(ax, occ, tgt, name + (f"  (selector chose {ch})" if i == 0 and ch not in ("", "core") else ""))
        txts[key] = fig.text(0.25 + 0.5 * i, 0.105, "", ha="center", color=DEEP, fontsize=22, family="DejaVu Sans Mono")
    clock_t = fig.text(0.5, 0.055, "", ha="center", color=TEAL, fontsize=21)
    legend(fig)
    T_end = max(pair[n]["tr"]["moves"][-1]["t"] for n in pair)
    n_frames = int(30 * FPS); dt = T_end / n_frames
    ks = {n: 0 for n in pair}; clock = 0.0; started = {n: False for n in pair}
    for f in range(n_frames + 3 * FPS):
        clock += dt
        for n, d in pair.items():
            tr, bd = d["tr"], boards[n]
            if not started[n] and clock >= tr["t_plan_ms"]:
                bd.lose_planning(tr["lost_planning"]); started[n] = True
            if started[n]:
                while ks[n] < len(tr["moves"]) and tr["moves"][ks[n]]["t"] <= clock:
                    bd.apply(tr["moves"][ks[n]]); ks[n] += 1
            bd.render()
            done = ks[n] >= len(tr["moves"])
            txts[n].set_text(f"lost {bd.lost:3d}   moves {ks[n]:3d}/{len(tr['moves'])}   "
                             f"{min(clock, tr['moves'][-1]['t']):6.1f} ms" + ("  done" if done else ""))
        clock_t.set_text(f"hardware clock {clock:6.1f} ms   ·   expected loss on this array (exact, averaged over "
                         f"random losses): AtomSort {pair['AtomSort v6']['ev']['exp_losses_plan']:.1f}, "
                         f"Tetris {pair['Tetris']['ev']['exp_losses_plan']:.1f} atoms")
        writer.grab_frame()
    # one honest caption card for this array
    a, t = pair["AtomSort v6"]["ev"]["exp_losses_plan"], pair["Tetris"]["ev"]["exp_losses_plan"]
    card(writer, fig, "One array is one draw", [
        (f"On this array the expected loss is {a:.1f} (AtomSort) vs {t:.1f} (Tetris) atoms: almost the same.", "white", 26),
        ("The live counters above are one random draw of losses on top of that.", PALE, 24),
        ("The real comparison is the average over 1200 unseen arrays (next).", MINT, 24)], 6.0)


def scene_closed_loop(writer, fig):
    _, named = profiles(); prof = named["spec"]
    occ, tgt = instance(0.5, 777, 32, 0.6)
    cfg = V2Config(uniform_displacement=False, **prof.planner_overrides())
    imaging = dict(p_loss_image=0.0, p_false_pos=0.001, p_false_neg=0.001)
    rng = np.random.default_rng([777, 32, 4])
    fig.clf(); fig.set_facecolor(BG); chapter(fig, 4, "Closed loop")
    ax = fig.add_axes([0.03, 0.08, 0.5, 0.8]); b = Board(ax, occ, tgt, "Sort → re-image → repair (fast hardware timing)")
    head = fig.text(0.58, 0.80, "", color=DEEP, fontsize=36, fontweight="bold")
    sub = fig.text(0.58, 0.70, "", color=TEAL, fontsize=25, linespacing=1.4)
    cnt = fig.text(0.58, 0.40, "", color=DEEP, fontsize=27, family="DejaVu Sans Mono", linespacing=1.6)
    legend(fig)
    true = occ.copy(); total_lost = 0
    for rnd in range(1, 4):
        true, meas, _ = acquire(true, rng, imaging, cfg)
        holes = int((tgt & ~meas).sum())
        if holes == 0:
            break
        b.grid = true.astype(np.int8).copy()
        for _ in range(int(1.5 * FPS)):                     # imaging flash
            head.set_text(f"Round {rnd}: camera image"); sub.set_text(f"{holes} target sites are empty.\nPlan the repair.")
            cnt.set_text(f"round        {rnd}\natoms lost   {total_lost:4d}")
            b.render(); writer.grab_frame()
        pl = plan_v6(meas, tgt, cfg, prof)
        tr = trace(true, pl.moves, cfg, prof, rng=[777, rnd, 11])
        moves = tr["moves"]; T_end = moves[-1]["t"] if moves else 0.0
        n = int((9 if rnd == 1 else 5) * FPS); per = max(T_end, 1e-9) / n; k, clock = 0, 0.0
        b.lost = total_lost
        for f in range(n + FPS // 2):
            clock += per
            while k < len(moves) and moves[k]["t"] <= clock:
                b.apply(moves[k]); k += 1
            b.render()
            head.set_text(f"Round {rnd}: rearranging"); sub.set_text(f"{len(moves)} AOD moves planned from the image.")
            cnt.set_text(f"round        {rnd}\natoms lost   {b.lost:4d}\nhardware     {min(clock, T_end):6.1f} ms")
            writer.grab_frame()
        total_lost = b.lost
        true = tr["final"]
    ok = bool(true[tgt].all())
    for _ in range(int(3 * FPS)):
        head.set_text("Defect-free" if ok else "Not defect-free after 3 rounds")
        sub.set_text(f"after {rnd - 1 if ok else 3} rearrangement round(s)." if ok else
                     "This happens too: the benchmark reports\nthe success rate over many runs.")
        b.render(); writer.grab_frame()


def main():
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100)
    writer = FFMpegWriter(fps=FPS, bitrate=7000)
    mp4 = os.path.join(HERE, "atomsort_judges_demo.mp4")
    h = headline_numbers()
    t0 = time.time()
    with writer.saving(fig, mp4, dpi=100):
        card(writer, fig, "AtomSort", [("Loss-aware atom rearrangement for neutral-atom quantum computers", "white", 32),
                                       ("Build 2036 · prototype demo", PALE, 26),
                                       (TEAM, PALE, 24)], 5.0,
             foot="Everything shown is a simulation with the real planners and a literature-based loss model")
        scene_problem(writer, fig)
        scene_walkthrough(writer, fig)
        scene_versus(writer, fig)
        scene_closed_loop(writer, fig)
        hp = headline_numbers("psca|rel")
        card(writer, fig, "Results (fresh test set, never tuned on)", [
            ("Atoms lost by AtomSort v6 relative to PSCA, the strongest of 18 reference planners (~1000 atoms, loading 0.5–0.6)", "white", 21),
            (f"fast hardware:          U {hp[('spec', 'U')][0]:+.0f} … {hp[('spec', 'U')][1]:+.0f} %     P {hp[('spec', 'P')][0]:+.0f} … {hp[('spec', 'P')][1]:+.0f} %", MINT, 28),
            (f"Darmstadt-like:         U {hp[('darmstadt', 'U')][0]:+.0f} … {hp[('darmstadt', 'U')][1]:+.0f} %     P {hp[('darmstadt', 'P')][0]:+.0f} … {hp[('darmstadt', 'P')][1]:+.0f} %", MINT, 28),
            (f"slow (Barredo 2016):    U {hp[('barredo', 'U')][0]:+.0f} … {hp[('barredo', 'U')][1]:+.0f} %     P {hp[('barredo', 'P')][0]:+.0f} … {hp[('barredo', 'P')][1]:+.0f} %", MINT, 28),
            (f"vs the best of the 17 earlier planners: {min(v[0] for v in h.values()):+.0f} to {max(v[1] for v in h.values()):+.0f} % · lower in all 576 timing settings per model", PALE, 24),
            ("10k–20k atoms, P model: lower loss than PSCA in all 36 settings (−1 to −7 %), than v5 by 5–26 %", "white", 24),
            ("Planning 37× faster than v5 at 20,000 atoms (1.10 s → 30 ms)", "white", 24),
            ("U = all tones move together, P = each tone moves separately · paired 95 % CIs within ±0.6 points", PALE, 20)],
             11.0)
        card(writer, fig, "Honest limits", [
            ("Simulation only: not yet validated on hardware", "white", 28),
            ("U model, loading 0.55, 10k–20k atoms, fast hardware: PSCA loses up to 22 % fewer atoms", PALE, 24),
            ("PSCA is also better on 5 of 30 odd-shaped target settings", PALE, 24),
            ("Closed loop, U model, loading 0.5, fast hardware: fills defect-free less often than v5 (0.13 vs 0.23)", PALE, 24),
            ("With 10× better pick-up survival, Tetris wins in many settings", PALE, 24)], 8.0)
        card(writer, fig, "Try it", [
            ("github.com/varshith-varshi/atomsort  ·  open source (MIT)", "white", 28),
            ("demo/index.html  ·  interactive, runs offline in any browser", PALE, 24),
            ("./reproduce_all.sh headline  ·  rebuilds the results table from scratch", PALE, 24),
            ("Thank you", MINT, 34)], 5.0, foot=TEAM)
    print("wrote", mp4, os.path.getsize(mp4) // 1024, "KB in", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
