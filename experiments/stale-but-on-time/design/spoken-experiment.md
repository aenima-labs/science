# Design: one spoken experiment

Status: drafted on 26 November 2026, revised and approved on 2 December 2026. Nothing of the
experiment has run.
This design replaces the three experiments of the present paper with one.

**Changed after discussion.** On 2 December 2026, after the Aina pilot, the design was
brought in line with the decisions of 26 November: the memory is the demo presence Aina
in the product, and the system is the product beside an open reference agent.

## 1. What we are trying to show

**Goal.** A voice agent with a large memory that answers from the right memory without
a long pause.

**Premise.** Recall good enough for that is slow. A fast search by keywords and
embeddings takes milliseconds but misses memories. Finding them takes model work
(rewriting the query, reading the candidates, a second search), and that takes seconds.

**Hypothesis.** An agent that never waits for slow recall starts speaking as soon as an
agent with only the fast search, and answers correctly nearly as often as an agent that
waits for full recall. "Never waits" means: it waits for the fast search, and it also
reads the last result of full recall that has finished in the background.

The premise has never been tested, and the hypothesis has been tested only on turns we
built to order. This experiment tests the premise first, then the hypothesis.

## 2. What was wrong before

| Fault in the present paper | What this design does |
|---|---|
| Recall took 12 ms on a store of 48 notes written for the cases | Aina's memory in the product: 1,000 to 2,000 pages compiled from about 300 sittings, the way a real presence is built; search also timed on 20,000 and 100,000 pages |
| The slow step was made slow: 16 model calls in a row, chosen to take five seconds | The product's own recall levels; full recall is the cheapest level that finds the most, and its time is measured, not chosen |
| Turns were built to fall into four kinds | Whole conversations; the kinds of turn are counted afterwards, not built |
| Text only; the time a background job had was computed from a speaking rate | Real audio in and out, one real clock |
| Three experiments, four agents, six classes of case | One experiment, three agents, one headline figure, on two systems |

## 3. Stage 1: test the premise

Before any spoken run we measure recall alone, on the frozen memory of section 4 and on
the twelve development conversations, which are not in the test set (about 96 lines that
need a memory). The same two measures are reported again on the test conversations after
the run.

The ladder is the product's recall levels, cheapest first. Each loads at most four pages.

| | Level | Model calls |
|---|---|---|
| L0 | Fused search (keywords and embeddings) on the newest three utterances | none |
| L1 | L0 with a third leg that matches the memory's cues, filters by the time a question names, and one step along the links between pages | none |
| L2 | L1's best 12, then a model reads them and keeps what the reply needs | 1 |
| L2+ | L2 with a hosted model as the reader | 1 |

For each level we measure two things:

- **What it finds:** the share of lines in which a page holding the needed fact is among
  the pages it loads. Which pages hold a fact comes from the table of section 4, not from
  any retrieval.
- **How long it takes:** median and 90th percentile, on the laptop, and for L2+ with the
  hosted reader.

The search of L0 is also timed on the store padded to 20,000 and 100,000 pages, which
answers directly whether a large store makes the search slow. The reference agent's open
recall is measured on the same lines; if it finds more than 5 points less than the
product at the same level, we report it.

**Choosing the levels.** "Fast" is L0. "Full" is the fastest level that finds within two
points of the best. No level is kept because it is slow.

**The premise holds if** full recall finds the needed page in at least 10 points more
lines than L0, and takes at least half a second longer. If it does not:

- L0 finds as much as anything: there is nothing to wait for, and the paper says that.
- Better recall costs under half a second: the agent should wait for it, and the paper
  says that.

In both cases we stop and report before building the rest.

What is known so far, for orientation only:

| Step | Time | Where measured |
|---|---|---|
| Fused search, 1,000 / 5,000 / 20,000 pages | 5 / 13 / 50 ms | the product's benchmark, laptop, median |
| One model call ranking 16 notes | 0.3 to 0.8 s | earlier probe, `gemma4:e4b`, laptop |
| L2's reader on a real presence | not yet measured | |

So full recall may take about one second, not five. The experiment then runs with that.

## 4. The memory

The memory is the demo presence Aina Kaarnisto. Today's starter has 29 pages from five
sittings and two letters. It grows to about 300 sittings, built the way a real presence
is built: a sitting is the transcript of an interviewer talking with Aina, and the
product's own memorizer compiles the sittings into pages, one at a time.

**The canon.** A fixed record of the life, against which every later step is checked:

- a timeline: each person with the years of birth and death, each home, job and company
  with its years, and the dated events;
- about 300 episode cards written from the timeline. A card says who, when, where and
  what, and lists 6 to 10 facts, each with an id. This is the pilot's format.

A script checks every card against the timeline: no one appears before birth or after
death, ages and dates agree, no one works somewhere outside its years. These are exactly
the ways the pilot's sittings broke the canon, for example Elias spoken of as alive after
his death.

**The sittings.** One per card, generated by a model from the card, the timeline and two
of the starter's sittings as examples of Aina's voice.

- **Length** as in the starter, 330 to 1,200 words. The pilot's ran to 2,700 to 3,700
  words and drifted from her voice.
- **Kinds.** About 260 tell a new episode, about 30 retell an earlier one with other
  details, and about 10 decline a topic. Real donations do both, and they exercise the
  memorizer's revisions and its record of what is not known.
- **Checked by a judge model** against the card (every fact is said) and the timeline
  (nothing contradicts it). A sitting that fails is generated once more; one that fails
  twice is dropped and its card marked. The pilot's word-matching check failed in both
  directions, so it is not used.
- **Read by a person.** The author reads 20 sittings chosen at random, with the judge's verdicts.
  If the judge missed more than one contradiction in the 20, the check is redone.

**Compiling.** The product's memorizer compiles the sittings in the order they were
given, with its write guard on. In the pilot, neither local model tried (`gemma4:e4b`,
`gpt-oss:20b`) wrote or compiled ten sittings well enough, so an open-weights model on a
hosted service builds the memory. Its cost is stated before it runs.

**What arrived.** After compiling, a judge model reads the pages and records for every
card fact where it is (page and passage), or that it is missing or wrong. This table is
the ground truth for section 5: only facts found correct are asked about. The memory is
usable if at least three in four card facts are found correct and no page was destroyed.
Otherwise we stop and fix the memorizer first. In the pilot, `gemma4:e4b` got 14 of 81
correct.

**Size.** Ten sittings gave 41 new pages in the pilot, so 300 should give 1,000 to 2,000
pages and a few hundred thousand words. A lifetime record could be far larger, so search
time is also measured on the store padded with copies to 20,000 and 100,000 pages.
Kodama's own benchmark puts the fused search at 5 ms for 1,000 pages and 50 ms for 20,000
(median, laptop).

**Frozen.** The compiled memory is exported with its vectors as one snapshot and not
changed again. Both systems of section 6 load this snapshot.

**Published:** the timeline, the cards, the generator and judge prompts, every sitting
and attempt with its check, the snapshot (pages and vectors, with the embedding model
named) and the table of where each fact arrived. **Not published:** the product's source
and the memorizer's instructions.

**To decide before publishing:**

- the two starter files that name a real person;
- the starter's photos, which carry a lookalike risk (proposal: leave them out);
- whether the schema file, which is also the memorizer's prompt, is published.

## 5. The conversations

52 conversations of about 12 exchanges each, a member of Aina's family talking with her
presence. The listeners are the family the canon has (Kaisa, Mikko, Eero), so the
product keeps each listener's memory as it does in use.

Of the 12 listener lines, about 8 need a memory, 2 are small talk and 2 ask about
something no sitting told. On those the agent must say it does not know.

- **Drawn, not chosen.** Each conversation starts from a card drawn at random, with the
  draw spread evenly over the decades of her life, and wanders to other facts as talk
  does. Needed facts are drawn only from facts found correct in the memory (section 4).
- **Written blind.** The writer sees the cards and the timeline, never a page, a search
  or a recall result.
- **Must-abstain lines** ask about plausible things in her life that no card holds. The
  judge checks the pages to confirm that none holds them either.
- **Written by a model** with a fixed prompt. The cost is stated before a hosted model
  writes them.
- **Each line is marked** with what a good reply needs: the fact ids it must state, none
  (small talk), or a fact that does not exist (abstain).
- **Scripted listener, live agent.** The lines are fixed and spoken by a synthetic voice
  (Piper, one voice per listener, none of them the agent's). They are written to make
  sense whatever the agent just said.
- **Split at random** into 12 development and 40 test conversations. No recall and no
  model runs on a test conversation before the registered run.
- **The author reads five** before the run and can reject the set.

About 320 test lines need a memory. After the run each is sorted by rule, not by hand:

- **Continues:** the needed fact, or another on the same page, was needed or spoken of in
  the exchange before.
- **Turns:** it was not.

The share of each kind follows from how the conversations were written. We report it,
and also the drift measure we have for LoCoMo, so a reader can compare our conversations
with a public set.

**Published:** the conversations, their marks, the audio of every line, and the split.

## 6. The systems

Two systems run the same protocol on the same snapshot and the same audio: the product
and an open reference agent.

**The product** runs its cascade voice engine: speech recognition, the reply model, the
output checks and speech synthesis, with audio carried by LiveKit. The three agents of
section 7 are presence settings, not changes to the code:

| Agent | Settings |
|---|---|
| Fast only | `recall=wait`, `recall.wait_level=0` |
| Waits for full recall | `recall=wait`, `recall.wait_level=`*full* |
| Never waits for slow recall | `recall=both`, `recall.wait_level=0`, `recall.background_level=`*full* |

- *Full* is the recall level that stage 1 chooses.
- In all three, the model's own search tool is off (`recall.tool=off`), so recall happens
  only where the setting places it.
- Filler words are off, so a pause is silence.
- The output checks stay as shipped.
- The time of each step comes from the product's turn record, so every pause can be
  split into recognition, recall, reply, checks and synthesis.

The product's Gemini Live engine is not used. It runs no recall of its own on each turn,
only the search tool, so recall cannot be placed in it.

**The reference agent** is code in this repository. It runs recognition (Whisper),
recall, the reply model and synthesis (Piper), with audio going straight in and out of
the machine.

- Its recall is open: for level 0, the fused search by keywords and embeddings over the
  snapshot's pages; for full recall, the steps of the level stage 1 chose, written anew
  with a published prompt.
- It uses none of the product's code.
- Anyone with the published data can run it.

**One harness for both.** It plays each listener line into the system in real time and
records the system's audio, and the recording is the clock. A background recall job
starts when the reply exists as text. It has the time the reply takes to play plus the
listener's next line, as that time really passes. On the laptop the job shares the
machine with the reply, and we report how often it is still running when the next reply
starts.

**Where it runs.**

- **The main run:** everything on the laptop with local models, at no cost.
- **One further run of the product with hosted models** (reply, reader and embeddings).
  There, a background job does not compete with the reply for one machine. The snapshot
  must first be embedded again with the hosted embedding model. Its cost is stated before
  this run.

**Judged on both.** The criteria of section 9 are applied to each system separately. The
paper gives the result of each. If the two disagree, it says so and why, and does not
claim the hypothesis as supported.

## 7. The three agents

| Agent | Waits for | Also reads |
|---|---|---|
| Fast only | the fast search on the latest words | nothing |
| Waits for full recall | full recall on the latest words | nothing |
| Never waits for slow recall | the fast search on the latest words | the newest finished result of full recall, whatever its age |

One check besides: with no memory loaded, each test conversation runs once, to show that
the answers cannot be guessed.

## 8. What is measured

For every listener turn, from the true end of the listener's audio:

- **Pause:** time to the first audio of the reply.
- **Time to the answer:** time to the end of the sentence that states the needed memory.
- **Correct:** the reply states the needed fact. Grading is that of the present paper,
  with the key words of the fact's card: a key must begin a word; a refusal in plain
  words counts on must-abstain turns.

**Headline figure.** For each agent, the share of memory-needing turns answered
correctly within T seconds, for T from 0 to 15. One curve per agent.

**Headline table.** Per agent: percentage correct, median pause, 90th percentile pause.
Then the same split into turns that continue and turns that turn.

**One further figure.** The percentage correct of each agent as the share of turning
turns goes from 0 to 100%, computed from the two kinds. A reader with a different mix of
conversation can read off their own answer.

Unit of analysis: the conversation. Intervals from a bootstrap over conversations.

## 9. What would count as what, written before the run

Let F, W and N be the percentage correct of the fast-only agent, the agent that waits,
and the agent that never waits for slow recall.

| Outcome | Condition | The paper then says |
|---|---|---|
| Supported | N is at least 10 points above F, within 10 points of W, and its median pause is within 0.3 s of the fast-only agent | Run slow recall in the background; do not wait for it |
| Half supported | N is above F but more than 10 points below W | Background recall helps, and does not replace waiting; it says on which turns |
| Refuted | N is not above F (the interval of the difference includes zero) | Background recall is not worth running here |

From the text runs we expect "half supported": the stale result should help on turns that
continue and fail on turns that turn, so the overall result depends on the share of
each.

## 10. Size and cost

- **The memory:** about 300 sittings generated and compiled, then judged. Local models
  were too weak in the pilot (and would take 28 to 43 hours on the laptop), so a hosted
  open-weights model does it; its cost is stated first.
- **The conversations:** 52, written by a model; minutes of machine time.
- **Stage 1:** an hour or two, plus a few cents for the hosted reader of L2+.
- **The spoken runs:** 40 test conversations, three agents, three runs each, on two
  systems: 720 conversations of three to four minutes, about two days of machine time
  with nothing else on the laptop. The product needs its local stack running; the
  reference agent does not.
- **The hosted run of the product:** 40 conversations, three agents, one run each. Its
  cost is stated first.

## 11. What it still cannot show

- **Real listeners.** The listener is scripted and cannot react to the agent. A person
  talking freely would interrupt, repair and change the subject in other ways.
- **How often real conversations turn.** We report the share in ours and the comparison
  with LoCoMo. The further figure of section 8 is the remedy, not a measurement.
- **Other machines.** The main run is on one laptop, where a background job competes with
  the reply. One hosted run of the product shows the other case, with one run per agent
  instead of three.
- **One reply model, one life,** and a life generated by a model, not told by a person.
- **Agents that keep notes between turns.** Each reply here loads its pages anew.

## 12. What happens to the present paper

- The question, the statement of the design and the related work stay.
- The LoCoMo result becomes a paragraph of motivation and the comparison of section 5.
- The text experiments go to one appendix as pilots, or leave the paper. Their data stay
  in the repository either way.
- The abstract, results, discussion and limits are written anew from this experiment.

## 13. Order of work

1. The design is approved (2 December 2026).
2. The pilot settles which model builds the memory: a hosted open-weights model.
3. The timeline and the 300 cards, checked by script.
4. The sittings, checked by the judge; the author reads 20.
5. Compile, record where each fact arrived, apply the usability check, freeze the
   snapshot.
6. The 52 conversations; random split; the author reads five.
7. Stage 1 on the development conversations. **We report, and decide whether to go on.**
8. The harness and the reference agent, with a check of the clock against known delays.
9. Commit and publish the design, data, code and expected outcome. Then run.
10. Analyse, write, and have the result reviewed. A sample of turns is audited by a person.

## 14. Choices made in this design

- **Synthetic listener voices**, not recorded people.
- **The product and an open reference agent**, each judged on its own, instead of a
  minimal agent alone.
- **About 300 sittings**, giving 1,000 to 2,000 pages, with search also timed on stores
  padded to 100,000.
- **The main run on the laptop**, and one hosted run of the product.
- **The model's own search tool off** in all three agents. The product ships with it on;
  here it would mix where recall is placed with whether the model chooses to search.
- **Filler words off**, so that the pause measured is silence.
- **Gemini Live left out**, since it cannot place recall.
- **Judge models, not people,** check the sittings and record where facts arrived; a
  person reads samples of both.
- **Three agents.** An agent that reads only the stale result and waits for nothing is
  left out: the text runs showed it fails on most turns that turn, and it is not a
  design anyone would ship.
