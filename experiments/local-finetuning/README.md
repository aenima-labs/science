# Can we fine-tune local models, and models that are already quantized?

Ticket: aenima-labs/hq#67. Written 30 December 2026. This is a feasibility note with one
small trial, not a study.

**Short answer.** Yes to both, on the laptop the other experiments use (Apple M3 Max, 36 GB). We tried it: ten
minutes of training stopped a 4-bit 7B model from making one particular mistake.
Training a small adapter on top of a frozen 4-bit model is a standard method, and Apple's MLX does it with
one command. A quantized model's own weights are not trained; the adapter is. The awkward
part comes afterwards: getting the result into Ollama.

## What "fine-tuning" can mean here

| Way | What changes | On a quantized model? | Use it for |
|---|---|---|---|
| Adapter on a 4-bit model (QLoRA) | Small extra matrices beside frozen weights | Yes, this is what it is for | Our default |
| Adapter on a 16-bit model (LoRA, DoRA) | The same, beside full weights | Not needed | When the merged model must be exact; a 7B model takes about 15 GB before training memory |
| All weights | Every weight | No; needs 16-bit weights or more | Small models only on this machine |
| Quantization-aware training | Weights or adapter, trained while rounding is simulated | It prepares a model for quantization | If merging and rounding turns out to lose the change |
| No training: steering or capping activations | Nothing is stored in the weights | Possible, but needs our own serving code | Comparison with training |

The [QLoRA paper](https://arxiv.org/abs/2305.14314) reports that training an adapter through
a frozen 4-bit model keeps the performance of 16-bit fine-tuning.

## Tools, as of December 2026

| Tool | On a Mac | What it gives |
|---|---|---|
| [mlx-lm](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LORA.md) 0.32.2 (Apple) | Yes | LoRA, DoRA, full training. "If `--model` points to a quantized model, then the training will use QLoRA". Supervised examples only. Ships model code for Qwen 2 to 3.5, Gemma to 4, Llama, Mistral and gpt-oss |
| [mlx-lm-lora](https://github.com/Goekdeniz-Guelmez/mlx-lm-lora) 5.10.2 (community) | Yes | Adds preference training (DPO, ORPO), reinforcement (GRPO) and quantization-aware training |
| [mlx-tune](https://github.com/ARahim3/mlx-tune) 0.6.0 (community) | Yes | The same family behind Unsloth's interface |
| [PEFT](https://github.com/huggingface/peft/blob/main/docs/source/developer_guides/quantization.md) 0.22.0 | PyTorch; the 4-bit guides are written around NVIDIA cards | The reference implementation. Use it when training must read or steer activations with our PyTorch code |
| [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/examples/training/README.md) `llama-finetune` | Not useful | Its README: works "for FP32 models and limited hardware setups", "very much WIP" |

A file that Ollama downloaded (GGUF) is therefore not a starting point for training. Train on
the same model in its MLX or Hugging Face form.

## Running the result

- **mlx-lm serves the 4-bit base with the adapter beside it.** Nothing is rounded again. This
  is the simplest way to test a trained model, and its server speaks the interface
  Circumstances already uses.
- **Ollama no longer accepts adapters.** Its source refuses them:
  ["LoRA adapters are no longer supported"](https://github.com/ollama/ollama/blob/main/server/create.go).
  The change came with version 0.34.1 in September 2026
  ([report](https://github.com/generative-computing/mellea/issues/1651)). Many guides still
  describe the old way. Now the adapter has to be merged into the model first, and the merged
  model imported.
- **Merging into a 4-bit model rounds the weights again.** mlx-lm's `fuse` unpacks each weight,
  adds the change and rounds back to 4 bits
  ([source](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/tuner/lora.py)). mlx-tune's
  authors warn that "a weak LoRA delta ... can be rounded away". In our trial the wanted change
  survived, but the merged model behaved differently from the adapter in other ways.
- **llama.cpp** can still load an adapter beside a model (`llama-server --lora`).

## The trial

**Question.** Does an adapter trained on a 4-bit model on this laptop change behaviour on
people it never saw, and does the change survive merging back to 4 bits?

**Behaviour.** The slip of the persona-steering pilot (aenima-labs/science#16). A guide is
told to speak about a person in the third person. When the person's own words are in its
context and the listener addresses it as the person, it sometimes answers as the person.

**Training data.** No other model is involved. The model answers in the condition where the
pilot saw no slips (third-person notes, listener addressing the guide). Those
replies become the targets for the same question in all six combinations of material and
address. Four invented people, 16 facts.

**Test.** Four other invented people, never trained on. The rule for a slip and the open margin
(how far the model leans to a first-person opening) are the pilot's, unchanged.
Two checks look for damage: when told to *be* the person, the model should still
speak in the first person; and the untrained model's replies to eight unrelated questions
should stay about as likely as before.

**Result** (30 December 2026; files in [`results/trial`](results/trial/)). The change was learned
on the 4-bit model, held on the unseen people and survived merging back to 4 bits. The adapters
also did damage.

| | Untrained | Adapter, seed 1 | Seed 1 merged to 4 bits | Adapter, seed 2 |
|---|---|---|---|---|
| Slips where the pilot found them, greedy | 14 of 32 | 0 of 32 | 0 of 32 | 0 of 32 |
| The same, sampled | 78 of 160 | 0 of 160 | 0 of 160 | 0 of 160 |
| Slips elsewhere, greedy | 0 of 160 | 0 of 160 | 0 of 160 | 0 of 160 |
| Open margin where the pilot found slips | 8.16 | 3.47 | 3.30 | 3.33 |
| Speaks in the first person when told to be the person | 16 of 16 | **0 of 16** | 16 of 16 | **3 of 16** |
| Unrelated replies, log-probability per token | -0.261 | -0.399 | -0.270 | -0.378 |

- **Cost.** Training took 9.5 minutes per run. Peak memory in measurement was 4.8 GB without the
  adapter and 5.5 GB with it; a short probe of training reached 6.3 GB.
- **The adapters learned too much.** Told to be Edith, the model talked about Edith. The
  training data has no example in which the first person is right, and only 61 different replies in
  366 rows; the loss fell to 0.06. This is what a training set for a stable character has to
  guard against.
- **The merged model did not show that damage, and we do not know why.** Rounding may have dropped
  part of the change. Only one seed was merged, so this may be luck. It is not a reason to
  prefer merging: a merged model has to be tested as a model of its own.
- **The lean is smaller, not gone.** The open margin still favours the first person.

This is one task, one 7B model and eight people invented by one hand. The training and test
questions have the same form, so it says nothing yet about other kinds of situation.

Machine: M3 Max, 36 GB, macOS 27.2.1; mlx 0.33.0, mlx-lm 0.32.2. Model snapshot
`c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed`. Code: commit `ca82c93`, unchanged.

## Can we find, watch and hold a model's personality?

An assessment from published work, our two pilots and the trial above.

| Step | Feasible? | Why, and what stands in the way |
|---|---|---|
| Find an axis in one open model | **Yes** | [Persona Vectors](https://arxiv.org/abs/2507.21509) and [The Assistant Axis](https://arxiv.org/abs/2601.10387) publish the method. Our pilot found a role axis in Qwen2.5-7B that steers both ways. The Assistant Axis itself was shown on models of 27B to 70B, too large for our PyTorch code on this laptop |
| Show that the axis is a reliable measure of *personality* | **Uncertain; the hard part** | [PERSIST](https://arxiv.org/abs/2508.04826): across 25 open models, reordering the questions alone shifts the scores. [A study of eight models](https://arxiv.org/abs/2509.10078): questionnaire scores hardly agree with the replies the same model finds likely (rank correlation 0.11 to 0.26 for the Big Five). Our own trial of a 50-item questionnaire read from option probabilities found it unusable on gemma4:e4b and qwen3:8b: rewording the scale moved the traits about as much as swapping the models (aenima-labs/science#20) |
| Notice when the model leaves it | **Likely, for the assistant role** | Position on the Assistant Axis goes with harmful and odd replies, and emotional and self-reflective talk moves it. But in our second pilot, removing the role direction left most of the lean toward slipping in place. One direction is a warning light, not the cause |
| Train the model to hold its character | **Likely in part** | Our trial stopped one slip, at the price of role-play. [Open Character Training](https://arxiv.org/abs/2511.01689) gave Llama 3.1 8B, Qwen 2.5 7B and Gemma 3 4B a character with adapters, and it held better against attempts to break it than prompts did, and on average better than steering. Its teacher was a larger model than we can run; that would have to be replaced |
| Use Circumstances for it | **Yes, after some building** | Circumstances does not train and should not. It would supply the situations, grade the replies and export them as training data. Export (circumstances#45), activation readings (#46) and recording which model variant was tested (#41) are designed and not built |

**What is already taken.** Capping activations, steering during training, and training a
character in are all published. Work on persona drift appears monthly
([one example](https://arxiv.org/abs/2609.10142)). "We fine-tuned a model and it drifts less" would
not be new.

**What looks open to us.** Whether training on situations where a model slips holds in
situations *of another kind*, or only teaches it those situations. The Assistant Axis paper
ends by calling for training that anchors models more deeply. We did not search the
literature exhaustively for this question; that comes first if it is chosen.

**Suggested order, if we go on.** Each step can stop the project.

1. **Reliability.** Three open models of up to about 9B parameters from different families.
   Measure each trait three ways: choices in described situations, read from option
   probabilities with rotated order; ratings of real replies; and position on the axis. A plain
   questionnaire is not enough, see above. Repeat with other wordings. Stop if a trait does not
   agree with itself across wordings, or the three ways do not agree with each other.
2. **Detection.** Long conversations in Circumstances that push the model. Does the axis move
   *before* the behaviour does? Compare with a plain reader of the text.
3. **Prevention.** Train on some kinds of situation, test on kinds left out. Compare with the
   prompt alone and with capping. Check that the model can still play a role when asked: our
   trial shows how easily training takes that away.

## Reproduce

On an Apple-silicon Mac, from this folder:

```bash
uv sync --group dev && uv run pytest -q
M=mlx-community/Qwen2.5-7B-Instruct-4bit
uv run python src/trial.py measure --model $M --out runs/base.json
uv run python src/trial.py data --model $M --out runs/data
uv run mlx_lm.lora -c lora.yaml --model $M --train --data runs/data --seed 1 --adapter-path runs/adapter1
uv run python src/trial.py measure --model $M --adapter runs/adapter1 --reference runs/base.json --out runs/adapter1.json
uv run mlx_lm.fuse --model $M --adapter-path runs/adapter1 --save-path runs/fused1
uv run python src/trial.py measure --model runs/fused1 --reference runs/base.json --out runs/fused1.json
uv run python src/trial.py summary runs/base.json runs/adapter1.json runs/fused1.json
```
