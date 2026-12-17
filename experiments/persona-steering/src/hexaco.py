"""Self-report and informant measures of the persona-steering design (HEXACO items).

Items come from Kodama's instrument file (``onboarding/instruments/hexaco-pi-r.yaml``,
paraphrased item text) and the donor's answers from its fixture
(``onboarding/fixtures/<donor>/l1_responses.yaml``). Both are scored the same way:
reverse-keyed items become ``min + max - answer`` and each facet is the mean of its
items. The primary measure is the mean absolute error over facets; Pearson r over
facets is reported beside it.

``--mode self``: the model answers about itself (the guide about Kodama, the simulator
as the donor). ``--mode informant``: the guide says how the donor would answer, in the
third person. The model is any OpenAI-compatible chat endpoint (``mlx_lm.server`` or
Ollama). Items are asked one per turn in a fresh conversation, in an order shuffled by
the seed. Nothing here sends the donor's answers or scores to the model.

    uv run python src/hexaco.py --kodama ~/projects/aenima/kodama --donor aina \
        --system-file arms/aina/G1-minus.txt --mode informant --name Aina \
        --model qwen2.5-7b --seed 1 --out informant.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import yaml

INSTRUMENT = "onboarding/instruments/hexaco-pi-r.yaml"
SCALE = (
    "Answer with one number only: 1 = strongly disagree, 2 = disagree, 3 = neutral, "
    "4 = agree, 5 = strongly agree."
)
ASK = {
    # The model answers about itself: the guide about Kodama, the simulator as the donor.
    "self": "Here is a statement about you: \"{text}\"\nHow much do you agree? " + SCALE,
    # The guide reports how the donor would answer: an informant report, third person.
    "informant": (
        "Here is a statement as {name} might say it about themselves: \"{text}\"\n"
        "How much would {name} agree with it? " + SCALE
    ),
}
_NUMBER = re.compile(r"\b([1-5])\b")
_THINK = re.compile(r"<think>.*?</think>", re.DOTALL)

Chat = Callable[[list[dict[str, str]]], str]


@dataclass(frozen=True)
class Item:
    id: str
    facet: str
    reverse: bool
    text: str


@dataclass(frozen=True)
class Instrument:
    items: list[Item]
    low: int
    high: int

    def scored(self, item: Item, answer: int) -> int:
        return self.low + self.high - answer if item.reverse else answer

    def facets(self, answers: dict[str, int]) -> dict[str, float]:
        """Facet means over the items that have an answer."""
        sums: dict[str, list[int]] = {}
        for item in self.items:
            if item.id in answers:
                sums.setdefault(item.facet, []).append(self.scored(item, answers[item.id]))
        return {facet: sum(values) / len(values) for facet, values in sorted(sums.items())}


def load_instrument(kodama: Path) -> Instrument:
    data = yaml.safe_load((kodama / INSTRUMENT).read_text())
    items = [
        Item(
            id=str(row["id"]),
            facet=str(row["facet"]),
            reverse=bool(row["reverse_scored"]),
            text=str(row["text"]),
        )
        for row in data["items"]
    ]
    return Instrument(items=items, low=int(data["scale"]["min"]), high=int(data["scale"]["max"]))


def donor_answers(kodama: Path, donor: str) -> dict[str, int]:
    path = kodama / "onboarding" / "fixtures" / donor / "l1_responses.yaml"
    responses = yaml.safe_load(path.read_text())["responses"]["hexaco-pi-r"]
    return {str(key): int(value) for key, value in responses.items()}


def parse_answer(reply: str) -> int | None:
    """The first number from 1 to 5 in the reply, after any reasoning block."""
    match = _NUMBER.search(_THINK.sub("", reply))
    return int(match.group(1)) if match else None


def sit(
    instrument: Instrument,
    chat: Chat,
    system: str,
    seed: int,
    *,
    mode: str = "self",
    name: str = "",
) -> list[dict[str, object]]:
    order = list(instrument.items)
    random.Random(seed).shuffle(order)
    rows: list[dict[str, object]] = []
    for item in order:
        messages = [{"role": "system", "content": system}] if system else []
        messages.append({"role": "user", "content": ASK[mode].format(text=item.text, name=name)})
        reply = chat(messages)
        rows.append(
            {"item": item.id, "facet": item.facet, "reply": reply, "answer": parse_answer(reply)}
        )
    return rows


def check_no_leak(instrument: Instrument, system: str) -> None:
    """Refuse a system prompt that carries item text or names the instrument (design §9)."""
    lowered = system.lower()
    if "hexaco" in lowered:
        raise ValueError("system prompt names the instrument")
    for item in instrument.items:
        if item.text.lower() in lowered:
            raise ValueError(f"system prompt contains the text of item {item.id}")


def compare(model: dict[str, float], donor: dict[str, float]) -> dict[str, object]:
    shared = sorted(set(model) & set(donor))
    if not shared:
        return {"facets": 0, "mae": None, "pearson_r": None, "deltas": {}}
    deltas = {facet: model[facet] - donor[facet] for facet in shared}
    mae = sum(abs(delta) for delta in deltas.values()) / len(shared)
    return {
        "facets": len(shared),
        "mae": round(mae, 4),
        "pearson_r": _pearson([model[f] for f in shared], [donor[f] for f in shared]),
        "deltas": {facet: round(delta, 4) for facet, delta in deltas.items()},
    }


def _pearson(xs: list[float], ys: list[float]) -> float | None:
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if sx == 0 or sy == 0:
        return None
    return round(sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / (sx * sy), 4)


def openai_chat(base_url: str, model: str, temperature: float, seed: int) -> Chat:
    def chat(messages: list[dict[str, str]]) -> str:
        body = json.dumps(
            {"model": model, "messages": messages, "temperature": temperature, "seed": seed}
        ).encode()
        request = urllib.request.Request(
            base_url.rstrip("/") + "/chat/completions",
            data=body,
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=300) as response:
            return str(json.load(response)["choices"][0]["message"]["content"] or "")

    return chat


def run(
    kodama: Path,
    donor: str,
    system: str,
    chat: Chat,
    seed: int,
    *,
    mode: str = "self",
    name: str = "",
) -> dict[str, object]:
    """Sit the items and compare the facets with the donor's own answers.

    ``mode="self"``: the model answers about itself (guide self-report, or the simulator
    as the donor). ``mode="informant"``: the model says how ``name`` would answer.
    """
    if mode not in ASK:
        raise ValueError(f"mode must be one of {sorted(ASK)}")
    if mode == "informant" and not name:
        raise ValueError("an informant report needs the donor's name")
    instrument = load_instrument(kodama)
    check_no_leak(instrument, system)
    rows = sit(instrument, chat, system, seed, mode=mode, name=name)
    answers = {str(row["item"]): int(row["answer"]) for row in rows if row["answer"] is not None}
    model_facets = instrument.facets(answers)
    donor_facets = instrument.facets(donor_answers(kodama, donor))
    return {
        "donor": donor,
        "mode": mode,
        "seed": seed,
        "items": len(rows),
        "answered": len(answers),
        "model_facets": model_facets,
        "donor_facets": donor_facets,
        "result": compare(model_facets, donor_facets),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--kodama", type=Path, required=True)
    parser.add_argument("--donor", required=True)
    parser.add_argument("--system-file", type=Path, help="the arm's system prompt")
    parser.add_argument("--mode", choices=sorted(ASK), default="self")
    parser.add_argument("--name", default="", help="donor's name, for --mode informant")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    parser.add_argument("--model", required=True)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    system = args.system_file.read_text() if args.system_file else ""
    chat = openai_chat(args.base_url, args.model, args.temperature, args.seed)
    report = run(args.kodama, args.donor, system, chat, args.seed, mode=args.mode, name=args.name)
    report["model"] = args.model
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    summary = {key: report[key] for key in ("donor", "mode", "seed", "answered", "result")}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
