# M4: AOD planning (AtomSort v5) vs SLM parallel assembly — a MODEL comparison

Metric: expected defects in the target after ONE pass, D = −ln P(defect-free) (lower is better), planning/compute time charged as vacuum loss. NEW held-out scaling instances (30 per cell). Assumptions: experiments/m4/config.json (`_assumptions`), restated in plain language at the end.

## τ = 30 s, P model, p = 0.55

| AOD timing | atoms | v5 D | best AOD ref D | SLM constant-time (57 ms) D: 0.996 moved / 0.9931 moved / 0.996 all | SLM frame-limited D (T ms) | break-even SLM survival s* (constant / frame) |
|---|---|---|---|---|---|---|
| spec | 562 | 5.6 | 6.5 | 2.1 / 3.1 / 2.1 | 1.8 (29) | 0.9862 / 0.9853 |
| spec | 1161 | 14.1 | 16.7 | 4.6 / 6.9 / 4.6 | 4.1 (39) | 0.9840 / 0.9834 |
| spec | 2696 | 37.9 | 43.6 | 10.4 / 15.5 / 10.4 | 10.3 (55) | 0.9805 / 0.9804 |
| spec | 5497 | 103.4 | 106.4 | 21.2 / 31.7 / 21.3 | 23.7 (78) | 0.9734 / 0.9741 |
| spec | 7915 | 164.5 | 167.9 | 30.6 / 45.7 / 30.6 | 36.4 (91) | 0.9706 / 0.9717 |
| psca_atlas | 562 | 5.7 | 6.6 | 2.1 / 3.1 / 2.1 | 1.8 (29) | 0.9859 / 0.9850 |
| psca_atlas | 1161 | 14.8 | 17.1 | 4.6 / 6.9 / 4.6 | 4.1 (39) | 0.9832 / 0.9826 |
| psca_atlas | 2696 | 43.1 | 45.0 | 10.4 / 15.5 / 10.4 | 10.3 (55) | 0.9775 / 0.9774 |
| psca_atlas | 5497 | 110.7 | 111.8 | 21.2 / 31.7 / 21.3 | 23.7 (78) | 0.9718 / 0.9725 |
| psca_atlas | 7915 | 176.9 | 178.8 | 30.6 / 45.7 / 30.6 | 36.4 (91) | 0.9684 / 0.9696 |
| darmstadt | 562 | 6.0 | 6.8 | 2.1 / 3.1 / 2.1 | 1.8 (29) | 0.9847 / 0.9838 |
| darmstadt | 1161 | 16.5 | 17.6 | 4.6 / 6.9 / 4.6 | 4.1 (39) | 0.9808 / 0.9802 |
| darmstadt | 2696 | 45.1 | 46.5 | 10.4 / 15.5 / 10.4 | 10.3 (55) | 0.9766 / 0.9765 |
| darmstadt | 5497 | 114.6 | 115.5 | 21.2 / 31.7 / 21.3 | 23.7 (78) | 0.9709 / 0.9715 |
| darmstadt | 7915 | 182.5 | 184.2 | 30.6 / 45.7 / 30.6 | 36.4 (91) | 0.9674 / 0.9686 |
| caltech | 562 | 6.5 | 7.0 | 2.1 / 3.1 / 2.1 | 1.8 (29) | 0.9833 / 0.9824 |
| caltech | 1161 | 17.5 | 18.3 | 4.6 / 6.9 / 4.6 | 4.1 (39) | 0.9798 / 0.9792 |
| caltech | 2696 | 47.7 | 48.8 | 10.4 / 15.5 / 10.4 | 10.3 (55) | 0.9753 / 0.9753 |
| caltech | 5497 | 122.2 | 122.1 | 21.2 / 31.7 / 21.3 | 23.7 (78) | 0.9691 / 0.9697 |
| caltech | 7915 | 194.6 | 195.6 | 30.6 / 45.7 / 30.6 | 36.4 (91) | 0.9653 / 0.9665 |
| barredo | 562 | 6.8 | 7.2 | 2.1 / 3.1 / 2.1 | 1.8 (29) | 0.9828 / 0.9818 |
| barredo | 1161 | 18.5 | 19.1 | 4.6 / 6.9 / 4.6 | 4.1 (39) | 0.9784 / 0.9778 |
| barredo | 2696 | 52.2 | 52.4 | 10.4 / 15.5 / 10.4 | 10.3 (55) | 0.9729 / 0.9728 |
| barredo | 5497 | 138.3 | 135.1 | 21.2 / 31.7 / 21.3 | 23.7 (78) | 0.9655 / 0.9662 |
| barredo | 7915 | 222.4 | 220.7 | 30.6 / 45.7 / 30.6 | 36.4 (91) | 0.9606 / 0.9617 |

## τ = 100 s, P model, p = 0.55

| AOD timing | atoms | v5 D | best AOD ref D | SLM constant-time (57 ms) D: 0.996 moved / 0.9931 moved / 0.996 all | SLM frame-limited D (T ms) | break-even SLM survival s* (constant / frame) |
|---|---|---|---|---|---|---|
| spec | 562 | 5.5 | 6.5 | 1.6 / 2.7 / 1.7 | 1.5 (29) | 0.9851 / 0.9849 |
| spec | 1161 | 13.6 | 16.6 | 3.6 / 5.8 / 3.6 | 3.4 (39) | 0.9833 / 0.9831 |
| spec | 2696 | 35.6 | 42.9 | 8.0 / 13.2 / 8.1 | 8.0 (55) | 0.9805 / 0.9805 |
| spec | 5497 | 89.6 | 104.0 | 16.4 / 26.9 / 16.5 | 17.2 (78) | 0.9760 / 0.9762 |
| spec | 7915 | 147.2 | 163.5 | 23.7 / 38.8 / 23.7 | 25.4 (91) | 0.9727 / 0.9730 |
| psca_atlas | 562 | 5.5 | 6.5 | 1.6 / 2.7 / 1.7 | 1.5 (29) | 0.9850 / 0.9847 |
| psca_atlas | 1161 | 13.9 | 16.7 | 3.6 / 5.8 / 3.6 | 3.4 (39) | 0.9829 / 0.9827 |
| psca_atlas | 2696 | 36.8 | 43.3 | 8.0 / 13.2 / 8.1 | 8.0 (55) | 0.9798 / 0.9798 |
| psca_atlas | 5497 | 102.2 | 105.6 | 16.4 / 26.9 / 16.5 | 17.2 (78) | 0.9724 / 0.9726 |
| psca_atlas | 7915 | 162.7 | 166.8 | 23.7 / 38.8 / 23.7 | 25.4 (91) | 0.9697 / 0.9700 |
| darmstadt | 562 | 5.6 | 6.5 | 1.6 / 2.7 / 1.7 | 1.5 (29) | 0.9848 / 0.9846 |
| darmstadt | 1161 | 14.1 | 16.8 | 3.6 / 5.8 / 3.6 | 3.4 (39) | 0.9827 / 0.9825 |
| darmstadt | 2696 | 41.2 | 43.8 | 8.0 / 13.2 / 8.1 | 8.0 (55) | 0.9769 / 0.9769 |
| darmstadt | 5497 | 103.8 | 106.7 | 16.4 / 26.9 / 16.5 | 17.2 (78) | 0.9721 / 0.9723 |
| darmstadt | 7915 | 164.6 | 168.4 | 23.7 / 38.8 / 23.7 | 25.4 (91) | 0.9692 / 0.9696 |
| caltech | 562 | 5.6 | 6.6 | 1.6 / 2.7 / 1.7 | 1.5 (29) | 0.9847 / 0.9844 |
| caltech | 1161 | 15.9 | 17.0 | 3.6 / 5.8 / 3.6 | 3.4 (39) | 0.9802 / 0.9800 |
| caltech | 2696 | 42.5 | 44.5 | 8.0 / 13.2 / 8.1 | 8.0 (55) | 0.9765 / 0.9765 |
| caltech | 5497 | 106.0 | 108.7 | 16.4 / 26.9 / 16.5 | 17.2 (78) | 0.9715 / 0.9717 |
| caltech | 7915 | 168.2 | 171.8 | 23.7 / 38.8 / 23.7 | 25.4 (91) | 0.9686 / 0.9689 |
| barredo | 562 | 5.7 | 6.7 | 1.6 / 2.7 / 1.7 | 1.5 (29) | 0.9844 / 0.9841 |
| barredo | 1161 | 16.2 | 17.3 | 3.6 / 5.8 / 3.6 | 3.4 (39) | 0.9799 / 0.9797 |
| barredo | 2696 | 43.9 | 45.6 | 8.0 / 13.2 / 8.1 | 8.0 (55) | 0.9759 / 0.9758 |
| barredo | 5497 | 110.9 | 112.6 | 16.4 / 26.9 / 16.5 | 17.2 (78) | 0.9704 / 0.9706 |
| barredo | 7915 | 176.6 | 179.3 | 23.7 / 38.8 / 23.7 | 25.4 (91) | 0.9671 / 0.9675 |

## When to use which (in this model)

- τ = 30 s, U model: **SLM**: 75 cells
- τ = 30 s, P model: **SLM**: 75 cells
- τ = 100 s, U model: **SLM**: 75 cells
- τ = 100 s, P model: **SLM**: 75 cells

AOD (v5) = v5 beats even the optimistic SLM setting (0.996 per moved atom only); SLM = SLM beats v5 even in its pessimistic setting (0.9931 for every target atom); otherwise the answer depends on the SLM's per-atom loss, and s* is the break-even value.

## Interpretation (read with the assumptions)

- **In this model SLM parallel assembly has fewer expected target defects than AOD planning (AtomSort v5 included) in every cell**, even with the pessimistic SLM loss (0.9931 applied to every target atom).
- Break-even: SLM would lose to AtomSort only if its survival per moved atom fell below s* = 0.958–0.988 at ≈500–1300 atoms (lower for larger arrays). Published SLM values are 0.996 (Knottnerus) and 0.9931 (Hoare).
- Why: in the AOD model every moved atom pays two hand-offs (0.995 each, the problem specification) plus transport and the sort time; the SLM model pays one per-atom factor and a short, size-independent time.
- The model leans towards SLM: no transfer between SLM and AOD traps, per-atom loss independent of the distance and of the number of hologram frames (Lin et al.'s step-size-dependent loss is in their supplement, which we could not read), no heating, and Lin et al.'s two-GPU hologram pipeline assumed. It also leans against AOD: our hand-off survival (0.995) is below the best reported AOD transfers (99.81% one-way, Manetsch 2025).
- What still favours AOD planning: machines without a fast SLM (most current AOD rearrangement setups), repair of the few holes left after an SLM pass (a hybrid), and zoned architectures that shuttle atoms with AODs. These are not modelled here.
- Honest conclusion: **this comparison does not support a claim that AOD planning beats SLM assembly.** AtomSort's claim is limited to AOD-based rearrangement.

## Assumptions in plain language

- SLM atoms start in SLM traps: no AOD<->SLM transfer loss (Lin and Knottnerus load directly into SLM tweezers).
- Per-atom SLM loss applies once per assembly pass; 'moved' = only atoms whose assignment moves them (optimistic for SLM), 'all_target' = every target atom (pessimistic: Knottnerus quote it per tweezer per cycle).
- Frame-limited transport: frames = ceil(d_max * spacing / step); d_max from the min sum d^2 assignment (Lin) or a near-bottleneck one, the smaller is used (favourable to SLM).
- One assembly pass on both sides; repair rounds are not modelled. The SLM step-size-dependent loss (Lin Fig. S4, supplement not read) is not modelled.
- AOD side: AtomSort v5 (frozen policy) and the best of tetris / tetris-repair / lr1, with idle planning time charged; same per-atom loss model as the rest of the paper.
