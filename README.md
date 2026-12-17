# Ænima Labs science

Experiments of [Ænima Labs](https://aenimalabs.com), each with its data, code,
results and paper, so that anyone can check and rerun them.

| Experiment | Question | Status of the paper |
|---|---|---|
| [Stale but on Time](experiments/stale-but-on-time/) | What does it cost a voice agent to never wait for slow memory recall? | Draft; the spoken experiment of [its design](experiments/stale-but-on-time/design/spoken-experiment.md) is being built |
| [Search ablation](experiments/search-ablation/) | Does each leg of Kodama's memory search earn its place? | Design drafted, not approved ([design](experiments/search-ablation/design/search-ablation.md)) |

## Layout

| Path | What it is |
|---|---|
| `experiments/<name>/` | One experiment: its own `pyproject.toml` and `uv.lock`, code, results, paper and README with the steps to reproduce it |

Experiments run on [Circumstances](https://github.com/aenima-labs/circumstances),
the open framework for testing agents in situations, pinned by commit in each
experiment's `pyproject.toml`. Large data lives outside git and is fetched by
each experiment's own tasks.

## Reproduce an experiment

```bash
cd experiments/<name>
uv sync
uv run inv --list
```

## Licence

Code, packs and results: Apache-2.0 ([LICENSE](LICENSE)), unless an experiment
says otherwise for a file it includes.
