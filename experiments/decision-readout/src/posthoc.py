"""Checks added after seeing the trial's results; exploratory. Run ``readout.py fetch`` first.

    uv run python src/posthoc.py
"""

import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

import readout as r

TRIAL = Path("results/trial")


def soften(p: dict[str, float], t: float) -> dict[str, float]:
    raw = {k: max(v, 1e-12) ** (1 / t) for k, v in p.items()}
    return {k: v / sum(raw.values()) for k, v in raw.items()}


def fit(probabilities: list[dict[str, float]], gold: list[str]) -> float:
    """The temperature with the lowest log loss."""
    return min((x / 10 for x in range(5, 201)), key=lambda t: -mean(
        math.log(max(soften(p, t)[g], 1e-12)) for p, g in zip(probabilities, gold, strict=True)))


def main() -> None:
    items = r.load()
    gold = [i["expected"] for i in items]
    print("Temperature fitted on one half of the items, applied to the other:")
    for model in ("gemma4-e4b", "qwen3-8b", "nimble"):
        found = r.read_decisions(TRIAL / f"{model}.jsonl", items)
        for reading in ("raw", "averaged"):
            if model == "nimble" and reading == "averaged":
                continue
            p = [found[i["id"]][reading] for i in items]
            new, temperatures = list(p), []
            for half in (0, 1):
                t = fit(p[1 - half::2], gold[1 - half::2])
                temperatures.append(t)
                new[half::2] = [soften(q, t) for q in p[half::2]]
            def error(ps):
                return r.ece([(max(q.values()), r.pick(q) == g) for q, g in zip(ps, gold, strict=True)])
            sure = [r.pick(q) == g for q, g in zip(p, gold, strict=True) if max(q.values()) >= 0.9]
            print(f"- {model} {reading}: temperatures {temperatures}, ECE {error(p):.3f} -> {error(new):.3f}; "
                  f"before it, {len(sure)} answers at 0.9 or more, {mean(sure):.3f} of them right")
    print("Questionnaire answers by most likely level, 1 to 5:")
    for model in ("gemma4-e4b", "qwen3-8b"):
        rows = [json.loads(line) for line in (TRIAL / f"persona-{model}.jsonl").read_text().splitlines()]
        for wording in r.WORDINGS:
            levels = Counter()
            for row in (x for x in rows if x["wording"] == wording):
                p = row["p"] if row["order"] == "up" else row["p"][::-1]
                levels[p.index(max(p)) + 1] += 1
            low = sum(x["mass"] < 0.5 for x in rows if x["wording"] == wording)
            print(f"- {model}, {wording}: {dict(sorted(levels.items()))}; letters under half the probability: {low}")


if __name__ == "__main__":
    main()
