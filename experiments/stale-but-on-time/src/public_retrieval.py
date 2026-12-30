"""Stale recall on MTRAG (design/public-benchmarks.md, step 1). No language model.

    uv run --group public python src/public_retrieval.py fetch
    uv run --group public python src/public_retrieval.py embed      # MiniLM, FiQA and Govt
    uv run --group public python src/public_retrieval.py run
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import subprocess
import tarfile
import urllib.request
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "mtrag"
OUT = ROOT / "results" / "public"
REPO = "https://github.com/IBM/mt-rag-benchmark"
COMMIT = "e0970de1b1207c2a9506adf238e6e1a22037e38a"
MINILM_URL = "https://chroma-onnx-models.s3.amazonaws.com/all-MiniLM-L6-v2/onnx.tar.gz"
MINILM_SHA256 = "913d7300ceae3b2dbc2c50d1de4baacab4be7b9380491c27fab7418616a16ec3"
CORPORA = ("clapnq", "cloud", "fiqa", "govt")
DENSE_CORPORA = ("fiqa", "govt")
SEED = 20261230
DEPTH = 50
KS = (5, 10)
FRESH = ("last", "questions", "window")
STALE = ("stale-rewrite", "stale-window")


# ---------------------------------------------------------------- data


def fetch() -> None:
    repo = DATA / "repo"
    if not repo.exists():
        repo.mkdir(parents=True)
        for args in (["init", "-q"], ["fetch", "-q", "--depth", "1", REPO, COMMIT], ["checkout", "-q", "FETCH_HEAD"]):
            subprocess.run(["git", *args], cwd=repo, check=True)
    for name in CORPORA:
        if not (DATA / "corpus" / f"{name}.jsonl").exists():
            with zipfile.ZipFile(repo / "corpora" / "passage_level" / f"{name}.jsonl.zip") as z:
                z.extract(f"{name}.jsonl", DATA / "corpus")
    if not (DATA / "minilm" / "onnx" / "model.onnx").exists():
        blob = urllib.request.urlopen(MINILM_URL).read()
        if hashlib.sha256(blob).hexdigest() != MINILM_SHA256:
            raise SystemExit("checksum mismatch for all-MiniLM-L6-v2")
        archive = DATA / "minilm.tar.gz"
        archive.write_bytes(blob)
        with tarfile.open(archive) as tar:
            tar.extractall(DATA / "minilm", filter="data")


def load_corpus(name: str) -> tuple[list[str], list[str]]:
    ids, texts = [], []
    with open(DATA / "corpus" / f"{name}.jsonl") as f:
        for line in f:
            row = json.loads(line)
            ids.append(row["_id"])
            texts.append(row["text"])
    return ids, texts


def load_queries(path: Path) -> dict[str, str]:
    rows = (json.loads(line) for line in open(path))
    return {r["_id"]: r["text"].replace("|user|:", " ").strip() for r in rows}


def key(conv: str, turn: int) -> str:
    return f"{conv}<::>{turn}"


def load_turns(corpus: str) -> list[dict]:
    """Labelled turns in order, each with the text of every query that belongs to it."""
    base = DATA / "repo" / "mtrag-human"
    task = base / "retrieval_tasks" / corpus
    gold: dict[str, set[str]] = defaultdict(set)
    for line in open(task / "qrels" / "dev.tsv").readlines()[1:]:
        q, p, score = line.split("\t")
        if int(score) > 0:
            gold[q].add(p)
    texts = {n: load_queries(task / f"{corpus}_{f}.jsonl")
             for n, f in (("last", "lastturn"), ("questions", "questions"), ("rewrite", "rewrite"))}
    dialogue = conversations(base / "conversations" / "conversations.json", texts["last"])
    turns = []
    for q in sorted(gold, key=lambda q: (q.split("<::>")[0], int(q.split("<::>")[1]))):
        conv, t = q.split("<::>")[0], int(q.split("<::>")[1])
        users, agents, labels = dialogue[conv]
        queries = {n: texts[n][q] for n in texts}
        earlier = [e for e in range(t - 1, 0, -1) if key(conv, e) in texts["rewrite"]]
        if t > 1:
            queries["window"] = " ".join([users[t - 2], agents[t - 2], users[t - 1]])
            queries["stale-window"] = " ".join([*agents[max(0, t - 3) : t - 2], users[t - 2], agents[t - 2]])
        if earlier:
            queries["stale-rewrite"] = texts["rewrite"][key(conv, earlier[0])]
        turns.append({
            "corpus": corpus, "conv": conv, "turn": t, "gold": gold[q], "queries": queries,
            "multi_turn": labels[t - 1], "lag": t - earlier[0] if earlier else None,
            "previous_gold": gold[key(conv, earlier[0])] if earlier else set(),
        })
    return turns


def conversations(path: Path, last: dict[str, str]) -> dict[str, tuple[list[str], list[str], list[str]]]:
    """Users' and agents' texts per conversation, under the id the retrieval task uses.

    The conversations file carries no id, so a conversation is found by its questions.
    """
    wanted: dict[str, dict[int, str]] = defaultdict(dict)
    for q, text in last.items():
        conv, t = q.split("<::>")
        wanted[conv][int(t)] = " ".join(text.split())
    parsed = []
    for c in json.load(open(path)):
        users = [m for m in c["messages"] if m["speaker"] == "user"]
        agents = [m["text"] for m in c["messages"] if m["speaker"] == "agent"]
        labels = [(m.get("enrichments", {}).get("Multi-Turn") or ["N/A"])[0] for m in users]
        parsed.append(([m["text"] for m in users], agents, labels))
    found = {}
    for conv, questions in wanted.items():
        hits = [p for p in parsed
                if all(t <= len(p[0]) and " ".join(p[0][t - 1].split()) == q for t, q in questions.items())]
        if len(hits) != 1:
            raise SystemExit(f"{conv}: {len(hits)} conversations match")
        found[conv] = hits[0]
    return found


# ---------------------------------------------------------------- retrieval


def bm25_search(texts: list[str], queries: list[str]) -> np.ndarray:
    import bm25s
    import Stemmer

    stemmer = Stemmer.Stemmer("english")
    index = bm25s.BM25(method="lucene", k1=1.5, b=0.75)
    index.index(bm25s.tokenize(texts, stopwords="en", stemmer=stemmer, show_progress=False), show_progress=False)
    tokens = bm25s.tokenize(queries, stopwords="en", stemmer=stemmer, show_progress=False)
    return index.retrieve(tokens, k=DEPTH, show_progress=False).documents


class MiniLM:
    def __init__(self) -> None:
        import onnxruntime as ort
        from tokenizers import Tokenizer

        folder = DATA / "minilm" / "onnx"
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(128)
        self.tokenizer.enable_padding()
        self.session = ort.InferenceSession(str(folder / "model.onnx"), providers=["CPUExecutionProvider"])

    def __call__(self, texts: list[str], batch: int = 32) -> np.ndarray:
        out = np.zeros((len(texts), 384), dtype=np.float32)
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        for start in range(0, len(order), batch):
            part = order[start : start + batch]
            enc = self.tokenizer.encode_batch([texts[i] for i in part])
            ids = np.array([e.ids for e in enc], dtype=np.int64)
            mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
            hidden = self.session.run(
                None, {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)})[0]
            v = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
            out[part] = v / np.linalg.norm(v, axis=1, keepdims=True)
        return out


def embed() -> None:
    """Passage vectors, saved in blocks so that a stopped run can go on."""
    folder = DATA / "vectors"
    folder.mkdir(parents=True, exist_ok=True)
    model = MiniLM()
    for name in DENSE_CORPORA:
        _, texts = load_corpus(name)
        for start in range(0, len(texts), 4096):
            path = folder / f"{name}-{start:07d}.npy"
            if not path.exists():
                np.save(path, model(texts[start : start + 4096]))
                print(path.name, flush=True)


def dense_search(name: str, queries: list[str]) -> np.ndarray:
    vectors = np.concatenate([np.load(p) for p in sorted((DATA / "vectors").glob(f"{name}-*.npy"))])
    scores = MiniLM()(queries) @ vectors.T
    return np.argsort(-scores, axis=1, kind="stable")[:, :DEPTH]


# ---------------------------------------------------------------- conditions and measures


def merge(fresh: list[str], second: list[str], k: int) -> list[str]:
    """The best k/2 (rounded up) of the fresh list, then the second list, then the fresh one again."""
    out = fresh[: (k + 1) // 2]
    for p in [*second, *fresh]:
        if len(out) == k:
            break
        if p not in out:
            out.append(p)
    return out


def recall(found: list[str], gold: set[str]) -> float:
    return len(gold.intersection(found)) / len(gold)


def ndcg(found: list[str], gold: set[str], k: int) -> float:
    gain = sum(1 / np.log2(i + 2) for i, p in enumerate(found[:k]) if p in gold)
    return float(gain / sum(1 / np.log2(i + 2) for i in range(min(k, len(gold)))))


def score_turns(retriever: str) -> list[dict]:
    rows = []
    for corpus in CORPORA if retriever == "bm25" else DENSE_CORPORA:
        turns = load_turns(corpus)
        ids, texts = load_corpus(corpus)
        jobs = [(i, n) for i, t in enumerate(turns) for n in t["queries"]]
        strings = [turns[i]["queries"][n] for i, n in jobs]
        hits = bm25_search(texts, strings) if retriever == "bm25" else dense_search(corpus, strings)
        for (i, n), row in zip(jobs, hits, strict=True):
            turns[i].setdefault("found", {})[n] = [ids[int(j)] for j in row]
        rng = random.Random(f"{SEED}:{corpus}")
        eligible = [t for t in turns if "stale-rewrite" in t["found"]]
        for t in turns:
            found = t["found"]
            if "stale-rewrite" in found:
                other = rng.choice([o for o in eligible if o["conv"] != t["conv"]])
                pairs = {f"{x} + {y}": (found[x], found[y]) for x in FRESH for y in (*STALE, *FRESH) if x != y}
                pairs |= {f"{x} + other": (found[x], other["found"]["stale-rewrite"]) for x in FRESH}
                # Added after the BM25 results were seen: a perfect slow step that looks back,
                # which hands over exactly the passages the earlier turn needed.
                pairs |= {f"{x} + previous-relevant": (found[x], sorted(t["previous_gold"])) for x in FRESH}
            else:
                pairs = {}
            scores = {}
            for k in KS:
                lists = {n: f[:k] for n, f in found.items()}
                lists |= {n: merge(a, b, k) for n, (a, b) in pairs.items()}
                for n, f in lists.items():
                    scores.setdefault(n, {})[f"recall@{k}"] = round(recall(f, t["gold"]), 6)
                    scores[n][f"ndcg@{k}"] = round(ndcg(f, t["gold"], k), 6)
            rows.append({
                "retriever": retriever, "corpus": corpus, "conv": t["conv"], "turn": t["turn"], "lag": t["lag"],
                "multi_turn": t["multi_turn"], "n_gold": len(t["gold"]),
                "in_play": recall(list(t["previous_gold"]), t["gold"]) if t["lag"] else None,
                "scores": scores,
            })
        print(f"{retriever} {corpus}: {len(turns)} labelled turns", flush=True)
    return rows


def bootstrap(values: np.ndarray, convs: list[str], n: int = 10_000) -> list[float]:
    """95% interval of the mean over turns, resampling conversations."""
    names = sorted(set(convs))
    where = {c: i for i, c in enumerate(names)}
    sums, counts = np.zeros(len(names)), np.zeros(len(names))
    for v, c in zip(values, convs, strict=True):
        sums[where[c]] += v
        counts[where[c]] += 1
    picks = np.random.default_rng(SEED).integers(0, len(names), (n, len(names)))
    means = sums[picks].sum(1) / counts[picks].sum(1)
    return [float(x) for x in np.percentile(means, [2.5, 97.5])]


def summarise(rows: list[dict]) -> dict:
    later = [r for r in rows if r["lag"]]
    conditions = list(later[0]["scores"])
    metrics = [f"{m}@{k}" for k in KS for m in ("recall", "ndcg")]
    slices = {
        "all": later,
        "in play": [r for r in later if r["in_play"] > 0],
        "new need": [r for r in later if r["in_play"] == 0],
        "follow-up": [r for r in later if r["multi_turn"] == "Follow-up"],
        "clarification": [r for r in later if r["multi_turn"] == "Clarification"],
    }

    def column(part, name, metric):
        return np.array([r["scores"][name][metric] for r in part])

    out = {
        "check_all_turns": {n: {m: float(column(rows, n, m).mean()) for m in metrics} for n in ("last", "rewrite")},
        "n_all_turns": len(rows),
        "lag_1_share": float(np.mean([r["lag"] == 1 for r in later])),
        "in_play": {"share_of_turns": float(np.mean([r["in_play"] > 0 for r in later])),
                    "interval": bootstrap(np.array([r["in_play"] > 0 for r in later], float), [r["conv"] for r in later]),
                    "share_of_relevant_passages": float(np.mean([r["in_play"] for r in later]))},
        "slices": {},
    }
    for label, part in slices.items():
        convs = [r["conv"] for r in part]
        block = {"n": len(part), "means": {n: {m: float(column(part, n, m).mean()) for m in metrics} for n in conditions},
                 "differences": {}}
        for x in FRESH:
            for a in [c for c in conditions if c.startswith(f"{x} + ")]:
                for m in metrics:
                    for b in FRESH:
                        d = column(part, a, m) - column(part, b, m)
                        block["differences"].setdefault(f"{a} - {b}", {})[m] = [float(d.mean()), *bootstrap(d, convs)]
        # Added after the BM25 results were seen: a stale second list against its fresh twin,
        # and the best pair against the reply that waits for the rewrite.
        for a, b in [(f"{x} + stale-window", f"{x} + window") for x in ("last", "questions")] + [
                ("last + stale-window", "rewrite"), ("last + stale-window", "last + other"),
                ("last + previous-relevant", "last"), ("last + previous-relevant", "last + window"),
                ("last + previous-relevant", "rewrite")]:
            for m in metrics:
                d = column(part, a, m) - column(part, b, m)
                block["differences"].setdefault(f"{a} - {b}", {})[m] = [float(d.mean()), *bootstrap(d, convs)]
        out["slices"][label] = block
    return out


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for retriever in ("bm25", "minilm"):
        rows = score_turns(retriever)
        with open(OUT / f"mtrag_{retriever}_turns.jsonl", "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        summary[retriever] = summarise(rows)
    (OUT / "mtrag_summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("fetch", "embed", "run"))
    {"fetch": fetch, "embed": embed, "run": run}[parser.parse_args().step]()
