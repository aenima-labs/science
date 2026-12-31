"""Stale recall on public multi-turn data (design/public-benchmarks.md)."""

from invoke import task

from ._common import ROOT


def _step(c, step):
    with c.cd(str(ROOT)):
        c.run(f"uv run --group public python src/public_retrieval.py {step}")


@task
def fetch(c):
    """Download MTRAG and the embedding model (about 0.6 GB unpacked)."""
    _step(c, "fetch")


@task
def embed(c):
    """Embed the FiQA and Govt passages (about 20 minutes on four cores)."""
    _step(c, "embed")


@task
def run(c):
    """Retrieve, score and summarise into results/public."""
    _step(c, "run")


@task
def forecast(c, heldout=False):
    """Forward-looking step: gemma4:e4b on Ollama, then scores (1 to 2 hours without a GPU). --heldout for MTRAG-UN."""
    with c.cd(str(ROOT)):
        for step in ("generate", "score"):
            c.run(f"uv run --group public python src/public_forecast.py {step} --set {'un' if heldout else 'dev'}")
