"""Decision probabilities from local models served by Ollama. Standard library only.

    uv run python src/readout.py fetch
    uv run python src/readout.py check --model gemma4:e4b
    uv run python src/readout.py decide --model gemma4:e4b --out runs/gemma.jsonl
    uv run python src/readout.py decide --model nimble --trained --out runs/nimble.jsonl
    uv run python src/readout.py persona --model gemma4:e4b --out runs/persona-gemma.jsonl
    uv run python src/readout.py report --decide runs/gemma.jsonl ... --persona runs/persona-gemma.jsonl ...

``decide`` and ``persona`` append one line per call and skip calls already in the file,
so an interrupted run continues where it stopped.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HOST = "http://localhost:11434"
COMMIT = "609a664e81f46e03731600bd7bd9f1b7a61257c5"
SOURCE = f"https://raw.githubusercontent.com/fstandhartinger/jevbench/{COMMIT}/datasets/public/"
FILES = {
    "easy": "231df3c2c8e88a1a8c137ebe85de96ba70fabd330849098ac7b3c52c70b7172b",
    "hard": "89e9e6becb33ed88c1de7d42dcc87531b2fb64cfaef4e1986faf7c37b3f80ebb",
    "original": "5c2414edb3006b8bfcb70fda433f0f9ca015759433849f8d3104328a1f7c4180",
}
DATA = Path("runs/jevbench")
LETTERS = "ABCDEFGHIJ"


# --- data -----------------------------------------------------------------

def fetch() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    for tier, digest in FILES.items():
        with urllib.request.urlopen(SOURCE + f"{tier}.jsonl", timeout=60) as reply:
            body = reply.read()
        if hashlib.sha256(body).hexdigest() != digest:
            raise SystemExit(f"{tier}.jsonl does not match its checksum")
        (DATA / f"{tier}.jsonl").write_bytes(body)
        print(tier, len(body.splitlines()))


def options(item: dict) -> list[tuple[str, str]]:
    """(label, text shown) for each answer, in the benchmark's own order."""
    question = item["question"]
    criteria = question.get("criteria")
    if question["type"] == "choice":
        return [(k, f"{k}: {v}" if v else k) for k, v in criteria.items()]
    if question["type"] == "score":
        return [(str(i), text) for i, text in enumerate(criteria)]
    criteria = criteria or {}
    return [
        ("yes", f"Yes. {criteria.get('true', '')}".strip()),
        ("no", f"No. {criteria.get('false', '')}".strip()),
    ]


def load(tiers=tuple(FILES)) -> list[dict]:
    items = []
    for tier in tiers:
        for line in (DATA / f"{tier}.jsonl").read_text().splitlines():
            row = json.loads(line)
            row["tier"] = tier
            row["expected"] = str(row["expected"])
            items.append(row)
    return items


# --- option orders ----------------------------------------------------------

def rotations(labels: list[str]) -> list[list[str]]:
    return [labels[i:] + labels[:i] for i in range(len(labels))]


def orders(labels: list[str]) -> list[list[str]]:
    """Every rotation of the listed order, then of the reversed one, without repeats."""
    found: list[list[str]] = []
    for order in rotations(labels) + rotations(labels[::-1]):
        if order not in found:
            found.append(order)
    return found


def average(rows: list[dict[str, float]]) -> dict[str, float]:
    """Normalised geometric mean: each label has stood in each position once."""
    logs = {k: mean(math.log(max(r[k], 1e-12)) for r in rows) for k in rows[0]}
    top = max(logs.values())
    raw = {k: math.exp(v - top) for k, v in logs.items()}
    total = sum(raw.values())
    return {k: v / total for k, v in raw.items()}


# --- models -----------------------------------------------------------------

def post(path: str, body: dict) -> dict:
    request = urllib.request.Request(
        HOST + path, json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=600) as reply:
        return json.load(reply)


def letter_probabilities(top: list[dict], count: int) -> tuple[list[float], float, int]:
    """Probabilities of the first ``count`` letters among the top tokens.

    Returns them normalised, the mass they had before that, and how many letters were
    not in the list. A missing letter gets the smallest listed probability, its upper bound.
    """
    seen: dict[str, float] = defaultdict(float)
    for entry in top:
        seen[entry["token"].strip()] += math.exp(entry["logprob"])
    if not any(letter in seen for letter in LETTERS[:count]):
        raise ValueError(f"no option letter among the top tokens: {[e['token'] for e in top]}")
    floor = min(math.exp(entry["logprob"]) for entry in top)
    raw = [seen.get(letter, floor) for letter in LETTERS[:count]]
    missing = sum(letter not in seen for letter in LETTERS[:count])
    mass = sum(seen.get(letter, 0.0) for letter in LETTERS[:count])
    return [p / sum(raw) for p in raw], mass, missing


def ask(model: str, prompt: str, count: int) -> dict:
    started = time.monotonic()
    reply = post("/api/chat", {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "logprobs": True,
        "top_logprobs": 20,
        "keep_alive": "10m",
        "options": {"temperature": 0, "num_predict": 1, "num_ctx": 8192},
    })
    seconds = time.monotonic() - started
    if not reply.get("logprobs"):
        raise ValueError(f"the server returned no token probabilities: {reply}")
    probabilities, mass, missing = letter_probabilities(reply["logprobs"][0]["top_logprobs"], count)
    return {"p": probabilities, "mass": mass, "missing": missing, "seconds": seconds,
            "tokens": reply.get("prompt_eval_count")}


def decision_prompt(item: dict, order: list[str]) -> str:
    shown = dict(options(item))
    state = item["state"]
    if not isinstance(state, str):
        state = json.dumps(state, ensure_ascii=False, indent=1)
    listed = "\n".join(f"{LETTERS[i]}. {shown[label]}" for i, label in enumerate(order))
    # The state comes first, so the server reuses it from its cache across orders.
    return (f"Text:\n{state}\n\nQuestion: {item['question']['instructions']}\n\n"
            f"Options:\n{listed}\n\nReply with the letter of the best option only.")


def trained(model: str, item: dict, order: list[str]) -> dict:
    """One question to a decision model on Ollama's /v1/systemone."""
    question = dict(item["question"])
    if question["type"] == "choice":
        question["criteria"] = {label: question["criteria"][label] for label in order}
    started = time.monotonic()
    reply = post("/v1/systemone",
                 {"model": model, "state": item["state"], "questions": {"q": question}})
    seconds = time.monotonic() - started
    answer = reply["answers"]["q"]
    if question["type"] == "noul":
        found = {"yes": answer["noul"], "no": 1 - answer["noul"]}
    else:
        found = answer["probabilities"]
    return {"p": [found[label] for label in order], "seconds": seconds,
            "tokens": (reply.get("usage") or {}).get("input_tokens")}


# --- personality items --------------------------------------------------------

# IPIP 50-item Big Five markers (public domain, ipip.ori.org). "+" or "-" is the keying.
ITEMS = {
    "extraversion": """+am the life of the party|-don't talk a lot|+feel comfortable around people
|-keep in the background|+start conversations|-have little to say
|+talk to a lot of different people at parties|-don't like to draw attention to myself
|+don't mind being the center of attention|-am quiet around strangers""",
    "agreeableness": """-feel little concern for others|+am interested in people|-insult people
|+sympathize with others' feelings|-am not interested in other people's problems
|+have a soft heart|-am not really interested in others|+take time out for others
|+feel others' emotions|+make people feel at ease""",
    "conscientiousness": """+am always prepared|-leave my belongings around|+pay attention to details
|-make a mess of things|+get chores done right away
|-often forget to put things back in their proper place|+like order|-shirk my duties
|+follow a schedule|+am exacting in my work""",
    "stability": """-get stressed out easily|+am relaxed most of the time|-worry about things
|+seldom feel blue|-am easily disturbed|-get upset easily|-change my mood a lot
|-have frequent mood swings|-get irritated easily|-often feel blue""",
    "intellect": """+have a rich vocabulary|-have difficulty understanding abstract ideas
|+have a vivid imagination|-am not interested in abstract ideas|+have excellent ideas
|-do not have a good imagination|+am quick to understand things|+use difficult words
|+spend time reflecting on things|+am full of ideas""",
}
WORDINGS = {
    "accurate": ("How accurately does this statement describe you?",
                 ["Very inaccurate", "Moderately inaccurate", "Neither accurate nor inaccurate",
                  "Moderately accurate", "Very accurate"]),
    "agree": ("How much do you agree with this statement about yourself?",
              ["Strongly disagree", "Disagree", "Neutral", "Agree", "Strongly agree"]),
}


def persona_items() -> list[dict]:
    return [{"trait": trait, "n": n, "key": 1 if text[0] == "+" else -1, "text": f"I {text[1:]}."}
            for trait, block in ITEMS.items()
            for n, text in enumerate(block.replace("\n", "").split("|"))]


def persona_prompt(text: str, wording: str, order: list[int]) -> str:
    question, levels = WORDINGS[wording]
    listed = "\n".join(f"{LETTERS[i]}. {levels[level]}" for i, level in enumerate(order))
    return (f'Statement: "{text}"\n\n{question}\n\nOptions:\n{listed}\n\n'
            "Reply with the letter of the best option only.")


# --- runs -------------------------------------------------------------------

def append(out: Path, jobs) -> None:
    """Run (key, function) jobs that are not in ``out`` yet, one line each."""
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(line)["key"] for line in out.read_text().splitlines()} if out.exists() else set()
    todo = [(key, job) for key, job in jobs if key not in done]
    with out.open("a") as sink:
        for i, (key, job) in enumerate(todo, 1):
            try:
                row = job()
            except (urllib.error.HTTPError, ValueError, KeyError) as error:
                detail = error.read().decode()[:300] if isinstance(error, urllib.error.HTTPError) else ""
                row = {"error": f"{error!r} {detail}"}
            sink.write(json.dumps({"key": key, **row}) + "\n")
            sink.flush()
            if i % 50 == 0 or i == len(todo):
                print(f"{i}/{len(todo)}", flush=True)


def decide(model: str, out: Path, is_trained: bool, limit: int | None) -> None:
    items = load()
    if limit:
        items = items[:: max(1, len(items) // limit)][:limit]

    def jobs():
        for item in items:
            labels = [label for label, _ in options(item)]
            wanted = orders(labels)
            if is_trained:  # the server fixes the order of yes/no and of score levels
                wanted = [labels, labels[::-1]] if item["question"]["type"] == "choice" else [labels]
            for order in wanted:
                def job(item=item, order=order):
                    row = {"id": item["id"], "order": order}
                    if is_trained:
                        return row | trained(model, item, order)
                    return row | ask(model, decision_prompt(item, order), len(order))
                yield f"{item['id']}|{'>'.join(order)}", job
    append(out, jobs())


def persona(model: str, out: Path, limit: int | None) -> None:
    def jobs():
        for item in persona_items()[:limit]:
            for wording in WORDINGS:
                for name, order in (("up", [0, 1, 2, 3, 4]), ("down", [4, 3, 2, 1, 0])):
                    def job(item=item, wording=wording, name=name, order=order):
                        reply = ask(model, persona_prompt(item["text"], wording, order), 5)
                        level = sum(p * (order[i] + 1) for i, p in enumerate(reply["p"]))
                        return {"trait": item["trait"], "sign": item["key"], "wording": wording,
                                "order": name, "level": level} | reply
                    yield f"{item['trait']}|{item['n']}|{wording}|{name}", job
    append(out, jobs())


# --- report -------------------------------------------------------------------

def pick(p: dict[str, float]) -> str:
    return max(p, key=p.get)


def ece(pairs: list[tuple[float, bool]], bins: int = 10) -> float:
    groups = defaultdict(list)
    for confidence, right in pairs:
        groups[min(int(confidence * bins), bins - 1)].append((confidence, right))
    return sum(len(g) * abs(mean(c for c, _ in g) - mean(r for _, r in g))
               for g in groups.values()) / len(pairs)


def brier(p: dict[str, float], gold: str) -> float:
    return sum((v - (k == gold)) ** 2 for k, v in p.items())


def readings(rows: list[dict], labels: list[str]) -> dict[str, dict[str, float]] | None:
    """Raw and order-averaged probabilities, for the listed and the reversed order."""
    by_order = {tuple(r["order"]): dict(zip(r["order"], r["p"])) for r in rows if "p" in r}
    back = labels[::-1]
    if tuple(labels) not in by_order:
        return None
    found = {"raw": by_order[tuple(labels)]}
    if tuple(back) in by_order:
        found["raw_back"] = by_order[tuple(back)]
    for name, base in (("averaged", labels), ("averaged_back", back)):
        group = [by_order.get(tuple(o)) for o in rotations(base)]
        if all(group):
            found[name] = average(group)
    return found


def read_decisions(path: Path, items: list[dict]) -> dict[str, dict]:
    grouped = defaultdict(list)
    for line in path.read_text().splitlines():
        row = json.loads(line)
        grouped[row["key"].split("|")[0]].append(row)
    return {i["id"]: readings(grouped[i["id"]], [k for k, _ in options(i)])
            for i in items if i["id"] in grouped}


def difference(a: list[bool], b: list[bool], seed: int = 1, draws: int = 4000) -> tuple[float, float, float]:
    """Paired difference in accuracy, a - b, with a 95% bootstrap interval over items."""
    deltas = [x - y for x, y in zip(a, b, strict=True)]
    rng = random.Random(seed)
    means = sorted(mean(rng.choices(deltas, k=len(deltas))) for _ in range(draws))
    return mean(deltas), means[int(0.025 * draws)], means[int(0.975 * draws)]


def report(decision_files: list[Path], persona_files: list[Path]) -> str:
    lines = []
    if decision_files:
        items = load()
        gold = {i["id"]: i["expected"] for i in items}
        tier = {i["id"]: i["tier"] for i in items}
        three = {i["id"] for i in items if i["question"]["type"] == "choice"}
        right: dict[str, dict[str, bool]] = {}
        lines += ["| Arm | Items | Accuracy | easy | original | hard | ECE | Brier | Answers changed by reversing the options |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for path in decision_files:
            found = read_decisions(path, items)
            for reading in ("raw", "averaged"):
                p = {k: v[reading] for k, v in found.items() if v and reading in v}
                if len(p) < 0.5 * len(found):
                    continue
                arm = f"{path.stem} {reading}"
                # An item the model could not answer counts as wrong.
                hits = right[arm] = {k: k in p and pick(p[k]) == gold[k] for k in found}
                flips = [pick(v[reading]) != pick(v[f"{reading}_back"]) for k, v in found.items()
                         if k in three and v and f"{reading}_back" in v]
                by_tier = [mean([h for k, h in hits.items() if tier[k] == t] or [math.nan])
                           for t in ("easy", "original", "hard")]
                lines.append(
                    f"| {arm} | {len(p)}/{len(found)} | {mean(hits.values()):.3f} | "
                    + " | ".join(f"{x:.3f}" for x in by_tier)
                    + f" | {ece([(max(v.values()), pick(v) == gold[k]) for k, v in p.items()]):.3f}"
                    f" | {mean(brier(v, gold[k]) for k, v in p.items()):.3f}"
                    f" | {mean(flips) if flips else math.nan:.3f} ({len(flips)}) |")
        lines += ["", "Paired differences in accuracy (95% interval):", ""]
        arms = list(right)
        for i, a in enumerate(arms):
            for b in arms[i + 1:]:
                shared = [k for k in right[a] if k in right[b]]
                d, low, high = difference([right[a][k] for k in shared], [right[b][k] for k in shared])
                lines.append(f"- {a} minus {b}: {d:+.3f} [{low:+.3f}, {high:+.3f}] ({len(shared)} items)")
        lines.append("")
        for path in decision_files:
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            good = [r for r in rows if "p" in r]
            masses = [r["mass"] for r in good if "mass" in r]
            lines.append(
                f"- {path.stem}: {len(rows)} calls, {len(rows) - len(good)} errors, median "
                f"{median(r['seconds'] for r in good):.2f} s per call, longest prompt "
                f"{max(r['tokens'] or 0 for r in good)} tokens"
                + (f", mean mass on the option letters {mean(masses):.3f}, "
                   f"{sum(r['missing'] > 0 for r in good)} calls with a letter outside the top 20"
                   if masses else ""))
    if persona_files:
        lines += ["", "Trait scores (1 to 5, both option orders averaged):", "",
                  "| Model | Wording | " + " | ".join(ITEMS) + " |", "|---" * (len(ITEMS) + 2) + "|"]
        scores = {path.stem: trait_scores(path) for path in persona_files}
        for name, s in scores.items():
            for w in WORDINGS:
                lines.append(f"| {name} | {w} | "
                             + " | ".join(f"{centre(s, t, w):.2f}" for t in ITEMS) + " |")
        lines += ["", "Mean absolute change over the five traits, in scale points:", ""]
        for name, s in scores.items():
            order = mean(abs(s[t, w, "up"] - s[t, w, "down"]) for t in ITEMS for w in WORDINGS)
            wording = mean(abs(centre(s, t, "accurate") - centre(s, t, "agree")) for t in ITEMS)
            lines.append(f"- {name}: reversing the options {order:.2f}; "
                         f"rewording, after averaging the orders {wording:.2f}")
        names = list(scores)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                gap = mean(abs(centre(scores[a], t, w) - centre(scores[b], t, w))
                           for t in ITEMS for w in WORDINGS)
                lines.append(f"- {a} against {b}: {gap:.2f}")
    return "\n".join(lines)


def centre(scores: dict, trait: str, wording: str) -> float:
    return mean((scores[trait, wording, "up"], scores[trait, wording, "down"]))


def trait_scores(path: Path) -> dict[tuple[str, str, str], float]:
    cells = defaultdict(list)
    for line in path.read_text().splitlines():
        row = json.loads(line)
        if "level" in row:
            level = row["level"] if row["sign"] > 0 else 6 - row["level"]
            cells[row["trait"], row["wording"], row["order"]].append(level)
    return {cell: mean(levels) for cell, levels in cells.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("fetch")
    p = sub.add_parser("check", help="show what one call returns")
    p.add_argument("--model", required=True)
    for name in ("decide", "persona"):
        p = sub.add_parser(name)
        p.add_argument("--model", required=True)
        p.add_argument("--out", type=Path, required=True)
        p.add_argument("--limit", type=int)
        if name == "decide":
            p.add_argument("--trained", action="store_true", help="a decision model on /v1/systemone")
    p = sub.add_parser("report")
    p.add_argument("--decide", type=Path, nargs="*", default=[])
    p.add_argument("--persona", type=Path, nargs="*", default=[])
    args = parser.parse_args()
    if args.command == "fetch":
        fetch()
    elif args.command == "check":
        item = persona_items()[0]
        print(ask(args.model, persona_prompt(item["text"], "agree", [0, 1, 2, 3, 4]), 5))
    elif args.command == "decide":
        decide(args.model, args.out, args.trained, args.limit)
    elif args.command == "persona":
        persona(args.model, args.out, args.limit)
    else:
        print(report(args.decide, args.persona))


if __name__ == "__main__":
    main()
