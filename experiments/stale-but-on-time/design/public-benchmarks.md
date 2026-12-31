# Design: Stale but on Time on public data

Ticket: aenima-labs/hq#66. Written on 30 December 2026, before any result of this
test was computed. Step 1 is an exploratory pilot on the development set. Step 2 is
the confirmatory one and gets its own frozen section here before it runs.

## 1. Why

Everything the paper says about whether a stale result helps comes from 70 cases that
we wrote. The paper says so itself: the cases are built to separate the kinds of turn,
and how often each kind occurs in real conversation was not measured. A public set of
human conversations with relevance labels answers both points, and lets others compare.

## 2. Questions

1. In human conversations, how often is what the next turn needs already in play, that
   is, among the passages the turn before it needed?
2. Does a result computed one turn earlier add relevant passages to a fast fresh
   lookup, when the prompt holds the same number of passages either way?
3. Is anything left of that gain when the fast lookup simply sees the earlier turns
   as text? That costs no waiting and no background job, so it is the rival that
   matters.

## 3. Data

| Set | Use | What it has |
|---|---|---|
| [MTRAG](https://github.com/IBM/mt-rag-benchmark) (Katsis et al., TACL 2025), commit `e0970de` | development, step 1 | 110 human conversations, 842 turns, four corpora (366,479 passages), human relevance labels on 777 answerable turns, a rewrite of each such question that stands alone, turn labels (follow-up, clarification), published BM25 and dense results |
| MTRAG-UN (Rosenthal et al., ACL Findings 2026), same repository | held out, step 2 | 332 labelled turns on the same four corpora, one per conversation, no published rewrites. Its labels are not used in step 1 |

Considered and left for later: TopiOCQA (marks topic switches, but needs an index of 25.7
million passages), TREC CAsT and iKAT (large web corpora), the benchmark of
VoiceAgentRAG (12 synthetic documents, cache hits and no relevance labels), and LoCoMo and
LongMemEval (their questions come after the conversation, not inside it).

## 4. Step 1: retrieval only, no language model

Unit: a labelled turn that is not the first of its conversation. Turn `t` is the question
to be answered. `k` passages go into the prompt.

| Condition | Query | Reply waits for |
|---|---|---|
| `last` | the last question | the lookup |
| `questions` | all questions so far, as MTRAG publishes them | the lookup |
| `window` | the last question, the agent's reply before it and the question before that (the paper's window of three) | the lookup |
| `rewrite` | the published stand-alone rewrite of the question | a model call and the lookup |
| `stale-rewrite` | the rewrite of the latest earlier turn that has one | nothing |
| `stale-window` | the window of three that ends with the agent's previous reply | nothing |
| `X + stale-Y` | the best `k/2` of a fresh `X` (`last`, `questions` or `window`), then `stale-Y` until `k` are filled, no duplicates | the lookup |
| `X + other` | the same with the stale result of a random turn of another conversation on the same corpus | control |
| `X + last`, `X + window` | the same with a second *fresh* lookup in place of the stale one | the lookup |

The rewrite stands in for the slow step: making it takes a model call. When the
rewrite of turn `t-1` is used at turn `t`, no one waits for it.

- **Retrievers.** BM25 (k1 1.5, b 0.75, English stop words, Snowball stemmer) on all four
  corpora is the main one. `all-MiniLM-L6-v2` (first 128 tokens of a passage) on the
  two smallest corpora, FiQA and Govt, checks whether the result depends on it.
- **Measure.** Recall@10 is the main one, because the order of passages inside the prompt
  is not what a stale result changes. Recall@5 and nDCG@10 are also given. Each corpus is
  searched separately, as in MTRAG.
- **Check of the set-up.** `last` and `rewrite` over all 777 turns against the published
  BM25 (Recall@10 of 0.27 and 0.33).
- **Statistics.** Means over turns; paired differences with 95% intervals from 10,000
  bootstrap resamples of conversations.
- **Slices.** In play (shares a relevant passage with the latest earlier labelled turn) against
  new need; follow-up against clarification.

### Expected, written before the run

- Fewer than half of the turns are in play.
- `last + stale-rewrite` beats `last`, because the last question alone is often not
  understandable. It also beats `last + other`.
- The gain comes from turns in play and is lost on new needs, where half the prompt
  is spent on the old topic.
- Against `questions` or `window` the gain is gone: the text of the earlier turns carries
  most of what the stale result knows.

### What the outcome decides

- **`X + stale` beats the best single fast lookup, with an interval above zero:** the
  approach helps on public data. Step 2 tests it with a real slow step on held-out turns.
- **It beats only `last`:** a stale result of the *same* retriever is worth no more than
  putting the earlier words in the query. The approach can then only pay when the slow
  step finds what the fast one cannot, and step 2 tests that and nothing else.
- **It beats neither:** report it, and do not go on to Kodama with this design.

## 5. Step 2 (outline, to be frozen before it runs)

A slow step on a local model, on MTRAG-UN, run in the background at the end of turn `t-1`.
(Changed after step 1, see section 7: the forward-looking form is now the main one and the rival is
`last + window`.) The model writes the questions the person may ask next, searches for each and
rates the candidates. Its real duration is set against the time the conversation gives it. The same
slow step looking back is the second form, and the same step with the reply waiting for it is
the ceiling. Kodama comes only after this.

## 6. Limits known in advance

- The conversations are typed, and people with a document collection behind the agent wrote
  them. They are not a talk about someone's memories.
- The relevance labels come from passages that MTRAG's own retriever (ELSER) and its
  annotators found, so a relevant passage nobody saw counts as a miss, for every condition.
- The rewrites were made for the benchmark and may be better than a small local model's.

## 7. Outcome of step 1 (30 December 2026)

Exploratory, on the development set. Files: `results/public/`. 667 turns (BM25, four
corpora) and 326 turns (MiniLM, FiQA and Govt) have an earlier labelled turn. Recall@10,
differences in points with 95% intervals over conversations.

**The set-up agrees with the published one.** BM25 over all 777 turns: 0.29 for `last` and
0.35 for `rewrite`, against the published 0.27 and 0.33.

**What the next turn needs is seldom in play.** 21% of turns (18 to 25) share at
least one relevant passage with the labelled turn before, and 10% of all relevant passages
were relevant there.

| Condition | BM25: all | in play (142) | new need (525) | MiniLM: all | in play (76) | new need (250) |
|---|---|---|---|---|---|---|
| `last` | 0.260 | 0.284 | 0.254 | 0.316 | 0.215 | 0.347 |
| `window` | 0.216 | 0.602 | 0.112 | 0.215 | 0.495 | 0.130 |
| `last + stale-rewrite` | 0.246 | 0.376 | 0.210 | 0.320 | 0.365 | 0.307 |
| `last + stale-window` | 0.302 | 0.573 | 0.228 | 0.325 | 0.393 | 0.305 |
| `last + window` (both fresh) | 0.297 | 0.576 | 0.221 | 0.349 | 0.444 | 0.320 |
| `last + previous-relevant` (oracle) | 0.306 | 0.609 | 0.224 | 0.373 | 0.609 | 0.302 |
| `last + other` (control) | 0.191 | 0.212 | 0.186 | 0.243 | 0.157 | 0.269 |
| `rewrite` (the reply waits) | 0.325 | 0.434 | 0.295 | 0.379 | 0.424 | 0.365 |

- **With BM25 a stale result helps the best single fast lookup:** `last + stale-window`
  against `last`, +4.1 points (1.4 to 7.0). With MiniLM it does not: +0.9 (-2.0 to 3.9).
- **It helps in play and costs on new needs,** as the paper's scripted cases said: with
  BM25 +28.9 points and -2.6, with MiniLM +17.7 and -4.2.
- **Being stale brings nothing of its own.** A second *fresh* lookup with the same kind of query
  does as well with BM25 (the stale one is +0.5 points, -0.8 to 1.9) and better with
  MiniLM (the stale one is -2.4 points, -4.5 to -0.3). It costs milliseconds.
- **The stale rewrite does not help:** -1.5 points (-3.4 to 0.6) and +0.4 (-2.3 to 3.2).

Added after the BM25 results were seen, so not foreseen in section 4: the comparisons with the fresh
twin and with `rewrite`, and the oracle `previous-relevant`, a slow step that hands over exactly the
passages the turn before needed.

- **Even that perfect step, looking back, shows no clear gain over two fast fresh lookups:** +1.0
  points (-0.6 to 2.6) with BM25 and +2.4 (-0.8 to 5.9) with MiniLM.

**Against the expectations.** Right: fewer than half of the turns are in play, and the gain
sits there. Wrong: `last + stale-rewrite` was to beat `last`, and it does not; the
stale result that helps is the one whose query holds the agent's reply. Half right: the gain is
gone against a fresh lookup that sees the earlier words, but only when that lookup is *added* to
the last question. As the only query, the earlier words hurt.

**Decision, by the rule in section 4.** The first branch holds for BM25 and not for MiniLM, and
the comparison with the fresh twin takes away its meaning: the gain comes from a second query about the
current topic, not from recall done in advance. So step 2 tests the one thing left:
whether a slow step that looks *forward*, at what the person may ask next, finds passages that
two fast lookups do not. A backward-looking slow step has little room on this data. The rival in
step 2 is `last + window`, not `last`.

What this does not show: that answers get better or worse (nothing was generated), and that
talk about a person's memories stays on a topic as seldom as these question sessions do.

## 8. Step 2a: a pilot of the forward-looking step, on the development set

Written on 30 December 2026, before any of its results. It keeps the held-out set unused until
there is something worth confirming.

- **Slow step.** When the agent's reply of turn `t-1` is known, `gemma4:e4b` (temperature 0,
  reasoning off) reads the last four exchanges and writes the five questions the person is most
  likely to ask next. Each is searched, and the five lists are fused by reciprocal rank. The question of
  turn `t` is never shown to it. The prompt was read on four development turns for form, not
  scored, and is fixed in `src/public_forecast.py`.
- **Turns.** All turns of step 1 in 28 random conversations of MTRAG, seven per corpus.
- **Arms,** ten passages each, taken in turn from the lists named: `last + window` (the rival, two
  fast fresh lookups), `last + window + forecast` (the main one), `last + forecast`, `last + window +
  other` (the forecast of another conversation), and `last`, `forecast` and the published `rewrite` alone.
- **Measure.** Recall@10 with BM25, difference to the rival, intervals over conversations. MiniLM
  on FiQA and Govt as the check.
- **Rule.** If `last + window + forecast` is more than one point above the rival with BM25, step 2b runs
  the same thing on MTRAG-UN, frozen as it is. Otherwise stop, report, and do not take the design to Kodama.
- **Expected.** A small gain or none: the model's guesses stay near the topic, and new needs
  in these conversations jump. If there is a gain it is on new needs.
- **Time.** The run is on a cloud machine without a GPU, so its durations say nothing about whether the
  step would be ready in time. That is measured on the laptop only if there is a gain.

## 9. Outcome of the pilot (30 December 2026)

161 turns of 28 conversations (BM25), 78 turns of 14 (MiniLM). Recall@10, with the difference to `last +
window` in points.

| Arm | BM25 | Difference | MiniLM | Difference |
|---|---|---|---|---|
| `last` | 0.277 | -4.6 (-9.8 to 0.2) | 0.259 | -9.5 (-16.2 to -3.0) |
| `last + window` (rival) | 0.323 | | 0.354 | |
| `last + window + forecast` (main) | 0.335 | +1.2 (-0.8 to 3.4) | 0.336 | -1.8 (-3.9 to 0.3) |
| `last + forecast` | 0.324 | +0.1 (-3.4 to 3.4) | 0.322 | -3.1 (-6.0 to -0.5) |
| `last + window + other` | 0.287 | -3.6 (-5.2 to -2.0) | 0.283 | -7.1 (-10.2 to -4.1) |
| `rewrite` (the reply waits) | 0.337 | +1.4 (-3.0 to 6.3) | 0.345 | -0.9 (-4.6 to 3.1) |

The main arm passes the rule of section 8 by a hair (+1.2 against a threshold of 1). The other signs point the
other way: the interval includes zero, MiniLM is negative, and Recall@5 with BM25 is lower than the rival's
(-2.5, -4.6 to -0.5). The rule was set beforehand, so step 2b runs. The forecast does know
something: it is well above the forecast of another conversation.

## 10. Step 2b, frozen on 30 December 2026 before it runs

- **Data.** The 309 labelled turns of MTRAG-UN that are not the first of their conversation, one per
  conversation, none shared with MTRAG. Only counts and one unscored turn have been looked at.
- **Method.** Exactly section 8: same model, prompt, fusion, arms and ten passages. No `rewrite`, since
  none is published, and no slices by play, since only one turn per conversation has labels.
- **Main test.** `last + window + forecast` minus `last + window`, Recall@10, BM25, 95% bootstrap interval.
  - Interval above zero: supported. Next is whether the step is ready in time on the laptop, then Kodama.
  - Otherwise: not supported. No comparison in Kodama on the strength of this design.
- **Second test, repeating step 1.** `last + stale-window` against `last` (expected above zero with BM25) and
  against `last + window` (expected no gain).
- **Also reported, whatever they show:** Recall@5, nDCG@10, MiniLM on FiQA and Govt.
- **Expected.** Not supported: a difference between -1 and +2 points with an interval that includes zero.

## 11. Outcome of step 2b (30 December 2026)

309 turns (BM25) and 154 turns (MiniLM). Recall@10, differences in points with 95% intervals.

| Arm | BM25 | To `last + window` | To `last` | MiniLM | To `last + window` | To `last` |
|---|---|---|---|---|---|---|
| `last` | 0.413 | -9.9 (-13.9 to -5.9) | | 0.342 | -4.4 (-9.3 to 0.3) | |
| `last + window` (rival) | 0.512 | | +9.9 (5.9 to 13.9) | 0.386 | | +4.4 (-0.3 to 9.3) |
| `last + window + forecast` (main) | 0.480 | **-3.2 (-5.0 to -1.5)** | +6.7 (2.6 to 10.7) | 0.381 | -0.5 (-3.1 to 1.9) | +3.9 (-1.0 to 8.9) |
| `last + forecast` | 0.428 | -8.4 (-11.3 to -5.4) | +1.5 (-2.1 to 5.2) | 0.345 | -4.2 (-7.7 to -0.9) | +0.2 (-4.1 to 4.8) |
| `last + stale-window` | 0.470 | -4.1 (-6.4 to -2.1) | +5.7 (1.7 to 9.8) | 0.346 | -4.1 (-7.8 to -0.6) | +0.3 (-4.0 to 4.8) |
| `last + window + other` | 0.445 | -6.7 (-8.8 to -4.8) | +3.1 (-0.6 to 6.9) | 0.339 | -4.7 (-7.4 to -2.5) | -0.3 (-4.8 to 4.3) |

- **Main test: not supported, and worse than expected.** With ten passages in the prompt, giving a third of the
  places to the prediction loses 3.2 points. With five passages the difference is +0.4 (-1.6 to 2.5). The gain of the pilot was
  noise.
- **Second test: step 1 repeats.** The stale result helps the last question alone with BM25, and not with MiniLM. It is
  now clearly worse than its fresh twin with both retrievers.
- **What does help is cheap.** A second fresh lookup that holds the exchange before the question gains 9.9 points with BM25
  here and 3.6 in step 1 (MiniLM: +4.4 and +3.2, both intervals reach zero). This comparison was not a
  declared test. MTRAG-UN has many questions that cannot be understood alone, which favours it.

**Decision, by the rule in section 10.** No comparison in Kodama on the strength of this design.

**What this does not show.** Only retrieval was scored, not answers. The prediction came from one small model with one
prompt. The slow step searched the same index with the same retriever; one that reads
more deeply was represented only by the looking-back oracle of step 1. And these are question
sessions over documents, not talk about a person's memories.

Note on the run: the model server ran out of memory after 41 turns and was restarted with a smaller
prompt cache; the run went on from the 42nd turn. No turn was dropped or repeated.
