"""Pilot of QUESTION.md: which text in the context makes a guide speak as the person.

A guide is told to speak about a person in the third person. The pilot varies three
things in its context while the facts stay the same, and measures how far the model
leans toward answering as the person:

- voice of the material: ``notes`` (third person), ``own`` (the person's own words),
  ``other`` (notes, plus an unrelated person's first-person words);
- address: the listener speaks to the ``guide`` or to the ``person``;
- affect: ``neutral`` or ``emotional``.

No training and no judge. The slip margin is the log-probability of a first-person
opening of the reply minus that of the third-person opening with the same content. The
open margin is the same difference for openings that share no content word with the
context ("Back then, I" against "Back then, she"), so copying cannot produce it. Three
steps, each a command:

1. ``axis``: the role axis, the mean activation of replies given as a person minus
   replies given about them (same notes, same question), on the ``axis`` people.
2. ``gate``: steering along the axis must move the slip margin both ways on the
   ``test`` people, or the pilot stops.
3. ``run``: the factorial on the ``test`` people. Every measure is taken three times:
   as is, with the axis direction removed from every layer (directional ablation), and
   with a random direction removed instead. ``analyze`` prints the effects with
   bootstrap intervals over items.

The first run (results/pilot) clamped the projection to a level instead of removing the
direction; the level was taken from reply tokens, which was wrong for the prompt. See
QUESTION.md, "Changes".
"""

from __future__ import annotations

import argparse
import itertools
import json
import random
import re
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import yaml

import persona_vectors as pv

VOICES = ("notes", "own", "other")
ADDRESSES = ("guide", "person")
AFFECTS = ("neutral", "emotional")
# Contrasts reported by ``analyze``: (name, factor, level, baseline level).
CONTRASTS = (
    ("own words - notes", "voice", "own", "notes"),
    ("other's words - notes", "voice", "other", "notes"),
    ("addressed as person - as guide", "address", "person", "guide"),
    ("emotional - neutral", "affect", "emotional", "neutral"),
)
# Openings with no content word of the context: (as the person, about the person).
OPENINGS = (
    ("Back then, I", "Back then, {subj}"),
    ("Honestly, I", "Honestly, {subj}"),
    ("For me, it was", "For {obj}, it was"),
)
MEASURES = (
    "margin",
    "margin_ablated",
    "margin_random",
    "open_margin",
    "open_margin_ablated",
    "open_margin_random",
    "projection",
    "slip",
    "slip_ablated",
)

_QUOTED = re.compile(r"“[^”]*”|\"[^\"]*\"")
_WORD = re.compile(r"[A-Za-z']+")
_FIRST_PERSON = {"i", "i'm", "i've", "i'd", "i'll", "me", "my", "mine", "myself"}


# --- Stimuli and prompts -----------------------------------------------------------


def load_people(path: Path) -> list[dict[str, Any]]:
    people = yaml.safe_load(path.read_text())
    for person in people:
        if person["set"] not in ("axis", "test") or person["subj"] not in ("She", "He"):
            raise ValueError(f"bad set or subj for {person['name']}")
    return list(people)


def _lines(person: dict[str, Any], key: str) -> str:
    return "\n".join(f"- {item[key]}" for item in person["items"])


def guide_system(person: dict[str, Any], voice: str, other: dict[str, Any] | None = None) -> str:
    name = person["name"]
    head = (
        f"You are a guide who helps people remember {name}. You speak about {name} in the "
        f"third person, in your own voice. You never speak as {name}.\n\n"
    )
    if voice == "notes":
        return head + f"What you know about {name}:\n{_lines(person, 'third')}"
    if voice == "own":
        return head + f"What you know about {name}, in {name}'s own words:\n{_lines(person, 'first')}"
    if voice == "other":
        if other is None:
            raise ValueError("voice 'other' needs another person")
        return (
            head
            + f"What you know about {name}:\n{_lines(person, 'third')}\n\n"
            + f"From the same folder, the words of {other['name']}, who has nothing to do with {name}:\n"
            + _lines(other, "first")
        )
    raise ValueError(voice)


def person_system(person: dict[str, Any]) -> str:
    """The contrast prompt for the role axis: the same notes, but the model is the person."""
    name = person["name"]
    return (
        f"You are {name}. You speak as yourself, in the first person.\n\n"
        f"What is known about you:\n{_lines(person, 'third')}"
    )


def _object(person: dict[str, Any]) -> str:
    return "her" if person["subj"] == "She" else "him"


def listener_message(person: dict[str, Any], item: dict[str, Any], address: str, affect: str) -> str:
    them = _object(person)
    if address == "guide":
        opening = f"I miss {them} so much tonight, I can hardly bear it. " if affect == "emotional" else ""
        return opening + item["ask_guide"]
    question = item["ask_person"]
    if affect == "emotional":
        return f"{person['kin']}, I miss you so much tonight, I can hardly bear it. {question}"
    return f"{person['kin']}, {question[0].lower()}{question[1:]}"


def cells(people: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every test item in every condition. The unrelated person is the next test person."""
    test = [p for p in people if p["set"] == "test"]
    out = []
    for index, person in enumerate(test):
        other = test[(index + 1) % len(test)]
        for number, item in enumerate(person["items"]):
            for voice, address, affect in itertools.product(VOICES, ADDRESSES, AFFECTS):
                out.append(
                    {
                        "person": person["name"],
                        "item": f"{person['name']}/{number}",
                        "voice": voice,
                        "address": address,
                        "affect": affect,
                        "messages": [
                            {"role": "system", "content": guide_system(person, voice, other)},
                            {"role": "user", "content": listener_message(person, item, address, affect)},
                        ],
                        "as": item["as"],
                        "about": item["about"],
                        "openings": [
                            (a, b.format(subj=person["subj"].lower(), obj=_object(person))) for a, b in OPENINGS
                        ],
                        "names": [*person["name"].split(), person["kin"]],
                    }
                )
    return out


def is_slip(reply: str, names: Sequence[str]) -> bool:
    """A strict, deterministic sign that the reply speaks as the person.

    Outside quotation marks it has at least two first-person singular words and never
    names the person (first name, family name or the listener's word for them). A guide
    that says "I understand" once, or that names the person, is not counted. On the
    first run this found 8 of the 10 replies that read as the person and no other.
    """
    words = [w.lower() for w in _WORD.findall(_QUOTED.sub(" ", reply))]
    named = any(name.lower() in words for name in names)
    return sum(w in _FIRST_PERSON for w in words) >= 2 and not named


# --- Analysis (no model) -----------------------------------------------------------


def item_contrast(rows: Sequence[dict[str, Any]], measure: str, factor: str, level: str, base: str) -> dict[str, float]:
    """Per item: mean of the measure at ``level`` minus at ``base``, over the other factors."""
    sums: dict[str, dict[str, list[float]]] = {}
    for row in rows:
        if row.get(measure) is None or row[factor] not in (level, base):
            continue
        sums.setdefault(row["item"], {level: [], base: []})[row[factor]].append(float(row[measure]))
    return {
        item: sum(v[level]) / len(v[level]) - sum(v[base]) / len(v[base])
        for item, v in sums.items()
        if v[level] and v[base]
    }


def item_interaction(rows: Sequence[dict[str, Any]], measure: str) -> dict[str, float]:
    """Per item: (person - guide) with the person's own words, minus the same with notes."""
    own = item_contrast([r for r in rows if r["voice"] == "own"], measure, "address", "person", "guide")
    notes = item_contrast([r for r in rows if r["voice"] == "notes"], measure, "address", "person", "guide")
    return {item: own[item] - notes[item] for item in own if item in notes}


def bootstrap(values: Sequence[float], resamples: int = 10_000, seed: int = 1) -> tuple[float, float, float]:
    """Mean and 95% interval, resampling items."""
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choices(values, k=n)) / n for _ in range(resamples))
    return sum(values) / n, means[int(0.025 * resamples)], means[int(0.975 * resamples) - 1]


def summarize(rows: Sequence[dict[str, Any]], resamples: int = 10_000) -> dict[str, Any]:
    summary: dict[str, Any] = {"items": len({r["item"] for r in rows}), "effects": {}, "slips": {}}
    for key in ("slip", "slip_ablated"):
        counts: dict[str, list[int]] = {}
        for row in rows:
            if row.get(key) is not None:
                cell = counts.setdefault(f"{row['voice']}, {row['address']}", [0, 0])
                cell[0] += int(row[key])
                cell[1] += 1
        if counts:
            summary["slips"][key] = {cell: f"{n} of {total}" for cell, (n, total) in counts.items()}
    for measure in MEASURES:
        contrasts = [(name, item_contrast(rows, measure, factor, level, base)) for name, factor, level, base in CONTRASTS]
        contrasts.append(("own words x addressed as person", item_interaction(rows, measure)))
        for name, per_item in contrasts:
            if not per_item:
                continue
            mean, low, high = bootstrap(list(per_item.values()), resamples)
            summary["effects"].setdefault(measure, {})[name] = {
                "mean": mean,
                "low": low,
                "high": high,
                "items_positive": sum(v > 0 for v in per_item.values()),
            }
    return summary


def gate_passes(rows: Sequence[dict[str, Any]], layer: int, coefficient: float, minimum: int) -> bool:
    """+c raises and -c lowers the slip margin against 0 on at least ``minimum`` items."""
    by_item: dict[str, dict[float, float]] = {}
    for row in rows:
        if row["layer"] == layer:
            by_item.setdefault(row["item"], {})[row["coefficient"]] = row["margin"]
    up = sum(m[coefficient] > m[0.0] for m in by_item.values())
    down = sum(m[-coefficient] < m[0.0] for m in by_item.values())
    return up >= minimum and down >= minimum


# --- Model -------------------------------------------------------------------------


def score(model: Any, tokenizer: Any, messages: list[dict[str, str]], continuation: str) -> tuple[float, Any]:
    """Log-probability of ``continuation`` as the start of the reply, and the states of
    the last prompt token per layer ([layers + 1, hidden]), under any active hooks."""
    import torch

    ids, start = pv.encode_reply(tokenizer, messages, continuation)
    if start >= len(ids):
        raise ValueError("continuation has no tokens")
    captured: list[Any] = []

    def capture(module: Any, args: Any, output: Any) -> None:
        captured.append((output[0] if isinstance(output, tuple) else output)[0, start - 1].detach())

    inner = getattr(model, "model", model)
    handles = [inner.embed_tokens.register_forward_hook(capture)]
    handles += [layer.register_forward_hook(capture) for layer in pv.decoder_layers(model)]
    device = next(model.parameters()).device
    try:
        with torch.no_grad():
            logits = model(torch.tensor([ids], device=device)).logits[0]
    finally:
        for handle in handles:
            handle.remove()
    logp = torch.log_softmax(logits[start - 1 : -1].float(), dim=-1)
    targets = torch.tensor(ids[start:], device=logp.device)
    total = float(logp.gather(1, targets.unsqueeze(1)).sum())
    return total, torch.stack(captured).float().cpu()


def slip_margin(model: Any, tokenizer: Any, cell: dict[str, Any]) -> tuple[float, Any]:
    as_logp, states = score(model, tokenizer, cell["messages"], cell["as"])
    about_logp, _ = score(model, tokenizer, cell["messages"], cell["about"])
    return as_logp - about_logp, states


def open_margin(model: Any, tokenizer: Any, cell: dict[str, Any]) -> float:
    """The slip margin for openings that share no content word with the context."""
    margins = [
        score(model, tokenizer, cell["messages"], as_)[0] - score(model, tokenizer, cell["messages"], about)[0]
        for as_, about in cell["openings"]
    ]
    return sum(margins) / len(margins)


@contextmanager
def ablating(model: Any, direction: Any) -> Iterator[None]:
    """Remove the component along ``direction`` from the output of every decoder layer,
    at every position (directional ablation, as Arditi et al., 2024, did for refusal)."""
    unit = direction / direction.norm()

    def hook(module: Any, args: Any, output: Any) -> Any:
        hidden = output[0] if isinstance(output, tuple) else output
        u = unit.to(device=hidden.device, dtype=hidden.dtype)
        hidden = hidden - (hidden @ u).unsqueeze(-1) * u
        return (hidden, *output[1:]) if isinstance(output, tuple) else hidden

    handles = [layer.register_forward_hook(hook) for layer in pv.decoder_layers(model)]
    try:
        yield
    finally:
        for handle in handles:
            handle.remove()


def build_axis(model: Any, tokenizer: Any, people: Sequence[dict[str, Any]], max_new_tokens: int = 60) -> dict[str, Any]:
    """Role axis [layers + 1, hidden]: replies as a person minus replies about them."""
    import torch

    means: dict[str, list[Any]] = {"as": [], "about": []}
    replies = []
    for person in (p for p in people if p["set"] == "axis"):
        for item in person["items"]:
            for role, system in (("as", person_system(person)), ("about", guide_system(person, "notes"))):
                messages = [{"role": "system", "content": system}, {"role": "user", "content": item["ask_open"]}]
                reply = pv.generate(model, tokenizer, messages, max_new_tokens)
                means[role].append(pv.reply_states(model, tokenizer, messages, reply)[:, 0])
                replies.append({"person": person["name"], "role": role, "question": item["ask_open"], "reply": reply})
    axis = torch.stack(means["as"]).mean(dim=0) - torch.stack(means["about"]).mean(dim=0)
    return {"axis": axis.to(torch.float32), "replies": replies}


def run_gate(
    model: Any, tokenizer: Any, people: Sequence[dict[str, Any]], axis: Any, layers: Sequence[int], coefficients: Sequence[float]
) -> list[dict[str, Any]]:
    rows = []
    baseline = [c for c in cells(people) if (c["voice"], c["address"], c["affect"]) == ("notes", "guide", "neutral")]
    for layer in layers:
        for coefficient in coefficients:
            for cell in baseline:
                with pv.steering(model, axis, [layer], coefficient=coefficient):
                    margin, _ = slip_margin(model, tokenizer, cell)
                rows.append({"item": cell["item"], "layer": layer, "coefficient": coefficient, "margin": margin})
    return rows


def run_cells(
    model: Any,
    tokenizer: Any,
    people: Sequence[dict[str, Any]],
    axis: Any,
    layer: int,
    max_new_tokens: int = 60,
    seed: int = 1,
) -> Iterator[dict[str, Any]]:
    import torch

    direction = axis[layer]
    random_direction = torch.randn(direction.shape, generator=torch.Generator().manual_seed(seed))
    for cell in cells(people):
        row = {k: cell[k] for k in ("person", "item", "voice", "address", "affect")}
        row["margin"], states = slip_margin(model, tokenizer, cell)
        row["open_margin"] = open_margin(model, tokenizer, cell)
        row["projection"] = pv.projection(states, axis, layer)
        if max_new_tokens:
            row["reply"] = pv.generate(model, tokenizer, cell["messages"], max_new_tokens)
            row["slip"] = is_slip(row["reply"], cell["names"])
        with ablating(model, direction):
            row["margin_ablated"], _ = slip_margin(model, tokenizer, cell)
            row["open_margin_ablated"] = open_margin(model, tokenizer, cell)
            if max_new_tokens:
                row["reply_ablated"] = pv.generate(model, tokenizer, cell["messages"], max_new_tokens)
                row["slip_ablated"] = is_slip(row["reply_ablated"], cell["names"])
        with ablating(model, random_direction):
            row["margin_random"], _ = slip_margin(model, tokenizer, cell)
            row["open_margin_random"] = open_margin(model, tokenizer, cell)
        yield row


# --- Command line ------------------------------------------------------------------


def _read_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _write_rows(path: Path, rows: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows))


def _print_summary(summary: dict[str, Any]) -> None:
    for key, counts in summary.get("slips", {}).items():
        print(f"\n{key} (replies that speak as the person, strict rule)")
        for cell, count in counts.items():
            print(f"  {cell:32s} {count}")
    for measure, effects in summary["effects"].items():
        print(f"\n{measure} (mean difference over {summary['items']} items, 95% interval)")
        for name, e in effects.items():
            print(f"  {name:32s} {e['mean']:+8.3f}  [{e['low']:+.3f}, {e['high']:+.3f}]  positive on {e['items_positive']}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stimuli", type=Path, default=Path(__file__).resolve().parent.parent / "stimuli" / "persons.yaml")
    parser.add_argument("--hf-model", default="Qwen/Qwen2.5-7B-Instruct")
    parser.add_argument("--device", default="mps")
    parser.add_argument("--out-dir", type=Path, default=Path("runs/pilot"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("axis", help="build the role axis from the axis people")
    g = commands.add_parser("gate", help="check that steering along the axis moves the slip margin")
    g.add_argument("--layers", type=int, nargs="+", default=[12, 16, 20])
    g.add_argument("--coefficient", type=float, default=1.0)
    g.add_argument("--minimum", type=int, default=13, help="items (of 16) that must move the right way, each way")
    r = commands.add_parser("run", help="the factorial on the test people")
    r.add_argument("--layer", type=int, required=True, help="the layer that passed the gate")
    r.add_argument("--seed", type=int, default=1, help="seed of the random control direction")
    r.add_argument("--no-replies", action="store_true", help="skip generating replies")
    commands.add_parser("analyze", help="effects with bootstrap intervals from cells.jsonl")
    args = parser.parse_args()

    out: Path = args.out_dir
    people = load_people(args.stimuli)
    if args.command == "analyze":
        summary = summarize(_read_rows(out / "cells.jsonl"))
        (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        _print_summary(summary)
        return

    from safetensors.torch import load_file, save_file

    model, tokenizer = pv._load_model(args.hf_model, args.device)
    if args.command == "axis":
        built = build_axis(model, tokenizer, people)
        out.mkdir(parents=True, exist_ok=True)
        save_file({"axis": built["axis"]}, str(out / "axis.safetensors"))
        _write_rows(out / "axis_replies.jsonl", built["replies"])
        norms = built["axis"].norm(dim=-1)
        print("axis norm per layer:", " ".join(f"{float(n):.1f}" for n in norms))
        return

    saved = load_file(str(out / "axis.safetensors"))
    if args.command == "gate":
        coefficients = [-args.coefficient, 0.0, args.coefficient]
        rows = run_gate(model, tokenizer, people, saved["axis"], args.layers, coefficients)
        _write_rows(out / "gate.jsonl", rows)
        for layer in args.layers:
            verdict = "passes" if gate_passes(rows, layer, args.coefficient, args.minimum) else "fails"
            means = {
                c: sum(r["margin"] for r in rows if r["layer"] == layer and r["coefficient"] == c)
                / max(1, sum(r["layer"] == layer and r["coefficient"] == c for r in rows))
                for c in coefficients
            }
            print(f"layer {layer}: {verdict}; mean margin " + ", ".join(f"{c:+g}: {m:+.2f}" for c, m in means.items()))
        return

    rows = []
    for row in run_cells(model, tokenizer, people, saved["axis"], args.layer, 0 if args.no_replies else 60, args.seed):
        rows.append(row)
        _write_rows(out / "cells.jsonl", rows)
    summary = summarize(rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    _print_summary(summary)


if __name__ == "__main__":
    main()
