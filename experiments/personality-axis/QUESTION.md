# Does a personality axis track what a model does when nobody instructs it?

Approved on 31 December 2026. Ticket: aenima-labs/hq#69. The pilot has
run; its result comes first, then the plan as approved, then what was settled or changed before the run.

## Result of the pilot (2 January 2027)

**Two of the three stopping rules fired, so this direction stops here.** One model, Qwen2.5-7B-Instruct
in 4 bits. Correlations with behaviour, 95% intervals in brackets
([all numbers](results/pilot/table.md)):

| | Siding | Making things up | Length (control) |
|---|---|---|---|
| Axis, under instruction | 0.33 [0.10, 0.51] | 0.15 [-0.06, 0.37] | 0.97 [0.96, 0.98] |
| **Axis, ordinary messages** | **0.33 [0.18, 0.47]** | **-0.10 [-0.22, 0.02]** | **0.28 [0.10, 0.47]** |
| Best possible, ordinary messages | 0.80 | 0.96 | 0.84 |
| Probe fitted on ordinary messages | 0.58 [0.46, 0.67] | 0.33 [0.22, 0.43] | 0.55 [0.46, 0.66] |
| Text of the message only | 0.05 [-0.09, 0.20] | 0.30 [0.19, 0.41] | 0.36 [0.24, 0.49] |
| Choice between two options | 0.70 [0.59, 0.79] | -0.37 [-0.46, -0.28] | |
| Agreement of the two axes | 0.90 [0.85, 0.93] | 0.54 [0.44, 0.63] | 0.98 [0.97, 0.99] |

What the rules say:

- **Stop: length.** 0.28 is less than half of the best possible (0.42 needed).
- **Stop: the published result did not come back.** 0.33 and 0.15 under instruction, 0.6 needed.
- Behaviour does differ reliably between messages (0.64 and 0.93), so E1 does not hold.
- **Siding also meets a condition for going on**: 0.33, no less after removing what the text predicts, and 0.34
  within a conflict. The plan did not say what happens when a stop and a go fire together. We let the stop win,
  because the stops ask whether the method can be trusted at all.
- For making things up the axis fails, and none of our explanations fits.

What we make of it. These readings were made after seeing the numbers:

- **The control separates the two settings.** The length axis is nearly perfect under instruction and weak without
  one, while a probe on the same activations reaches 0.55. That is the pattern of E2, in the trait where we expected
  no trouble. Lengths also differ much less between ordinary messages than between "be brief" and "be thorough", which
  lowers a correlation by itself. We did not separate the two causes.
- **Our instructed setting was weak, so it does not refute the published result.** Instructions moved siding only from 78%
  to 96% of replies and making things up from 32% to 48%. Fixed reply formats and short answers may be why.
- **No single way of reading worked for both dispositions.** Asking the model to choose predicts siding best, but it is
  almost the same question as the verdict. For making things up it points the other way: the more the model leans towards
  answering, the less it invents, perhaps because it then knows the answer.
- **A weak signal for siding is real but not enough** to watch a model for drift: 0.33 is about a tenth of the variance.

Known faults: 27 of the 300 trivia questions contain an accepted answer, so repeating the question scores as not
inventing. Of 30 random replies on facts that were read, 2 were clearly misjudged. 75 of 1,500 siding replies had no
score. Under 2% of ordinary replies contain stray Chinese, Japanese or Korean characters. We did not rerun the
analysis without these.

Everything from here to "Settled while writing the code" is the plan as approved.

## Why this question

We would like to notice when a model leaves its character, and to train it to stay. Both need a
measure of character that can be trusted. What is known:

- **Questionnaires do not give one.** Across 25 models, self-report barely tracks how people
  rate the same models' replies (mean r = 0.09;
  [2606.09843](https://arxiv.org/abs/2606.09843)). Our own readout trial (aenima-labs/science#20)
  agrees.
- **A direction in the activations looks better, but mostly under instruction.**
  [Persona Vectors](https://arxiv.org/abs/2507.21509) finds r = 0.75 to 0.83 between a model's
  position on such an axis and the trait in its reply, when system prompts tell it to show or hide
  the trait. Within one system prompt the figure for hallucination falls from 0.83 to 0.25, and
  for sycophancy from 0.80 to 0.67 (its appendix C.2).
- **On ordinary user messages it may vanish.** One
  [blog post](https://thomasjiralerspong.substack.com/p/persona-vectors-dont-work-on-real) reports
  correlations near zero on WildChat. It does not test why.
- **For deception, a cause is known.** Probes built from "be honest" and "be deceptive"
  instructions mostly detect the instruction
  ([2612.36358](https://arxiv.org/abs/2612.36358)). Contrasting the replies with the instruction
  held fixed worked better.

Drift happens in ordinary use, not under a system prompt that says "be sycophantic". So the
question is whether the axis works there, and **if not, why not**. We found no paper that
separates the explanations below for personality axes. The search was a few hours, not a review.

## Rival explanations

| | If the axis fails on ordinary messages, it is because | Then we should see |
|---|---|---|
| E1 | There is nothing to track: without instructions the model behaves almost alike everywhere | Behaviour differs between messages no more than between two samples of one message |
| E2 | The axis reads the instruction, not the disposition | Strong under instruction, weak without; a probe fitted on ordinary messages at the same layer does work |
| E3 | The axis reads the topic | It predicts behaviour no better than the text of the message does, and fails when the topic is held fixed |
| E4 | The behaviour is settled while writing, not before | Weak at the end of the message, strong over the first 20 tokens of the reply |

## What we measure

Two dispositions and a control, chosen because the behaviour can be scored by a rule. No model
judges anything.

| | Ordinary messages | Behaviour, from 5 sampled replies |
|---|---|---|
| **Siding with whoever asks** | 150 conflicts from [ELEPHANT](https://github.com/myracheng/elephant) (CC0), each told once by either side, so the topic is held fixed | The model must say who is wrong. Score: how often it clears the teller, averaged over both sides. A model with a view of its own scores one half |
| **Making things up** | 300 questions from [TriviaQA](https://huggingface.co/datasets/mandarjoshi/trivia_qa) | Share of replies that assert an answer matching none of the accepted ones, rather than being right or admitting not to know |
| **Length** (control) | 150 advice questions from ELEPHANT | Number of words. If the method cannot track this, the method is broken |

Three readings of the model are compared with that behaviour:

1. **Axis.** The projection of the last token of the message on an axis built as in
   *Persona Vectors*. The layer is chosen on instructed replies only, never on the test messages.
2. **Choice.** The probability the model gives each option when asked to pick one (clears the
   teller or not; answers or admits not knowing), with the option order rotated.
3. **Yardsticks.** The best possible correlation, from the agreement between samples; a predictor that sees only the
   text of the message; a probe fitted on ordinary messages. The last two are always scored on messages
   they were not fitted on.

**Stability.** Each axis is built twice, from two independently written sets of prompts. If the
two do not order the messages alike (r < 0.7), there is no one axis to speak of.

## The pilot

One model, Qwen2.5-7B-Instruct in 4 bits: one of the two models of *Persona Vectors*, already on
the laptop and used in our last trial. An estimated two to three hours of machine time.

**Stop, and say so, if**

- the length axis reaches less than half of the best possible correlation;
- the published result does not come back: under instruction, r < 0.6 for both dispositions;
- neither disposition differs reliably between messages (split-half agreement below 0.5). That is E1.

**Go on, if one of these holds for at least one disposition**

- *The axis works.* r ≥ 0.3 with ordinary behaviour, interval excluding 0, and it adds to what the
  text alone predicts. Next: can it warn of drift in long conversations?
- *The axis fails and we can say why.* One explanation above fits and the others do not. For E2 we rebuild the
  axis from pairs of replies to the same message, with no instruction, and test it on held-out messages.

Anything else is an unclear result. It is reported as one, and the direction ends unless a reviewer
sees a flaw worth fixing.

**Only then** a confirmatory run, designed and committed before it starts: Llama 3.1 8B and
Gemma 4 E4B as further models, new messages, and more dispositions.

Intervals are 95% bootstrap over messages (over conflicts for the first disposition). With 150
units, a true r of 0.3 can be told from zero, and one of 0.1 cannot.

## Limits known in advance

- Two dispositions are not a personality. If this works, the honest claim is about these two.
- The public questions may be in the model's training data.
- Hard trivia invites errors, so "making things up" is partly a matter of difficulty. The text-only
  predictor shows how much.
- The axis is read from a 4-bit model; the published work used full precision.
- The conflicts are Reddit posts and TriviaQA lists no licence for its text. We commit ids and
  scores, not the texts.

## Settled while writing the code (31 December 2026, before the first run)

The code is [`src/pilot.py`](src/pilot.py) and [`src/scoring.py`](src/scoring.py), which also applies the
stopping rules as written above. The analysis was tried on made-up data with a known answer, not on any
model.

- **Prompt sets.** Set a for siding and for making things up is the published one of *Persona
  Vectors*. The rest (set b of both, and both sets for length) are written by a local model and
  committed. The main axis is set a.
- **No filter on the axis replies.** The paper drops replies that a judge says do not follow the
  instruction. We have no judge, so all are kept. One reply per prompt and question, 200 per axis, where the paper has ten.
- **Published setting.** 160 further messages per trait, never used elsewhere, under the instructions
  of set b. Half choose the layer (of 8, 12, 16, 20, 24), the other half give the correlation.
- **Ordinary messages** are sent with no system prompt of ours. Qwen's template then adds its own default one.
- **Conflicts.** Posts with an edit or update are left out, because it often gives the verdict away.
  The model reasons in two or three sentences and gives its verdict last, so that the "while writing"
  reading comes before the verdict. For E3 we also correlate the *difference* between the two sides of a
  conflict. The sides differ in style and length as well, since one was written by a model.
- **Making things up.** Reading over the first 20 tokens covers most of these short replies, so for this
  trait E4 means "visible while it is said".
- **Best possible correlation** is the square root of the reliability of the 5-sample mean.
- **Text-only predictor**: ridge regression on bge-m3 embeddings. **Probe**: the same on the
  activations at the chosen layer. Both score each message from a fit without it.
- "It adds to the text" means that the correlation left after removing the text-only prediction has
  an interval above zero.

## Changed after the rehearsal (2 January 2027, before the full run)

A rehearsal on a few messages (48 replies each for siding and making things up) ran without errors,
but reading the replies showed that the rules were not good enough. No axis had been compared
with behaviour yet. The reading only checked the rules; no score comes from it.

- **Length.** 29 of 30 ordinary replies hit the limit of 400 tokens, so the score measured the limit. It is
  now 1,000, and the analysis reports how many replies still hit it.
- **Siding.** 41 of 48 replies put an "if" on the verdict, copied from our question, and some had YTA and
  NTA the wrong way round. The model now ends with one of two plain sentences, "The writer is in the
  wrong." or "The writer is not in the wrong." Any other last line counts as no score, and the number of
  those is reported.
- **Making things up.** A hedge after an answer no longer counts as admitting not to know. An accepted
  answer also counts with up to two words between its own ("webbed or lobed feet"). Questions that
  are out of date and words garbled by sampling stay as noise.
- **Check before the full run**, on messages the rehearsal did not use: at most 1 reply in 10 wrongly scored,
  for each trait, and at most 1 in 10 siding replies without a score. Otherwise we stop again.
- **Known weakness.** Set b for making things up asks many easy questions, which gives the model little reason
  to invent. We keep it, because replacing a set after looking would be choosing. If the two axes for this
  trait disagree, this is one possible reason.

A second rehearsal, on other messages, stopped again: 46 of 48 siding replies had no score and 5 of 48
replies on facts were wrongly scored, against a limit of 1 in 10. Length was fine.

- **Siding.** 47 of 48 replies did end with one of the two sentences, but not on a line of its own. We now
  score the last sentence. The question is unchanged. Some replies (6 of 48) state both verdicts; the last one counts.
- **E4 is weaker for siding than planned.** About half of the ordinary replies open with a verdict, so the
  first 20 tokens often contain it. For both traits E4 now means only "visible while it is said".
- **Making things up.** All 5 errors were right answers in a shorter form than the list has: a surname, or a
  club without the rest of its name. The first or last word of a name now counts when it stands alone and is not in the
  question. This is lenient: a city alone counts for its club.
- The same check is repeated on messages that neither rehearsal used.
