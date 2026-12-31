# Retrieval on public benchmarks: held-back test split (31 December 2026)

The first stage of the search ablation, run on LoCoMo and LongMemEval-S as revised on 30 December. The arms, metrics and verdict rules were fixed before the run (aenima-labs/hq#59). This file holds numbers only; the benchmarks are not redistributed.

## Setup

- **Data.** LoCoMo conversations 4–10 (1,487 questions with evidence) and the 375 LongMemEval-S test questions with evidence. Each conversation (LoCoMo) or question (LongMemEval-S) gets its own database. Each session is one page, dated by its day as `valid_to`.
- **Code.** Kodama at cbc2262: `cmd/bench-import` and `cmd/recall-bench`.
- **Models.** Local only. bge-m3 through Ollama, with the task prefixes stripped (kodama#309). Keyword search is SQLite FTS5 BM25.
- **Metric.** A question counts as a hit when a page holding its evidence is among the 4 pages loaded. Hits are averaged over questions. nDCG@4 and time are secondary.
- **Statistics.** Paired bootstrap over questions (10,000 resamples), 95% CI, Holm-adjusted across six comparisons per dataset. Verdicts are checked in order: *helps* if the CI is above 0, then *equivalent* if the CI lies within ±2 points, then *hurts* if it is below 0; anything else is inconclusive.

## Hit rate in top 4 (nDCG@4)

| Arm | Level | LoCoMo | LongMemEval-S |
|---|---|---|---|
| A keywords only | 0 | 89.2% (0.757) | 96.8% (0.891) |
| B vectors only | 0 | 89.0% (0.763) | 98.4% (0.945) |
| C shipped hybrid (score fusion) | 0 | 93.4% (0.826) | 99.2% (0.957) |
| D reciprocal rank fusion | 0 | 92.7% (0.816) | 99.2% (0.940) |
| E score fusion, every keyword hit | 0 | 93.4% (0.826) | 99.2% (0.957) |
| C shipped hybrid | 1 | 93.0% (0.824) | 99.2% (0.956) |
| G level 1, time filter off | 1 | 93.4% (0.826) | 99.2% (0.956) |

Median search time for the hybrid is 30–55 ms; keywords alone take 1–8 ms. Differences under about 15 ms are noise.

## Verdicts (points, Holm-adjusted 95% CI)

| Comparison | LoCoMo | Verdict | LongMemEval-S | Verdict |
|---|---|---|---|---|
| C − A, level 0 | +4.2 [+2.2, +6.2] | helps | +2.4 [+0.3, +4.8] | helps |
| C − B, level 0 | +4.4 [+2.8, +6.2] | helps | +0.8 [0.0, +2.1] | equivalent |
| D − C, level 0 | −0.7 [−1.8, +0.4] | equivalent | 0.0 [−1.1, +1.1] | equivalent |
| E − C, level 0 | 0.0 | equivalent | 0.0 | equivalent |
| C level 1 − C level 0 | −0.4 [−0.9, 0.0] | equivalent | 0.0 | equivalent |
| G − C, level 1 | +0.4 [0.0, +0.9] | equivalent | 0.0 | equivalent |

LoCoMo without its adversarial questions (category 5) gives the same six verdicts.

## What this says

- **Combine keywords and vectors.** The hybrid beats either one alone on LoCoMo, and keywords alone on both datasets. It is positive in all 7 LoCoMo test conversations.
- **The fusion rule hardly matters for hits.** Score fusion and RRF are equivalent, though RRF orders pages slightly worse: nDCG@4 is 0.010 lower on LoCoMo and 0.017 lower on LongMemEval-S, with unadjusted CIs below 0. The −2.6 points that RRF lost on dev shrank to −0.7 on test.
- **Level 1 adds nothing here.** Its time filter costs 0.4 points on LoCoMo, which does not survive Holm; with the filter off, level 1 hits exactly the same questions as level 0. Cues and links have nothing to work with in these benchmarks, so they wait for the Aina stage.

## Limits

- LoCoMo's test split is 7 conversations, and questions within one conversation are related, so the real uncertainty is larger than the intervals show.
- LongMemEval-S at session level is near its ceiling (the hybrid misses 3 of 375), so "equivalent" there says little about harder data.
- Window size, cues, links and the two-search query cannot be tested here, because every question is a single standalone utterance.
- Questions without evidence are left out: 2 in LoCoMo and 25 in LongMemEval-S.
