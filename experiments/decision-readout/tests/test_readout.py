"""The readout against a stand-in model whose bias and knowledge are known."""

import json
import math

import pytest
import readout as r


def token(text, p):
    return {"token": text, "logprob": math.log(p)}


def test_letters_are_summed_and_missing_ones_bounded():
    p, mass, missing = r.letter_probabilities([token("A", .5), token(" A", .1), token("B", .3), token("x", .01)], 3)
    assert mass == pytest.approx(.9) and missing == 1
    assert p[0] == pytest.approx(.6 / .91) and sum(p) == pytest.approx(1)
    with pytest.raises(ValueError):
        r.letter_probabilities([token("The", .9)], 2)


def test_orders_put_each_label_in_each_position():
    assert len(r.orders(list("abcd"))) == 8 and len(r.orders(["yes", "no"])) == 2
    for place in range(4):
        assert sorted(o[place] for o in r.rotations(list("abcd"))) == list("abcd")


def test_averaging_removes_a_pure_position_bias():
    bias, truth = [.7, .2, .1], {"a": .2, "b": .5, "c": .3}
    rows = []
    for order in r.rotations(list("abc")):
        raw = {k: truth[k] * bias[i] for i, k in enumerate(order)}
        rows.append({k: v / sum(raw.values()) for k, v in raw.items()})
    assert r.pick(rows[0]) == "a"
    assert r.average(rows) == pytest.approx(truth)


def test_ece_and_brier():
    assert r.ece([(.95, True)] * 95 + [(.95, False)] * 5) == pytest.approx(0)
    assert r.ece([(.95, False)] * 10) == pytest.approx(.95)
    assert r.brier({"a": 1.0, "b": 0.0}, "b") == 2


def test_items_are_the_fifty_markers():
    items = r.persona_items()
    assert len(items) == 50 and items[1]["text"] == "I don't talk a lot."
    assert [sum(i["key"] > 0 for i in items if i["trait"] == t) for t in r.ITEMS] == [5, 6, 6, 2, 7]


def test_whole_run_with_a_biased_model(tmp_path, monkeypatch):
    questions = [{"id": f"q{n}", "state": "s", "expected": "abc"[n % 3],
                  "question": {"type": "choice", "instructions": f"{'abc'[n % 3]}?",
                               "criteria": {"a": "", "b": "", "c": ""}}} for n in range(9)]
    monkeypatch.setattr(r, "DATA", tmp_path)
    for tier in r.FILES:
        rows = questions if tier == "easy" else []
        (tmp_path / f"{tier}.jsonl").write_text("\n".join(json.dumps(q) for q in rows))

    def post(path, body):
        """Knows the answer, but likes position A more."""
        prompt = body["messages"][0]["content"]
        wanted = prompt.split("Question: ")[1][0] if "Question: " in prompt else None
        shown = [line for line in prompt.splitlines() if line[1:3] == ". "]
        raw = [(5 if i == 0 else 1) * (3 if line[3:] == wanted else 1) for i, line in enumerate(shown)]
        return {"prompt_eval_count": 9, "logprobs": [{"top_logprobs": [
            token(r.LETTERS[i], v / sum(raw)) for i, v in enumerate(raw)]}]}

    monkeypatch.setattr(r, "post", post)
    out, who = tmp_path / "m.jsonl", tmp_path / "p.jsonl"
    r.decide("m", out, False, None)
    size = len(out.read_text().splitlines())
    r.decide("m", out, False, None)  # a second run adds nothing
    assert len(out.read_text().splitlines()) == size == 9 * 6
    r.persona("m", who, None)
    text = r.report([out], [who])
    assert "| m raw | 9/9 | 0.333 |" in text and "| m averaged | 9/9 | 1.000 |" in text
    assert "0.667 (9) |" in text or "1.000 (9) |" in text
    # A model that only likes position A has no personality: neutral once orders are averaged.
    s = r.trait_scores(who)
    assert r.centre(s, "extraversion", "agree") == pytest.approx(3)
    assert abs(s["stability", "agree", "up"] - s["stability", "agree", "down"]) > .5
