# red-rec and bird reproduction (re-implementation, papers' own loss model)

Script `experiments/m7/waterloo_repro.py`; model in its docstring (Afiouni et al. 2025 Sec. V; Cimring et al. 2023 Sec. III): p_α = p_ν = 0.985 per transfer / unit step, t_α = 15 µs, t_ν = 67 µs, τ = 60 s, ε = 0.6, Na0 = εN_t atoms, repeated cycles; 200 trials per point; unbatched.

| algorithm | grid (atoms × traps) | mean success p̄ (± s.e.) | paper | deviation | mean cycles |
|---|---|---|---|---|---|
| red-rec-2023 | 32² in 32x64 | 0.000 ± 0.000 | 0.21 | -100 % | 3.7 |
| red-rec-2023 | 16² in 16x32 | 0.925 ± 0.019 | 0.913 | +1 % | 5.8 |
| red-rec-2025 | 32² in 32x64 | 0.045 ± 0.015 | 0.3 | -85 % | 4.7 |
| red-rec-2025 | 16² in 16x32 | 0.995 ± 0.005 | — | — | 5.0 |
| bird | 32² in 32x64 | 0.490 ± 0.035 | 0.54 | -9 % | 6.5 |
| bird | 16² in 16x32 | 1.000 ± 0.000 | — | — | 4.2 |
