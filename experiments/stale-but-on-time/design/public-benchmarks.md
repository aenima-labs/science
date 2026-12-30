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

A slow step on a local model, on MTRAG-UN: rewrite with `gemma4:e4b`, 50
candidates, a rating of each. It runs in the background at the end of turn `t-1`,
in two forms: for the turn just finished, and for the question the model expects next.
Its real duration is set against the time the conversation gives it. The rivals are the best
fast lookup of step 1 and the same slow step with the reply waiting for it. Kodama
comes only after this.

## 6. Limits known in advance

- The conversations are typed, and people with a document collection behind the agent wrote
  them. They are not a talk about someone's memories.
- The relevance labels come from passages that MTRAG's own retriever (ELSER) and its
  annotators found, so a relevant passage nobody saw counts as a miss, for every condition.
- The rewrites were made for the benchmark and may be better than a small local model's.
