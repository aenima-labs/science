"""Recall for a predicted question on MTRAG (design/public-benchmarks.md, section 8).

    uv run --group public python src/public_forecast.py generate   # needs Ollama; resumes
    uv run --group public python src/public_forecast.py score
    ... generate --set un, score --set un                           # MTRAG-UN, held out (section 10)
"""

from __future__ import annotations

import argparse
import json
import random
import time
import urllib.request
from collections import defaultdict

import numpy as np

from public_retrieval import (
    CORPORA, DATA, DENSE_CORPORA, DEPTH, KS, OUT, SEED, bm25_search, bootstrap, conversations,
    dense_search, load_corpus, load_queries, load_turns, ndcg, recall,
)
from retrieval import OLLAMA_URL

MODEL = "gemma4:e4b"
N_CONVERSATIONS = 28
SYSTEM = (
    "You prepare a search assistant for the next question in a conversation. Read the conversation and write "
    "the five questions the user is most likely to ask next. Follow where the conversation is heading, do not "
    "repeat a question that was answered, and make the five differ from each other. Each must be "
    "understandable without the conversation: name the people, products, places and things it is about."
)
SCHEMA = {
    "type": "object",
    "properties": {"questions": {"type": "array", "items": {"type": "string"}, "minItems": 5, "maxItems": 5}},
    "required": ["questions"],
}
NAMES = {"dev": "mtrag", "un": "mtragun"}


def forecasts_path(which: str):
    return OUT / f"{NAMES[which]}_forecasts.jsonl"


def pilot_turns() -> list[dict]:
    """Every turn of step 1 in 28 random conversations, seven per corpus."""
    out = []
    for corpus in CORPORA:
        turns = [t for t in load_turns(corpus) if t["lag"]]
        names = sorted({t["conv"] for t in turns})
        chosen = set(random.Random(f"{SEED}:pilot:{corpus}").sample(names, N_CONVERSATIONS // len(CORPORA)))
        out += [t for t in turns if t["conv"] in chosen]
    return out


def heldout_turns() -> list[dict]:
    """The labelled turns of MTRAG-UN that are not the first of their conversation."""
    base = DATA / "repo" / "mtragun-human"
    gold: dict[str, set[str]] = defaultdict(set)
    corpus_of = {}
    for corpus in CORPORA:
        for line in open(base / "retrieval_tasks" / "qrels" / f"{corpus}.tsv").readlines()[1:]:
            q, p, score = line.split("\t")
            if int(score) > 0:
                gold[q].add(p)
                corpus_of[q] = corpus
    out = []
    for r in map(json.loads, open(base / "generation_tasks" / "reference.jsonl")):
        q, turn = r["task_id"], int(r["turn"])
        users = [m["text"] for m in r["input"] if m["speaker"] == "user"]
        agents = [m["text"] for m in r["input"] if m["speaker"] == "agent"]
        if q not in gold or turn == 1:
            continue
        if (len(users), len(agents)) != (turn, turn - 1):
            raise SystemExit(f"{q}: {len(users)} questions and {len(agents)} replies before turn {turn}")
        out.append({
            "corpus": corpus_of[q], "conv": r["conversation_id"], "turn": turn, "gold": gold[q], "previous_gold": set(),
            "queries": {"last": users[-1], "window": " ".join([users[-2], agents[-1], users[-1]]),
                        "stale-window": " ".join([*agents[-2:-1], users[-2], agents[-1]])},
            "dialogue": (users[:-1], agents),
        })
    return out


def transcript(users: list[str], agents: list[str], turn: int) -> str:
    """The last four exchanges before the question of ``turn``; replies cut to 120 words."""
    pairs = list(zip(users, agents))[: turn - 1][-4:]
    return "\n".join(f"User: {u}\nAssistant: {' '.join(a.split()[:120])}" for u, a in pairs)


def ask(text: str) -> dict:
    body = {
        "model": MODEL, "stream": False, "think": False, "format": SCHEMA, "keep_alive": "2h",
        "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": 400},
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": "Conversation:\n" + text}],
    }
    request = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    started = time.time()
    reply = json.loads(urllib.request.urlopen(request, timeout=900).read())
    return {"questions": json.loads(reply["message"]["content"])["questions"], "seconds": round(time.time() - started, 2),
            "tokens_in": reply["prompt_eval_count"], "tokens_out": reply["eval_count"]}


def load_set(which: str) -> list[dict]:
    if which == "un":
        return heldout_turns()
    base = DATA / "repo" / "mtrag-human"
    dialogue = {}
    for c in CORPORA:
        last = load_queries(base / "retrieval_tasks" / c / f"{c}_lastturn.jsonl")
        dialogue |= conversations(base / "conversations" / "conversations.json", last)
    return [t | {"dialogue": dialogue[t["conv"]][:2]} for t in pilot_turns()]


def generate(which: str) -> None:
    path = forecasts_path(which)
    done = {(r["conv"], r["turn"]) for r in map(json.loads, open(path))} if path.exists() else set()
    turns = load_set(which)
    # A random order, so that a run that is cut short is still a fair sample.
    random.Random(SEED).shuffle(turns)
    with open(path, "a") as f:
        for n, t in enumerate(turns, 1):
            if (t["conv"], t["turn"]) in done:
                continue
            answer = ask(transcript(*t["dialogue"], t["turn"]))
            f.write(json.dumps({"corpus": t["corpus"], "conv": t["conv"], "turn": t["turn"], **answer}) + "\n")
            f.flush()
            print(f"{n}/{len(turns)} {answer['seconds']} s", flush=True)


def fuse(lists: list[list[str]]) -> list[str]:
    """Reciprocal rank fusion of the results of the five questions."""
    score: dict[str, float] = {}
    for found in lists:
        for rank, p in enumerate(found, 1):
            score[p] = score.get(p, 0.0) + 1 / (60 + rank)
    return sorted(score, key=lambda p: (-score[p], p))


def share(lists: list[list[str]], k: int) -> list[str]:
    """``k`` passages from several lists, taken in turn, the first list first; no duplicates."""
    out: list[str] = []
    queues = [list(x) for x in lists]
    while len(out) < k and any(queues):
        for q in queues:
            while q and q[0] in out:
                q.pop(0)
            if q and len(out) < k:
                out.append(q.pop(0))
    return out


def score(which: str) -> None:
    forecasts = {(r["conv"], r["turn"]): r for r in map(json.loads, open(forecasts_path(which)))}
    everything = load_set(which)
    summary = {}
    for retriever, corpora in (("bm25", CORPORA), ("minilm", DENSE_CORPORA)):
        rows = []
        for corpus in corpora:
            turns = [t for t in everything if t["corpus"] == corpus and (t["conv"], t["turn"]) in forecasts]
            ids, texts = load_corpus(corpus)
            jobs = [(i, n, t["queries"][n]) for i, t in enumerate(turns) for n in ("last", "window", "rewrite", "stale-window")
                    if n in t["queries"]]
            jobs += [(i, f"q{j}", q) for i, t in enumerate(turns)
                     for j, q in enumerate(forecasts[t["conv"], t["turn"]]["questions"])]
            strings = [q for *_, q in jobs]
            hits = bm25_search(texts, strings) if retriever == "bm25" else dense_search(corpus, strings)
            found: list[dict] = [{} for _ in turns]
            for (i, n, _), row in zip(jobs, hits, strict=True):
                found[i][n] = [ids[int(p)] for p in row]
            for f in found:
                f["forecast"] = fuse([f[f"q{j}"] for j in range(5)])[:DEPTH]
            rng = random.Random(f"{SEED}:forecast:{corpus}")
            for t, f in zip(turns, found, strict=True):
                other = rng.choice([g["forecast"] for o, g in zip(turns, found) if o["conv"] != t["conv"]])
                arms = {
                    "last": [f["last"]], "forecast": [f["forecast"]],
                    "last + window": [f["last"], f["window"]],
                    "last + forecast": [f["last"], f["forecast"]],
                    "last + window + forecast": [f["last"], f["window"], f["forecast"]],
                    "last + window + other": [f["last"], f["window"], other],
                }
                if "rewrite" in f:
                    arms["rewrite"] = [f["rewrite"]]
                if which == "un":
                    arms["last + stale-window"] = [f["last"], f["stale-window"]]
                rows.append({
                    "corpus": corpus, "conv": t["conv"], "turn": t["turn"],
                    "in_play": recall(list(t["previous_gold"]), t["gold"]) > 0 if which == "dev" else None,
                    "scores": {n: {m: round(v, 6) for k in KS for m, v in (
                        (f"recall@{k}", recall(share(x, k), t["gold"])), (f"ndcg@{k}", ndcg(share(x, k), t["gold"], k)))}
                        for n, x in arms.items()},
                })
        summary[retriever] = summarise(rows)
    seconds = [r["seconds"] for r in forecasts.values()]
    summary["model"] = {"name": MODEL, "calls": len(seconds), "median_seconds_cloud_cpu": float(np.median(seconds))}
    (OUT / f"{NAMES[which]}_forecast_summary.json").write_text(json.dumps(summary, indent=1) + "\n")


def summarise(rows: list[dict]) -> dict:
    out = {}
    for label, part in (("all", rows), ("in play", [r for r in rows if r["in_play"]]),
                        ("new need", [r for r in rows if r["in_play"] is False])):
        if not part:
            continue
        convs = [r["conv"] for r in part]
        arms, metrics = list(rows[0]["scores"]), list(rows[0]["scores"]["last"])
        value = {a: {m: np.array([r["scores"][a][m] for r in part]) for m in metrics} for a in arms}
        out[label] = {
            "n": len(part), "conversations": len(set(convs)),
            "means": {a: {m: float(value[a][m].mean()) for m in metrics} for a in arms},
            **{f"against {b}": {
                a: {m: [float((d := value[a][m] - value[b][m]).mean()), *bootstrap(d, convs)] for m in metrics}
                for a in arms if a != b} for b in ("last + window", "last")},
        }
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("generate", "score"))
    parser.add_argument("--set", dest="which", choices=tuple(NAMES), default="dev")
    args = parser.parse_args()
    {"generate": generate, "score": score}[args.step](args.which)
