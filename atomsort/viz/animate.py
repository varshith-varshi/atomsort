"""
Visualise plans.

    before_after(occ, plan, target, "out.png")        # initial | final
    animate_plan(occ, plan, target, "out.gif")        # one frame per AOD move

Drawing conventions: grey squares = target sites, dark dots = atoms, the
atoms picked by the current move are highlighted with arrows to their
destination, and the AOD tones (rows R, columns C) are drawn as thin lines
so that the rank-1 (row-set x column-set) structure is visible.
"""
from __future__ import annotations
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

from ..config import Config, DEFAULT
from ..model.legality import apply_move

INK, MUTED, TGT, HL, TONE = "#0b0b0b", "#9a9893", "#e7e5df", "#eb6834", "#2a78d6"


def draw_state(ax, occ, target, move=None, title=""):
    ax.clear()
    n_r, n_c = occ.shape
    tr, tc = np.nonzero(target)
    ax.scatter(tc, tr, s=(260 / max(n_r, n_c)) ** 2 * 1.6, marker="s", c=TGT, linewidths=0, zorder=0)
    r, c = np.nonzero(occ)
    ax.scatter(c, r, s=(170 / max(n_r, n_c)) ** 2, c=INK, linewidths=0, zorder=2)
    if move is not None:
        for row in move.rows:
            ax.axhline(row, color=TONE, lw=0.6, alpha=0.5, zorder=1)
        for col in move.cols:
            ax.axvline(col, color=TONE, lw=0.6, alpha=0.5, zorder=1)
        for i, row in enumerate(move.rows):
            for j, col in enumerate(move.cols):
                if occ[row, col]:
                    ax.scatter([col], [row], s=(170 / max(n_r, n_c)) ** 2, c=HL, zorder=3)
                    ax.annotate("", xy=(col + move.dc[j], row + move.dr[i]), xytext=(col, row),
                                arrowprops=dict(arrowstyle="->", color=HL, lw=1.2), zorder=4)
    ax.set_xlim(-0.7, n_c - 0.3); ax.set_ylim(n_r - 0.3, -0.7)
    ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=10, color=INK)


def _final(occ, plan, cfg):
    cur = occ.copy()
    for m in plan.moves:
        cur = apply_move(cur, m, cfg, check=True)
    return cur


def before_after(occ, plan, target, path, cfg: Config = DEFAULT, dpi=150):
    fin = _final(occ, plan, cfg)
    fig, axs = plt.subplots(1, 2, figsize=(8, 4.2))
    draw_state(axs[0], occ, target, title=f"before: {int(occ.sum())} atoms, {int((target & ~occ).sum())} holes")
    draw_state(axs[1], fin, target, title=f"after {len(plan)} AOD moves ({plan.planner}): "
                                         f"{int((target & ~fin).sum())} holes")
    fig.tight_layout()
    fig.savefig(path, dpi=dpi)
    plt.close(fig)
    return path


def animate_plan(occ, plan, target, path, cfg: Config = DEFAULT, fps=4, max_frames=200, dpi=90):
    """GIF with one frame per move (subsampled to <= max_frames)."""
    states, cur = [occ.copy()], occ.copy()
    for m in plan.moves:
        cur = apply_move(cur, m, cfg, check=True)
        states.append(cur)
    idx = np.unique(np.linspace(0, len(plan.moves), min(max_frames, len(plan.moves) + 1)).astype(int))
    fig, ax = plt.subplots(figsize=(4.6, 4.8))

    def frame(k):
        i = idx[k]
        mv = plan.moves[i] if i < len(plan.moves) else None
        tag = f"move {i + 1}/{len(plan.moves)}" if mv is not None else "done"
        if mv is not None:
            tag += f"  |R|={len(mv.rows)} |C|={len(mv.cols)}"
        draw_state(ax, states[i], target, mv, f"{plan.planner}: {tag}")

    anim = FuncAnimation(fig, frame, frames=len(idx), interval=1000 / fps)
    anim.save(path, writer=PillowWriter(fps=fps))
    plt.close(fig)
    return path
