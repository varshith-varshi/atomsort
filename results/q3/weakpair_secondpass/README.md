# Archived: second pass (seeded Stim, but weak pairing across policies)

These runs used per-shot scalar draws from the main random stream for refill failures, state-transfer noise and
random priorities. Each such draw shifted every later loss and Pauli draw, so policies that refill differently lost
their common random numbers after the first refill: PAR and SEQ (identical refills) shared only ~1/3 of their failing
shots (dev diagnostic, slow d=7, 36,000 shots). Error-rate tests here are valid but have almost no pairing power, and
several cells show noise-level inversions (e.g. ORACLE worse than SEQ, slow d=9, p=0.002 unadjusted). Cycle times T
are unaffected. Superseded by the runs in results/q3/ (fixed-shape coins, separate policy stream; 99.9% shared fails).
