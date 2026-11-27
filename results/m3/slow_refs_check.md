# Slow references on the NEW held-out set (first 40 seeds per cell; ParallelHungarian variants: first 10)

Plain expected loss (no planning charge) of each slow reference, mean over its instances, vs the best FAST reference's CHARGED loss on all 200 seeds. A slow reference could only change the comparison if its plain loss were below that value.

| setting | model | p | best slow ref (plain) | best fast ref (charged) | v5 (charged) | could be best? |
|---|---|---|---|---|---|---|
| barredo | P | 0.5 | parhungarian 68.2 | 22.2 | 21.7 | no |
| barredo | P | 0.55 | parhungarian 63.1 | 20.1 | 19.7 | no |
| barredo | P | 0.6 | amv-BalanceAndCompact+m 56.9 | 17.4 | 15.6 | no |
| barredo | U | 0.5 | parhungarian 68.2 | 46.8 | 41.0 | no |
| barredo | U | 0.55 | parhungarian 63.1 | 41.8 | 36.4 | no |
| barredo | U | 0.6 | amv-BalanceAndCompact+m 56.9 | 36.1 | 29.8 | no |
| darmstadt | P | 0.5 | parhungarian 42.1 | 19.9 | 19.3 | no |
| darmstadt | P | 0.55 | parhungarian 38.8 | 17.9 | 17.0 | no |
| darmstadt | P | 0.6 | parhungarian 35.2 | 15.2 | 13.3 | no |
| darmstadt | U | 0.5 | parhungarian 42.1 | 30.3 | 27.4 | no |
| darmstadt | U | 0.55 | parhungarian 38.8 | 27.0 | 23.4 | no |
| darmstadt | U | 0.6 | parhungarian 35.2 | 23.1 | 19.2 | no |
| spec | P | 0.5 | parhungarian 25.4 | 18.7 | 16.6 | no |
| spec | P | 0.55 | parhungarian 23.0 | 16.7 | 14.2 | no |
| spec | P | 0.6 | parhungarian 20.5 | 14.0 | 12.1 | no |
| spec | U | 0.5 | parhungarian 25.4 | 21.0 | 17.8 | no |
| spec | U | 0.55 | parhungarian 23.0 | 18.7 | 15.5 | no |
| spec | U | 0.6 | parhungarian 20.5 | 15.7 | 13.4 | no |

Cells where a slow reference could be the best reference: 0 of 18.
