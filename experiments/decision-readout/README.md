# Decision readout: a trial

Can an unchanged local model give usable decision probabilities? Not a paper: a short engineering trial that decides
whether to build on this readout.

A "decisions" API takes a text and typed questions (yes or no, pick one, score on a scale) and returns a probability for
every answer, without generating text. [Jev](https://docs.typesafe.ai/introduction) and the
[Gemini Decisions API](https://blog.google/innovation-and-ai/technology/developers-tools/gemini-decisions-api/) are
hosted examples. Locally there are two ways: read the probabilities an ordinary model gives the option letters, or run
an open model trained for decisions. Only the first tells us about the ordinary model itself, which is what measuring a
model's personality needs.

## Plan (30 December 2026, before the first run)

**Decisions.** The 231 public items of [JevBench](https://github.com/fstandhartinger/jevbench) (MIT), pinned by commit
and checksum in `src/readout.py`: 48 easy, 72 original, 111 hard.

| Arm | What it is |
|---|---|
| raw | `gemma4:e4b` and `qwen3:8b`, unchanged, on Ollama. Options are lettered; the first token's probabilities of the letters, normalised, are the answer. Thinking is off |
| averaged | The same, asked once per rotation of the options, so that each option stands in each position once; geometric mean |
| trained | [`nimble`](https://github.com/bespokelabsai/nimble) (9B, a Qwen3.5 fine-tune) through Ollama's `/v1/systemone` |

Measures: accuracy, calibration error (ECE, 10 bins), Brier score, and how often the answer to a pick-one question
changes when the options are listed in reverse. An item a model could not answer counts as wrong.

**Personality.** The 50 public-domain [IPIP](https://ipip.ori.org) Big Five markers, on the two ordinary models, with
two wordings of the scale, each in ascending and descending order.

**What we will conclude**

1. Averaging is worth its extra calls if it at least halves the changed answers and does not lower accuracy.
2. The unchanged model is good enough for decisions if its averaged accuracy is not worse than Nimble's: the 95%
   interval of the paired difference includes zero or lies above it. With 231 items, only gaps of roughly 6 points or
   more can be told apart, so "no difference found" is not "equal".
3. The personality readout is steady enough to build on if, once the orders are averaged, rewording the scale moves the
   traits by at most 0.25 points on average, and by less than half the distance between the two models. Passing shows
   only that the reading is steady, not that it predicts how the model behaves.

**Limits known in advance.** The public items may be in the training data of any of these models. The models differ in
size and family, so the comparison is between things we could use, not a test of what training for decisions adds.

## Run

Needs [Ollama](https://ollama.com) 0.35 or later and the three models. Everything runs locally.

```bash
uv sync --group dev && uv run pytest -q
uv run python src/readout.py fetch
uv run python src/readout.py check --model gemma4:e4b
uv run python src/readout.py decide --model gemma4:e4b --out runs/gemma4-e4b.jsonl
uv run python src/readout.py persona --model gemma4:e4b --out runs/persona-gemma4-e4b.jsonl
# the same two for qwen3:8b, then
uv run python src/readout.py decide --model nimble --trained --out runs/nimble.jsonl
uv run python src/readout.py report --decide runs/gemma4-e4b.jsonl runs/qwen3-8b.jsonl runs/nimble.jsonl \
    --persona runs/persona-gemma4-e4b.jsonl runs/persona-qwen3-8b.jsonl
```

## Results

Not run yet.
