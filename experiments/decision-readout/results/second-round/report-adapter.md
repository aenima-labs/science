| Questions | Model | Reading | Items | Right | ECE | Brier |
|---|---|---|---|---|---|---|
| trained kind (typed-decisions) | adapter-base | raw | 500/500 | 0.594 | 0.349 | 0.738 |
| trained kind (typed-decisions) | adapter-base | averaged | 500/500 | 0.580 | 0.367 | 0.769 |
| trained kind (typed-decisions) | adapter-tuned | raw | 500/500 | 0.626 | 0.102 | 0.497 |
| trained kind (typed-decisions) | adapter-tuned | averaged | 500/500 | 0.622 | 0.109 | 0.506 |
| other kinds (JevBench) | adapter-base | raw | 231/231 | 0.688 | 0.279 | 0.586 |
| other kinds (JevBench) | adapter-base | averaged | 231/231 | 0.714 | 0.238 | 0.518 |
| other kinds (JevBench) | adapter-tuned | raw | 231/231 | 0.688 | 0.136 | 0.406 |
| other kinds (JevBench) | adapter-tuned | averaged | 231/231 | 0.710 | 0.136 | 0.400 |

Paired differences in accuracy, second file minus first (95% interval):

- trained kind (typed-decisions), raw: +0.032 [-0.012, +0.076]
- trained kind (typed-decisions), averaged: +0.042 [-0.002, +0.090]
- other kinds (JevBench), raw: +0.000 [-0.048, +0.048]
- other kinds (JevBench), averaged: -0.004 [-0.056, +0.048]

- adapter-base: 2604 calls, 0 errors, median 0.20 s, mean mass on the letters 1.001
- adapter-tuned: 2604 calls, 0 errors, median 0.23 s, mean mass on the letters 0.997
