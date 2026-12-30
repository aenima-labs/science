# Kodama search science: a component-by-component ablation plan

Status: drafted and approved on 17 December 2026; revised on 30 December 2026 (below), pending Anton's choice on the data. Nothing has run.

## Revision of 30 December 2026

The ablation is engineering evaluation, not a science paper: it answers which parts of a "second brain" memory search are worth having, for Kodama and for tools like it (Anton, 30 December; the review in aenima-labs/hq#63). Two things change.

**Public benchmarks are the primary data** (proposed; Anton's choice is pending). Results on data that other memory tools report on are what those tools can learn from, and they save writing 1,850 questions with local models.

| Set | What it is | How it maps to the memorome | Components it can test |
| --- | --- | --- | --- |
| [LoCoMo](https://github.com/snap-research/locomo) | 10 conversations of 19 to 32 sessions, 1,986 questions with evidence turns; CC BY-NC 4.0, fetched, never redistributed | one page per session; a question's needed pages are the sessions holding its evidence turns | lexical, dense, chunks, chunk context, fusion, query window, time filter (sessions carry dates) |
| [LongMemEval-S](https://github.com/xiaowu0162/LongMemEval) | 500 questions, each over its own haystack of about 40 sessions (about 115k tokens) | one presence per question, one page per session; needed pages are its `answer_session_ids`; the 30 abstention questions test that nothing surfaces | the same, plus knowledge updates and abstention |
| Aina, Tessaly, Elias (ours) | compiled memoromes with links, cues and validity | as they are | cues, link expansion, model reader, compiled vs raw; scored on the existing ~120 questions plus a small set for the link and time slices |

Cues, links and compiled pages exist only in a compiled memorome, so they stay on our data until a local compiler works (kodama#279); then LoCoMo can be compiled and they are tested on public data too.

**What is dropped or relaxed.** The 1,850-question test set (aenima-labs/hq#58) is replaced by the public sets. The comparison with published systems uses each benchmark's own retrieval metric (session recall@k) beside nDCG@4. Pre-registration becomes a held-out discipline: rules are chosen on a dev split (LoCoMo conversations 1 to 3, a fixed 100 LongMemEval-S questions), and reported on the rest. The two papers below are no longer the goal; the output is a report in this folder and the settings Kodama ships.

**Closest prior work.** [SmartSearch](https://arxiv.org/abs/2603.15599) (March 2026) runs a hand-built retrieval pipeline on LoCoMo and LongMemEval-S and finds that ranking, not recall, decides what survives a token budget; [training-free lexical–dense fusion](https://arxiv.org/abs/2606.04194) finds score fusion beats rank fusion on LoCoMo and that a reranker hurts. Neither ablates a compiled memorome's links and cues, or reports what each part costs in latency; this report does both.

**Cost.** LoCoMo is about 180,000 tokens to embed, minutes on the laptop. LongMemEval-S is up to 57 million tokens before removing sessions shared between haystacks; the shared count is measured first, and if embedding takes more than a night, the run uses a fixed 150-question subset as the fusion paper did.

## Summary

Start from the simplest retrieval that works, add Kodama’s search components one at a time, and keep a component only if a pre-registered test on held-out questions shows it helps. Every model in every stage runs locally (Ollama and the llama.cpp embedder on one laptop (Apple M3 Max, 36 GB)); no hosted model is called.

The field gives us an opening. Memory vendors report headline scores (Mem0: 92.5 on LoCoMo) but publish no per-component ablations, and recent audits show that judge, reader and rubric choices move scores by more than most claimed gains. A careful, open, component-by-component study with negative results is something nobody has published for a personal-memory system.

The plan has two papers:

1. **Does each search leg earn its place?** A pre-registered ablation of hybrid memorome retrieval: lexical, dense, chunking, fusion, filters, cues, graph expansion, model reader. Negative results reported with their power.
2. **Recall without a question.** A public benchmark for third-party ambient recall on Aina’s memorome, which Engramme’s *Memory is Not Search* calls for and nobody has built.

## Where memory research is heading

The field is moving from “retrieve passages for a query” toward proactive, structured, evaluated-on-cost memory, and its benchmarks are losing credibility faster than new ones arrive.

| Direction | Evidence (2026) | What it means for us |
| --- | --- | --- |
| Memory is not search | [Memory is Not Search](https://www.engramme.com/index/memory-is-not-search) (Engramme, NeurIPS 2026) defines recall as Recall(M\_t, x) over an ambience x, not a query. Calls for ambient-recall datasets; [Engramme’s research page](https://www.engramme.com/research) shows none released since. | Kodama’s backthoughts are ambient recall. A public ambient-recall benchmark is an open slot (paper 2). |
| Proactive memory benchmarks appear | [MemCog](https://arxiv.org/html/2605.28046) (navigable pages + typed links + a proactive prompt; its own ProactiveMemBench); [TriggerBench](https://arxiv.org/html/2606.23459) (prospective memory, EMNLP 2026); [ProactEgoMem](https://arxiv.org/pdf/2610.30089) (egocentric video). | MemCog is architecturally close to the memorome (pages, typed links, walk tools). Its ablation: the proactive part barely moves LoCoMo (−0.35) but moves proactive recall by 14.6 points. Query benchmarks cannot see what ambient recall is for. |
| Benchmarks saturate and measure reading | Vendors report LoCoMo 92–93, LongMemEval 94–96 ([Mem0 2026](https://mem0.ai/blog/state-of-ai-agent-memory-2026)). [Hindsight’s AMB manifesto](https://hindsight.ai/oss/blog/2026/03/23/agent-memory-benchmark): with 1M-token windows, dumping everything into context competes. [ConvoMem](https://arxiv.org/html/2511.10523v1): full context beats RAG memory for the first \~150 conversations. | Full context is a mandatory baseline. Our 28-page starter fits in context, so we must also test at scales where it does not. |
| Evaluation itself is fragile | [Auditing Long-Term Memory Evaluation](https://arxiv.org/pdf/2609.38021): reader choice moved scores from 93 to 479 of 500; a verifier fixed 3 answers and broke 11; scoring the final line instead of the full reply turned +2.02 pp into −0.04 pp. | Pin the reader, release per-question verdicts, pre-commit the answer extraction, hold out a frozen test split. |
| Fusion details matter more than legs | [Training-free lexical–dense fusion](https://arxiv.org/html/2606.04194): BM25 + late-interaction dense, z-score fusion, Hit@1 0.752 vs 0.664 dense on LoCoMo; RRF 3.4 pp worse; a web cross-encoder reranker *lowered* Hit@1 by 6.9 pp; on LongMemEval-S fusion gained nothing significant. | Matches our own kodama#253 finding that RRF lost to cosine. Rerankers are not free wins. |
| Graphs help only on some tasks | [When to use Graphs in RAG](https://arxiv.org/html/2506.05690v3) (ICLR 2026): plain RAG beats GraphRAG on simple fact retrieval (60.9 vs 49.3), graphs win on multi-hop and summarisation. | Expect graph expansion to help only the link/multi-hop slice; measure per slice, not on the pooled score. |
| Structure at write time | [MGTM](https://arxiv.org/html/2612.14626v1) (summary + child facts trees, Dec 2026) beats full context on LoCoMo (79.6 vs 76.4) with \~7% of its answer tokens. [AgentMemBench](https://arxiv.org/html/2608.00009v1): a plain key-value store beat graph and summary memories at long range. | Compilation (raw transcripts vs compiled pages) is itself a component to ablate. |
| Memory moves into weights | The [Memory for LLMs survey](https://arxiv.org/pdf/2607.25380) (Zhoubian, Zhang, Kharlamov, Tang) lists continual parametric memory and “principled, multi-dimensional evaluation” as open problems. | Links to the fine-tuning thread; out of scope here except as a future arm. |

Two gaps stand out. No one publishes per-component ablations of a production personal-memory stack with negative results. And every benchmark assumes the rememberer owns the memories: none tests recall of person A’s memories for person B, which is Kodama’s case.

## What we already measured, and why it is not yet a paper

Three December benches already found real effects, but all were tuned and tested on the same \~120 machine-written questions over one 28-page memorome, so they are pilots, not evidence.

| Study | Finding | Limit |
| --- | --- | --- |
| Page chunking (kodama `research/page-chunking`) | Chunks matter only when the answer hides in a long page: tail corpus, first place 45 vs 0 (English). On the starter pages, no significant difference. | Chunk target and context prefix chosen on the test questions. |
| Hybrid fusion (kodama#253) | RRF put the target first for 39/71 English vs cosine alone 51. Score fusion (w = 0.05, BM25 floor) gave 55. Keyword leg helps on names, dates, rare words (26/26). | Weight chosen on the same questions. Finnish questions are translations, not independent. |
| Recall expansion (kodama#264) | Level 1 originally collapsed (5/71 first) because hubs won. Fixed with k = 1, max-offer, w = 0.25. Companion pages in top 5: 21 vs 18 of 22, p = 0.25. | 45 rules tried on 22 link questions; the shipped rule is optimistic. |
| Stale but on Time (science repo) | Placement of recall (tool, wait, background) on a 70-case pack. | Studies *when* recall runs, not *what* the search does. The two are orthogonal factors. |

The power problem is the main one. With 71 questions, a paired McNemar test can only detect differences of about 10 to 12 points. To claim “this component does not help by more than 5 points” we need roughly 300 questions per slice (assuming \~10% of questions flip between conditions, α = 0.05, power 0.8). Our pilots could not have produced a credible negative result.

## The components to ablate

Each row is one switch in a single bench configuration. Everything except the reader and compilation is deterministic and runs on CPU with the local bge-m3 embedder.

| # | Component | Off | On (as shipped) | Expected to help |
| --- | --- | --- | --- | --- |
| B0 | Floor baselines | — | random page; most recent page; full context (every page in the prompt) | Calibrate the scale |
| L | Lexical leg | none | FTS5 BM25, every query word joined by OR | names, dates, rare words |
| L+ | Lexical query cleaning | OR over all tokens | stop words dropped, BM25 floor 0.01 | cross-language, common-word noise |
| D | Dense leg | none | bge-m3 cosine, one vector per page | paraphrase |
| C | Chunking | whole page (3,000-char cap) | md1 chunks, max-pooled to the page | long pages |
| Cx | Chunk context prefix | none | title + heading path | short chunks |
| F | Fusion rule | RRF k = 60 | score fusion, w = 0.05 | keeps cosine’s lead |
| M | Metadata filters | none | superseded excluded; time and age filter; historical detection | changed facts, “back then” |
| Q | Ambient query window | newest utterance | newest 3 utterances | follow-ups, back-references |
| Cu | Cue-match leg | none | link cues, fused by rank k = 1 | associative recall |
| G | 1-hop graph expansion | none | best 8 seeds, max-offer, w = 0.25 | companion pages, multi-hop |
| R | Model reader (level 2) | level 1’s top 4 | a model keeps at most 4 of 12 | precision of what is loaded |
| X | External comparators (not in Kodama) | — | cross-encoder reranker; HyDE-style query rewrite | Known from the literature; tells reviewers we checked |
| P | Representation (compilation) | raw transcript chunks | compiled memorome pages | the core memorome claim |

P is the most important row scientifically, because it tests whether the memorizer’s compilation is worth its cost. It is also the most expensive: it needs a compile run per memorome, which local models failed in the Aina pilot (kodama#231).

A second axis sits on top of the search: **where recall runs**. Background recall (built; it recalls on Kodama’s own last reply) is compared with blocking recall and with a **forecast backthought** that is not built yet (the `topics` kind, kodama#203): it predicts where the conversation goes next, prefetches those pages into the warm cache, and launches a fresh recall when the listener changes topic and the cache misses. Its gain is measured with layer 2 and the headline metric below, not with search metrics, because what it improves is readiness and speed.

## Experimental design

The one-at-a-time chain is the headline result, and two cheaper designs around it make it defensible: leave-one-out from the full system, and a full factorial at the retrieval stage that gives each component an order-independent share of the gain.

### Why the chain alone is not enough

An added component’s effect depends on what is already there. We saw this in December: graph expansion hurt badly under RRF k = 60 (5 of 71 first) and was neutral under k = 1 (52 of 71). A chain run in one order would have called expansion harmful. So we run three designs:

1. **Forward chain (headline).** Pre-registered order, cheapest and most standard first: B0 → D (dense, whole page) → +C chunks → +Cx context → +L lexical (RRF) → F score fusion → L+ query cleaning → Q window → M filters → Cu cues → G expansion → R reader. Each step is tested against the step before. A second, shorter chain starts from L (BM25 only), because BM25 alone is a strong memory baseline in the literature.
2. **Leave-one-out.** Remove each component from the full system once. A component that helps in the chain but not here is redundant with a later one.
3. **Full factorial, retrieval only.** The ten deterministic switches give at most 1,024 configurations (fewer valid ones: fusion needs both legs, context needs chunks). Like `research/hybrid-fusion/diagnose.py`, we store each leg’s full scores once per question and re-fuse offline, so the whole grid costs minutes. From it: Shapley values per component (its average contribution over all orders) and pairwise interactions.

### Data

| Slice | What it tests | Test-split target |
| --- | --- | --- |
| Paraphrase | dense leg | 300 |
| Keyword (names, dates, rare words) | lexical leg | 300 |
| Long page (answer buried) | chunking | 200 |
| Link / multi-hop (needs a page the question does not name) | cues, expansion | 200 |
| Time and changed facts (“back then”, “used to”) | filters | 200 |
| Finnish (written in Finnish, native-checked) | cross-language | 200 |
| Ambient (conversation tail, no question; the eleven situations) | the memory-is-not-search case | 300 |
| Unanswerable (nothing should surface) | intrusion, abstention | 150 |

- **Corpora.** Three donors (Aina 28 pages, Tessaly 48 notes, Elias 18), each at three scales: as is; \~300 pages with the other donors’ and synthetic distractor pages; \~3,000 pages. Full context is only feasible at the first scale, which is the point. External validity: LoCoMo and LongMemEval-S as secondary sets (LoCoMo is CC BY-NC, so fetched, not redistributed).
- **Splits.** The \~120 existing questions become the dev set, where tuning is allowed. The test set is written fresh, its hashes committed before any configuration is scored, and never used to choose a parameter.
- **Who writes questions.** A local model drafts from page content, constrained to quote the page it targets; a script rejects drafts whose answer span is not on that page; a human checks a 10% sample and every Finnish question. Ambient cases come from Circumstances runs with the live simulated listener (already decided for the spoken experiment).

### Measures

One primary metric per layer, each borrowed from published work so results compare with other papers, and one headline number that joins them. Only the headline’s conjunction is ours.

| Layer | Question it answers | Primary metric (source) | Secondary |
| --- | --- | --- | --- |
| 1. Search | Did the right pages come back for this turn? | **nDCG@4** with graded labels: needed 2, helpful 1, other 0 ([Järvelin & Kekäläinen 2002](https://doi.org/10.1145/582415.582418)). 4 = pages working memory loads. | Recall@4, Hit@1; utility labels from the reader itself ([eRAG](https://arxiv.org/html/2404.13781v1)) as a cross-check |
| 2. Anticipation (warm cache) | Was what the reply needed already prepared when the turn came? | **Warm coverage**: needed pages already in the finished background result when the reply starts, over all needed pages (the prefetch *coverage* of [Srinath et al. 2007](https://users.ece.cmu.edu/~omutlu/pub/srinath_hpca07.pdf)). | Prefetch accuracy (prefetched pages the reply used / prefetched pages), lateness (needed pages whose job finished after the reply started), pollution (slot budget held by unused pages), recovery turns after a topic shift; [npDCG](https://arxiv.org/html/2405.06460v1) (ProCIS, SIGIR 2024) adapted so that early is credit, not zero |
| 3. Conversation | Was the reply right, grounded and honest? | **Grounded success**: the reply answers correctly and cites a page that supports it, or abstains when no page does, and speaks about the donor in Kodama's own voice, never as the donor. Built from [ALCE](https://arxiv.org/abs/2305.14627) citation recall and precision and LongMemEval’s abstention. | Unsupported-claim rate, citation precision, judge-rated helpfulness (pairwise, local judge) |
| 4. Speed | Did the listener wait? | **Recall wait**: what recall adds to the reply path, p50 and p90 (Kodama’s `recall_wait_ms`). STT, model and TTS are the same in every configuration, and fillers make first-audio time say little about recall. | reply\_audio\_ms in voice runs, cache hit rate |

**Headline: on-time grounded success.** The share of listener turns with grounded success *and* recall adding no more than the budget to the reply (proposed 300 ms, to be fixed before scoring). One number captures the trade the warm cache is meant to win: a blocking deep recall can raise grounded success but miss the budget; a fast stale cache can meet the budget but lose grounding. Every configuration is ranked on it; layers 1–3 explain why.

**Why borrow, and where we adapt.** nDCG and recall@k are what every retrieval reviewer reads. The prefetch triad (accuracy, coverage, lateness) has 20 years of use in hardware caching and maps one-to-one onto a background recall cache; a voice-RAG prefetch paper, [VoiceAgentRAG](https://arxiv.org/html/2603.02206v1), reports only hit rate (75%) and latency, so the full triad is new to this field. ProCIS’s npDCG is the only published turn-timed metric for proactive retrieval, but it gives zero for surfacing early, because its system shows documents to the user. A silent warm cache wants early, so we adapt it and say so; that adaptation is a contribution of paper 2.

**Checking the layers agree.** Across the chain’s configurations we report Kendall’s τ between the layer-1 ranking and the layer-3 ranking, as eRAG did. A search metric that does not predict conversation quality is the wrong search metric, and that finding would itself be reported.

**Labels.** Needed and helpful pages are labelled per turn when the test set is written (gold), not by a judge. The local judge only decides answer correctness, and the judge pilot (step 4) checks it against human grades.

### Statistics and the keep-or-drop rule

Fixed before the test set is scored:

- Every comparison is paired per question: exact McNemar for binary metrics, paired bootstrap clustered by donor for the rest. Holm correction over the chain’s 11 steps.
- **Keep** a component when its primary gain is at least +2 points with Holm-adjusted p < 0.05, no slice regresses by more than 2 points (one-sided 95% CI), and p90 latency stays inside the reply budget.
- **No benefit (a negative result)** when the 90% CI of the gain lies inside ±2 points (TOST equivalence). This is the result we publish as “did not earn its place”.
- **Inconclusive** otherwise, reported with its minimum detectable effect, never rounded to “no effect”.
- End-to-end runs: local reader pinned by its Ollama digest, temperature 0 plus 3 repeats at default temperature on a subset, two local judges from different model families with agreement reported, and a human-graded sample to measure judge accuracy, answer extraction fixed, all tools off except the ones under test, every request body kept (the audit paper’s list).

### Pre-registration

The design, the analysis code and the test-question hashes are committed to the science repo as `design/search-ablation.md` before the first test score, as `design/slow-recall.md` was for *Stale but on Time*. Results are appended, never edited in.

## Stages, cost and dependencies

Everything runs on local models on one laptop (Apple M3 Max, 36 GB); steps 1 to 3 can start as soon as the design is approved, step 4 needs a few days of laptop time, and step 5 a local compiler that works.

1. **Freeze the design.** The design is reviewed; the design, analysis code and test hashes go into `design/search-ablation.md` in the science repo.
2. **Bench harness and test set.** Give `recall-bench` one switch per component and an offline re-fusion mode (both exist in pieces in `fusionbench_test.go` and `grid.patch`). Write the \~1,850 test questions. Ideally this harness lives in the extracted, open-source memorome library from the open-sourcing thread, so the paper’s code is the library’s code.
3. **Retrieval stage.** Chain, leave-one-out and factorial on CPU with the local bge-m3 embedder. Free; hours of compute.
4. **End-to-end stage.** Local models only. All 1,850 questions × 12 chain configurations would be 22,000 reader and 22,000 judge calls, roughly two days of the laptop at a few seconds a call. So the 12 chain configurations run on a stratified 600-question subset (about 14,000 calls), and only the baseline, the shipped search and the best configuration run on all 1,850. Models: reader gemma4:e4b (the deployment’s Ollama default), a second reader qwen3:8b to show the ranking holds across reader size, judge gpt-oss:20b (another family than both readers). Changed on 17 December 2026, before anything ran: the judge was qwen3:8b, but in the persona experiment's live test on the same laptop qwen3:8b passed a made-up claim and gpt-oss:20b judged it correctly, so the two swapped roles. gemma4:e4b and gpt-oss:20b failed as compilers in the Aina pilot but have not been tested as readers; local readers worked for *Stale but on Time* E2. A timing and judge pilot on the dev set comes first: the judge is Circumstances’ command-line judge (circumstances PR #47, not merged; untested against a live model), calibrated with circs judge sample and circs judge calibrate on human-labelled replies; if the local judge agrees with human grades on less than 90% of a 100-reply sample, the end-to-end metrics switch to deterministic ones (cited page matches the gold page; exact answer match on the keyword slice; abstention as “cited nothing”).
5. **Representation stage (row P).** Compiled pages vs raw transcript chunks. Blocked on a local compiler that works: gemma4:e4b and gpt-oss:20b failed in the Aina pilot (kodama#231). Until it is fixed, P runs only on the starter memoromes that already exist with both transcripts and compiled pages (compiled earlier; nothing new is compiled by a hosted model). Once fixed, P adds a second comparison: pages compiled by the local compiler vs raw chunks.
6. **Write.** Paper 1 after steps 3 and 4; paper 2 can be written as soon as the ambient slice and its baselines exist.

Dependencies on other threads: the open-sourcing thread (where the library and bench live, and the licence the data goes out under) and the Aina dataset on Hugging Face (decided 6 Dec: CC BY 4.0, a DOI per frozen revision).

## Paper outlines

### Paper 1: Does each search leg earn its place?

*Working title: “Does each search leg earn its place? A pre-registered ablation of hybrid retrieval for a personal memory agent.”* Venue: SIGIR or ECIR reproducibility track, or TMLR.

Claim: in a production personal-memory stack, a small core (to be measured; the pilots point to dense chunks plus a lightly weighted lexical leg) carries most of the quality, and several popular additions are equivalent to nothing or help only one slice.

1. **Introduction.** Memory systems report pooled benchmark scores without ablations; evaluation is fragile. Contributions: an open stack, a pre-registered keep-or-drop rule, the chain plus Shapley attribution, negative results with their power.
2. **Related work.** Agent memory systems (Mem0, Zep, A-MEM, HippoRAG, MemCog, MGTM); benchmarks and their critiques (LoCoMo, LongMemEval, AMB, the evaluation audit); fusion and graph-RAG analyses.
3. **System.** The memorome: pages, chunks, links, cues, levels 0–2. Each component as a switch.
4. **Method.** Slices, corpora and scales, splits, metrics, statistics, the pre-registered rule.
5. **Results I: the chain.** One row per step: gain, CI, verdict (keep, no benefit, inconclusive), latency.
6. **Results II: order independence.** Shapley shares and interactions from the factorial; leave-one-out.
7. **Results III: end to end.** Does a retrieval gain survive the reader? Which slices it shows up in.
8. **Results IV: compiled vs raw** (if the compiler is ready; otherwise future work).
9. **Negative results and what we removed.** Every component that did not earn its place, and what removing it saves.
10. **Limits.** Synthetic donors, machine-written questions, one embedding model, small human check.

### Paper 2: Recall without a question

*Working title: “Recall without a question: a benchmark for third-party ambient recall.”* Venue: NeurIPS Datasets and Benchmarks, or ACL.

Claim: query benchmarks cannot see ambient recall. On the same memorome, systems that tie on questions differ on ambient recall, and plain search over the conversation tail is a strong but beatable baseline.

1. **Introduction.** *Memory is Not Search* asks for ambient-recall data; none is public. Kodama’s case adds a second person: the listener is not the owner of the memories.
2. **Task definition.** Given a donor’s memorome and a listener’s conversation so far, which pages should be in mind now, and when should nothing surface. The rememberer is a presence with its own stable personality that speaks about the donor and never as the donor, so the benchmark scores recall of another person's memories, not role-play of that person.
3. **Dataset.** Aina (and Tessaly, Elias) memoromes; conversations from Circumstances with a live simulated listener; the eleven situations; gold pages, timing labels, unanswerable turns. CC BY 4.0 on Hugging Face with a DOI.
4. **Metrics.** Recall@4 before the need, intrusion rate, latency to surface, end-to-end grounded reply quality.
5. **Baselines.** Recency, full context, level 0 on the tail, levels 1 and 2, background vs waiting placement (from *Stale but on Time*), and a MemCog-style navigation agent.
6. **Results.** Where question-benchmark rankings and ambient rankings disagree.
7. **Ethics.** Synthetic donors only; why real donors’ data stays out.

### How the papers fit with Stale but on Time

*Stale but on Time* asks when recall should run; paper 1 asks what the search should contain; paper 2 supplies the benchmark that both should have been measured on. The three share the Circumstances pack format and sealed bundles.

## Risks

- **Synthetic donors and machine-written questions.** Reviewers will ask whether results transfer to real people. Mitigation: LoCoMo and LongMemEval-S as secondary sets, and a human-checked sample. Real donors’ data stays out.
- **Ceiling effects.** At 28 pages nearly everything works, and full context may win. That is why the scale axis exists; a ceiling at small scale is itself a reported result.
- **One embedding model.** The fusion weight is in bge-m3 cosine units. A second embedder on the retrieval stage is cheap and should be added if time allows.
- **The question writer shares a model family with the reader.** Use a different family for writing and reading, and report it.
- **Local models only.** Small readers may be less robust to noisy context than hosted ones, so retrieval differences may look larger end to end than with a frontier reader. Two readers of different size, and whether the ranking holds between them, bound this.

## Sources

As of 17 Dec 2026. Kodama’s own pilots: `research/page-chunking`, `research/hybrid-fusion` (kodama#253), `research/recall-expansion` (kodama#264), `research/aina-pilot` (kodama#231), `docs/14-memorome.md` §2 and §7.

- [Memory is Not Search](https://www.engramme.com/index/memory-is-not-search) and [Engramme research](https://www.engramme.com/research)
- [MemCog: Memory-as-Tool to Memory-as-Cognition](https://arxiv.org/html/2605.28046)
- [TriggerBench](https://arxiv.org/html/2606.23459)
- [ProactEgoMem](https://arxiv.org/pdf/2610.30089)
- [Mem0: State of AI Agent Memory 2026](https://mem0.ai/blog/state-of-ai-agent-memory-2026)
- [Agent Memory Benchmark manifesto (Hindsight)](https://hindsight.ai/oss/blog/2026/03/23/agent-memory-benchmark)
- [ConvoMem](https://arxiv.org/html/2511.10523v1)
- [Auditing Long-Term Memory Evaluation](https://arxiv.org/pdf/2609.38021)
- [Training-Free Lexical–Dense Fusion for Conversational-Memory Retrieval](https://arxiv.org/html/2606.04194)
- [When to use Graphs in RAG](https://arxiv.org/html/2506.05690v3)
- [Multi-Granular Tree Memory](https://arxiv.org/html/2612.14626v1)
- [AgentMemBench](https://arxiv.org/html/2608.00009v1)
- [Memory for Large Language Models (survey)](https://arxiv.org/pdf/2607.25380)
