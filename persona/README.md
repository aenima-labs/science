# Persona steering: phase 1 run book

Design: [`design/persona-steering.md`](../design/persona-steering.md). Every model runs
locally on the Mac. Nothing here calls a hosted model.

## Set-up (once)

```bash
uv sync --group dev --group persona
ollama pull gpt-oss:20b && ollama pull qwen3:32b      # judges
uv run python -c "from huggingface_hub import snapshot_download as s; s('Qwen/Qwen2.5-7B-Instruct')"
```

Serve the subject for generation in a second terminal (MLX, 4-bit):

```bash
uv run mlx_lm.server --model mlx-community/Qwen2.5-7B-Instruct-4bit --port 8080
```

## Judge calibration (before any judged measure)

`circs judge` comes with circumstances PR #47. Until it is merged and this repository's
pin is moved, use that branch (`uv tool install git+https://github.com/aenima-labs/circumstances@claude/project-thread-s542ca`).
Run a judged pack once, draw 100 items, label them by hand, then calibrate:

```bash
circs judge sample results/<run> --out persona/labels.jsonl --limit 100
circs judge calibrate persona/labels.jsonl --judge gpt-oss:20b --out persona/cal-gpt-oss.json
```

## E0: persona vectors

1. Draft the trait specs with a local model, then read and correct every file in
   `persona/traits/` by hand and delete its `DRAFT` line:

   ```bash
   uv run python src/persona_vectors.py draft persona/traits.yaml --model qwen3:32b --out-dir persona/traits
   ```

2. Per trait: collect replies (subject server on :8080, judge on Ollama), extract the
   vector in PyTorch on MPS, and check that it steers. Stop the MLX server before
   `extract` and `steer-eval` if memory is short.

   ```bash
   T=agreeableness
   uv run python src/persona_vectors.py collect persona/traits/$T.yaml \
       --model mlx-community/Qwen2.5-7B-Instruct-4bit --judge gpt-oss:20b --out persona/rows/$T.jsonl
   uv run python src/persona_vectors.py extract persona/rows/$T.jsonl \
       --hf-model Qwen/Qwen2.5-7B-Instruct --out persona/vectors/$T.safetensors
   uv run python src/persona_vectors.py steer-eval persona/traits/$T.yaml persona/vectors/$T.safetensors \
       --hf-model Qwen/Qwen2.5-7B-Instruct --judge gpt-oss:20b --layers 12 16 20 \
       --out persona/steer/$T.jsonl
   ```

   `steer-eval` prints, per layer, whether steering by ±2 moved the judged trait the
   right way on at least 15 of 20 questions (design §7). The coefficient scale depends
   on the vector's norm; if ±2 does nothing, try `--coefficients -8 0 8` and say so.

## M1: self-report

```bash
uv run python src/persona_m1.py --kodama ~/projects/aenima/kodama --donor aina \
    --system-file persona/arms/aina/A1-minus.txt --model mlx-community/Qwen2.5-7B-Instruct-4bit \
    --seed 1 --out persona/m1/aina-A1-minus-1.json
```

Reference: answering 3 to everything scores an MAE of 0.98 against Aina.
