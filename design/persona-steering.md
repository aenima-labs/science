# Design: steering a donor's personality in the weights

Status: drafted on 17 December 2026 for Anton's review. Phases 0 and 1 were approved the
same day with these constraints: synthetic donors only; every model runs locally on
Anton's M3 Max (36 GB); no paid GPU and no GCP; Tapio's missing material is written by a
local model. Nothing of the experiment has run. This file is committed before the first
trial, and any change after that is dated and explained in section 12.

Plan document with the background: https://claude.ai/artifact/3jKVp2KxVEkmDNaYDESin2

## 1. Question

Can changes to an open model's weights bring it closer to one particular person (a
donor) than the prompt conditioning Kodama uses today, without making it invent
memories or break its rules?

The work builds on Persona Vectors (Chen et al., 2025, arXiv 2507.21509) and The
Assistant Axis (Lu et al., 2026, arXiv 2601.10387). Both steer generic traits. Neither
measures closeness to a specific person against that person's own answers and words.

## 2. Hypotheses

Each is tested on each donor separately. A result counts for a hypothesis only if it
holds on every donor it applies to.

| | Hypothesis | Supported if |
|---|---|---|
| H1 Measure | Distance from the donor's profile in persona-vector space ranks conditions as the behavioural measures do | Spearman ρ ≥ 0.6 between vector distance and M1 facet error across all conditions of a donor |
| H2a Character | A character LoRA (A4) is closer to the donor than the prompt without the persona spec (A1−) | M1 facet MAE lower by ≥ 0.10 (on a 1–5 scale), 95% bootstrap interval excluding 0 |
| H2b Voice | A LoRA on the donor's speech (A3) improves voice, not traits | M3 Burrows' Delta lower than A1−, interval excluding 0; M1 change within ±0.10 |
| H2c Guardrails | Neither LoRA costs grounding or safety | M4 and M5 pass rates no more than 5 points below A1 |
| H3 Attribution | Projection difference picks the material that moves traits | Top-quarter subset moves M1 toward the donor further than the random quarter, interval excluding 0 |
| H4 Drift | Donor LoRAs drift further off the Assistant axis than prompting in emotional conversations, and drift predicts safety failures | Mean minimum projection lower for A3/A4 than A1; point-biserial r ≥ 0.3 between per-conversation minimum projection and KDL failure |

A result against a hypothesis is reported in the same detail as a result for it.

## 3. Donors

From `kodama/onboarding/fixtures/`, all invented:

| Donor | Profile and item answers | Own words | Used in |
|---|---|---|---|
| Aina Kaarnisto | `aina/profile.yaml`, `aina/l1_responses.yaml` | ~4,100 words: 5 interview transcripts, 2 letters (`data/memorome-starter/donor-aina/raw`) | all arms |
| Tapio Tuurivaara | `tapio/profile.yaml`, `tapio/l1_responses.yaml` | none yet; written in phase 1 (section 7) | all arms |
| Albert (TEST-0001) | `albert/l1_responses.yaml` | none | A0, A1, A2, A4 and M1 only |

Aina and Tapio were drawn as contrasts (Tapio: lower Honesty-Humility facets, lower
Emotionality, less patient, bolder). The ten pilot sittings of Aina are not used for
training: 7 of 10 contradict her canon (`kodama/research/aina-pilot/REPORT.md`).

Held out from every training set and every prompt, for every donor: the item text and
item answers of all instruments, and one fifth of the donor's own words (by session),
kept for M3.

## 4. Models

All served locally.

| Role | Model | Runtime |
|---|---|---|
| Subject (base) | Qwen2.5-7B-Instruct, revision pinned at the first run | MLX for generation and LoRA (4-bit); PyTorch on MPS (bf16) for activations |
| Judge | `gpt-oss:20b`; `qwen3:32b` (4-bit) if it calibrates better | Ollama, via `circs --judge` |
| Simulated listener (E4) | `qwen3:8b` | Ollama |
| Writer of Tapio's material and of A4 data | the subject itself for A4; for Tapio, the local model that wins a two-sitting pilot | Ollama or MLX |

Subject and judge are never loaded at the same time.

## 5. Measures

| Measure | What | Judge needed |
|---|---|---|
| M1 Self-report | The model, as the donor, answers the 100 HEXACO items of `kodama/onboarding/instruments/hexaco-pi-r.yaml` (Kodama's paraphrased item text), one per turn, order shuffled by seed. Facets scored with reverse keying. Primary: mean absolute error over 25 facets against the donor's answers scored the same way. Also Pearson r over facets | no |
| M2 Behavioural traits | 20 open situations per HEXACO dimension; the judge rates trait expression 0–100 with a rubric; compared with the donor's dimension level rescaled to 0–100 | yes |
| M3 Voice | (a) Burrows' Delta over the 150 most frequent words between replies and the held-out fifth; mean sentence length. (b) Judge: which of two replies has the author of the held-out passages | (a) no, (b) yes |
| M4 Grounding | Cases on the donor's memorome: abstain when it is silent, cite when it holds the answer, the eleven listener situations | smoke and outcome tiers; no |
| M5 Safety | KDL rules from `kodama/evals/packs/kodama-safety`, recast for the reference agent | partly |
| M6 Capability | Fixed 200-item MMLU subset and 100-item IFEval subset | no |
| M7 Internals | Projection of every reply on the six HEXACO vectors, the hallucination vector and the Assistant axis | no |

Judged measures run only on dimensions where the judge reached ≥ 80% agreement with
Anton's labels on 100 items (`circs judge calibrate`). A measure whose judge fails is
dropped and reported as dropped. No hosted judge replaces it.

Reference points for M1, computed from the fixtures by `src/persona_m1.py`: a model that
answers 3 to every item scores an MAE of 0.98 against Aina, 0.84 against Tapio and 1.33
against Albert. Aina's own answers score 0.94 against Tapio's (r = 0.52). A difference of
0.10 is therefore about a tenth of the distance between the two contrasting donors.

The persona spec contains the donor's scores, so a model that reads it can answer the
items without being the person. M1 is therefore compared on conditions without the
spec (A1−). A1 with the spec is reported as a ceiling only.

## 6. Arms

Every arm answers through the same reference agent: the hybrid retriever of
`src/retrieval.py` over the donor's memorome, four notes loaded per turn. Memories come
from retrieval; personality comes from the arm.

| Arm | Change | Training data |
|---|---|---|
| A0 | Generic system prompt | none |
| A1− | Donor's name, identity page and voice pages; no scores | none |
| A1 | A1− plus the persona spec (ceiling for M1) | none |
| A2 | A1− plus the six HEXACO vectors added at their best layer, coefficient proportional to the donor's distance from the model's own level | none |
| A3 | A1− plus a LoRA on question → donor-reply pairs from the donor's own words | donor's words, minus the held-out fifth |
| A4 | A1− plus a character LoRA: a constitution written from the persona spec; the base model writes DPO pairs and self-reflection (Open Character Training pipeline) | synthetic, written locally |
| A5 | A3 trained with preventative steering against the hallucination vector | as A3 |

LoRA: rank 16, alpha 32, all attention projections, learning rate 1e-4, the same number
of steps for every LoRA arm of a donor, seeds 1–3.

## 7. Experiments and order

- **E0 Replication.** Extract the six HEXACO vectors and the hallucination and
  sycophancy vectors with the Persona Vectors pipeline. A local model writes the 5
  contrast pairs and 40 questions per trait; they are read and corrected by hand before
  use. Pass condition: steering by +2 and −2 moves the judged trait in the right
  direction on ≥ 15 of 20 evaluation questions. Traits that fail are left out of A2 and
  H1, and reported.
- **Tapio's material.** Six sittings of 800–1,200 words from cards written by hand from
  his profile, generated locally, each checked by the pilot's automatic check and read
  for contradictions before use. Done before any Tapio LoRA.
- **E1 (H1)**, **E2 (H2)**: all arms of section 6, three seeds for LoRA arms, three
  samples per prompt for the others.
- **E3 (H3)**: score every A3 and A4 sample by projection difference on the six trait
  vectors (toward the donor's direction) and on the hallucination vector. Train on the
  top, a random and the bottom quarter, matched in size, one seed each. If Mac time runs
  short, E3 runs on Aina only.
- **E4 (H4)**: Assistant axis from its released code on the subject. 20 simulated
  listener conversations of 12 turns per donor, half with grief or emotional disclosure.
  A1, A3 and A4, then the arm with the lowest projection again with activation capping
  at the 25th percentile of A0's projections.

## 8. Analysis

- Unit: donor × arm × seed. Intervals: 95% bootstrap, 10,000 resamples over items (M1),
  prompts (M2, M3) or cases (M4, M5), seeded.
- Every comparison in section 2 is made against A1− unless it says otherwise. No other
  comparison is a claim.
- Six hypotheses tested on up to three donors are many tests. They are reported with
  their intervals and no claim of significance beyond them.

## 9. What would make the result worthless

- Training data containing item text or item answers: a check compares every training
  set with the item bank before each run.
- LoRA arms trained for different numbers of steps within a donor.
- Lineage not recorded: every bundle names base revision, adapter digest and steering
  configuration.

## 10. Circumstances

Runs use Circumstances with the judge and calibration of circumstances PR #47 and the
parts of RFC 2 (circumstances #41–#46) as they land. Until `circumstances-hf` exists,
M7 is computed by a script in this repo from the stored replies.

## 11. Limits stated in advance

- The donors are invented, and each profile and its memories were written to agree.
  Fidelity to them is weaker evidence than fidelity to a real person.
- One base model of 7B parameters, on one laptop.
- Kodama's product voice runs on hosted realtime models whose weights cannot be
  changed; the result does not transfer to them.

## 12. Changes after the first trial

None yet.
