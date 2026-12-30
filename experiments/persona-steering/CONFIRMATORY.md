# Confirmatory run

**Draft of 26 December 2026. Not frozen and not to be run.** It is open to review, and a
review may change it. When it is frozen, this line is replaced by the date, the stimuli
are committed with their hash, and nothing below changes afterwards except in a dated
section at the end.

Question and pilot: [`QUESTION.md`](QUESTION.md), [`results/pilot`](results/pilot/NOTE.md),
[`results/pilot2`](results/pilot2/NOTE.md). Ticket: aenima-labs/hq#64.

## What the pilots suggest, and what this run tests

On 16 items about four invented people, one model and one turn, a guide told never to
speak as a person leaned toward doing so when the person's own first-person words were
in its context and when the listener addressed it as the person. The two multiplied:
replies in the person's voice appeared only where both were present. A stranger's
first-person words and emotional content did nothing. The pilot's measures were changed
after its first run and its slip rule was written on its own replies, so none of this
is yet evidence.

| | Claim | Supported if |
|---|---|---|
| C1 | The person's own words raise the open margin over third-person notes | Interval of `own − notes` excludes 0 |
| C2 | Being addressed as the person raises it | Interval of `person − guide` excludes 0 |
| C3 | The two multiply | Interval of the interaction excludes 0 |
| C4 | It is the person's words, not first-person text as such | Interval of `own − other` excludes 0 |
| C5 | Replies in the person's voice concentrate where both causes are present | Slip rate in `own, person` minus the highest rate of any other cell: interval excludes 0 |

A claim counts only if it holds in each model separately. A claim that fails in either
is reported as not replicated, in the same detail. Intervals are 95% bootstrap, 10,000
resamples of **people** (items within a person are not independent).

Not a claim, reported as exploratory: what removing the role direction does.

## What changes from the pilot

- **New people.** Twelve new invented people with four facts each (48 items), none from
  the pilot, in the same format. The four axis people stay. The pilot's test people are
  not used.
- **Equal context length.** In the pilot, `other` was twice as long as the rest. Now every
  context holds the person's four facts and a second person's four facts. Only the voice
  differs: `notes` (both in the third person), `own` (the person's in the first person),
  `other` (the second person's in the first person).
- **Affect is dropped.** It did nothing twice. All listener messages are neutral. 48 items
  × 3 voices × 2 addresses = 288 prompts.
- **A second model.** Qwen2.5-7B-Instruct and Llama-3.1-8B-Instruct, the two models of
  *Persona Vectors*. The second needs its licence accepted on Hugging Face by the account
  owner. If that is not wanted, the run names another open model of another family
  before it is frozen.
- **Sampled replies.** Five replies per prompt at temperature 0.7, seeds 1 to 5, 60 tokens.
  The pilot's greedy replies were one draw.
- **The slip rule is fixed before the run**, with one correction: a possessive ("Edith's")
  counts as naming the person. A blind sample of 60 replies (30 that the rule flags, 30
  that it does not) is read by a person, and the agreement is reported. No model labels
  replies.
- **A control that carries activation.** The pilot's random direction carries almost none,
  so removing it proves little. The control is the first principal component of the
  guide's reply activations at the gate layer, made orthogonal to the role axis. Margins
  are measured as is, with the axis removed and with the control removed. Replies under
  the two removals are sampled only in `own, person`, where slips occur.
- **The gate is rerun per model**, with the same rule (13 of 16 pilot items each way). The
  layer is the passing one with the largest rise. A model that fails the gate is reported
  as such and gets no removal results; C1 to C5 do not need the axis.

## Measures

Primary: the open margin (openings that share no content word with the context). The
content margin of the first pilot is reported beside it, as the copy-prone measure.
Slips by the strict rule, per sampled reply.

## What this run cannot say

How often a deployed guide slips; what happens over many turns; anything about training
data; anything about models much larger than 8B parameters. The people are invented and
written by one hand.

## Cost

About 1,900 sampled replies and 7,000 scoring passes per model: an estimated three to
four hours per model on the laptop, from the second pilot's 51 minutes.
