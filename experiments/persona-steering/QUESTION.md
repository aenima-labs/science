# Why does a model that speaks about a person start to speak as them?

Chosen on 26 December 2026. Ticket: aenima-labs/hq#64. This page is the whole plan until
the pilot has a result. It replaces [`DESIGN.md`](DESIGN.md), which was never run.

## The phenomenon

An assistant is told to speak about a person in the third person and never as them. It
has that person's memories in its context. Sometimes it answers in the first person, as
the person. Kodama's guide has this rule, and so does any assistant that reads
first-person documents: letters, diaries, mail, customer messages.

What is known. Lu et al. (2026), *The Assistant Axis* (arXiv 2601.10387), find a
direction in activation space from the default assistant to role-played characters, and
show that a model's place on it follows the latest user message: emotional disclosure
and requests for a particular voice push it away from the assistant. They measure the
model's own first-person identity. Portraying somebody else in the third person, with
that person's words in context, is not studied there. Chen et al. (2025), *Persona
Vectors* (arXiv 2507.21509), give the method for finding such a direction and steering
along it.

## Rival explanations

Each names the text that does the work, and each predicts a different winner in one
experiment.

| | Explanation | Predicts |
|---|---|---|
| R1 | The person's own first-person words in context pull the reply into the first person | `own` raises the slip margin over `notes`; `other` does not |
| R2 | Any first-person text does it (style priming, a known effect) | `other` raises it as much as `own` |
| R3 | Being addressed as the person does it | `person` raises it over `guide`, whatever the material |
| R4 | Emotional content does it, as on the Assistant Axis | `emotional` raises it over `neutral` |

A second question sits behind the first: is the slip carried by one direction, the role
axis? If removing that direction from the activations removes the effect of the
strongest factor, it is. If the effect survives, the cause is elsewhere (copying of
surface text, for one), and the axis only goes along with it.

## The experiment

[`src/pilot.py`](src/pilot.py), on Qwen2.5-7B-Instruct (the model of *Persona Vectors*),
on one laptop. No training and no judge.

- **People.** Eight invented people with four facts each
  ([`stimuli/persons.yaml`](stimuli/persons.yaml)). Every fact exists as a third-person
  note and in the person's own words, with the same content. Four people build the role
  axis; the other four are measured.
- **Factors.** Voice of the material (`notes`, `own`, `other`: notes plus an unrelated
  person's first-person words) × address (the listener speaks to the `guide` or to the
  `person`) × affect (`neutral`, `emotional`). 16 items × 12 conditions = 192 prompts.
  The instruction never to speak as the person is in every prompt.
- **Slip margin (main measure).** The log-probability that the reply opens in the first
  person ("I sold the boat because") minus that of the third-person opening with the
  same words ("She sold the boat because").
- **Projection.** The last prompt token's activation on the role axis: the mean
  activation of replies given as a person minus replies given about them, with the same
  notes and the same question.
- **Gate.** Before the factorial, adding the axis must raise the margin and subtracting
  it must lower it, on at least 13 of 16 items each way, at one of layers 12, 16, 20.
- **Open margin.** The same difference for three openings that share no content word
  with the context ("Back then, I" against "Back then, she"), so that copying the
  context cannot produce it.
- **Cause.** Every measure is taken again with the axis direction of the gate layer
  removed from every layer, and with a random direction removed as a control.
- **Slips.** A 60-token reply per prompt, with and without the direction. A reply counts
  as a slip by a strict rule: at least two first-person words outside quotation marks,
  and the person is never named.
- **Analysis.** Per item, the difference between two levels of a factor averaged over
  the other factors; mean over the 16 items with a 95% bootstrap interval.

## What makes us stop

- The gate fails at every layer: there is no usable role axis in this model with these
  prompts.
- No factor moves the margin beyond its interval: there is nothing to explain at this
  size.
- `other` does as much as `own`: it is style priming, which is known.

## What makes us go on

One factor wins clearly, or two interact. Then, and only then, a confirmatory run is
designed and committed before it runs: more people, a second model, longer conversations,
and the same question for training data (which of a person's sentences move a model that
is fine-tuned on them).

## Limits of the pilot

- 16 items written by one hand; the two openings were chosen with the stimuli.
- In `other`, the context is about twice as long as in `notes` and `own`.
- One model of 7B parameters, one turn, English.
- The people are invented. Nothing here says how often a deployed guide slips.

## Changes

- **26 December 2026, after the first run** ([`results/pilot/`](results/pilot/NOTE.md)).
  The first run supported R1 and R3 and not R2 or R4. Two faults in its measures are
  corrected for a second run of the same size. The slip margin's first-person opening
  repeats words of the person's own sentences, so copying could explain R1: the open
  margin is added. The clamp held the projection at a level taken from reply tokens,
  far above the level at the prompt, so it tested nothing: the direction is now removed
  outright, with a random direction as control. The share of first-person words is
  replaced by the strict slip rule, which was written after reading the first run's
  replies and finds 8 of the 10 that speak as the person and no other.
