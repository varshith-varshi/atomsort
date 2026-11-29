# v7 gap-transport rule (DEV only)

Dev arrays: seeds 530000+, N = 46 (20 seeds), 71 (8 seeds), 100 (6 seeds), 141 (4 seeds), 173 (3 seeds), 200 (3 seeds), loading 0.5/0.55/0.6, named timings spec, psca_atlas, darmstadt, darmstadt_cj, caltech, barredo; in-process planning times. Script `experiments/m7/tune_gap.py`.

Chosen: n_s = 6000, n_l = 0, k_l = 4 (mean regret 1.55 %, worst dev cell vs v6 +0.26 %).

| N | atoms | timing | GT3-S | GT3-L | v6 | chosen |
|---|---|---|---|---|---|---|
| 46 | 1159 | barredo | 12.2 | 14.0 | 16.9 | gt3-s |
| 46 | 1159 | caltech | 10.0 | 10.8 | 15.8 | gt3-s |
| 46 | 1159 | darmstadt | 9.3 | 9.9 | 15.1 | gt3-s |
| 46 | 1159 | darmstadt_cj | 9.5 | 10.0 | 15.2 | gt3-s |
| 46 | 1159 | psca_atlas | 8.8 | 9.0 | 14.6 | gt3-s |
| 46 | 1159 | spec | 8.2 | 8.1 | 14.2 | gt3-s |
| 71 | 2754 | barredo | 42.6 | 48.6 | 50.8 | gt3-s |
| 71 | 2754 | caltech | 32.5 | 35.1 | 45.5 | gt3-s |
| 71 | 2754 | darmstadt | 30.2 | 31.5 | 43.0 | gt3-s |
| 71 | 2754 | darmstadt_cj | 31.7 | 33.5 | 44.0 | gt3-s |
| 71 | 2754 | psca_atlas | 29.2 | 29.3 | 41.5 | gt3-s |
| 71 | 2754 | spec | 25.5 | 24.6 | 39.5 | gt3-s |
| 100 | 5501 | barredo | 119.4 | 131.3 | 123.9 | gt3-s |
| 100 | 5501 | caltech | 87.8 | 91.7 | 106.6 | gt3-s |
| 100 | 5501 | darmstadt | 80.9 | 81.8 | 100.1 | gt3-s |
| 100 | 5501 | darmstadt_cj | 89.8 | 92.8 | 105.5 | gt3-s |
| 100 | 5501 | psca_atlas | 80.1 | 77.8 | 97.2 | gt3-s |
| 100 | 5501 | spec | 67.7 | 62.5 | 89.8 | gt3-s |
| 141 | 10994 | barredo | 364.0 | 396.7 | 329.1 | v6 |
| 141 | 10994 | caltech | 253.9 | 255.1 | 270.2 | v6 |
| 141 | 10994 | darmstadt | 235.4 | 227.8 | 251.6 | v6 |
| 141 | 10994 | darmstadt_cj | 286.8 | 288.6 | 277.2 | v6 |
| 141 | 10994 | psca_atlas | 243.6 | 231.2 | 248.3 | v6 |
| 141 | 10994 | spec | 198.7 | 169.1 | 219.7 | gt3-l |
| 173 | 16480 | barredo | 697.7 | 734.2 | 579.9 | v6 |
| 173 | 16480 | caltech | 486.8 | 477.7 | 461.6 | v6 |
| 173 | 16480 | darmstadt | 452.2 | 415.8 | 428.4 | v6 |
| 173 | 16480 | darmstadt_cj | 562.5 | 560.1 | 490.9 | v6 |
| 173 | 16480 | psca_atlas | 481.9 | 429.2 | 431.2 | v6 |
| 173 | 16480 | spec | 398.1 | 298.6 | 368.6 | v6 |
| 200 | 22038 | barredo | 1176.9 | 1182.8 | 884.8 | v6 |
| 200 | 22038 | caltech | 814.1 | 754.7 | 689.3 | v6 |
| 200 | 22038 | darmstadt | 759.4 | 685.6 | 640.1 | v6 |
| 200 | 22038 | darmstadt_cj | 990.6 | 972.3 | 757.3 | v6 |
| 200 | 22038 | psca_atlas | 828.1 | 724.1 | 655.2 | v6 |
| 200 | 22038 | spec | 649.4 | 480.9 | 543.4 | v6 |
