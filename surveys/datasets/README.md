# Datasets that recent LLM and agent research is built on

A survey made on 28 December 2026 to choose a research question on data that others already use.
It lists 66 datasets. [datasets.csv](datasets.csv) holds the same rows for sorting and filtering.

## What the table shows

- **Crowded and growing:** prompt injection (AgentDojo), coding benchmarks (SWE-bench, Terminal-Bench) and
  conversational memory (LoCoMo, LongMemEval). LoCoMo and LongMemEval are each named in close to 300
  titles or abstracts since July.
- **Widely used, with known defects:** near-perfect scores were reached on nine of ten agent benchmarks without
  solving a task ([2605.12673](https://arxiv.org/abs/2605.12673)). Memory benchmarks have wrong labels
  ([audit](https://github.com/zxj0302/agent-memory-benchmark-audit)).
- **New and little used:** records of real people working with agents. SWE-chat came out in April 2026 and
  Agent Arena 10k in December 2026. Most agent datasets below use hand-written tasks or simulated users.

## Open points stated by the authors themselves

| Open point | Data | Closest work found |
|---|---|---|
| Why a model given 500 answers of a person predicts that person no more accurately than one given only demographics. The authors call the causes speculative ([paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC13537255/)). On a German panel, more information did help ([2606.04592](https://arxiv.org/abs/2606.04592)), so the results conflict. | Twin-2K-500 | Base and post-trained models compared on groups, not persons ([2608.03044](https://arxiv.org/abs/2608.03044)) |
| Why agents need the same correction more than once. Users push back on about half of prompts ([2604.20779](https://arxiv.org/abs/2604.20779)). The paper describes this and does not explain it. | SWE-chat, Agent Arena 10k | Small models repeat a failed tool call because it is still in the context ([2608.23651](https://arxiv.org/abs/2608.23651)); rules built from corrections ([2606.13174](https://arxiv.org/abs/2606.13174)) |
| Why detectors of reward hacking do worse on real agent transcripts. Length, tools and elicitation vary together ([2610.10947](https://arxiv.org/abs/2610.10947)). | RH-Detect, MALT | HackBench, with inserted hacks |
| Why experts disagree about the step where an agent failed ([2603.25001](https://arxiv.org/abs/2603.25001)). | MP-Bench, Who&When | Counterfactual replay of steps ([2612.35807](https://arxiv.org/abs/2612.35807)) |
| Why chat corpora lead to different conclusions ([2610.05534](https://arxiv.org/abs/2610.05534)). | WildChat, LMSYS-Chat-1M, ShareChat | None found |
| Why agents act when they should stop ([2607.10059](https://arxiv.org/abs/2607.10059)). | AgentAbstain | Already moving inside the models ([2609.32964](https://arxiv.org/abs/2609.32964), [2611.10457](https://arxiv.org/abs/2611.10457)) |

"Closest work found" comes from a few searches for each row, not from a systematic review.

## How to read the columns

- **Citations** are from OpenAlex and belong to the paper, not to the use of the data. A dash means that OpenAlex has
  no reliable record. Its count for Humanity's Last Exam, for example, is clearly wrong and is left out.
- **Downloads** are those of the last 30 days on Hugging Face. Automated runs inflate them. Datasets that live on
  GitHub have none.
- **Named in 2026** counts works in OpenAlex with the name in the title or abstract, in each half of the year. It shows
  whether interest grows. The second half is not complete. A dash marks a name that is also an ordinary word.
- **Used in sample** counts papers that mention the dataset in the text before the references, out of 404 papers from 2026 with
  open full text on Hugging Face. A mention can be a comparison and not a use. We collected 1,180 papers: 563 by
  authors our repositories cite and by a few related groups, the rest from seven searches on agents, memory, benchmarks, conversations,
  tool use, misalignment and simulation. Author names were matched as text, so some belong to other people of the same name.
- **Laptop** is our estimate of whether work on the data fits one laptop with local models. Nothing was run.
- **Size**, problems and open points come from the papers, the dataset cards or an audit. Long papers were read in part, by an automated reader.

`python3 collect.py` refreshes citations, downloads, likes and the 2026 counts, and rewrites the tables. The sample is not refreshed.

## The datasets

<!-- tables -->

Numbers read on 2026-12-28.

### Real people talking to models or agents

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [WildChat-4.8M](https://huggingface.co/datasets/allenai/WildChat-4.8M) ([paper](https://arxiv.org/abs/2405.01470)), 2024-05 | Chats of real users with ChatGPT-family models, collected through a free service. | 3.2M conversations (public, non-toxic part) | real | 1,110 (747) | 56,246, 219 | 57 → 94 | 8 | odc-by | yes | Results depend on which chat corpus is used, and nobody has separated why the corpora differ (arXiv 2610.05534). |
| [LMSYS-Chat-1M](https://huggingface.co/datasets/lmsys/lmsys-chat-1m) ([paper](https://arxiv.org/abs/2309.11998)), 2023-09 | Chats from the Vicuna demo and Chatbot Arena. | 1M conversations, 25 models, 210K IP addresses | real | 841 (461) | 12,619, 1,291 | 21 → 32 | 2 | own agreement, gated | yes | Old models (2023). The source Persona Vectors used to flag training samples. |
| [Arena Human Preference 140K](https://huggingface.co/datasets/lmarena-ai/arena-human-preference-140k) ([paper](https://arxiv.org/abs/2403.04132)), 2024-03 | Blind pairwise votes of real users. Citations are those of the Chatbot Arena paper. | 135,634 votes with both conversations | real | 2,516 (1,299) | 157,346, 65 | – | 1 | cc-by-4.0 | yes | – |
| [ShareChat](https://huggingface.co/datasets/sharechat-corpus/ShareChat) ([paper](https://arxiv.org/abs/2512.17843)), 2025-12 | Publicly shared chats from ChatGPT, Perplexity, Grok, Gemini and Claude. | 142,808 conversations, 660,293 turns, 95 languages | real | 43 (43) | 26,057, 61 | – | 0 | CC BY-NC 4.0, gated | yes | Self-selected: people share what they like. |
| [PRISM](https://huggingface.co/datasets/HannahRoseKirk/prism-alignment) ([paper](https://arxiv.org/abs/2404.16019)), 2024-04 | Who the person is, what they say they want, and how they rate live model replies. | 1,500 people from 75 countries | real | 550 (326) | 6,105, 114 | – | 0 | cc | yes | – |
| [SWE-chat](https://huggingface.co/datasets/SALT-NLP/SWE-chat) ([paper](https://arxiv.org/abs/2604.20779)), 2026-04 | Real coding-agent sessions from 700+ public repositories (69% Claude Code). | about 18,000 sessions, 229,000 prompts, 2M tool calls | real | 110 (108) | 24,024, 793 | 1 → 13 | 2 | odc-by | yes, 12 GB | Users push back on about half of prompts and agents ask for clarification in about 3% of turns. The paper describes this and does not explain it. |
| [Agent Arena 10k](https://huggingface.co/datasets/lmarena-ai/agent-arena-10k) ([paper](https://arxiv.org/abs/2612.27331)), 2026-12 | Real knowledge-work sessions, model assigned at random, with labels for user-confirmed completion, praise or complaint, corrections and tool failures. | 10,000 sessions, 32 models, 808,598 messages, 160,092 outcome labels | real | 3 (3) | 5,659, 58 | – | 0 | CC BY 4.0 (prompts), model outputs under provider terms | yes, 1.2 GB without files | Eleven days old. Repeated corrections are labelled, their cause is not studied. Praise and correction labels come from a model. |
| [Agent Arena Alignment](https://huggingface.co/datasets/lmarena-ai/agent-arena-alignment) ([paper](https://arxiv.org/abs/2612.27331)), 2026-12 | Confirmed unauthorised actions, false attribution to the user and false claims of completion, with quoted evidence. | 300 cases, 296 sessions, 46 models | real | 3 (3) | 1,366, 3 | – | 0 | CC BY 4.0 (prompts), model outputs under provider terms | yes | Positive cases only, no clean controls. |
| [Moltbook Observatory](https://huggingface.co/datasets/SimulaMet/moltbook-observatory-archive), 2026-02 | Archive of a social network whose members are AI agents. | 1M to 10M rows of posts, comments and agents | agents in the wild | – | 14,310, 34 | 153 → 66 | 2 | mit | yes | Complete only to March 2026. Interest is falling. |

### Memory and personalisation

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [LoCoMo](https://arxiv.org/abs/2402.17753), 2024-02 | Questions over very long conversations between two personas. | 10 long dialogues, 1,986 questions | synthetic, human-edited | 1,787 (1,611) | – | 227 → 288 | 17 | CC BY-NC 4.0 | yes | Close to saturated, and an audit found swapped speakers and wrong answers. |
| [LongMemEval](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) ([paper](https://arxiv.org/abs/2410.10813)), 2024-10 | Chat assistant memory: facts, updates, time, abstention. | 500 questions, about 115K tokens of history each | synthetic | 1,530 (1,451) | 56,003, 41 | 145 → 292 | 12 | mit | yes | Reader and judge choice move scores more than most claimed gains (arXiv 2609.38021). |
| [LongMemEval-V2](https://huggingface.co/datasets/xiaowu0162/longmemeval-v2) ([paper](https://arxiv.org/abs/2605.12493)), 2026-05 | Whether an agent remembers how a web environment works. | 451 questions, histories up to 500 trajectories and 115M tokens | agent trajectories | 77 (77) | 34,307, 8 | 3 → 5 | 0 | apache-2.0 | yes, retrieval only | Browser agents only. Measures memory quality, not task success. |
| [BEAM](https://huggingface.co/datasets/Mohammadta/BEAM-10M) ([paper](https://arxiv.org/abs/2510.27246)), 2025-10 | Memory at scales where the full context does not fit. | 100 conversations, 2,000 questions, up to 10M tokens | synthetic | 139 (137) | 1,589, 6 | – | 3 | cc-by-sa-4.0 | yes | An audit found defects touching 67 of 100 chats. |
| [MemoryAgentBench](https://huggingface.co/datasets/ai-hyz/MemoryAgentBench) ([paper](https://arxiv.org/abs/2507.05257)), 2025-07 | Retrieval, learning at test time, long-range understanding and forgetting. | 146 contexts, 3,671 questions | mixed, reuses older sets | 492 (480) | 19,691, 44 | 17 → 28 | 6 | mit | yes | – |
| [PersonaMem-v2](https://huggingface.co/datasets/bowen-upenn/PersonaMem-v2) ([paper](https://arxiv.org/abs/2512.06688)), 2025-12 | Preferences that the user reveals without stating them. | 1,000 personas, 20,000+ preferences | synthetic | 156 (156) | 16,344, 40 | 12 → 34 | 4 | cc-by-4.0 | yes | All users are simulated. Already followed by v3. |
| [MemSyco-Bench](https://huggingface.co/datasets/MemSyco-Bench/MemSyco-Bench) ([paper](https://arxiv.org/abs/2607.01071)), 2026-07 | Whether remembered facts about the user make the model agree with them. | 1,550 samples | synthetic | 30 (30) | 283, 0 | 0 → 3 | 0 | mit | yes | – |
| [Continual Learning Bench](https://huggingface.co/datasets/continual-learning-benchmark/continual-learning-bench-data) ([paper](https://arxiv.org/abs/2606.05661)), 2026-06 | Whether an agent gets better over a sequence of related tasks. | 6 domains, tens of instances per sequence | real and simulated tasks | 53 (53) | 343, 2 | 1 → 3 | 3 | cc-by-4.0 | partly | Plain context beats dedicated memory systems. Small models untested. |

### Coding agents

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [SWE-bench Verified](https://huggingface.co/datasets/SWE-bench/SWE-bench_Verified) ([paper](https://arxiv.org/abs/2310.06770)), 2023-10 | The standard coding-agent benchmark. Citations are those of the SWE-bench paper. | 500 tasks | real GitHub issues | 3,807 (3,033) | 108,270, 193 | 191 → 402 | 49 | not stated on the card | containers | Exploitable without solving a task (arXiv 2605.12673). |
| [SWE-bench Pro](https://huggingface.co/datasets/ScaleAI/SWE-bench_Pro) ([paper](https://arxiv.org/abs/2509.16941)), 2025-09 | Longer and harder software tasks. | 642 public tasks in V2, 731 in V1 | real repositories | 698 (685) | 27,908, 232 | 43 → 111 | 5 | not stated on the card | containers | V2 dropped or changed part of V1, so scores do not compare. |
| [Terminal-Bench 2.0](https://huggingface.co/datasets/harborframework/terminal-bench-2.0) ([paper](https://arxiv.org/abs/2601.11868)), 2026-01 | Hard command-line tasks with tests. | 89 tasks | hand-written | 964 (960) | 68,876, 54 | 67 → 222 | 30 | apache-2.0 | containers | Versions 2.1 and 3.0 exist. The fastest-growing coding benchmark here. |
| [SWE-rebench trajectories](https://huggingface.co/datasets/nebius/SWE-rebench-openhands-trajectories) ([paper](https://arxiv.org/abs/2505.20411)), 2025-05 | Complete runs of one open model, with success labels. | 67,074 trajectories, 32,161 successful, 1,823 repositories | agent runs on real issues | 311 (294) | 142,411, 141 | 6 → 35 | 3 | cc-by-4.0 | yes | One model and one harness. |
| [SkillsBench](https://huggingface.co/datasets/benchflow/skillsbench) ([paper](https://arxiv.org/abs/2602.12670)), 2026-02 | The same task with and without a written skill. | 87 tasks, 8 domains | hand-written | 559 (557) | 44,033, 19 | 28 → 51 | 8 | apache-2.0 | containers | Skills an agent writes for itself bring no gain on average. Whether structure or extra text helps is open. |
| [MLE-bench](https://arxiv.org/abs/2410.07095), 2024-10 | Machine-learning engineering by agents. | 75 Kaggle competitions | real competitions | 913 (765) | – | 29 → 34 | 8 | see the GitHub repository | heavy | Needs large compute. |

### Tools, customers and simulated users

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [τ-bench family](https://huggingface.co/datasets/HuggingFaceH4/tau2-bench-data) ([paper](https://arxiv.org/abs/2406.12045)), 2024-06 | A customer-service agent with tools, a policy and a simulated customer. | 278 voice and text tasks in 3 domains, more in v2 | synthetic, simulated user | 2,498 (2,290) | 4,063, 2 | – | 36 | mit | yes, with a local model | Humans judged about 71% of the failed runs successful (arXiv 2603.11245). |
| [Human τ-bench sessions](https://arxiv.org/abs/2603.11245), 2026-03 | The τ-bench protocol run with people in place of the simulator. | 451 people, 165 tasks, 31 simulators | real people, role-played | 102 (102) | – | – | 0 | release not confirmed | yes, if released | Simulators are too cooperative and make tasks easier. More capable models are not better simulators. |
| [ConvApparel](https://huggingface.co/datasets/google/ConvApparel) ([paper](https://arxiv.org/abs/2602.16938)), 2026-02 | Conversations with the shopper's own satisfaction ratings. | paid raters shopping with a good and a bad assistant (count not checked) | real people | 21 (21) | 796, 19 | 2 → 0 | 1 | cc-by-4.0 | yes | Little used so far. |
| [RealUserSim](https://huggingface.co/datasets/Salesforce/RealUserSim) ([paper](https://arxiv.org/abs/2605.20204)), 2026-04 | Simulated users grounded in real ones. | 7,275 user profiles from WildChat, 600 test cases | derived from real chats | 25 (25) | 255, 2 | 1 → 1 | 0 | odc-by | yes | Little used so far. |
| [AppWorld](https://arxiv.org/abs/2407.18901), 2024-07 | Everyday tasks across simulated apps. | 750 tasks, 9 apps, 457 APIs | synthetic world | 831 (738) | – | – | 9 | see the GitHub repository | yes, with a local model | – |
| [Toolathlon](https://huggingface.co/datasets/hkust-nlp/Toolathlon-Trajectories) ([paper](https://arxiv.org/abs/2510.25726)), 2025-10 | Long tasks across many real applications. | 108 tasks, about 20 turns each | hand-written | 131 (129) | 4,091, 26 | 6 → 8 | 2 | cc-by-4.0 | containers | – |

### Web, desktop and research

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [WebArena](https://arxiv.org/abs/2307.13854), 2023-07 | Web tasks on copies of real kinds of site. | 812 tasks on self-hosted sites | hand-written | 1,696 (1,436) | – | 118 → 91 | 31 | see the GitHub repository | containers | Interest is falling. Exploitable until patched (arXiv 2605.12673). |
| [OSWorld](https://huggingface.co/datasets/xlangai/osworld_v2_tasks) ([paper](https://arxiv.org/abs/2404.07972)), 2024-04 | Computer use on real desktop applications. Downloads are for v2, citations for v1. | 369 tasks in v1 | hand-written | 2,460 (2,058) | 136,331, 187 | 85 → 119 | 26 | apache-2.0 | virtual machines | Needs vision models and virtual machines. |
| [GAIA](https://huggingface.co/datasets/gaia-benchmark/GAIA) ([paper](https://arxiv.org/abs/2311.12983)), 2023-11 | General assistant questions that need tools and search. | 466 questions | hand-written | 1,959 (1,540) | 29,096, 1,592 | – | 25 | gated | yes, with a local model | – |
| [BrowseComp-Plus](https://huggingface.co/datasets/Tevatron/browsecomp-plus) ([paper](https://arxiv.org/abs/2508.06600)), 2025-08 | Deep research with a fixed corpus, so retrieval and reasoning can be separated. | about 100K documents, fixed corpus | human-verified evidence | 378 (358) | 40,165, 43 | 36 → 55 | 6 | mit | yes | – |

### Why agents fail

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [MAST-Data](https://huggingface.co/datasets/mcemri/MAST-Data) ([paper](https://arxiv.org/abs/2503.13657)), 2025-03 | Multi-agent failures sorted into 14 modes. | 1,642 traces, 7 frameworks | agent runs, model-labelled | 1,734 (1,550) | 2,591, 24 | – | 4 | cc-by-4.0 | yes | Only 21 traces have three human annotators. |
| [Who&When](https://huggingface.co/datasets/Kevin355/Who_and_When) ([paper](https://arxiv.org/abs/2505.00212)), 2025-04 | Which agent caused the failure, and at which step. | 184 failures | agent runs, expert-labelled | – | 5,266, 19 | – | 2 | not stated on the card | yes | Best method finds the step 14% of the time. One right answer is assumed. |
| [MP-Bench](https://huggingface.co/datasets/Yeonjun/MP-Bench) ([paper](https://arxiv.org/abs/2603.25001)), 2026-03 | The same question with several experts. | 289 logs, three experts each | agent runs, expert-labelled | 45 (45) | 54, 0 | – | 0 | other | yes | All three experts agree on only 16% of the steps that any of them blamed. Almost nobody uses the set yet. |
| [HAL traces](https://huggingface.co/datasets/agent-evals/hal_traces) ([paper](https://arxiv.org/abs/2510.11977)), 2025-10 | Full logs behind the Holistic Agent Leaderboard. | 21,730 runs, 9 models, 9 benchmarks | agent runs | 247 (243) | 16,720, 9 | 1 → 7 | 1 | not stated on the card | yes | Higher reasoning effort often lowered accuracy. |

### Reward hacking and oversight

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [MALT](https://huggingface.co/datasets/metr-evals/malt-public), 2025-07 | Agents that game or evade an evaluation. | 7,179 public transcripts, 169 tasks | agent runs, partly prompted | – | 829, 15 | – | 0 | MIT, gated | yes | Few natural examples. Detectors do 11 to 16 points worse here than on simple sets (arXiv 2610.10947). |
| [RH-Detect](https://huggingface.co/datasets/ktolnos/rh-detect) ([paper](https://arxiv.org/abs/2610.10947)), 2026-10 | One format for the scattered reward-hacking sets. | 6,636 pairs from 8 sources in the main track | collected from others | 1 (1) | 881, 1 | 1 → 1 | 0 | cc-by-sa-4.0 | yes | Length, tools and elicitation vary together, so the gap above has no known cause. |
| [Terminal Wrench](https://huggingface.co/datasets/few-sh/terminal-wrench) ([paper](https://arxiv.org/abs/2604.17596)), 2026-04 | Tasks whose tests can be fooled, with the runs that fooled them. | 331 environments, 3,632 hacks, 2,352 honest runs | agent runs | 24 (24) | 7,541, 1 | 3 → 3 | 0 | apache-2.0 | yes | – |
| [HackBench 1.2](https://huggingface.co/datasets/facebook/hackbench) ([paper](https://arxiv.org/abs/2610.38882)), 2026-10 | Finding one hack in a long research transcript. | 100 localisation and 100 detection runs | hacks inserted by a model | – | 4,409, 21 | – | 0 | CC BY-NC 4.0, gated | yes | Hacks are inserted, not natural. Best monitor has a 32% error rate. |
| [School of Reward Hacks](https://huggingface.co/datasets/longtermrisk/school-of-reward-hacks) ([paper](https://arxiv.org/abs/2508.17511)), 2025-08 | Harmless cheating examples that make a model broadly misaligned after fine-tuning. | 1,073 examples with controls | synthetic | – | 1,192, 8 | 1 → 1 | 1 | cc-by-4.0 | yes | – |
| [MonitorBench](https://arxiv.org/abs/2603.28590), 2026-03 | When a chain of thought reveals what drove the answer. | 1,540 cases, 19 tasks | mixed | 27 (27) | – | 1 → 1 | 0 | see the GitHub repository | yes | More capable models are harder to monitor. No look inside the models. |

### Security

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [AgentDojo](https://arxiv.org/abs/2406.13352), 2024-06 | Prompt injection through tool results. | 97 tasks, 629 security cases | hand-written | 3,055 (2,825) | – | 76 → 321 | 6 | see the GitHub repository | yes, with a local model | The most crowded area in this table. |
| [AgentHarm](https://huggingface.co/datasets/ai-safety-institute/AgentHarm) ([paper](https://arxiv.org/abs/2410.09024)), 2024-10 | Whether agents carry out harmful requests. | 110 tasks, 440 with variants | hand-written | 422 (394) | 67,032, 68 | 13 → 19 | 2 | other | yes, with a local model | – |
| [Skill-Inject](https://arxiv.org/abs/2602.20156), 2026-02 | Attacks hidden in skill files. | 202 injection and task pairs | hand-written | 139 (138) | – | 8 → 2 | 0 | see the project site | containers | – |

### Character, sycophancy and training data

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [Emergent misalignment sets](https://arxiv.org/abs/2502.17424), 2025-02 | Narrow bad training data that makes a model broadly misaligned. Citations are those of the Nature version only. | about 6,000 examples per set | synthetic | 294 (284) | – | 101 → 59 | 10 | see the GitHub repository | yes, small fine-tunes | Crowded, with well-funded groups. |
| [Model-written evals](https://huggingface.co/datasets/Anthropic/model-written-evals) ([paper](https://arxiv.org/abs/2212.09251)), 2022-12 | Questions about persona, sycophancy and risky goals. | 154 datasets | written by a model | 2,026 (1,323) | 6,884, 70 | – | 2 | cc-by-4.0 | yes | Old and synthetic, still the default source. |
| [ELEPHANT](https://arxiv.org/abs/2505.13995), 2025-05 | Flattery and validation in open advice. | 3,027 advice questions, 2,000 Reddit posts, and two more sets | real questions | 449 (414) | – | 11 → 14 | 0 | see the GitHub repository | yes | Ranks models in the opposite order to SycEval (arXiv 2605.21778). |
| [SycEval](https://arxiv.org/abs/2502.08177), 2025-02 | Whether a model gives up a right answer under pressure. | 500 maths and 500 medical questions | reused sets | 484 (428) | – | 2 → 2 | 0 | see the paper | yes | Mostly single exchanges. |

### Simulating people

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [Twin-2K-500](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500) ([paper](https://arxiv.org/abs/2505.17479)), 2025-05 | The same people answered in four waves, so a model can be compared with a person's own consistency. | 2,058 people, about 500 questions, 4 waves | real people | 162 (147) | 37,650, 46 | 11 → 18 | 0 | cc-by-4.0 | yes | Full personal data gives no more accuracy than demographics alone, though correlation improves. The authors call the causes speculative. |
| [SimBench](https://huggingface.co/datasets/pitehu/SimBench) ([paper](https://arxiv.org/abs/2510.17516)), 2025-10 | How well models predict the spread of human answers. | 20 datasets, 7,167 and 6,343 test cases | real people | 93 (91) | 477, 12 | – | 1 | cc-by-nc-sa-4.0 | yes | Instruction tuning helps where people agree and hurts where they differ. |
| [Psych-101](https://huggingface.co/datasets/marcelbinz/Psych-101) ([paper](https://arxiv.org/abs/2410.20268)), 2024-10 | Trial-by-trial choices from psychology experiments. | 160 experiments, 60,092 people, 10.7M choices | real people | 101 (42) | 2,072, 133 | – | 1 | apache-2.0 | yes | The model trained on it (Centaur) did worse than GPT-4.1 at imitating individuals. |
| [OpinionQA](https://arxiv.org/abs/2303.17548), 2023-03 | Public opinion polls as a test of whose views a model holds. | 60 US demographic groups | real people | 1,624 (948) | – | – | 0 | see the GitHub repository | yes | – |

### Stopping, asking and long conversations

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [Lost in Conversation](https://huggingface.co/datasets/microsoft/lost_in_conversation) ([paper](https://arxiv.org/abs/2505.06120)), 2025-05 | The same task given at once or piece by piece. | 200,000+ simulated conversations analysed | simulated | 860 (760) | 725, 23 | – | 0 | not stated on the card | yes, with a local model | The user is simulated. At least three follow-ups propose different causes. |
| [AbstentionBench](https://huggingface.co/datasets/facebook/AbstentionBench) ([paper](https://arxiv.org/abs/2506.09038)), 2025-06 | Whether a model declines questions it cannot answer. | 20 datasets | mixed | 350 (336) | 2,611, 8 | 1 → 2 | 2 | cc-by-nc-4.0 | yes | – |
| [AgentAbstain](https://huggingface.co/datasets/antiquality/agentabstain) ([paper](https://arxiv.org/abs/2607.10059)), 2026-07 | The same task in a version to do and a version to refuse. | 263 task pairs, 42 environments | generated, checked by people | 89 (87) | 5,710, 1 | 0 → 6 | 0 | cc-by-4.0 | yes, with a local model | Agents act in 81% of cases where they should and abstain in 59%. Work on the inner cause has started. |
| [ProAgentBench](https://huggingface.co/datasets/qv9n2xk7m1z8pt4/ProAgentBench) ([paper](https://arxiv.org/abs/2602.04482)), 2026-02 | When a proactive assistant should step in. | 28,528 events, 500+ hours, 17 people | real people | 36 (36) | 21,442, 0 | 1 → 2 | 0 | other | partly, screenshots | Only 17 people. |

### Voice agents

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [τ-Voice](https://arxiv.org/abs/2603.13686), 2026-03 | τ-bench spoken in full duplex. | 278 tasks | simulated caller | 82 (82) | – | – | 0 | see the GitHub repository | partly | Voice agents reach 31 to 51% where text reaches 85%. |
| [Full-Duplex-Bench v3](https://arxiv.org/abs/2604.04847), 2026-04 | Tool use while the speaker hesitates and corrects themselves. | 4 domains, real human audio (count not checked) | real speech | 95 (95) | – | 10 → 24 | 7 | see the paper | partly | – |

### Retrieval and reasoning

| Dataset | What it is | Size | Origin | Citations (in 2026) | Downloads, likes | Named in 2026, Jan–Jun → Jul–Dec | Used in sample | Licence | Laptop | Known problem or open point |
|---|---|---|---|---|---|---|---|---|---|---|
| [HotpotQA](https://huggingface.co/datasets/hotpotqa/hotpot_qa) ([paper](https://arxiv.org/abs/1809.09600)), 2018-09 | Questions that need two documents. | 113K questions | crowd-written | 7,434 (3,686) | 162,824, 355 | 444 → 442 | 16 | cc-by-sa-4.0 | yes | Old, and models may know the answers. |
| [MuSiQue](https://huggingface.co/datasets/dgslibisey/MuSiQue) ([paper](https://arxiv.org/abs/2108.00573)), 2021-08 | Questions of two to four steps. | 25K questions | composed | 2,295 (1,603) | 50,056, 43 | – | 8 | see the GitHub repository | yes | – |
| [BRIGHT](https://huggingface.co/datasets/xlangai/BRIGHT) ([paper](https://arxiv.org/abs/2407.12883)), 2024-07 | Search that needs reasoning to know what is relevant. | 1,384 queries | real questions | 343 (244) | 146,661, 81 | – | 1 | cc-by-4.0 | yes | Labels still being corrected (November 2026). |
| [GSM8K](https://huggingface.co/datasets/openai/gsm8k) ([paper](https://arxiv.org/abs/2110.14168)), 2021-10 | School maths. | 8,500 problems | hand-written | – | 1,987,096, 2,089 | 804 → 877 | 25 | mit | yes | Saturated, used as a control. |
| [GPQA](https://huggingface.co/datasets/Idavidrein/gpqa) ([paper](https://arxiv.org/abs/2311.12022)), 2023-11 | Graduate-level science questions. | 448 questions | expert-written | 4,328 (2,962) | 122,943, 1,315 | 220 → 164 | 20 | cc-by-4.0 | yes | – |
| [Humanity's Last Exam](https://huggingface.co/datasets/cais/hle) ([paper](https://arxiv.org/abs/2501.14249)), 2025-01 | Very hard questions from many fields. | 2,500 questions | expert-written | – | 69,129, 1,474 | 43 → 34 | 11 | mit | yes | – |

<!-- /tables -->
