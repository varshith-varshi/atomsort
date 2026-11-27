# M2 robustness (oat) — v5 vs best fast reference, charged loss, NEW HELD-OUT (50 seeds/cell)

Δ in %, negative = v5 loses fewer atoms. W/T/L from paired bootstrap 95% CI. p = 0.7 is outside the tuning range (extrapolation) and uses p = 0.6 planning times.

Plans that changed with the loss setting (instances): core10 230, core2 270, core4 254, endres 0, hungarian 0, lr1 0, shuttle 0, tetris 0, tetris-repair 0, tetris-rr3 0

## U model

| setting | timing | p=0.5 | p=0.55 | p=0.6 | p=0.7 | v4-rt (same cells) |
|---|---|---|---|---|---|---|
| default | spec | -14.4 (W) | -17.1 (W) | -14.8 (W) | -6.8 (W) | -14 / -17 / -15 / -7 |
| default | psca_atlas | -9.6 (W) | -14.4 (W) | -15.1 (W) | -8.2 (W) | -10 / -14 / -15 / -8 |
| default | darmstadt | -9.5 (W) | -13.6 (W) | -16.6 (W) | -10.4 (W) | -10 / -15 / -17 / -10 |
| default | barredo | -12.5 (W) | -12.9 (W) | -17.1 (W) | -12.6 (W) | -3 / -11 / -17 / -13 |
| s_pair=0.98 | spec | -19.7 (W) | -22.1 (W) | -17.5 (W) | -7.1 (W) | -21 / -22 / -17 / -7 |
| s_pair=0.98 | psca_atlas | -17.4 (W) | -19.9 (W) | -17.4 (W) | -8.0 (W) | -17 / -20 / -17 / -8 |
| s_pair=0.98 | darmstadt | -16.6 (W) | -19.4 (W) | -18.1 (W) | -9.6 (W) | -17 / -19 / -18 / -10 |
| s_pair=0.98 | barredo | -10.8 (W) | -14.0 (W) | -18.0 (W) | -11.6 (W) | -9 / -15 / -18 / -12 |
| s_pair=0.995 | spec | -6.2 (W) | -10.9 (W) | -11.6 (W) | -6.4 (W) | -6 / -11 / -12 / -6 |
| s_pair=0.995 | psca_atlas | -1.3 (W) | -8.3 (W) | -12.6 (W) | -8.4 (W) | -1 / -8 / -13 / -8 |
| s_pair=0.995 | darmstadt | -10.7 (W) | -11.6 (W) | -15.2 (W) | -11.2 (W) | -4 / -10 / -15 / -11 |
| s_pair=0.995 | barredo | -13.8 (W) | -12.6 (W) | -16.3 (W) | -13.4 (W) | +2 / -7 / -16 / -13 |
| s_pair=0.999 | spec | -5.4 (W) | -3.9 (W) | -5.3 (W) | -5.6 (W) | +9 / +1 / -5 / -6 |
| s_pair=0.999 | psca_atlas | -8.9 (W) | -6.2 (W) | -8.6 (W) | -8.7 (W) | +12 / +2 / -9 / -9 |
| s_pair=0.999 | darmstadt | -12.5 (W) | -10.1 (W) | -13.1 (W) | -12.1 (W) | +8 / -2 / -13 / -12 |
| s_pair=0.999 | barredo | -15.2 (W) | -11.8 (W) | -15.3 (W) | -14.2 (W) | +11 / -2 / -15 / -14 |
| s_transport_per_site=0.9999 | spec | -20.0 (W) | -24.5 (W) | -20.3 (W) | -8.8 (W) | -20 / -25 / -20 / -9 |
| s_transport_per_site=0.9999 | psca_atlas | -15.8 (W) | -19.9 (W) | -19.7 (W) | -10.2 (W) | -16 / -20 / -20 / -10 |
| s_transport_per_site=0.9999 | darmstadt | -11.4 (W) | -17.3 (W) | -20.3 (W) | -12.2 (W) | -15 / -19 / -20 / -12 |
| s_transport_per_site=0.9999 | barredo | -13.9 (W) | -14.6 (W) | -19.3 (W) | -13.9 (W) | -5 / -13 / -19 / -14 |
| s_transport_per_site=0.998 | spec | -8.3 (W) | -11.9 (W) | -10.9 (W) | -5.3 (W) | -8 / -12 / -11 / -5 |
| s_transport_per_site=0.998 | psca_atlas | -5.1 (W) | -10.2 (W) | -11.6 (W) | -6.7 (W) | -5 / -10 / -12 / -7 |
| s_transport_per_site=0.998 | darmstadt | -8.0 (W) | -10.6 (W) | -13.6 (W) | -8.9 (W) | -6 / -11 / -14 / -9 |
| s_transport_per_site=0.998 | barredo | -11.2 (W) | -11.3 (W) | -15.0 (W) | -11.4 (W) | -1 / -9 / -15 / -11 |
| tau_vacuum=10.0 | spec | -8.8 (W) | -13.8 (W) | -15.3 (W) | -8.7 (W) | -9 / -14 / -15 / -9 |
| tau_vacuum=10.0 | psca_atlas | -10.2 (W) | -9.9 (W) | -15.7 (W) | -10.9 (W) | -1 / -9 / -16 / -11 |
| tau_vacuum=10.0 | darmstadt | -13.4 (W) | -13.8 (W) | -17.9 (W) | -13.5 (W) | -4 / -12 / -18 / -13 |
| tau_vacuum=10.0 | barredo | -15.3 (W) | -13.7 (W) | -17.7 (W) | -14.8 (W) | +2 / -7 / -18 / -15 |
| tau_vacuum=100.0 | spec | -16.6 (W) | -18.2 (W) | -14.1 (W) | -4.9 (W) | -17 / -19 / -15 / -6 |
| tau_vacuum=100.0 | psca_atlas | -15.2 (W) | -17.6 (W) | -14.7 (W) | -6.4 (W) | -15 / -18 / -15 / -6 |
| tau_vacuum=100.0 | darmstadt | -14.8 (W) | -17.5 (W) | -15.4 (W) | -7.5 (W) | -15 / -17 / -15 / -8 |
| tau_vacuum=100.0 | barredo | -10.3 (W) | -14.8 (W) | -15.9 (W) | -9.3 (W) | -10 / -15 / -16 / -9 |
| tau_vacuum=1000.0 | spec | -18.2 (W) | -19.3 (W) | -14.5 (W) | -5.3 (W) | -18 / -19 / -15 / -5 |
| tau_vacuum=1000.0 | psca_atlas | -18.0 (W) | -19.2 (W) | -14.5 (W) | -5.3 (W) | -18 / -19 / -15 / -5 |
| tau_vacuum=1000.0 | darmstadt | -18.0 (W) | -19.2 (W) | -14.6 (W) | -5.5 (W) | -18 / -19 / -15 / -6 |
| tau_vacuum=1000.0 | barredo | -17.3 (W) | -18.8 (W) | -14.7 (W) | -5.9 (W) | -17 / -19 / -15 / -6 |

## P model

| setting | timing | p=0.5 | p=0.55 | p=0.6 | p=0.7 | v4-rt (same cells) |
|---|---|---|---|---|---|---|
| default | spec | -10.8 (W) | -15.2 (W) | -13.6 (W) | -5.1 (W) | -11 / -15 / -14 / -5 |
| default | psca_atlas | -4.5 (W) | -11.6 (W) | -12.5 (W) | -4.3 (W) | -1 / -10 / -12 / -5 |
| default | darmstadt | -2.9 (W) | -6.0 (W) | -12.2 (W) | -4.4 (W) | +9 / -4 / -12 / -5 |
| default | barredo | -2.4 (W) | -2.0 (W) | -10.2 (W) | -4.5 (W) | +43 / +15 / -8 / -5 |
| s_pair=0.98 | spec | -18.0 (W) | -21.5 (W) | -17.0 (W) | -6.2 (W) | -18 / -21 / -17 / -6 |
| s_pair=0.98 | psca_atlas | -11.7 (W) | -18.1 (W) | -16.2 (W) | -5.7 (W) | -12 / -18 / -16 / -6 |
| s_pair=0.98 | darmstadt | -7.3 (W) | -11.3 (W) | -15.9 (W) | -5.7 (W) | -5 / -15 / -16 / -6 |
| s_pair=0.98 | barredo | -1.7 (W) | -6.4 (W) | -13.8 (W) | -5.6 (W) | +17 / -2 / -13 / -6 |
| s_pair=0.995 | spec | -0.6 (T) | -7.2 (W) | -8.7 (W) | -2.6 (W) | +1 / -7 / -9 / -4 |
| s_pair=0.995 | psca_atlas | -2.0 (W) | -2.9 (W) | -7.6 (W) | -2.6 (W) | +16 / +1 / -8 / -4 |
| s_pair=0.995 | darmstadt | -1.9 (W) | -1.4 (W) | -7.3 (W) | -3.3 (W) | +30 / +9 / -7 / -4 |
| s_pair=0.995 | barredo | -1.4 (W) | +1.7 (L) | -7.4 (W) | -3.2 (W) | +76 / +34 / -2 / -4 |
| s_pair=0.999 | spec | -0.1 (W) | +3.4 (L) | +1.9 (L) | +0.6 (T) | +27 / +13 / +1 / -1 |
| s_pair=0.999 | psca_atlas | +0.1 (L) | +4.7 (L) | +1.2 (T) | +0.4 (T) | +51 / +26 / +3 / -1 |
| s_pair=0.999 | darmstadt | +0.1 (L) | +5.6 (L) | -1.1 (T) | -0.4 (T) | +80 / +40 / +3 / -1 |
| s_pair=0.999 | barredo | +0.4 (L) | +9.1 (L) | -2.7 (W) | -1.0 (T) | +145 / +74 / +8 / -2 |
| s_transport_per_site=0.9999 | spec | -12.6 (W) | -23.2 (W) | -19.6 (W) | -7.0 (W) | -13 / -23 / -20 / -7 |
| s_transport_per_site=0.9999 | psca_atlas | -2.8 (W) | -18.2 (W) | -17.9 (W) | -6.0 (W) | +1 / -16 / -18 / -7 |
| s_transport_per_site=0.9999 | darmstadt | +4.2 (L) | -8.7 (W) | -17.1 (W) | -6.0 (W) | +15 / -8 / -17 / -7 |
| s_transport_per_site=0.9999 | barredo | +2.5 (L) | -3.5 (W) | -14.1 (W) | -5.8 (W) | +58 / +16 / -11 / -6 |
| s_transport_per_site=0.998 | spec | -4.9 (W) | -9.9 (W) | -9.6 (W) | -3.8 (W) | -5 / -10 / -10 / -4 |
| s_transport_per_site=0.998 | psca_atlas | -1.0 (W) | -7.1 (W) | -8.8 (W) | -3.2 (W) | +3 / -6 / -9 / -4 |
| s_transport_per_site=0.998 | darmstadt | -2.1 (W) | -4.0 (W) | -8.7 (W) | -3.3 (W) | +11 / -1 / -8 / -4 |
| s_transport_per_site=0.998 | barredo | -1.8 (W) | -0.9 (T) | -7.2 (W) | -3.5 (W) | +38 / +14 / -6 / -4 |
| tau_vacuum=10.0 | spec | -0.6 (T) | -6.7 (W) | -11.3 (W) | -2.8 (W) | +3 / -7 / -12 / -5 |
| tau_vacuum=10.0 | psca_atlas | -2.5 (W) | -2.4 (W) | -9.3 (W) | -3.6 (W) | +30 / +7 / -9 / -5 |
| tau_vacuum=10.0 | darmstadt | -2.3 (W) | -1.0 (T) | -10.4 (W) | -3.9 (W) | +52 / +19 / -8 / -5 |
| tau_vacuum=10.0 | barredo | -1.4 (W) | +3.7 (L) | -9.7 (W) | -3.6 (W) | +116 / +54 / -1 / -4 |
| tau_vacuum=100.0 | spec | -16.3 (W) | -18.2 (W) | -14.2 (W) | -5.0 (W) | -16 / -18 / -14 / -5 |
| tau_vacuum=100.0 | psca_atlas | -12.9 (W) | -16.4 (W) | -13.9 (W) | -5.2 (W) | -13 / -16 / -14 / -5 |
| tau_vacuum=100.0 | darmstadt | -12.1 (W) | -15.8 (W) | -13.8 (W) | -5.0 (W) | -10 / -15 / -14 / -5 |
| tau_vacuum=100.0 | barredo | -3.0 (W) | -7.0 (W) | -12.7 (W) | -4.9 (W) | +3 / -8 / -12 / -5 |
| tau_vacuum=1000.0 | spec | -18.2 (W) | -19.3 (W) | -14.5 (W) | -5.3 (W) | -18 / -19 / -14 / -5 |
| tau_vacuum=1000.0 | psca_atlas | -17.9 (W) | -19.2 (W) | -14.4 (W) | -5.3 (W) | -18 / -19 / -14 / -5 |
| tau_vacuum=1000.0 | darmstadt | -17.7 (W) | -19.1 (W) | -14.4 (W) | -5.3 (W) | -17 / -19 / -14 / -5 |
| tau_vacuum=1000.0 | barredo | -16.7 (W) | -18.5 (W) | -14.3 (W) | -5.3 (W) | -16 / -18 / -14 / -5 |

**All rows:** v5 win/tie/loss 266/10/12; frozen v4-rt 231/13/44 (of 288).
- U: v5 144/0/0; losses at: none
- P: v5 122/10/12; losses at: s_pair=0.995·barredo·p0.55, s_pair=0.999·barredo·p0.5, s_pair=0.999·barredo·p0.55, s_pair=0.999·darmstadt·p0.5, s_pair=0.999·darmstadt·p0.55, s_pair=0.999·psca_atlas·p0.5, s_pair=0.999·psca_atlas·p0.55, s_pair=0.999·spec·p0.55, s_pair=0.999·spec·p0.6, s_transport_per_site=0.9999·barredo·p0.5, s_transport_per_site=0.9999·darmstadt·p0.5, tau_vacuum=10.0·barredo·p0.55

## Influence (max change of v5's margin, percentage points)

| parameter | max |Δmargin| |
|---|---|
| s_pair | 18.6 |
| tau_vacuum | 16.5 |
| timing | 13.3 |
| p | 10.3 |
| s_transport_per_site | 8.0 |

Two most influential: **s_pair**, **tau_vacuum** → two-parameter grid.
Both are loss parameters: re-planned grid in robustness_grid2.*
