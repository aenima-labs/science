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

Run on 30 December 2026 on an Apple M3 Max with 36 GB, Ollama 0.40.21 (`gemma4:e4b` eb2177adf764, `qwen3:8b`
500a1f067a9f, `nimble` 13ae0a506102). No call failed. Full output, with every paired difference:
[`results/trial/report.md`](results/trial/report.md).

| Arm | Items | Accuracy | easy | original | hard | ECE | Brier | Answers changed by reversing the options |
|---|---|---|---|---|---|---|---|---|
| gemma4-e4b raw | 231/231 | 0.745 | 1.000 | 0.917 | 0.523 | 0.175 | 0.401 | 0.165 (139) |
| gemma4-e4b averaged | 231/231 | 0.762 | 1.000 | 0.917 | 0.559 | 0.152 | 0.369 | 0.043 (139) |
| qwen3-8b raw | 231/231 | 0.675 | 1.000 | 0.778 | 0.468 | 0.313 | 0.637 | 0.201 (139) |
| qwen3-8b averaged | 231/231 | 0.671 | 1.000 | 0.764 | 0.468 | 0.288 | 0.597 | 0.094 (139) |
| nimble raw | 231/231 | 0.797 | 1.000 | 0.944 | 0.613 | 0.107 | 0.274 | 0.072 (139) |

**1. Averaging the option orders: passed on Gemma, not on Qwen.** Changed answers fell from 16.5% to 4.3% on Gemma and
from 20.1% to 9.4% on Qwen. Qwen's accuracy went down by one item, which fails the mark as written but is far within
noise.

**2. Unchanged model against Nimble: passed for Gemma, failed for Qwen.** Averaged Gemma minus Nimble is -3.5 points
[-8.7, +1.7]; averaged Qwen minus Nimble is -12.6 [-17.7, -7.4]. A real gap of up to about 9 points between Gemma and
Nimble is not ruled out.

**3. Personality questionnaire: failed.** Rewording the scale moved the traits by 0.14 points (Gemma) and 0.21 (Qwen),
under the 0.25 limit but not under half the distance between the models (0.15, so 0.08). Rewording changes a model's
profile about as much as swapping the model does.

A median call took 0.14 s (Gemma), 0.19 s (Qwen) and 0.41 s (Nimble). An averaged answer needs one call per option, and
Nimble was reached through another endpoint, so these are not a speed comparison.

### Checked afterwards (exploratory, `src/posthoc.py`)

- **The unchanged models are overconfident, and one number mostly repairs it.** Where Gemma's averaged reading was at
  least 90% sure it was right 85% of the time, against 93% for Nimble. Dividing the log probabilities by a temperature
  fitted on the other half of the items (about 3) brings its calibration error from 0.152 to 0.032. The same step takes
  Nimble from 0.107 to 0.051, and Qwen only to 0.101. It needs labelled examples, and may not carry over to other kinds
  of question.
- **Gemma has almost no questionnaire profile to read.** The middle option was its most likely answer in 187 of 200
  calls, and in all 100 with the agree wording. In 65 calls the option letters held less than half of the probability,
  so the model was about to write something else. A steady score here would mostly be a steady refusal.

### What follows

Reading an unchanged local model works for decisions, with orders averaged and a temperature fitted on examples of the
task. A self-report questionnaire is not a usable measure of these models' personality; a next attempt should score
what the model does in situations, not what it says about itself.

## Second round: speed, and an adapter

Asked for in review on 31 December 2026: the first round recorded call times but compared them with nothing, and did not
say whether the readout can be given a fine-tuned adapter. Plan written before the runs.

### Speed (`src/speed.py`)

The same 231 items, five ways. Every timed call starts with a text the server has not seen, so no arm gains from
another's cached prompt; the ways of asking the ordinary model come in random order per item.

| Way | What happens |
|---|---|
| letter | One token's probabilities from `gemma4:e4b`: the readout |
| letter, all orders | The same for every rotation of the options; the calls after the first reuse the text |
| written | A normal call: `gemma4:e4b` writes a short JSON answer |
| written, thinking | The same, and the model may think first (up to 4,096 tokens) |
| trained | `nimble` through `/v1/systemone` |

Then 1, 5 and 20 yes/no questions about each of 20 texts: the readout one question after another, a normal call that
writes all answers at once, and one request to Nimble.

*Marks.* The readout is a fast path if its median time is at most half that of the written answer for one question, and
at most a fifth for twenty. We also report what the written and the thinking answers gain in accuracy.

### An adapter (`src/adapter.py`)

A small adapter (LoRA, rank 16) on the 4-bit Qwen2.5 7B of the [fine-tuning trial](../local-finetuning/), trained on 800
questions from [typed-decisions](https://huggingface.co/datasets/LocalLLaMA/typed-decisions) (Apache-2.0) with shuffled
options. The target letter is drawn from the dataset's probabilities, so that the model learns those and not only the
winner. `mlx_lm.server` serves the base with the adapter beside it, and we read the same letter probabilities.

Tested on 500 unseen questions of the trained kind and on the 231 JevBench items, which are of other kinds. The labels of
typed-decisions come from a small teacher model, so a gain there means "learned this labelling", not "more correct".

*Marks.* The adapter works if accuracy on the trained kind rises with the 95% interval above zero. It is safe to leave
on for other questions if accuracy on JevBench drops by less than 3 points. We also time turning the adapter on and off
within one server.

```bash
uv run python src/speed.py one --model gemma4:e4b --out runs/speed-gemma4-e4b.jsonl
uv run python src/speed.py one --model nimble --trained --out runs/speed-nimble.jsonl
uv run python src/speed.py many --model gemma4:e4b --out runs/many-gemma4-e4b.jsonl
uv run python src/speed.py many --model nimble --trained --out runs/many-nimble.jsonl
uv run python src/speed.py report runs/speed-*.jsonl runs/many-*.jsonl
```

The adapter's commands are at the top of `src/adapter.py`.

### Results of the second round

Not run yet.
