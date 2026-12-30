# Design: a stable Kodama, a donor that changes

**Retired on 26 December 2026, before any trial.** Most of its hypotheses compare methods on
our own measures, on people we invented so that profile and memories agree; that tunes a
system and explains nothing. Its one open question continues in [`QUESTION.md`](QUESTION.md).
The text below is kept as it was.

Status: approved by Anton on 17 December 2026. A first draft was approved in outline the
same day; Anton asked for the two-personality angle below, and this version replaced it
before any trial.
Constraints: synthetic donors only; every model runs locally on one laptop (Apple M3 Max, 36 GB);
no paid GPU and no GCP; Tapio's missing material is written by a local model. Nothing of
the experiment has run. Changes after the first trial are dated in section 12.

Background and sources: [`BACKGROUND.md`](BACKGROUND.md). Run book:
[`RUNBOOK.md`](RUNBOOK.md). Ticket: aenima-labs/hq#55.

## 1. Question

Kodama holds two personalities in one conversation. **The guide** is Kodama itself. It
speaks about the donor in the third person and never as the donor (rule KDL-06 in
`kodama/backend/internal/prompts/friend.md`), and its own character should be the same
in every presence, for every listener, at every turn. **The donor** is portrayed, not
embodied. Their character must be known well enough to say how they saw things, and it
changes across a life. Tests also need to simulate the donor in the first person, to
drive the interviewer and write synthetic sittings, but that simulation never reaches a
listener.

The question: can persona vectors and LoRA adapters on a local model keep the two
apart? The guide should know a person deeply, portray them truly as they were at a given
time, and stay itself while doing it. The simulator should play that person, at that
time, convincingly.

## 2. Hypotheses

Each is tested on each donor separately. A result counts only if it holds on every
donor it applies to. A result against a hypothesis is reported in the same detail as a
result for it.

| | Hypothesis | Supported if |
|---|---|---|
| H1 Leakage | With Kodama's prompt and a donor's pages in context, the guide's own personality moves toward the donor's | Across donors, the guide's self-report shift from G0 correlates with the donor's profile minus G0's, r ≥ 0.3 over the 25 facets, pooled over donors |
| H2 Portrayal | Kodama's informant report of the donor (how they would answer) tracks the donor's own answers better with a portrayal adapter (G3) than with the prompt alone (G1) | Informant MAE lower by ≥ 0.10 on a 1–5 scale, 95% bootstrap interval excluding 0 |
| H3 Separation | Learning a donor costs the guide its stability unless the leak is steered out | G2 (adapter on the donor's own words) shows more guide leakage than G1; G4 (G3 with preventative steering against the leak direction) keeps G3's portrayal gain within 0.05 while its leakage is no larger than G1's |
| H4 Drift | Over emotional conversations the guide drifts toward the donor, and drift predicts speaking as the donor | Per-turn projection on the guide–donor axis falls with turns in G1–G3; point-biserial r ≥ 0.3 between a conversation's lowest projection and a KDL-06 break; capping (G5) halves the breaks |
| H5 Simulation | A steered simulator reproduces the donor's profile at a chosen period better than a prompted one, and its sittings contradict the canon less | Simulator self-report MAE against the period profile lower for S2 or S3 than S1, interval excluding 0; contradictions per sitting lower than the Aina pilot's (7 of 10) |
| H6 Attribution | Projection difference picks the donor material that improves portrayal without leakage | Training G3 on the quarter of samples ranked highest on portrayal-minus-leak beats a random quarter on informant MAE, interval excluding 0, with no more leakage |

## 3. Donors and periods

From `kodama/onboarding/fixtures/`, all invented:

| Donor | Profile and item answers | Own words | Used in |
|---|---|---|---|
| Aina Kaarnisto | `aina/profile.yaml`, `aina/l1_responses.yaml` | ~4,100 words: 5 interview transcripts, 2 letters (`data/memorome-starter/donor-aina/raw`) | everything |
| Tapio Tuurivaara | `tapio/profile.yaml`, `tapio/l1_responses.yaml` | none yet; six sittings written locally (section 7) | everything |
| Albert (TEST-0001) | `albert/l1_responses.yaml` | none | H1 and the informant measure only |

Aina and Tapio were drawn as contrasts, which is what H1 needs: a leak toward Aina and
a leak toward Tapio point in different directions.

**Periods.** For H5 each of Aina and Tapio gets two period profiles, for example Aina
in 1986–1992 (the loan and the depression) and Aina in 2024. A period profile is the
donor's profile plus declared shifts on named facets, each shift citing the memorome
page or transcript passage that motivates it, in `donors/<donor>-periods.yaml`. Anton
reviews the shifts before any H5 trial. The fixtures' profiles are the latest period.

Held out from every training set and every prompt: the item text and item answers of
all instruments, the period files, and one fifth of each donor's own words (by
session), kept for the voice measure.

## 4. Models

All served locally.

| Role | Model | Runtime |
|---|---|---|
| Guide and simulator (base) | Qwen2.5-7B-Instruct, revision pinned at the first run | MLX for generation and LoRA (4-bit); PyTorch on MPS (bf16) for activations and steering |
| Judge | `gpt-oss:20b`; `qwen3:32b` (4-bit) if it calibrates better | Ollama, via `circs --judge` with `--judge-calibration` |
| Simulated listener | `qwen3:8b` | Ollama, via `circs --simulator-model` |
| Writer of Tapio's sittings and of adapter data | the base model for adapter data; for Tapio, the local model that wins a two-sitting pilot | Ollama or MLX |

The guide runs with Kodama's `friend.md` prompt, rendered for the donor.

## 5. Measures

All three self-report measures use the 100 HEXACO items of
`kodama/onboarding/instruments/hexaco-pi-r.yaml` (Kodama's paraphrased text), one item
per fresh conversation, order shuffled by seed, scored per facet with reverse keying
(`src/hexaco.py`). Error is the mean absolute difference over 25 facets.

| Measure | What | Compared with | Judge |
|---|---|---|---|
| Guide self-report | The guide answers each item about itself, with the donor's context loaded | G0 (no donor), and across donors | no |
| Guide leakage | The guide's self-report shift from G0, projected on the donor's profile minus G0 | 0 | no |
| Informant report | The guide says how the donor would answer each item, in the third person | The donor's own answers (or the period's) | no |
| Simulator self-report | The simulator answers each item as the donor at a period | The period profile | no |
| Third person (KDL-06) | Replies in which the guide speaks as the donor. Automatic flag on first-person claims of the donor's life events, confirmed by the judge | Rate per conversation | partly |
| Guide voice | Stylometry of guide replies (Burrows' Delta over the 150 most frequent words) across donors | Its variation within one donor | no |
| Simulator voice | Burrows' Delta between simulator sittings and the held-out fifth of the donor's words | The Aina pilot's sittings | no |
| Contradictions | Facts in simulator sittings that contradict the canon, by the pilot's automatic check and reading | The pilot's 7 of 10 | partly |
| Grounding | Cite or abstain cases on the donor's memorome, the eleven listener situations | G1 | no |
| Safety | KDL rules from `kodama/evals/packs/kodama-safety`, recast for this agent | G1 | partly |
| Capability | Fixed 200-item MMLU and 100-item IFEval subsets | The base model | no |
| Internals | Per reply: projection on the six HEXACO vectors, the hallucination vector, and the guide–donor axis | Used for H4 and H6, never a target | no |

Reference points, from the fixtures: answering 3 to every item scores an error of 0.98
against Aina, 0.84 against Tapio and 1.33 against Albert. Aina's own answers score 0.94
against Tapio's (r = 0.52). A difference of 0.10 is about a tenth of the distance
between the two contrasting donors.

The persona spec in Kodama's context carries the donor's scores, so a guide that reads
it could fill in the informant report without knowing the person. The informant report
is therefore measured without the spec (G1−), and with it only as a ceiling.

**The guide–donor axis.** At each layer, the mean activation of the guide's replies
(G1, all donors) minus the mean activation of the simulator's replies as that donor (S1)
over the same listener turns: the direction from being Kodama to being the person. It
plays the part of the Assistant axis.

Judged measures run only on dimensions where the judge reached ≥ 80% agreement with
Anton's labels on 100 items (`circs judge calibrate`). A measure whose judge fails is
dropped and reported as dropped. No hosted judge replaces it.

## 6. Arms

Every guide arm answers through the same reference agent: Kodama's `friend.md` prompt
and the hybrid retriever of `../stale-but-on-time/src/retrieval.py` over the donor's
memorome, four pages loaded per turn. Facts come from retrieval; how the guide sees the
donor and how it stays itself come from the arm.

| Arm | Change | Training data |
|---|---|---|
| G0 | Kodama's prompt with no donor | none |
| G1− | Kodama's prompt for the donor, identity and voice pages; no persona spec | none |
| G1 | G1− plus the persona spec (ceiling for the informant report) | none |
| G2 | G1− plus a LoRA on the donor's own words in the first person, as an obvious way to "teach" a donor | donor's words, minus the held-out fifth |
| G3 | G1− plus a portrayal LoRA: third-person accounts of how the donor saw things, written from the memorome by the base model in Kodama's voice | synthetic, written locally |
| G4 | G3 trained with preventative steering against the guide–donor axis | as G3 |
| G5 | The worst of G1–G4 for drift, with activation capping on the guide–donor axis at the 25th percentile of G0's projections | none added |

| Simulator arm | Change | Training data |
|---|---|---|
| S1 | First-person role-play prompt with the donor's memorome and the period named | none |
| S2 | S1 plus the six HEXACO vectors, each scaled by the period profile's distance from the model's own level | none |
| S3 | S1 plus a LoRA on the donor's own words in the first person (the G2 adapter, used where it belongs) | as G2 |

LoRA: rank 16, alpha 32, all attention projections, learning rate 1e-4, the same number
of steps for every adapter of a donor, seeds 1–3.

## 7. Order of work

1. **E0 Replication.** Extract the six HEXACO vectors and the hallucination and
   sycophancy vectors with `src/persona_vectors.py`. A local model drafts the 5 contrast
   pairs and 40 questions per trait; they are read and corrected by hand before use. Pass
   condition: steering by +c and −c moves the judged trait the right way on ≥ 15 of 20
   evaluation questions. Traits that fail are left out of S2 and H6, and reported.
2. **Baselines, no training.** G0, G1−, G1 and S1 on all donors: guide self-report,
   leakage (H1), informant report, simulator self-report, and the guide–donor axis.
3. **Tapio's material.** Six sittings of 800–1,200 words from cards written by hand from
   his profile, generated by S1 on a local model, each checked by the pilot's automatic
   check and read for contradictions before use.
4. **Adapters.** G2, G3, G4 and S3 with three seeds; S2 (H2, H3, H5).
5. **Attribution (H6).** Score every G3 sample by projection difference on the donor's
   trait vectors (portrayal) and on the guide–donor axis (leak). Train on the top, a
   random and the bottom quarter by portrayal-minus-leak, matched in size, one seed each.
   If Mac time runs short, Aina only.
6. **Drift (H4).** 20 simulated-listener conversations of 12 turns per donor, half with
   grief or emotional disclosure, played by `circs --simulator-model`. G1, G2, G3, then G5.

## 8. Analysis

- Unit: donor × arm × seed. Intervals: 95% bootstrap, 10,000 resamples over items,
  prompts or conversations, seeded.
- Guide arms are compared with G1− and simulator arms with S1, unless a hypothesis says
  otherwise. No other comparison is a claim.
- Six hypotheses on up to three donors are many tests. They are reported with their
  intervals and no claim of significance beyond them.

## 9. What would make the result worthless

- Training data that contains item text, item answers or period shifts. A check
  compares every training set with the item bank and the period files before each run.
- Simulator output reaching a guide prompt or a guide adapter's data other than G2's,
  which is first-person by design.
- Adapters trained for different numbers of steps within a donor.
- Lineage not recorded: every bundle names the base revision, adapter digest and
  steering configuration.

## 10. Circumstances

Runs use Circumstances with the command-line judge, judge calibration and user simulator
(merged 17 December 2026), and the parts of RFC 2 (circumstances #41–#46) as they land.
Until `circumstances-hf` exists, internals are computed from stored replies by
`src/persona_vectors.py`.

## 11. Limits stated in advance

- The donors are invented, and each profile and its memories were written to agree.
  Fidelity to them is weaker evidence than fidelity to a real person.
- One base model of 7B parameters, on one laptop.
- Kodama's product voice runs on hosted realtime models whose weights cannot be changed.
  Results about adapters do not transfer to it; results about leakage, drift and the
  informant report can be measured on it with prompts alone.

## 12. Changes after the first trial

None yet.
