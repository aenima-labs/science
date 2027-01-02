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
task (the second round below adds what this costs in time). A self-report questionnaire is not a usable measure of these models' personality; a next attempt should score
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

Run on 2 January 2027 on the same machine, with nothing else heavy running; swap use grew during the run, which may have
lengthened the slowest calls. No call failed. Full output: [`report-speed.md`](results/second-round/report-speed.md),
[`report-adapter.md`](results/second-round/report-adapter.md).

**Speed: a fast path for one question, not for many.**

| Way of asking | Items | Right | Median time | 95th percentile | easy | original | hard | Tokens written |
|---|---|---|---|---|---|---|---|---|
| gemma4-e4b, written | 231 | 0.766 | 0.35 s | 2.08 s | 0.28 s | 0.27 s | 0.75 s | 15 |
| gemma4-e4b, letter, all orders | 231 | 0.758 | 0.49 s | 3.74 s | 0.46 s | 0.36 s | 0.94 s | 0 |
| gemma4-e4b, letter | 231 | 0.736 | 0.13 s | 1.60 s | 0.11 s | 0.11 s | 0.37 s | 0 |
| gemma4-e4b, written, thinking | 231 | 0.913 | 2.64 s | 12.97 s | 1.31 s | 1.89 s | 6.40 s | 416 |
| nimble, trained | 231 | 0.797 | 0.41 s | 5.03 s | 0.33 s | 0.36 s | 1.18 s | 0 |

| Many questions about one text | 1 | 5 | 20 |
|---|---|---|---|
| gemma4-e4b, letter | 0.16 s | 0.41 s | 1.50 s |
| gemma4-e4b, written | 0.25 s | 0.37 s | 1.07 s |
| nimble, trained | 0.33 s | 0.94 s | 2.65 s |

- *One question: passed.* The letter took 0.13 s against 0.35 s for a written answer, about 2.5 times faster, and about 14
  times faster than an answer with thinking. Accuracy against the written answer shows no clear difference (-3.0 points
  [-7.4, +1.3]).
- *Twenty questions: failed.* Asked one after another, twenty letters took longer than one reply with twenty answers.
  Nimble through Ollama grew in the same way. The hosted services report nearly flat times for many questions, which
  needs a server that evaluates the questions together; we did not test one.
- *Averaging the option orders gives the gain away.* It took longer than writing the answer, and was not clearly more
  accurate (+2.2 points [-0.9, +5.2]).
- *Thinking is the large effect.* The same Gemma got 91.3% right when it could think, 11.7 points above Nimble
  [+6.5, +17.3].

**Adapter: it can be served this way, and it made the probabilities better rather than the answers.**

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

- *Trained kind: failed, narrowly.* Accuracy rose by 4.2 points [-0.2, +9.0] averaged and 3.2 [-1.2, +7.6] raw. The
  interval treats the 500 questions as independent, although they come five to a case, so it may be too narrow.
- *Other kinds: passed.* -0.4 points averaged [-5.6, +4.8], 0.0 raw.
- *Calibration, for which we had set no mark,* improved on both: the averaged calibration error fell from 0.367 to 0.109 on
  the trained kind and from 0.238 to 0.136 on JevBench.
- Training took 33 minutes; most of the loss was gone after 100 of 400 steps. The adapter is 162 MB. Reading took 0.23 s
  with it and 0.20 s without. Turning it on or off in a running server cost about half a second per switch.

This is one seed, one 7B model and a small training set.

**Checked afterwards (exploratory, `src/posthoc.py`).** Take the letter when Gemma is at least 99% sure and let it think
otherwise: 89.2% right, a median of 0.25 s and an average of 3.4 s, against 91.3%, 2.6 s and 4.4 s when it always
thinks. Most questions become fast; the average falls less, because the hard questions are the slow ones. The limit was
chosen on the same items.

### What follows from both rounds

Use the letter for a single quick decision, and thinking where being right matters more than time. For many questions
about one text, a normal written reply is faster on Ollama. An adapter is a practical way to get more honest
probabilities; whether it can also raise accuracy needs more and better labelled data than we used.
