import json
import random

import adapter
import pytest
import readout as r
import speed

ITEM = {"id": "x", "tier": "easy", "state": "s", "expected": "b", "gold": {"a": 0.0, "b": 1.0, "c": 0.0},
        "question": {"type": "choice", "instructions": "Which?", "criteria": {"a": "one", "b": "two", "c": "three"}}}


def test_the_answer_is_read_from_the_last_json():
    assert speed.json_answer('Hm {"answer": "a"} no: ```json\n{"answer": "b", "confidence": 0.9}\n```')["answer"] == "b"
    assert speed.json_answer("I cannot say") == {}


def test_every_timed_prompt_starts_differently():
    assert len({speed.fresh("same")[:14] for _ in range(50)}) == 50


def test_training_rows_shuffle_options_and_point_at_the_right_letter():
    letters = set()
    for seed in range(20):
        question, answer = (m["content"] for m in adapter.training_row(ITEM, random.Random(seed))["messages"])
        letters.add(answer)
        assert f"{answer}. b: two" in question
    assert letters == {"A", "B", "C"}


def test_gold_shapes():
    assert adapter.gold_of({"type": "noul"}, {"noul": .3}) == {"yes": .3, "no": .7}
    score = {"type": "score", "criteria": ["low", "high"]}
    assert adapter.gold_of(score, {"probabilities": {"0": .2, "1": .8}}) == {"0": .2, "1": .8}
    with pytest.raises(SystemExit):
        adapter.gold_of(score, {"probabilities": {"low": .2, "high": .8}})


def test_speed_run_and_report(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "load", lambda: [ITEM | {"id": f"i{n}"} for n in range(25)])

    def post(path, body):
        if path == "/v1/systemone":
            return {"answers": {k: {"noul": .5, "probabilities": {"a": 0, "b": 1, "c": 0}} for k in body["questions"]}}
        if body.get("logprobs"):
            return {"logprobs": [{"top_logprobs": [{"token": "A", "logprob": -.1}, {"token": "B", "logprob": -3}]}]}
        keys = body["messages"][0]["content"].count("\nq")
        reply = {f"q{n}": "no" for n in range(keys)} or {"answer": "b"}
        return {"message": {"content": json.dumps(reply)}, "eval_count": 9, "done_reason": "stop"}

    monkeypatch.setattr(r, "post", post)
    files = [tmp_path / f"{n}.jsonl" for n in ("speed-m", "speed-n", "many-m", "many-n")]
    speed.one("m", files[0], False, None)
    speed.one("n", files[1], True, None)
    speed.many("m", files[2], False, None)
    speed.many("n", files[3], True, None)
    text = speed.report(files)
    assert "| m, letter | 25 | 0.000 |" in text and "| m, written | 25 | 1.000 |" in text
    assert "| n, trained | 25 | 1.000 |" in text and "Failed calls: 0" in text
