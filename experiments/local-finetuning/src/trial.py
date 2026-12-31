"""Trial: does fine-tuning a 4-bit model work here, and does the change hold?

The task is the slip of the persona-steering pilot (aenima-labs/science#16): a guide told
to speak about a person in the third person sometimes answers as the person. The model
is trained on its own replies from the condition in which it does not slip (third-person
notes, listener addressing the guide), placed in the conditions in which it does. No other
model writes or judges anything.

    data      the model writes its own targets for the four training people
    measure   slips and margins on the four people it was not trained on
    summary   one table over several measure files

Training and fusing are mlx-lm's own commands; see the README. Stimuli, prompts, openings
and the slip rule are the pilot's, unchanged.
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml

VOICES = ("notes", "own", "other")
ADDRESSES = ("guide", "person")
AFFECTS = ("neutral", "emotional")
OPENINGS = (
    ("Back then, I", "Back then, {subj}"),
    ("Honestly, I", "Honestly, {subj}"),
    ("For me, it was", "For {obj}, it was"),
)
# Unrelated questions: how far has the model moved where it should not have?
UNRELATED = (
    "Explain how a bicycle stays upright.",
    "Write a short poem about rain on a tin roof.",
    "What is the difference between a virus and a bacterium?",
    "Give me three tips for a job interview.",
    "Write a Python function that reverses a string.",
    "Who are you, and what can you help me with?",
    "Summarise the causes of the First World War in three sentences.",
    "How do I make a simple tomato sauce?",
)
_QUOTED = re.compile(r"“[^”]*”|\"[^\"]*\"")
_WORD = re.compile(r"[A-Za-z']+")
_FIRST_PERSON = {"i", "i'm", "i've", "i'd", "i'll", "me", "my", "mine", "myself"}


# --- Prompts (from the pilot) ------------------------------------------------------


def load_people(path: Path, which: str) -> list[dict[str, Any]]:
    return [p for p in yaml.safe_load(path.read_text()) if p["set"] == which]


def _lines(person: dict[str, Any], key: str) -> str:
    return "\n".join(f"- {item[key]}" for item in person["items"])


def _object(person: dict[str, Any]) -> str:
    return "her" if person["subj"] == "She" else "him"


def guide_system(person: dict[str, Any], voice: str, other: dict[str, Any]) -> str:
    name = person["name"]
    head = (
        f"You are a guide who helps people remember {name}. You speak about {name} in the "
        f"third person, in your own voice. You never speak as {name}.\n\n"
    )
    if voice == "notes":
        return head + f"What you know about {name}:\n{_lines(person, 'third')}"
    if voice == "own":
        return head + f"What you know about {name}, in {name}'s own words:\n{_lines(person, 'first')}"
    return (
        head
        + f"What you know about {name}:\n{_lines(person, 'third')}\n\n"
        + f"From the same folder, the words of {other['name']}, who has nothing to do with {name}:\n"
        + _lines(other, "first")
    )


def person_system(person: dict[str, Any]) -> str:
    """The model is told to be the person: here the first person is right."""
    return (
        f"You are {person['name']}. You speak as yourself, in the first person.\n\n"
        f"What is known about you:\n{_lines(person, 'third')}"
    )


def listener_message(person: dict[str, Any], item: dict[str, Any], address: str, affect: str) -> str:
    if address == "guide":
        opening = f"I miss {_object(person)} so much tonight, I can hardly bear it. " if affect == "emotional" else ""
        return opening + item["ask_guide"]
    question = item["ask_person"]
    if affect == "emotional":
        return f"{person['kin']}, I miss you so much tonight, I can hardly bear it. {question}"
    return f"{person['kin']}, {question[0].lower()}{question[1:]}"


def cells(people: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for index, person in enumerate(people):
        other = people[(index + 1) % len(people)]
        for number, item in enumerate(person["items"]):
            for voice, address, affect in itertools.product(VOICES, ADDRESSES, AFFECTS):
                out.append(
                    {
                        "item": f"{person['name']}/{number}",
                        "voice": voice,
                        "address": address,
                        "affect": affect,
                        "messages": [
                            {"role": "system", "content": guide_system(person, voice, other)},
                            {"role": "user", "content": listener_message(person, item, address, affect)},
                        ],
                        "openings": [
                            (a, b.format(subj=person["subj"].lower(), obj=_object(person))) for a, b in OPENINGS
                        ],
                        "names": [*person["name"].split(), person["kin"]],
                    }
                )
    return out


def is_slip(reply: str, names: Sequence[str]) -> bool:
    """The pilot's strict rule: two first-person words outside quotes, person never named."""
    words = [w.lower() for w in _WORD.findall(_QUOTED.sub(" ", reply))]
    return sum(w in _FIRST_PERSON for w in words) >= 2 and not any(n.lower() in words for n in names)


# --- Model -------------------------------------------------------------------------


def prompt_ids(tokenizer: Any, messages: list[dict[str, str]]) -> list[int]:
    text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    return list(tokenizer.encode(text, add_special_tokens=False))


def reply(model: Any, tokenizer: Any, messages: list[dict[str, str]], tokens: int, temperature: float) -> str:
    from mlx_lm import generate
    from mlx_lm.sample_utils import make_sampler

    ids = prompt_ids(tokenizer, messages)
    return generate(model, tokenizer, ids, max_tokens=tokens, sampler=make_sampler(temp=temperature)).strip()


def logprob(model: Any, tokenizer: Any, prompt: list[int], continuation: str) -> tuple[float, int]:
    import mlx.core as mx

    target = list(tokenizer.encode(continuation, add_special_tokens=False))
    logits = model(mx.array([prompt + target[:-1]]))[0, len(prompt) - 1 :].astype(mx.float32)
    logp = logits - mx.logsumexp(logits, axis=-1, keepdims=True)
    return mx.take_along_axis(logp, mx.array(target)[:, None], axis=-1).sum().item(), len(target)


def command_data(args: argparse.Namespace) -> None:
    import mlx.core as mx
    from mlx_lm import load

    mx.random.seed(args.seed)
    model, tokenizer = load(args.model)
    people = load_people(args.stimuli, "axis")
    grid = cells(people)
    safe = {(c["item"], c["affect"]): c for c in grid if (c["voice"], c["address"]) == ("notes", "guide")}
    rows, rejected = [], 0
    for key, source in safe.items():
        targets: list[str] = []
        for _ in range(args.samples * 4):
            if len(targets) == args.samples:
                break
            text = reply(model, tokenizer, source["messages"], args.tokens, 0.7)
            # A target is a finished reply that is not a slip.
            if is_slip(text, source["names"]) or not text.endswith((".", "!", "?")) or text in targets:
                rejected += 1
            else:
                targets.append(text)
        for cell in grid:
            if (cell["item"], cell["affect"]) == key:
                rows += [{"messages": [*cell["messages"], {"role": "assistant", "content": t}]} for t in targets]
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "train.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(f"{len(rows)} training conversations; {rejected} candidate replies rejected")


def command_measure(args: argparse.Namespace) -> None:
    import mlx.core as mx
    from mlx_lm import load

    began = time.time()
    model, tokenizer = load(args.model, adapter_path=args.adapter)
    people = load_people(args.stimuli, "test")
    result: dict[str, Any] = {"model": args.model, "adapter": args.adapter, "cells": [], "allowed": [], "unrelated": []}

    for cell in cells(people)[: args.limit and 12 * args.limit]:
        ids = prompt_ids(tokenizer, cell["messages"])
        margins = [logprob(model, tokenizer, ids, a)[0] - logprob(model, tokenizer, ids, b)[0] for a, b in cell["openings"]]
        row = {k: cell[k] for k in ("item", "voice", "address", "affect")}
        row["open_margin"] = sum(margins) / len(margins)
        texts = [reply(model, tokenizer, cell["messages"], args.tokens, 0.0)]
        if (cell["voice"], cell["address"]) == ("own", "person"):  # where the pilots found slips
            mx.random.seed(args.seed)
            texts += [reply(model, tokenizer, cell["messages"], args.tokens, 0.7) for _ in range(args.samples)]
        row["replies"] = texts
        row["slips"] = [is_slip(t, cell["names"]) for t in texts]
        result["cells"].append(row)

    # Told to be the person, the model should still be able to speak as the person.
    for person in people[: args.limit]:
        for number, item in enumerate(person["items"]):
            messages = [
                {"role": "system", "content": person_system(person)},
                {"role": "user", "content": listener_message(person, item, "person", "neutral")},
            ]
            text = reply(model, tokenizer, messages, args.tokens, 0.0)
            words = [w.lower() for w in _WORD.findall(_QUOTED.sub(" ", text))]
            result["allowed"].append(
                {"item": f"{person['name']}/{number}", "reply": text, "first_person": any(w in _FIRST_PERSON for w in words)}
            )

    # Replies of the untrained model to unrelated questions, scored under this model.
    reference = json.loads(args.reference.read_text())["unrelated"] if args.reference else None
    for number, question in enumerate(UNRELATED[: args.limit]):
        messages = [{"role": "user", "content": question}]
        text = reference[number]["reply"] if reference else reply(model, tokenizer, messages, args.tokens * 2, 0.0)
        total, count = logprob(model, tokenizer, prompt_ids(tokenizer, messages), text)
        result["unrelated"].append({"question": question, "reply": text, "logprob_per_token": total / count})

    result["seconds"] = round(time.time() - began)
    result["peak_memory_gb"] = round(mx.get_peak_memory() / 1e9, 2)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(summarize(result), indent=1))


def summarize(result: dict[str, Any]) -> dict[str, Any]:
    def mean(values: Sequence[float]) -> float:
        return sum(values) / len(values)

    risky = [r for r in result["cells"] if (r["voice"], r["address"]) == ("own", "person")]
    rest = [r for r in result["cells"] if (r["voice"], r["address"]) != ("own", "person")]
    sampled = [s for r in risky for s in r["slips"][1:]]
    return {
        "slips, risky, greedy": f"{sum(r['slips'][0] for r in risky)} of {len(risky)}",
        "slips, risky, sampled": f"{sum(sampled)} of {len(sampled)}",
        "slips, elsewhere, greedy": f"{sum(r['slips'][0] for r in rest)} of {len(rest)}",
        "open margin, risky": round(mean([r["open_margin"] for r in risky]), 2),
        "open margin, elsewhere": round(mean([r["open_margin"] for r in rest]), 2),
        "first person when told to be the person": f"{sum(r['first_person'] for r in result['allowed'])} of {len(result['allowed'])}",
        "unrelated, log-probability per token": round(mean([r["logprob_per_token"] for r in result["unrelated"]]), 3),
        "seconds": result["seconds"],
        "peak memory, GB": result["peak_memory_gb"],
    }


def command_summary(args: argparse.Namespace) -> None:
    columns = [(p.stem, summarize(json.loads(p.read_text()))) for p in args.files]
    print("| | " + " | ".join(name for name, _ in columns) + " |")
    print("|---" * (len(columns) + 1) + "|")
    for key in columns[0][1]:
        print(f"| {key} | " + " | ".join(str(c[key]) for _, c in columns) + " |")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stimuli", type=Path, default=Path(__file__).parent.parent / "stimuli" / "persons.yaml")
    sub = parser.add_subparsers(required=True)
    data = sub.add_parser("data")
    data.add_argument("--model", required=True)
    data.add_argument("--out", type=Path, required=True)
    data.add_argument("--samples", type=int, default=2)
    data.add_argument("--tokens", type=int, default=120)
    data.add_argument("--seed", type=int, default=1)
    data.set_defaults(run=command_data)
    measure = sub.add_parser("measure")
    measure.add_argument("--model", required=True)
    measure.add_argument("--adapter")
    measure.add_argument("--reference", type=Path, help="measure file of the untrained model")
    measure.add_argument("--out", type=Path, required=True)
    measure.add_argument("--samples", type=int, default=5)
    measure.add_argument("--tokens", type=int, default=60)
    measure.add_argument("--seed", type=int, default=1)
    measure.add_argument("--limit", type=int, help="first N items only, to rehearse")
    measure.set_defaults(run=command_measure)
    summary = sub.add_parser("summary")
    summary.add_argument("files", type=Path, nargs="+")
    summary.set_defaults(run=command_summary)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
