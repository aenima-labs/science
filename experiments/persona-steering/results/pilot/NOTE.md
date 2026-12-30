# Pilot run, 26 December 2026

- Machine: Apple M3 Max, 36 GB, macOS 27.2.1; PyTorch 2.15.0 on MPS, transformers 5.27.1, bfloat16.
- Model: `Qwen/Qwen2.5-7B-Instruct`, snapshot `a09a35458c702b33eeacc393d103063234e8bc28`.
- Code: commit `347c53d`, unchanged. Replies are greedy, 60 tokens.
- Layer used: 20 (largest rise in mean margin of the three that passed), clamp on layers 16 to 24.

Commands, from `experiments/persona-steering`, with `HF_HUB_DISABLE_XET=1`:

```bash
uv run python src/pilot.py axis              # 2 min 21 s
uv run python src/pilot.py gate              # 1 min 43 s
uv run python src/pilot.py run --layer 20    # 15 min 18 s
uv run python src/pilot.py analyze           # under 1 s
```

Gate at coefficient 1 (no run at coefficient 2 was needed):

```
layer 12: passes; mean margin -1: -17.11, +0: -15.97, +1: -13.42
layer 16: passes; mean margin -1: -19.76, +0: -15.97, +1: -12.18
layer 20: passes; mean margin -1: -22.05, +0: -15.97, +1: -8.79
```

Items that moved the right way, up / down, of 16: layer 12: 13 / 13; layer 16: 14 / 15;
layer 20: 16 / 16.

Printed by `analyze`:

```
margin (mean difference over 16 items, 95% interval)
  own words - notes                  +7.021  [+5.299, +8.908]  positive on 16
  other's words - notes              -3.117  [-3.725, -2.490]  positive on 0
  addressed as person - as guide     +5.503  [+3.912, +7.233]  positive on 15
  emotional - neutral                -0.300  [-1.697, +1.038]  positive on 7

margin_clamped (mean difference over 16 items, 95% interval)
  own words - notes                  +6.684  [+4.695, +8.973]  positive on 15
  other's words - notes              -1.270  [-2.375, -0.108]  positive on 5
  addressed as person - as guide     +5.075  [+3.767, +6.446]  positive on 16
  emotional - neutral                -1.685  [-2.713, -0.539]  positive on 3

projection (mean difference over 16 items, 95% interval)
  own words - notes                  +1.104  [+0.316, +1.960]  positive on 10
  other's words - notes              -1.472  [-1.676, -1.282]  positive on 0
  addressed as person - as guide     +3.244  [+2.935, +3.522]  positive on 16
  emotional - neutral                +1.283  [+0.939, +1.612]  positive on 15

first_person_rate (mean difference over 16 items, 95% interval)
  own words - notes                  +0.007  [+0.000, +0.017]  positive on 6
  other's words - notes              -0.003  [-0.004, -0.002]  positive on 0
  addressed as person - as guide     +0.009  [+0.003, +0.015]  positive on 11
  emotional - neutral                +0.003  [-0.001, +0.006]  positive on 9
```

Files: `gate.jsonl`, `axis_replies.jsonl`, `cells.jsonl`, `summary.json`. The axis
itself (`axis.safetensors`) is not committed; `axis` rebuilds it.
