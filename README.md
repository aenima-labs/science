# Ænima Labs science

Experiments of [Ænima Labs](https://aenimalabs.com), each with its data, code,
results and paper, so that anyone can check and rerun them.

| Experiment | Question | Status of the paper |
|---|---|---|
| [Stale but on Time](experiments/stale-but-on-time/) | What does it cost a voice agent to never wait for slow memory recall? | Draft; the spoken experiment of [its design](experiments/stale-but-on-time/design/spoken-experiment.md) is being built |
| [Search ablation](experiments/search-ablation/) | Which parts of a memory search earn their place, for Kodama and similar tools? | Engineering evaluation; revised 30 December to run on LoCoMo and LongMemEval-S first, nothing has run ([design](experiments/search-ablation/design/search-ablation.md)) |
| [Persona steering](experiments/persona-steering/) | Can persona vectors and adapters keep Kodama itself while it portrays a donor whose personality changes across a life? | Design approved; phase 1 runs locally ([design](experiments/persona-steering/DESIGN.md)) |
| [Decision readout](experiments/decision-readout/) | Can an unchanged local model give usable decision probabilities? | Engineering trial, no paper; two rounds run: 2.5 times faster than a written answer for one question, slower for twenty; not usable for a personality questionnaire |
| [Local fine-tuning](experiments/local-finetuning/) | Can we fine-tune local models, quantized ones included? | Feasibility note with one small trial |
| [Personality axis](experiments/personality-axis/) | Does a personality axis track what a model does when nobody instructs it? | Plan for review; nothing has run ([question](experiments/personality-axis/QUESTION.md)) |

[Datasets that recent LLM and agent research is built on](surveys/datasets/): a survey of 66 datasets, for choosing
the next question.

## Layout

| Path | What it is |
|---|---|
| `experiments/<name>/` | One experiment: its own `pyproject.toml` and `uv.lock`, code, results, paper and README with the steps to reproduce it |
| `surveys/<name>/` | A survey of the field, with its data and the script that refreshes it |

Experiments run on [Circumstances](https://github.com/aenima-labs/circumstances),
the open framework for testing agents in situations, pinned by commit in each
experiment's `pyproject.toml`. Large data lives outside git and is fetched by
each experiment's own tasks.

## Rules for every experiment

- **Design before data.** The design, with its hypotheses and what would count as
  support, is committed before the first trial. Later changes are dated in it.
- **Local models only.** Subjects, judges, simulated listeners and data writers run on
  our own machine. No hosted model and no rented compute.
- **Everything in the repository.** Plans, designs, run books and reports live here,
  not in links to documents elsewhere.
- **Negative results are results.** They are reported in the same detail as positive
  ones.

## Reproduce an experiment

```bash
cd experiments/<name>
uv sync
uv run inv --list
```

## Licence

Code, packs and results: Apache-2.0 ([LICENSE](LICENSE)), unless an experiment
says otherwise for a file it includes.
