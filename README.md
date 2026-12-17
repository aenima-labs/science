# Ænima Labs science

Experiments and papers of Ænima Labs, mostly about Kodama: a voice companion that knows
a person's stories (the donor's) and speaks about them, never as them, to the people
who come after. Each experiment is a self-contained folder with its own design,
code, data, results and `pyproject.toml`. Run its commands from inside its folder.

| Experiment | Question | State |
|---|---|---|
| [`experiments/stale-but-on-time`](experiments/stale-but-on-time) | What does never waiting for memory recall cost a real-time conversational agent? | Paper drafted (TMLR); a spoken follow-up is designed |
| [`experiments/persona-steering`](experiments/persona-steering) | Can persona vectors and LoRA keep Kodama's own personality stable, while it portrays a donor whose personality changes over a life? | Designed; phase 1 runs locally |

## Rules for every experiment

- **Design before data.** The design, with its hypotheses and what would count as
  support, is committed before the first trial. Later changes are dated in it.
- **Local models only.** Subjects, judges, simulated listeners and data writers run on
  our own machine. No hosted model and no rented compute.
- **Everything in the repository.** Plans, designs, run books and reports live here,
  not in links to documents elsewhere.
- **Negative results are results.** They are reported in the same detail as positive
  ones.
- Evaluations run on [Circumstances](https://github.com/aenima-labs/circumstances) where
  it fits, and missing framework parts are built there.

Work is tracked on the [Ænima Labs board](https://github.com/orgs/aenima-labs/projects/1).
