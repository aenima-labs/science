"""Checks added after seeing the trial's results; exploratory. Run ``readout.py fetch`` first.

    uv run python src/posthoc.py
"""

import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean, median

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

    cascade(items)


def cascade(items: list[dict]) -> None:
    """Take the letter when the model is sure, and let it think when it is not.

    Confidence comes from the first round's readings of the same questions; answers and
    times come from the second round.
    """
    sure = r.read_decisions(TRIAL / "gemma4-e4b.jsonl", items)
    arms: dict[str, dict[str, dict]] = {}
    for line in Path("results/second-round/speed-gemma4-e4b.jsonl").read_text().splitlines():
        row = json.loads(line)
        arms.setdefault(row["arm"], {})[row["id"]] = row
    print("Gemma, one letter first, thinking only below a confidence:")
    for limit in (0, 0.9, 0.99, 0.999, 2):
        right, seconds, thought = [], [], 0
        for item in items:
            key, used = item["id"], arms["letter"][item["id"]]
            spent = used["seconds"]
            if max(sure[key]["raw"].values()) < limit:
                used, thought = arms["written, thinking"][key], thought + 1
                spent += used["seconds"]
            right.append(used["right"])
            seconds.append(spent)
        print(f"- below {limit}: thinks {thought} of {len(items)} times, {mean(right):.3f} right, "
              f"{mean(seconds):.2f} s on average, median {median(seconds):.2f} s")


if __name__ == "__main__":
    main()
