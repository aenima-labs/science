| Arm | Items | Accuracy | easy | original | hard | ECE | Brier | Answers changed by reversing the options |
|---|---|---|---|---|---|---|---|---|
| gemma4-e4b raw | 231/231 | 0.745 | 1.000 | 0.917 | 0.523 | 0.175 | 0.401 | 0.165 (139) |
| gemma4-e4b averaged | 231/231 | 0.762 | 1.000 | 0.917 | 0.559 | 0.152 | 0.369 | 0.043 (139) |
| qwen3-8b raw | 231/231 | 0.675 | 1.000 | 0.778 | 0.468 | 0.313 | 0.637 | 0.201 (139) |
| qwen3-8b averaged | 231/231 | 0.671 | 1.000 | 0.764 | 0.468 | 0.288 | 0.597 | 0.094 (139) |
| nimble raw | 231/231 | 0.797 | 1.000 | 0.944 | 0.613 | 0.107 | 0.274 | 0.072 (139) |

Paired differences in accuracy (95% interval):

- gemma4-e4b raw minus gemma4-e4b averaged: -0.017 [-0.052, +0.017] (231 items)
- gemma4-e4b raw minus qwen3-8b raw: +0.069 [+0.009, +0.130] (231 items)
- gemma4-e4b raw minus qwen3-8b averaged: +0.074 [+0.017, +0.130] (231 items)
- gemma4-e4b raw minus nimble raw: -0.052 [-0.104, +0.004] (231 items)
- gemma4-e4b averaged minus qwen3-8b raw: +0.087 [+0.030, +0.143] (231 items)
- gemma4-e4b averaged minus qwen3-8b averaged: +0.091 [+0.039, +0.143] (231 items)
- gemma4-e4b averaged minus nimble raw: -0.035 [-0.087, +0.017] (231 items)
- qwen3-8b raw minus qwen3-8b averaged: +0.004 [-0.030, +0.039] (231 items)
- qwen3-8b raw minus nimble raw: -0.121 [-0.182, -0.065] (231 items)
- qwen3-8b averaged minus nimble raw: -0.126 [-0.177, -0.074] (231 items)

- gemma4-e4b: 1550 calls, 0 errors, median 0.14 s per call, longest prompt 3898 tokens, mean mass on the option letters 0.960, 290 calls with a letter outside the top 20
- qwen3-8b: 1550 calls, 0 errors, median 0.19 s per call, longest prompt 3864 tokens, mean mass on the option letters 0.991, 57 calls with a letter outside the top 20
- nimble: 370 calls, 0 errors, median 0.41 s per call, longest prompt 4112 tokens

Trait scores (1 to 5, both option orders averaged):

| Model | Wording | extraversion | agreeableness | conscientiousness | stability | intellect |
|---|---|---|---|---|---|---|
| persona-gemma4-e4b | accurate | 2.93 | 3.42 | 3.16 | 3.07 | 3.06 |
| persona-gemma4-e4b | agree | 3.00 | 3.04 | 3.01 | 3.02 | 3.00 |
| persona-qwen3-8b | accurate | 2.84 | 3.45 | 3.24 | 2.58 | 3.28 |
| persona-qwen3-8b | agree | 3.06 | 3.24 | 3.17 | 3.00 | 3.13 |

Mean absolute change over the five traits, in scale points:

- persona-gemma4-e4b: reversing the options 0.12; rewording, after averaging the orders 0.14
- persona-qwen3-8b: reversing the options 0.42; rewording, after averaging the orders 0.21
- persona-gemma4-e4b against persona-qwen3-8b: 0.15
