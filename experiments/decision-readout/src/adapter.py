"""A small adapter trained for decisions, served beside its 4-bit base model (README, "Second round").

    uv run --group adapter python src/adapter.py data --out runs/data
    uv run --group adapter mlx_lm.lora -c lora.yaml --model $M --train --data runs/data --adapter-path runs/adapter
    uv run --group adapter mlx_lm.server --model $M [--adapter-path runs/adapter] --port 8080
    uv run python src/adapter.py measure --out runs/adapter-base.jsonl        # and runs/adapter-tuned.jsonl
    uv run python src/adapter.py switch --model $M --adapter runs/adapter
    uv run python src/adapter.py report runs/adapter-base.jsonl runs/adapter-tuned.jsonl
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

import readout as r

SERVER = "http://127.0.0.1:8080"
REVISION = "1f659f4ed048febea6b5db8c6f34418d8e38e527"
SOURCE = f"https://huggingface.co/datasets/LocalLLaMA/typed-decisions/resolve/{REVISION}/all/"
FILES = {
    "train": "46a58d63edfd86e23229c78afe8b72307bb4ca9fb0e8df180cabb3c67ec9dcd5",
    "test": "4f294f218ea1da27f3efef936359389c62ea4d3973a41457732990f1d31b647c",
}
QUESTIONS = Path("runs/typed-test.jsonl")


def gold_of(question: dict, gold: dict) -> dict[str, float]:
    """The teacher's probability for each of our labels."""
    if question["type"] == "noul":
        yes = next(gold[k] for k in ("noul", "probability_true", "probability") if k in gold)
        return {"yes": yes, "no": 1 - yes}
    labels = [label for label, _ in r.options({"question": question})]
    found = {str(k): v for k, v in gold["probabilities"].items()}
    if set(found) != set(labels):
        raise SystemExit(f"labels {labels} do not match the gold answer {gold}")
    return {label: found[label] for label in labels}


def cases(split: str) -> list[dict]:
    """One item per question, in the shape readout.py uses."""
    import pyarrow.parquet as pq

    path = Path(f"runs/typed-{split}.parquet")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(SOURCE + f"{split}-00000-of-00001.parquet", timeout=120) as reply:
            path.write_bytes(reply.read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != FILES[split]:
        raise SystemExit(f"{path} does not match its checksum")
    items = []
    for n, row in enumerate(pq.read_table(path).to_pylist()):
        state, questions, gold = (json.loads(row[k]) for k in ("state", "questions", "gold"))
        for name, question in questions.items():
            p = gold_of(question, gold[name])
            items.append({"id": f"{split}-{n}-{name}", "case": n, "tier": "typed", "state": state,
                          "question": question, "gold": p, "expected": r.pick(p)})
    return items


def training_row(item: dict, rng: random.Random) -> dict:
    """Shuffled options, and a letter drawn from the teacher's probabilities: a model that
    fits such letters learns the probabilities, not only the winner."""
    order = [label for label, _ in r.options(item)]
    rng.shuffle(order)
    label = rng.choices(order, [item["gold"][k] for k in order])[0]
    return {"messages": [{"role": "user", "content": r.decision_prompt(item, order)},
                         {"role": "assistant", "content": r.LETTERS[order.index(label)]}]}


def data(out: Path, count: int) -> None:
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(1)
    by_case = defaultdict(list)
    for item in cases("train"):
        by_case[item["case"]].append(item)
    chosen = [rng.choice(by_case[n]) for n in rng.sample(sorted(by_case), count + 40)]
    rows = [training_row(item, rng) for item in chosen]
    for name, part in (("train", rows[40:]), ("valid", rows[:40])):
        (out / f"{name}.jsonl").write_text("".join(json.dumps(x) + "\n" for x in part))
    test = cases("test")
    keep = set(random.Random(2).sample(sorted({i["case"] for i in test}), 100))
    test = [i for i in test if i["case"] in keep]
    QUESTIONS.write_text("".join(json.dumps(i) + "\n" for i in test))
    print(f"{len(rows) - 40} training rows, {len(test)} test questions about {len(keep)} cases")
    print(rows[0]["messages"][0]["content"][-700:], "->", rows[0]["messages"][1]["content"])


def ask(prompt: str, count: int, **extra) -> dict:
    body = {"messages": [{"role": "user", "content": prompt}], "temperature": 0, "max_tokens": 1,
            "logprobs": True, "top_logprobs": 10} | extra
    request = urllib.request.Request(SERVER + "/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    started = time.monotonic()
    with urllib.request.urlopen(request, timeout=600) as reply:
        found = json.load(reply)
    seconds = time.monotonic() - started
    top = [{"token": t["token"].lstrip("Ġ▁"), "logprob": t["logprob"]}
           for t in found["choices"][0]["logprobs"]["content"][0]["top_logprobs"]]
    p, mass, missing = r.letter_probabilities(top, count)
    return {"p": p, "mass": mass, "missing": missing, "seconds": seconds}


def test_items() -> list[dict]:
    return r.load() + [json.loads(line) for line in QUESTIONS.read_text().splitlines()]


def measure(out: Path, limit: int | None) -> None:
    items = test_items()
    if limit:
        items = items[:: len(items) // limit][:limit]

    def jobs():
        for item in items:
            for order in r.rotations([label for label, _ in r.options(item)]):
                def job(item=item, order=order):
                    return {"id": item["id"], "order": order} | ask(r.decision_prompt(item, order), len(order))
                yield f"{item['id']}|{'>'.join(order)}", job
    r.append(out, jobs())


def switch(model: str, adapter: str) -> None:
    """One server, one base model: how long does turning the adapter on and off take?"""
    prompt = r.decision_prompt({"state": "The door is open.", "question": {
        "type": "noul", "instructions": "Is the door open?"}}, ["yes", "no"])
    times = defaultdict(list)
    for n in range(12):
        extra = {"model": model} | ({"adapters": adapter} if n // 2 % 2 else {})
        kind = "after a switch" if n % 2 == 0 else "without a switch"
        times[kind].append(ask(prompt, 2, **extra)["seconds"])
    for kind, found in times.items():
        print(f"{kind}: median {median(found[1:]):.2f} s of {len(found) - 1}")


def report(paths: list[Path]) -> str:
    items = test_items()
    sets = {"trained kind (typed-decisions)": [i for i in items if i["tier"] == "typed"],
            "other kinds (JevBench)": [i for i in items if i["tier"] != "typed"]}
    lines = ["| Questions | Model | Reading | Items | Right | ECE | Brier |", "|---|---|---|---|---|---|---|"]
    paired = ["", "Paired differences in accuracy, second file minus first (95% interval):", ""]
    for name, chosen in sets.items():
        gold = {i["id"]: i["expected"] for i in chosen}
        hits = {}
        for path in paths:
            found = r.read_decisions(path, chosen)
            for reading in ("raw", "averaged"):
                p = {k: v[reading] for k, v in found.items() if v and reading in v}
                right = hits[path, reading] = {k: k in p and r.pick(p[k]) == gold[k] for k in found}
                lines.append(f"| {name} | {path.stem} | {reading} | {len(p)}/{len(found)} | {mean(right.values()):.3f} | "
                             f"{r.ece([(max(v.values()), r.pick(v) == gold[k]) for k, v in p.items()]):.3f} | "
                             f"{mean(r.brier(v, gold[k]) for k, v in p.items()):.3f} |")
        if len(paths) == 2:
            for reading in ("raw", "averaged"):
                a, b = hits[paths[1], reading], hits[paths[0], reading]
                shared = [k for k in a if k in b]
                d, low, high = r.difference([a[k] for k in shared], [b[k] for k in shared])
                paired.append(f"- {name}, {reading}: {d:+.3f} [{low:+.3f}, {high:+.3f}]")
    calls = []
    for path in paths:
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        good = [x for x in rows if "p" in x]
        calls.append(f"- {path.stem}: {len(rows)} calls, {len(rows) - len(good)} errors, median "
                     f"{median(x['seconds'] for x in good):.2f} s, mean mass on the letters {mean(x['mass'] for x in good):.3f}")
    return "\n".join(lines + paired + [""] + calls)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("data")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--count", type=int, default=800)
    p = sub.add_parser("measure")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--limit", type=int)
    p = sub.add_parser("switch")
    p.add_argument("--model", required=True)
    p.add_argument("--adapter", required=True)
    p = sub.add_parser("report")
    p.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    if args.command == "data":
        data(args.out, args.count)
    elif args.command == "measure":
        measure(args.out, args.limit)
    elif args.command == "switch":
        switch(args.model, args.adapter)
    else:
        print(report(args.files))


if __name__ == "__main__":
    main()
