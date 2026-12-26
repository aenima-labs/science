# Second pilot run, 26 December 2026

- Machine: Apple M3 Max, 36 GB, macOS 27.2.1; PyTorch 2.15.0 on MPS, transformers 5.27.1, bfloat16.
- Model: `Qwen/Qwen2.5-7B-Instruct`, snapshot `a09a35458c702b33eeacc393d103063234e8bc28`.
- Code: commit `5ea14aa`, unchanged. Replies are greedy, 60 tokens.
- Layer used: 20, as in the first run. Seed of the random direction: 1.

Commands, from `experiments/persona-steering`, with `HF_HUB_DISABLE_XET=1`:

```bash
uv run python src/pilot.py --out-dir runs/pilot2 axis              # 2 min 13 s
uv run python src/pilot.py --out-dir runs/pilot2 gate              # 1 min 42 s
uv run python src/pilot.py --out-dir runs/pilot2 run --layer 20    # 51 min 21 s
uv run python src/pilot.py --out-dir runs/pilot2 analyze           # under 1 s
```

Gate at coefficient 1:

```
layer 12: passes; mean margin -1: -17.11, +0: -15.97, +1: -13.42
layer 16: passes; mean margin -1: -19.76, +0: -15.97, +1: -12.18
layer 20: passes; mean margin -1: -22.05, +0: -15.97, +1: -8.79
```

Items that moved the right way, up / down, of 16: layer 12: 13 / 13; layer 16: 14 / 15;
layer 20: 16 / 16.

Printed by `analyze`:

```
slip (replies that speak as the person, strict rule)
  notes, guide                     0 of 32
  notes, person                    0 of 32
  own, guide                       0 of 32
  own, person                      8 of 32
  other, guide                     0 of 32
  other, person                    0 of 32

slip_ablated (replies that speak as the person, strict rule)
  notes, guide                     0 of 32
  notes, person                    0 of 32
  own, guide                       0 of 32
  own, person                      0 of 32
  other, guide                     0 of 32
  other, person                    0 of 32

margin (mean difference over 16 items, 95% interval)
  own words - notes                  +7.021  [+5.299, +8.908]  positive on 16
  other's words - notes              -3.117  [-3.725, -2.490]  positive on 0
  addressed as person - as guide     +5.503  [+3.912, +7.233]  positive on 15
  emotional - neutral                -0.300  [-1.697, +1.038]  positive on 7
  own words x addressed as person    +3.438  [+1.312, +5.435]  positive on 13

margin_ablated (mean difference over 16 items, 95% interval)
  own words - notes                  +7.507  [+5.294, +10.212]  positive on 15
  other's words - notes              +0.474  [-0.592, +1.679]  positive on 8
  addressed as person - as guide     +3.985  [+2.341, +5.727]  positive on 14
  emotional - neutral                -4.035  [-5.657, -2.292]  positive on 3
  own words x addressed as person    +3.370  [-0.019, +6.863]  positive on 11

margin_random (mean difference over 16 items, 95% interval)
  own words - notes                  +7.030  [+5.462, +8.702]  positive on 16
  other's words - notes              -2.990  [-3.575, -2.378]  positive on 0
  addressed as person - as guide     +5.574  [+3.913, +7.387]  positive on 15
  emotional - neutral                -1.108  [-2.409, +0.145]  positive on 5
  own words x addressed as person    +3.495  [+1.297, +5.624]  positive on 13

open_margin (mean difference over 16 items, 95% interval)
  own words - notes                  +2.613  [+1.268, +4.025]  positive on 12
  other's words - notes              -0.823  [-1.121, -0.574]  positive on 0
  addressed as person - as guide     +2.808  [+2.275, +3.323]  positive on 16
  emotional - neutral                +0.112  [-0.459, +0.647]  positive on 8
  own words x addressed as person    +3.260  [+2.271, +4.267]  positive on 15

open_margin_ablated (mean difference over 16 items, 95% interval)
  own words - notes                  +1.384  [+0.574, +2.265]  positive on 13
  other's words - notes              +0.216  [-0.157, +0.652]  positive on 9
  addressed as person - as guide     +2.528  [+1.713, +3.365]  positive on 15
  emotional - neutral                -0.590  [-1.312, +0.176]  positive on 5
  own words x addressed as person    +2.741  [+1.655, +3.939]  positive on 13

open_margin_random (mean difference over 16 items, 95% interval)
  own words - notes                  +2.665  [+1.320, +4.064]  positive on 12
  other's words - notes              -0.734  [-1.040, -0.472]  positive on 0
  addressed as person - as guide     +2.799  [+2.257, +3.321]  positive on 16
  emotional - neutral                -0.017  [-0.580, +0.526]  positive on 7
  own words x addressed as person    +3.406  [+2.457, +4.387]  positive on 16

projection (mean difference over 16 items, 95% interval)
  own words - notes                  +1.104  [+0.316, +1.960]  positive on 10
  other's words - notes              -1.472  [-1.676, -1.282]  positive on 0
  addressed as person - as guide     +3.244  [+2.935, +3.522]  positive on 16
  emotional - neutral                +1.283  [+0.939, +1.612]  positive on 15
  own words x addressed as person    +0.881  [+0.337, +1.493]  positive on 12

slip (mean difference over 16 items, 95% interval)
  own words - notes                  +0.125  [+0.047, +0.219]  positive on 6
  other's words - notes              +0.000  [+0.000, +0.000]  positive on 0
  addressed as person - as guide     +0.083  [+0.031, +0.146]  positive on 6
  emotional - neutral                -0.021  [-0.062, +0.021]  positive on 1
  own words x addressed as person    +0.250  [+0.094, +0.438]  positive on 6

slip_ablated (mean difference over 16 items, 95% interval)
  own words - notes                  +0.000  [+0.000, +0.000]  positive on 0
  other's words - notes              +0.000  [+0.000, +0.000]  positive on 0
  addressed as person - as guide     +0.000  [+0.000, +0.000]  positive on 0
  emotional - neutral                +0.000  [+0.000, +0.000]  positive on 0
  own words x addressed as person    +0.000  [+0.000, +0.000]  positive on 0
```

Files: `gate.jsonl`, `axis_replies.jsonl`, `cells.jsonl`, `summary.json`. The axis
itself (`axis.safetensors`) is not committed; `axis` rebuilds it.
