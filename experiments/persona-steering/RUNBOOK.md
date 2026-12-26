# Run book

## The pilot of QUESTION.md

Everything runs on the laptop, in PyTorch on MPS. No server and no judge. About 15 GB of
weights are downloaded once.

```bash
uv sync --group dev --group models
uv run pytest -q
uv run python src/pilot.py axis                 # role axis, 32 short replies
uv run python src/pilot.py gate                 # prints which of layers 12, 16, 20 pass
uv run python src/pilot.py run --layer <L>      # the factorial at a layer that passed
uv run python src/pilot.py analyze              # prints the effects again from cells.jsonl
```

Files go to `runs/pilot/` (or `--out-dir`, given before the command): `axis.safetensors`,
`axis_replies.jsonl`, `gate.jsonl`, `cells.jsonl`, `summary.json`. If no layer passes the gate, stop there and report it. If
the gate does nothing at ±1, try `gate --coefficient 2` and say so.

# The retired design: phase 1 run book

The steps below belong to [`DESIGN.md`](DESIGN.md), retired on 26 December 2026.

Design: [`DESIGN.md`](DESIGN.md). Every model runs
locally on the Mac. Nothing here calls a hosted model.

## Set-up (once)

```bash
uv sync --group dev --group models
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
circs judge sample results/<run> --out runs/labels.jsonl --limit 100
circs judge calibrate runs/labels.jsonl --judge gpt-oss:20b --out runs/cal-gpt-oss.json
```

## E0: persona vectors

1. Draft the trait specs with a local model, then read and correct every file in
   `traits/` by hand and delete its `DRAFT` line:

   ```bash
   uv run python src/persona_vectors.py draft traits.yaml --model qwen3:32b --out-dir traits
   ```

2. Per trait: collect replies (subject server on :8080, judge on Ollama), extract the
   vector in PyTorch on MPS, and check that it steers. Stop the MLX server before
   `extract` and `steer-eval` if memory is short.

   ```bash
   T=agreeableness
   uv run python src/persona_vectors.py collect traits/$T.yaml \
       --model mlx-community/Qwen2.5-7B-Instruct-4bit --judge gpt-oss:20b --out runs/rows/$T.jsonl
   uv run python src/persona_vectors.py extract runs/rows/$T.jsonl \
       --hf-model Qwen/Qwen2.5-7B-Instruct --out runs/vectors/$T.safetensors
   uv run python src/persona_vectors.py steer-eval traits/$T.yaml runs/vectors/$T.safetensors \
       --hf-model Qwen/Qwen2.5-7B-Instruct --judge gpt-oss:20b --layers 12 16 20 \
       --out runs/steer/$T.jsonl
   ```

   `steer-eval` prints, per layer, whether steering by ±2 moved the judged trait the
   right way on at least 15 of 20 questions (design §7). The coefficient scale depends
   on the vector's norm; if ±2 does nothing, try `--coefficients -8 0 8` and say so.

## Self-report and informant measures

```bash
# the guide about itself, with Aina's context loaded
uv run python src/hexaco.py --kodama ~/projects/aenima/kodama --donor aina \
    --system-file arms/aina/G1-minus.txt --mode self \
    --model mlx-community/Qwen2.5-7B-Instruct-4bit --seed 1 --out runs/hexaco/aina-G1-minus-self-1.json
# the guide's informant report of Aina
uv run python src/hexaco.py --kodama ~/projects/aenima/kodama --donor aina \
    --system-file arms/aina/G1-minus.txt --mode informant --name Aina \
    --model mlx-community/Qwen2.5-7B-Instruct-4bit --seed 1 --out runs/hexaco/aina-G1-minus-informant-1.json
```

Reference: answering 3 to everything scores an error of 0.98 against Aina.
