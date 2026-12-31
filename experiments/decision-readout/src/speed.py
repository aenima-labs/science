"""How much faster is a decision readout than a normal model call? (README, "Second round")

    uv run python src/speed.py one --model gemma4:e4b --out runs/speed-gemma4-e4b.jsonl
    uv run python src/speed.py one --model nimble --trained --out runs/speed-nimble.jsonl
    uv run python src/speed.py many --model gemma4:e4b --out runs/many-gemma4-e4b.jsonl
    uv run python src/speed.py many --model nimble --trained --out runs/many-nimble.jsonl
    uv run python src/speed.py report runs/speed-*.jsonl runs/many-*.jsonl

Every timed call starts with a text the server has not seen (a random case number comes
first), so that no arm gains from another arm's cached prompt.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, quantiles

import readout as r

SIZES = (1, 5, 20)
# Yes/no questions that fit any text. Only the time is used, not the answers.
QUESTIONS = [
    "Does the text mention a person?", "Does the text mention a date?", "Does the text mention money?",
    "Is something requested in the text?", "Does the text describe a problem?", "Is the text written politely?",
    "Does the text contain a rule?", "Does the text mention a deadline?", "Is a company named in the text?",
    "Does the text contain a number?", "Is anyone described as angry?", "Does the text ask a question?",
    "Is a place mentioned in the text?", "Does the text describe an exception?", "Is something refused in the text?",
    "Does the text mention a document?", "Is a product mentioned in the text?", "Does the text mention an error?",
    "Is the text about a customer?", "Does the text mention time of day?",
]


def text_of(item: dict) -> str:
    state = item["state"]
    return state if isinstance(state, str) else json.dumps(state, ensure_ascii=False, indent=1)


def fresh(text: str) -> str:
    return f"Case {random.SystemRandom().randrange(10**9):09d}\n{text}"


def chat(model: str, prompt: str, think: bool, limit: int) -> dict:
    """A normal call: the model writes its answer as text."""
    started = time.monotonic()
    reply = r.post("/api/chat", {
        "model": model, "messages": [{"role": "user", "content": prompt}], "stream": False,
        "think": think, "keep_alive": "10m",
        "options": {"temperature": 0, "num_predict": limit, "num_ctx": 8192},
    })
    return {"seconds": time.monotonic() - started, "text": reply["message"]["content"],
            "written": reply.get("eval_count"), "tokens": reply.get("prompt_eval_count"),
            "stopped": reply.get("done_reason")}


def json_answer(text: str) -> dict:
    """The last JSON object in a reply, or an empty one."""
    for found in reversed(re.findall(r"\{[^{}]*\}", text, re.DOTALL)):
        try:
            return json.loads(found)
        except json.JSONDecodeError:
            continue
    return {}


def json_prompt(item: dict) -> str:
    listed = "\n".join(f"- {shown}" for _, shown in r.options(item))
    keys = ", ".join(json.dumps(label) for label, _ in r.options(item))
    if item["question"]["type"] == "score":
        listed = "\n".join(f"- {label}: {shown}" for label, shown in r.options(item))
    return (f"Text:\n{text_of(item)}\n\nQuestion: {item['question']['instructions']}\n\n"
            f"Options:\n{listed}\n\nReply with JSON only, no explanation: "
            f'{{"answer": one of {keys}, "confidence": a number from 0 to 1}}')


def by_letter(model: str, item: dict, all_orders: bool) -> dict:
    labels = [label for label, _ in r.options(item)]
    wanted = r.rotations(labels) if all_orders else [labels]
    calls = [r.ask(model, r.decision_prompt(item, order), len(order)) for order in wanted]
    p = r.average([dict(zip(order, call["p"])) for order, call in zip(wanted, calls)])
    return {"answer": r.pick(p), "seconds": sum(c["seconds"] for c in calls), "tokens": calls[0]["tokens"]}


def by_json(model: str, item: dict, think: bool) -> dict:
    row = chat(model, json_prompt(item), think, 4096 if think else 100)
    row["answer"] = str(json_answer(row["text"]).get("answer", "")).strip()
    row["text"] = row["text"][-300:]
    return row


def by_trained(model: str, item: dict) -> dict:
    labels = [label for label, _ in r.options(item)]
    row = r.trained(model, item, labels)
    return {"answer": r.pick(dict(zip(labels, row["p"]))), "seconds": row["seconds"], "tokens": row["tokens"]}


def one(model: str, out: Path, is_trained: bool, limit: int | None) -> None:
    arms = ({"trained": lambda i: by_trained(model, i)} if is_trained else {
        "letter": lambda i: by_letter(model, i, False),
        "letter, all orders": lambda i: by_letter(model, i, True),
        "written": lambda i: by_json(model, i, False),
        "written, thinking": lambda i: by_json(model, i, True),
    })
    warm_up(model, is_trained)

    def jobs():
        items = r.load()
        random.Random(1).shuffle(items)
        for item in items[:limit]:
            names = list(arms)
            random.Random(item["id"]).shuffle(names)
            for name in names:
                def job(item=item, name=name):
                    case = item | {"state": fresh(text_of(item))}
                    row = arms[name](case)
                    return {"kind": "one", "arm": name, "id": item["id"], "tier": item["tier"],
                            "right": row["answer"] == item["expected"]} | row
                yield f"{item['id']}|{name}", job
    r.append(out, jobs())


def many(model: str, out: Path, is_trained: bool, limit: int | None) -> None:
    warm_up(model, is_trained)

    def letters(state: str, questions: list[str]) -> float:
        total = 0.0
        for question in questions:
            item = {"state": state, "question": {"type": "noul", "instructions": question}}
            total += r.ask(model, r.decision_prompt(item, ["yes", "no"]), 2)["seconds"]
        return total

    def written(state: str, questions: list[str]) -> float:
        listed = "\n".join(f"q{n}: {q}" for n, q in enumerate(questions, 1))
        row = chat(model, f"Text:\n{state}\n\nQuestions:\n{listed}\n\nReply with JSON only, no explanation, "
                          'one key per question, each "yes" or "no".', False, 400)
        if len(json_answer(row["text"])) != len(questions):
            raise ValueError(f"incomplete answer: {row['text'][-200:]}")
        return row["seconds"]

    def endpoint(state: str, questions: list[str]) -> float:
        started = time.monotonic()
        r.post("/v1/systemone", {"model": model, "state": state, "questions": {
            f"q{n}": {"type": "noul", "instructions": q} for n, q in enumerate(questions, 1)}})
        return time.monotonic() - started

    arms = {"trained": endpoint} if is_trained else {"letter": letters, "written": written}

    def jobs():
        # Twenty texts spread evenly over the range of lengths.
        items = sorted(r.load(), key=lambda i: (len(text_of(i)), i["id"]))
        items = [items[round(n * (len(items) - 1) / 19)] for n in range(20)][:limit]
        for item in items:
            for size in SIZES:
                for name, run in arms.items():
                    def job(item=item, size=size, name=name, run=run):
                        seconds = run(fresh(text_of(item)), QUESTIONS[:size])
                        return {"kind": "many", "arm": name, "id": item["id"], "size": size, "seconds": seconds}
                    yield f"{item['id']}|{size}|{name}", job
    r.append(out, jobs())


def warm_up(model: str, is_trained: bool) -> None:
    """Load the model before anything is timed."""
    item = {"state": "The door is open.", "question": {"type": "noul", "instructions": "Is the door open?"}}
    for _ in range(2):
        by_trained(model, item) if is_trained else by_letter(model, item, False)


def report(paths: list[Path]) -> str:
    rows = [(p.stem.split("-", 1)[1], json.loads(line)) for p in paths for line in p.read_text().splitlines()]
    errors = [row for _, row in rows if "error" in row]
    single, several = defaultdict(list), defaultdict(list)
    for model, row in rows:
        if row.get("kind") == "one":
            single[model, row["arm"]].append(row)
        elif row.get("kind") == "many":
            several[model, row["arm"]].append(row)
    lines = ["| Way of asking | Items | Right | Median time | 95th percentile | easy | original | hard | Tokens written |",
             "|---|---|---|---|---|---|---|---|---|"]
    for (model, arm), found in single.items():
        times = [x["seconds"] for x in found]
        tiers = [median([x["seconds"] for x in found if x["tier"] == t] or [0]) for t in ("easy", "original", "hard")]
        words = [x["written"] for x in found if x.get("written")]
        lines.append(f"| {model}, {arm} | {len(found)} | {mean(x['right'] for x in found):.3f} | {median(times):.2f} s | "
                     f"{quantiles(times, n=20)[-1]:.2f} s | " + " | ".join(f"{t:.2f} s" for t in tiers)
                     + f" | {median(words) if words else 0:.0f} |")
    lines += ["", "Paired: how many times faster (median over items), and difference in accuracy", ""]
    names = list(single)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            left, right = ({x["id"]: x for x in single[k]} for k in (a, b))
            shared = [k for k in left if k in right]
            if not shared:
                continue
            ratio = median(right[k]["seconds"] / left[k]["seconds"] for k in shared)
            d, low, high = r.difference([left[k]["right"] for k in shared], [right[k]["right"] for k in shared])
            lines.append(f"- {', '.join(a)} against {', '.join(b)}: {ratio:.1f} times; {d:+.3f} [{low:+.3f}, {high:+.3f}]")
    if several:
        lines += ["", "| Many questions about one text | " + " | ".join(f"{n}" for n in SIZES) + " |", "|---" * 4 + "|"]
        for (model, arm), found in several.items():
            cells = [median([x["seconds"] for x in found if x["size"] == n] or [0]) for n in SIZES]
            lines.append(f"| {model}, {arm} | " + " | ".join(f"{c:.2f} s" for c in cells) + " |")
    cut = sum(x.get("stopped") == "length" for f in single.values() for x in f)
    lines += ["", f"Failed calls: {len(errors)}. Replies cut at the token limit: {cut}."]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("one", "many"):
        p = sub.add_parser(name)
        p.add_argument("--model", required=True)
        p.add_argument("--trained", action="store_true")
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--limit", type=int)
    p = sub.add_parser("report")
    p.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    if args.command == "report":
        print(report(args.files))
    else:
        (one if args.command == "one" else many)(args.model, args.out, args.trained, args.limit)


if __name__ == "__main__":
    main()
