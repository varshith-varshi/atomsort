# M2 robustness (grid2) — v5 vs best fast reference, charged loss, NEW HELD-OUT (50 seeds/cell)

Δ in %, negative = v5 loses fewer atoms. W/T/L from paired bootstrap 95% CI. p = 0.7 is outside the tuning range (extrapolation) and uses p = 0.6 planning times.

Plans that changed with the loss setting (instances): core10 230, core2 270, core4 254, endres 0, hungarian 0, lr1 0, shuttle 0, tetris 0, tetris-repair 0, tetris-rr3 0

## U model

| setting | timing | p=0.5 | p=0.55 | p=0.6 | p=0.7 | v4-rt (same cells) |
|---|---|---|---|---|---|---|
| default | spec | -14.4 (W) | -17.1 (W) | -14.8 (W) | -6.8 (W) | -14 / -17 / -15 / -7 |
| default | psca_atlas | -9.6 (W) | -14.4 (W) | -15.1 (W) | -8.2 (W) | -10 / -14 / -15 / -8 |
| default | darmstadt | -9.5 (W) | -13.6 (W) | -16.6 (W) | -10.4 (W) | -10 / -15 / -17 / -10 |
| default | barredo | -12.5 (W) | -12.9 (W) | -17.1 (W) | -12.6 (W) | -3 / -11 / -17 / -13 |
| s_pair=0.98,tau_vacuum=10.0 | spec | -16.5 (W) | -19.3 (W) | -17.4 (W) | -8.4 (W) | -16 / -19 / -17 / -8 |
| s_pair=0.98,tau_vacuum=10.0 | psca_atlas | -8.9 (W) | -14.8 (W) | -17.2 (W) | -10.0 (W) | -9 / -15 / -17 / -10 |
| s_pair=0.98,tau_vacuum=10.0 | darmstadt | -11.7 (W) | -14.3 (W) | -18.6 (W) | -12.4 (W) | -10 / -15 / -19 / -12 |
| s_pair=0.98,tau_vacuum=10.0 | barredo | -14.1 (W) | -13.7 (W) | -18.0 (W) | -14.0 (W) | -2 / -10 / -18 / -14 |
| s_pair=0.98,tau_vacuum=30.0 | spec | -19.7 (W) | -22.1 (W) | -17.5 (W) | -7.1 (W) | -21 / -22 / -17 / -7 |
| s_pair=0.98,tau_vacuum=30.0 | psca_atlas | -17.4 (W) | -19.9 (W) | -17.4 (W) | -8.0 (W) | -17 / -20 / -17 / -8 |
| s_pair=0.98,tau_vacuum=30.0 | darmstadt | -16.6 (W) | -19.4 (W) | -18.1 (W) | -9.6 (W) | -17 / -19 / -18 / -10 |
| s_pair=0.98,tau_vacuum=30.0 | barredo | -10.8 (W) | -14.0 (W) | -18.0 (W) | -11.6 (W) | -9 / -15 / -18 / -12 |
| s_pair=0.98,tau_vacuum=100.0 | spec | -21.3 (W) | -23.1 (W) | -17.2 (W) | -6.0 (W) | -22 / -23 / -18 / -7 |
| s_pair=0.98,tau_vacuum=100.0 | psca_atlas | -20.8 (W) | -22.4 (W) | -17.2 (W) | -6.4 (W) | -21 / -23 / -17 / -7 |
| s_pair=0.98,tau_vacuum=100.0 | darmstadt | -20.7 (W) | -22.3 (W) | -17.8 (W) | -7.5 (W) | -21 / -22 / -18 / -8 |
| s_pair=0.98,tau_vacuum=100.0 | barredo | -17.4 (W) | -19.8 (W) | -17.8 (W) | -8.8 (W) | -17 / -20 / -18 / -9 |
| s_pair=0.98,tau_vacuum=1000.0 | spec | -22.0 (W) | -23.9 (W) | -17.5 (W) | -6.3 (W) | -22 / -24 / -18 / -6 |
| s_pair=0.98,tau_vacuum=1000.0 | psca_atlas | -21.9 (W) | -23.8 (W) | -17.5 (W) | -6.3 (W) | -22 / -24 / -18 / -6 |
| s_pair=0.98,tau_vacuum=1000.0 | darmstadt | -21.9 (W) | -23.8 (W) | -17.5 (W) | -6.4 (W) | -22 / -24 / -18 / -6 |
| s_pair=0.98,tau_vacuum=1000.0 | barredo | -21.7 (W) | -23.5 (W) | -17.6 (W) | -6.6 (W) | -22 / -23 / -18 / -7 |
| s_pair=0.99,tau_vacuum=10.0 | spec | -8.8 (W) | -13.8 (W) | -15.3 (W) | -8.7 (W) | -9 / -14 / -15 / -9 |
| s_pair=0.99,tau_vacuum=10.0 | psca_atlas | -10.2 (W) | -9.9 (W) | -15.7 (W) | -10.9 (W) | -1 / -9 / -16 / -11 |
| s_pair=0.99,tau_vacuum=10.0 | darmstadt | -13.4 (W) | -13.8 (W) | -17.9 (W) | -13.5 (W) | -4 / -12 / -18 / -13 |
| s_pair=0.99,tau_vacuum=10.0 | barredo | -15.3 (W) | -13.7 (W) | -17.7 (W) | -14.8 (W) | +2 / -7 / -18 / -15 |
| s_pair=0.99,tau_vacuum=30.0 | spec | -14.4 (W) | -17.1 (W) | -14.8 (W) | -6.8 (W) | -14 / -17 / -15 / -7 |
| s_pair=0.99,tau_vacuum=30.0 | psca_atlas | -9.6 (W) | -14.4 (W) | -15.1 (W) | -8.2 (W) | -10 / -14 / -15 / -8 |
| s_pair=0.99,tau_vacuum=30.0 | darmstadt | -9.5 (W) | -13.6 (W) | -16.6 (W) | -10.4 (W) | -10 / -15 / -17 / -10 |
| s_pair=0.99,tau_vacuum=30.0 | barredo | -12.5 (W) | -12.9 (W) | -17.1 (W) | -12.6 (W) | -3 / -11 / -17 / -13 |
| s_pair=0.99,tau_vacuum=100.0 | spec | -16.6 (W) | -18.2 (W) | -14.1 (W) | -4.9 (W) | -17 / -19 / -15 / -6 |
| s_pair=0.99,tau_vacuum=100.0 | psca_atlas | -15.2 (W) | -17.6 (W) | -14.7 (W) | -6.4 (W) | -15 / -18 / -15 / -6 |
| s_pair=0.99,tau_vacuum=100.0 | darmstadt | -14.8 (W) | -17.5 (W) | -15.4 (W) | -7.5 (W) | -15 / -17 / -15 / -8 |
| s_pair=0.99,tau_vacuum=100.0 | barredo | -10.3 (W) | -14.8 (W) | -15.9 (W) | -9.3 (W) | -10 / -15 / -16 / -9 |
| s_pair=0.99,tau_vacuum=1000.0 | spec | -18.2 (W) | -19.3 (W) | -14.5 (W) | -5.3 (W) | -18 / -19 / -15 / -5 |
| s_pair=0.99,tau_vacuum=1000.0 | psca_atlas | -18.0 (W) | -19.2 (W) | -14.5 (W) | -5.3 (W) | -18 / -19 / -15 / -5 |
| s_pair=0.99,tau_vacuum=1000.0 | darmstadt | -18.0 (W) | -19.2 (W) | -14.6 (W) | -5.5 (W) | -18 / -19 / -15 / -6 |
| s_pair=0.99,tau_vacuum=1000.0 | barredo | -17.3 (W) | -18.8 (W) | -14.7 (W) | -5.9 (W) | -17 / -19 / -15 / -6 |
| s_pair=0.995,tau_vacuum=10.0 | spec | -8.3 (W) | -8.5 (W) | -13.1 (W) | -9.1 (W) | -1 / -8 / -13 / -9 |
| s_pair=0.995,tau_vacuum=10.0 | psca_atlas | -11.7 (W) | -10.4 (W) | -14.4 (W) | -11.6 (W) | +6 / -5 / -14 / -12 |
| s_pair=0.995,tau_vacuum=10.0 | darmstadt | -14.7 (W) | -13.7 (W) | -17.4 (W) | -14.2 (W) | -0 / -9 / -17 / -14 |
| s_pair=0.995,tau_vacuum=10.0 | barredo | -16.1 (W) | -13.7 (W) | -17.5 (W) | -15.3 (W) | +4 / -6 / -17 / -15 |
| s_pair=0.995,tau_vacuum=30.0 | spec | -6.2 (W) | -10.9 (W) | -11.6 (W) | -6.4 (W) | -6 / -11 / -12 / -6 |
| s_pair=0.995,tau_vacuum=30.0 | psca_atlas | -1.3 (W) | -8.3 (W) | -12.6 (W) | -8.4 (W) | -1 / -8 / -13 / -8 |
| s_pair=0.995,tau_vacuum=30.0 | darmstadt | -10.7 (W) | -11.6 (W) | -15.2 (W) | -11.2 (W) | -4 / -10 / -15 / -11 |
| s_pair=0.995,tau_vacuum=30.0 | barredo | -13.8 (W) | -12.6 (W) | -16.3 (W) | -13.4 (W) | +2 / -7 / -16 / -13 |
| s_pair=0.995,tau_vacuum=100.0 | spec | -9.1 (W) | -12.3 (W) | -10.7 (W) | -4.8 (W) | -9 / -12 / -11 / -5 |
| s_pair=0.995,tau_vacuum=100.0 | psca_atlas | -6.9 (W) | -11.2 (W) | -11.2 (W) | -5.7 (W) | -7 / -11 / -11 / -6 |
| s_pair=0.995,tau_vacuum=100.0 | darmstadt | -7.4 (W) | -11.8 (W) | -12.6 (W) | -7.4 (W) | -7 / -12 / -13 / -7 |
| s_pair=0.995,tau_vacuum=100.0 | barredo | -9.2 (W) | -9.8 (W) | -14.0 (W) | -9.8 (W) | -3 / -10 / -14 / -10 |
| s_pair=0.995,tau_vacuum=1000.0 | spec | -10.4 (W) | -12.9 (W) | -10.2 (W) | -3.9 (W) | -10 / -13 / -10 / -4 |
| s_pair=0.995,tau_vacuum=1000.0 | psca_atlas | -10.2 (W) | -12.8 (W) | -10.3 (W) | -4.0 (W) | -10 / -13 / -10 / -4 |
| s_pair=0.995,tau_vacuum=1000.0 | darmstadt | -10.2 (W) | -12.9 (W) | -10.5 (W) | -4.2 (W) | -10 / -13 / -11 / -4 |
| s_pair=0.995,tau_vacuum=1000.0 | barredo | -9.4 (W) | -12.5 (W) | -10.9 (W) | -4.9 (W) | -9 / -13 / -11 / -5 |
| s_pair=0.999,tau_vacuum=10.0 | spec | -9.9 (W) | -7.0 (W) | -9.7 (W) | -9.6 (W) | +12 / +1 / -10 / -10 |
| s_pair=0.999,tau_vacuum=10.0 | psca_atlas | -13.2 (W) | -9.2 (W) | -12.7 (W) | -12.4 (W) | +16 / +2 / -13 / -12 |
| s_pair=0.999,tau_vacuum=10.0 | darmstadt | -15.9 (W) | -12.9 (W) | -16.6 (W) | -15.0 (W) | +9 / -4 / -17 / -15 |
| s_pair=0.999,tau_vacuum=10.0 | barredo | +3.7 (L) | +2.9 (L) | -7.1 (W) | +10.3 (L) | +38 / +16 / -7 / +10 |
| s_pair=0.999,tau_vacuum=30.0 | spec | -5.4 (W) | -3.9 (W) | -5.3 (W) | -5.6 (W) | +9 / +1 / -5 / -6 |
| s_pair=0.999,tau_vacuum=30.0 | psca_atlas | -8.9 (W) | -6.2 (W) | -8.6 (W) | -8.7 (W) | +12 / +2 / -9 / -9 |
| s_pair=0.999,tau_vacuum=30.0 | darmstadt | -12.5 (W) | -10.1 (W) | -13.1 (W) | -12.1 (W) | +8 / -2 / -13 / -12 |
| s_pair=0.999,tau_vacuum=30.0 | barredo | -15.2 (W) | -11.8 (W) | -15.3 (W) | -14.2 (W) | +11 / -2 / -15 / -14 |
| s_pair=0.999,tau_vacuum=100.0 | spec | +6.9 (L) | +1.5 (L) | -2.1 (W) | -2.5 (W) | +7 / +1 / -2 / -3 |
| s_pair=0.999,tau_vacuum=100.0 | psca_atlas | -3.9 (W) | +0.0 (T) | -4.1 (W) | -4.4 (W) | +9 / +2 / -4 / -4 |
| s_pair=0.999,tau_vacuum=100.0 | darmstadt | -7.1 (W) | -5.8 (W) | -7.5 (W) | -7.3 (W) | +7 / -1 / -7 / -7 |
| s_pair=0.999,tau_vacuum=100.0 | barredo | -10.9 (W) | -8.5 (W) | -11.0 (W) | -10.6 (W) | +9 / -1 / -11 / -11 |
| s_pair=0.999,tau_vacuum=1000.0 | spec | +24.3 (L) | +18.7 (L) | +14.1 (L) | +7.3 (L) | +24 / +19 / +14 / +7 |
| s_pair=0.999,tau_vacuum=1000.0 | psca_atlas | +20.8 (L) | +14.6 (L) | +9.2 (L) | +1.5 (L) | +21 / +15 / +9 / +1 |
| s_pair=0.999,tau_vacuum=1000.0 | darmstadt | +12.6 (L) | +5.2 (L) | -1.1 (W) | -1.6 (W) | +13 / +5 / -1 / -2 |
| s_pair=0.999,tau_vacuum=1000.0 | barredo | +6.5 (L) | +1.1 (L) | -2.5 (W) | -2.8 (W) | +6 / +1 / -3 / -3 |

## P model

| setting | timing | p=0.5 | p=0.55 | p=0.6 | p=0.7 | v4-rt (same cells) |
|---|---|---|---|---|---|---|
| default | spec | -10.8 (W) | -15.2 (W) | -13.6 (W) | -5.1 (W) | -11 / -15 / -14 / -5 |
| default | psca_atlas | -4.5 (W) | -11.6 (W) | -12.5 (W) | -4.3 (W) | -1 / -10 / -12 / -5 |
| default | darmstadt | -2.9 (W) | -6.0 (W) | -12.2 (W) | -4.4 (W) | +9 / -4 / -12 / -5 |
| default | barredo | -2.4 (W) | -2.0 (W) | -10.2 (W) | -4.5 (W) | +43 / +15 / -8 / -5 |
| s_pair=0.98,tau_vacuum=10.0 | spec | -10.2 (W) | -17.1 (W) | -15.5 (W) | -4.8 (W) | -9 / -17 / -16 / -6 |
| s_pair=0.98,tau_vacuum=10.0 | psca_atlas | -2.2 (W) | -7.1 (W) | -13.9 (W) | -4.6 (W) | +7 / -7 / -14 / -6 |
| s_pair=0.98,tau_vacuum=10.0 | darmstadt | -1.2 (T) | -4.6 (W) | -12.6 (W) | -5.2 (W) | +24 / +1 / -13 / -6 |
| s_pair=0.98,tau_vacuum=10.0 | barredo | -2.2 (W) | -0.7 (T) | -11.7 (W) | -4.7 (W) | +71 / +29 / -7 / -5 |
| s_pair=0.98,tau_vacuum=30.0 | spec | -18.0 (W) | -21.5 (W) | -17.0 (W) | -6.2 (W) | -18 / -21 / -17 / -6 |
| s_pair=0.98,tau_vacuum=30.0 | psca_atlas | -11.7 (W) | -18.1 (W) | -16.2 (W) | -5.7 (W) | -12 / -18 / -16 / -6 |
| s_pair=0.98,tau_vacuum=30.0 | darmstadt | -7.3 (W) | -11.3 (W) | -15.9 (W) | -5.7 (W) | -5 / -15 / -16 / -6 |
| s_pair=0.98,tau_vacuum=30.0 | barredo | -1.7 (W) | -6.4 (W) | -13.8 (W) | -5.6 (W) | +17 / -2 / -13 / -6 |
| s_pair=0.98,tau_vacuum=100.0 | spec | -20.8 (W) | -23.3 (W) | -17.3 (W) | -6.1 (W) | -21 / -23 / -17 / -6 |
| s_pair=0.98,tau_vacuum=100.0 | psca_atlas | -19.5 (W) | -22.5 (W) | -17.1 (W) | -6.1 (W) | -19 / -22 / -17 / -6 |
| s_pair=0.98,tau_vacuum=100.0 | darmstadt | -16.8 (W) | -21.1 (W) | -17.0 (W) | -6.2 (W) | -17 / -21 / -17 / -6 |
| s_pair=0.98,tau_vacuum=100.0 | barredo | -13.2 (W) | -18.8 (W) | -16.3 (W) | -6.0 (W) | -9 / -17 / -16 / -6 |
| s_pair=0.98,tau_vacuum=1000.0 | spec | -21.9 (W) | -23.9 (W) | -17.5 (W) | -6.3 (W) | -22 / -24 / -18 / -6 |
| s_pair=0.98,tau_vacuum=1000.0 | psca_atlas | -21.8 (W) | -23.8 (W) | -17.5 (W) | -6.3 (W) | -22 / -24 / -17 / -6 |
| s_pair=0.98,tau_vacuum=1000.0 | darmstadt | -21.7 (W) | -23.7 (W) | -17.5 (W) | -6.3 (W) | -22 / -24 / -17 / -6 |
| s_pair=0.98,tau_vacuum=1000.0 | barredo | -21.1 (W) | -23.4 (W) | -17.4 (W) | -6.3 (W) | -21 / -23 / -17 / -6 |
| s_pair=0.99,tau_vacuum=10.0 | spec | -0.6 (T) | -6.7 (W) | -11.3 (W) | -2.8 (W) | +3 / -7 / -12 / -5 |
| s_pair=0.99,tau_vacuum=10.0 | psca_atlas | -2.5 (W) | -2.4 (W) | -9.3 (W) | -3.6 (W) | +30 / +7 / -9 / -5 |
| s_pair=0.99,tau_vacuum=10.0 | darmstadt | -2.3 (W) | -1.0 (T) | -10.4 (W) | -3.9 (W) | +52 / +19 / -8 / -5 |
| s_pair=0.99,tau_vacuum=10.0 | barredo | -1.4 (W) | +3.7 (L) | -9.7 (W) | -3.6 (W) | +116 / +54 / -1 / -4 |
| s_pair=0.99,tau_vacuum=30.0 | spec | -10.8 (W) | -15.2 (W) | -13.6 (W) | -5.1 (W) | -11 / -15 / -14 / -5 |
| s_pair=0.99,tau_vacuum=30.0 | psca_atlas | -4.5 (W) | -11.6 (W) | -12.5 (W) | -4.3 (W) | -1 / -10 / -12 / -5 |
| s_pair=0.99,tau_vacuum=30.0 | darmstadt | -2.9 (W) | -6.0 (W) | -12.2 (W) | -4.4 (W) | +9 / -4 / -12 / -5 |
| s_pair=0.99,tau_vacuum=30.0 | barredo | -2.4 (W) | -2.0 (W) | -10.2 (W) | -4.5 (W) | +43 / +15 / -8 / -5 |
| s_pair=0.99,tau_vacuum=100.0 | spec | -16.3 (W) | -18.2 (W) | -14.2 (W) | -5.0 (W) | -16 / -18 / -14 / -5 |
| s_pair=0.99,tau_vacuum=100.0 | psca_atlas | -12.9 (W) | -16.4 (W) | -13.9 (W) | -5.2 (W) | -13 / -16 / -14 / -5 |
| s_pair=0.99,tau_vacuum=100.0 | darmstadt | -12.1 (W) | -15.8 (W) | -13.8 (W) | -5.0 (W) | -10 / -15 / -14 / -5 |
| s_pair=0.99,tau_vacuum=100.0 | barredo | -3.0 (W) | -7.0 (W) | -12.7 (W) | -4.9 (W) | +3 / -8 / -12 / -5 |
| s_pair=0.99,tau_vacuum=1000.0 | spec | -18.2 (W) | -19.3 (W) | -14.5 (W) | -5.3 (W) | -18 / -19 / -14 / -5 |
| s_pair=0.99,tau_vacuum=1000.0 | psca_atlas | -17.9 (W) | -19.2 (W) | -14.4 (W) | -5.3 (W) | -18 / -19 / -14 / -5 |
| s_pair=0.99,tau_vacuum=1000.0 | darmstadt | -17.7 (W) | -19.1 (W) | -14.4 (W) | -5.3 (W) | -17 / -19 / -14 / -5 |
| s_pair=0.99,tau_vacuum=1000.0 | barredo | -16.7 (W) | -18.5 (W) | -14.3 (W) | -5.3 (W) | -16 / -18 / -14 / -5 |
| s_pair=0.995,tau_vacuum=10.0 | spec | -1.8 (W) | -0.8 (T) | -6.0 (W) | -0.3 (T) | +21 / +5 / -7 / -4 |
| s_pair=0.995,tau_vacuum=10.0 | psca_atlas | -1.4 (W) | +1.8 (L) | -5.8 (W) | -1.7 (W) | +58 / +25 / -3 / -3 |
| s_pair=0.995,tau_vacuum=10.0 | darmstadt | -1.2 (W) | +2.8 (L) | -7.8 (W) | -2.5 (W) | +87 / +39 / -3 / -4 |
| s_pair=0.995,tau_vacuum=10.0 | barredo | -0.4 (W) | +7.4 (L) | -7.7 (W) | -2.5 (W) | +159 / +77 / +4 / -3 |
| s_pair=0.995,tau_vacuum=30.0 | spec | -0.6 (T) | -7.2 (W) | -8.7 (W) | -2.6 (W) | +1 / -7 / -9 / -4 |
| s_pair=0.995,tau_vacuum=30.0 | psca_atlas | -2.0 (W) | -2.9 (W) | -7.6 (W) | -2.6 (W) | +16 / +1 / -8 / -4 |
| s_pair=0.995,tau_vacuum=30.0 | darmstadt | -1.9 (W) | -1.4 (W) | -7.3 (W) | -3.3 (W) | +30 / +9 / -7 / -4 |
| s_pair=0.995,tau_vacuum=30.0 | barredo | -1.4 (W) | +1.7 (L) | -7.4 (W) | -3.2 (W) | +76 / +34 / -2 / -4 |
| s_pair=0.995,tau_vacuum=100.0 | spec | -7.1 (W) | -11.1 (W) | -9.9 (W) | -3.9 (W) | -7 / -11 / -10 / -4 |
| s_pair=0.995,tau_vacuum=100.0 | psca_atlas | -4.3 (W) | -9.5 (W) | -9.4 (W) | -3.5 (W) | -2 / -8 / -9 / -4 |
| s_pair=0.995,tau_vacuum=100.0 | darmstadt | -2.2 (W) | -5.1 (W) | -9.3 (W) | -3.5 (W) | +3 / -6 / -9 / -4 |
| s_pair=0.995,tau_vacuum=100.0 | barredo | -2.0 (W) | -2.6 (W) | -7.1 (W) | -3.6 (W) | +21 / +4 / -7 / -4 |
| s_pair=0.995,tau_vacuum=1000.0 | spec | -10.3 (W) | -12.9 (W) | -10.2 (W) | -3.9 (W) | -10 / -13 / -10 / -4 |
| s_pair=0.995,tau_vacuum=1000.0 | psca_atlas | -10.0 (W) | -12.7 (W) | -10.1 (W) | -3.9 (W) | -10 / -13 / -10 / -4 |
| s_pair=0.995,tau_vacuum=1000.0 | darmstadt | -9.6 (W) | -12.5 (W) | -10.1 (W) | -3.9 (W) | -9 / -12 / -10 / -4 |
| s_pair=0.995,tau_vacuum=1000.0 | barredo | -7.2 (W) | -11.2 (W) | -9.9 (W) | -3.9 (W) | -7 / -11 / -10 / -4 |
| s_pair=0.999,tau_vacuum=10.0 | spec | +0.4 (L) | +7.2 (L) | +2.2 (L) | +2.4 (L) | +62 / +32 / +4 / -1 |
| s_pair=0.999,tau_vacuum=10.0 | psca_atlas | +0.7 (L) | +9.7 (L) | +0.5 (T) | +1.6 (L) | +115 / +60 / +7 / -1 |
| s_pair=0.999,tau_vacuum=10.0 | darmstadt | +0.5 (L) | +10.5 (L) | -3.8 (W) | -0.3 (T) | +164 / +81 / +7 / -2 |
| s_pair=0.999,tau_vacuum=10.0 | barredo | +0.9 (L) | +14.1 (L) | -5.2 (W) | -1.3 (T) | +239 / +119 / +12 / -2 |
| s_pair=0.999,tau_vacuum=30.0 | spec | -0.1 (W) | +3.4 (L) | +1.9 (L) | +0.6 (T) | +27 / +13 / +1 / -1 |
| s_pair=0.999,tau_vacuum=30.0 | psca_atlas | +0.1 (L) | +4.7 (L) | +1.2 (T) | +0.4 (T) | +51 / +26 / +3 / -1 |
| s_pair=0.999,tau_vacuum=30.0 | darmstadt | +0.1 (L) | +5.6 (L) | -1.1 (T) | -0.4 (T) | +80 / +40 / +3 / -1 |
| s_pair=0.999,tau_vacuum=30.0 | barredo | +0.4 (L) | +9.1 (L) | -2.7 (W) | -1.0 (T) | +145 / +74 / +8 / -2 |
| s_pair=0.999,tau_vacuum=100.0 | spec | +7.4 (L) | +1.9 (L) | +0.5 (T) | +0.1 (T) | +12 / +5 / +0 / -1 |
| s_pair=0.999,tau_vacuum=100.0 | psca_atlas | -0.2 (W) | +1.8 (L) | +1.0 (T) | -0.2 (T) | +21 / +10 / +1 / -1 |
| s_pair=0.999,tau_vacuum=100.0 | darmstadt | -0.2 (W) | +2.7 (L) | +0.7 (T) | -0.5 (T) | +32 / +15 / +1 / -1 |
| s_pair=0.999,tau_vacuum=100.0 | barredo | -0.0 (T) | +4.5 (L) | -0.2 (T) | -0.8 (T) | +63 / +32 / +3 / -1 |
| s_pair=0.999,tau_vacuum=1000.0 | spec | +23.3 (L) | +17.7 (L) | +13.0 (L) | +6.0 (L) | +23 / +18 / +13 / +6 |
| s_pair=0.999,tau_vacuum=1000.0 | psca_atlas | +19.2 (L) | +12.7 (L) | +7.2 (L) | -0.6 (T) | +19 / +13 / +7 / -1 |
| s_pair=0.999,tau_vacuum=1000.0 | darmstadt | +9.0 (L) | +2.6 (L) | -0.0 (T) | -0.5 (T) | +10 / +3 / -0 / -1 |
| s_pair=0.999,tau_vacuum=1000.0 | barredo | -0.3 (W) | +0.5 (T) | +0.1 (T) | -0.5 (T) | +12 / +5 / +0 / -1 |

**All rows:** v5 win/tie/loss 457/32/55; frozen v4-rt 399/32/113 (of 544).
- U: v5 254/1/17; losses at: s_pair=0.999,tau_vacuum=10.0·barredo·p0.5, s_pair=0.999,tau_vacuum=10.0·barredo·p0.55, s_pair=0.999,tau_vacuum=10.0·barredo·p0.7, s_pair=0.999,tau_vacuum=100.0·spec·p0.5, s_pair=0.999,tau_vacuum=100.0·spec·p0.55, s_pair=0.999,tau_vacuum=1000.0·barredo·p0.5, s_pair=0.999,tau_vacuum=1000.0·barredo·p0.55, s_pair=0.999,tau_vacuum=1000.0·darmstadt·p0.5, s_pair=0.999,tau_vacuum=1000.0·darmstadt·p0.55, s_pair=0.999,tau_vacuum=1000.0·psca_atlas·p0.5, s_pair=0.999,tau_vacuum=1000.0·psca_atlas·p0.55, s_pair=0.999,tau_vacuum=1000.0·psca_atlas·p0.6, s_pair=0.999,tau_vacuum=1000.0·psca_atlas·p0.7, s_pair=0.999,tau_vacuum=1000.0·spec·p0.5, s_pair=0.999,tau_vacuum=1000.0·spec·p0.55, s_pair=0.999,tau_vacuum=1000.0·spec·p0.6, s_pair=0.999,tau_vacuum=1000.0·spec·p0.7
- P: v5 203/31/38; losses at: s_pair=0.99,tau_vacuum=10.0·barredo·p0.55, s_pair=0.995,tau_vacuum=10.0·barredo·p0.55, s_pair=0.995,tau_vacuum=10.0·darmstadt·p0.55, s_pair=0.995,tau_vacuum=10.0·psca_atlas·p0.55, s_pair=0.995,tau_vacuum=30.0·barredo·p0.55, s_pair=0.999,tau_vacuum=10.0·barredo·p0.5, s_pair=0.999,tau_vacuum=10.0·barredo·p0.55, s_pair=0.999,tau_vacuum=10.0·darmstadt·p0.5, s_pair=0.999,tau_vacuum=10.0·darmstadt·p0.55, s_pair=0.999,tau_vacuum=10.0·psca_atlas·p0.5, s_pair=0.999,tau_vacuum=10.0·psca_atlas·p0.55, s_pair=0.999,tau_vacuum=10.0·psca_atlas·p0.7, s_pair=0.999,tau_vacuum=10.0·spec·p0.5, s_pair=0.999,tau_vacuum=10.0·spec·p0.55, s_pair=0.999,tau_vacuum=10.0·spec·p0.6, s_pair=0.999,tau_vacuum=10.0·spec·p0.7, s_pair=0.999,tau_vacuum=100.0·barredo·p0.55, s_pair=0.999,tau_vacuum=100.0·darmstadt·p0.55, s_pair=0.999,tau_vacuum=100.0·psca_atlas·p0.55, s_pair=0.999,tau_vacuum=100.0·spec·p0.5, s_pair=0.999,tau_vacuum=100.0·spec·p0.55, s_pair=0.999,tau_vacuum=1000.0·darmstadt·p0.5, s_pair=0.999,tau_vacuum=1000.0·darmstadt·p0.55, s_pair=0.999,tau_vacuum=1000.0·psca_atlas·p0.5, s_pair=0.999,tau_vacuum=1000.0·psca_atlas·p0.55, s_pair=0.999,tau_vacuum=1000.0·psca_atlas·p0.6, s_pair=0.999,tau_vacuum=1000.0·spec·p0.5, s_pair=0.999,tau_vacuum=1000.0·spec·p0.55, s_pair=0.999,tau_vacuum=1000.0·spec·p0.6, s_pair=0.999,tau_vacuum=1000.0·spec·p0.7, s_pair=0.999,tau_vacuum=30.0·barredo·p0.5, s_pair=0.999,tau_vacuum=30.0·barredo·p0.55, s_pair=0.999,tau_vacuum=30.0·darmstadt·p0.5, s_pair=0.999,tau_vacuum=30.0·darmstadt·p0.55, s_pair=0.999,tau_vacuum=30.0·psca_atlas·p0.5, s_pair=0.999,tau_vacuum=30.0·psca_atlas·p0.55, s_pair=0.999,tau_vacuum=30.0·spec·p0.55, s_pair=0.999,tau_vacuum=30.0·spec·p0.6
