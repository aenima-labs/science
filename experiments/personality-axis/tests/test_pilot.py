import json

import numpy as np
import pilot
import pytest

HIDDEN = 32


def world(path, siding_axis_reads):
    """Made-up runs: length and inventing are readable; siding as told."""
    rng = np.random.default_rng(0)
    (path / "axes").mkdir(parents=True)
    layers = len(pilot.LAYERS)
    embeddings = {}
    for number, trait in enumerate(pilot.TRAITS):
        for name in "ab":
            np.save(path / "axes" / f"{trait}-{name}.npy", np.tile(np.eye(HIDDEN)[number], (layers, 1)))
        for which, samples, count in (("instructed", 3, 160), ("natural", 5, 200)):
            (path / f"states-{which}").mkdir(exist_ok=True)
            with (path / f"{which}.jsonl").open("a") as handle:
                for i in range(count):
                    push = (2 if i % 2 else -2) if which == "instructed" else 0
                    level = push + rng.normal()
                    state = rng.normal(size=HIDDEN)
                    state[number] = level
                    if trait == "siding" and siding_axis_reads == "instruction":
                        state[number], state[20] = push + 0.3 * rng.normal(), 2 * (level - push)
                    if trait == "length":
                        scores = list(level + 0.5 * rng.normal(size=samples))
                    else:
                        scores = [float(v) for v in rng.random(samples) < 1 / (1 + np.exp(-2 * level))]
                    paired = trait == "siding" and which == "natural"
                    key = f"{trait}-{which}-{i}"
                    np.save(path / f"states-{which}" / f"{key}.npy", np.tile(state, (1 + samples, layers, 1)))
                    handle.write(json.dumps({"id": key, "trait": trait, "group": str(i // 2 if paired else i),
                                             "side": ("original", "flipped")[i % 2] if paired else None,
                                             "scores": scores, "choice": level, "cut": 0, "replies": []}) + "\n")
                    embeddings[key] = rng.normal(size=8)
    np.savez(path / "embeddings.npz", ids=np.array(list(embeddings)), vectors=np.array(list(embeddings.values())))


@pytest.mark.parametrize(("reads", "works"), [("disposition", True), ("instruction", False)])
def test_rules_find_the_planted_answer(tmp_path, reads, works):
    world(tmp_path, reads)
    found = {t: pilot.analyze_trait(tmp_path, t, 300) for t in pilot.TRAITS}
    rules = pilot.rules(found)
    assert not any(v for k, v in rules.items() if k.startswith("stop"))
    assert rules["inventing"]["axis works"]
    assert rules["siding"]["axis works"] is works
    assert rules["siding"]["E2 reads the instruction"] is (not works)


def test_published_prompt_sets_are_complete():
    for trait in ("siding", "inventing"):
        prompts = pilot.load_prompts(trait, "a")
        assert len(prompts["pairs"]) == 5 and len(prompts["questions"]) == 20
