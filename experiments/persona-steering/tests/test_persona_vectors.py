from pathlib import Path
from typing import Any

import pytest
import yaml

import persona_vectors as pv

torch = pytest.importorskip("torch")
transformers = pytest.importorskip("transformers")


class CharTokenizer:
    """A character tokenizer with a chat template, enough for a tiny random model."""

    def apply_chat_template(self, messages: list[dict[str, str]], tokenize: bool, add_generation_prompt: bool) -> str:
        text = "".join(f"<{m['role'][0]}>{m['content']}" for m in messages)
        return text + ("<a>" if add_generation_prompt else "")

    def __call__(self, text: str, add_special_tokens: bool = False, return_tensors: str | None = None) -> dict[str, Any]:
        ids = [ord(ch) % 64 for ch in text]
        return {"input_ids": torch.tensor([ids]) if return_tensors == "pt" else ids}

    def decode(self, ids: Any, skip_special_tokens: bool = True) -> str:
        return "".join(chr(97 + int(i) % 26) for i in ids)


def tiny_model() -> Any:
    torch.manual_seed(0)
    config = transformers.Qwen2Config(
        vocab_size=64,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=3,
        num_attention_heads=2,
        num_key_value_heads=1,
        max_position_embeddings=256,
    )
    return transformers.Qwen2ForCausalLM(config).eval()


def rows() -> list[dict[str, Any]]:
    out = []
    for polarity, system in (("pos", "be warm"), ("neg", "be cold")):
        for question in ("hi?", "how?"):
            out.append({"polarity": polarity, "system": system, "question": question, "reply": f"{polarity} reply", "score": 80 if polarity == "pos" else 10})
    return out


def test_reply_tokens_start_after_the_prompt() -> None:
    ids, start = pv.encode_reply(CharTokenizer(), [{"role": "user", "content": "hi"}], "yo")
    assert len(ids) - start == 2


def test_extract_gives_one_vector_per_hidden_state() -> None:
    model = tiny_model()
    vector = pv.extract(model, CharTokenizer(), rows())
    assert tuple(vector.shape) == (4, 16)
    assert float(vector[0].norm()) > 0


def test_extract_needs_both_polarities() -> None:
    with pytest.raises(ValueError, match="both polarities"):
        pv.extract(tiny_model(), CharTokenizer(), [r for r in rows() if r["polarity"] == "pos"])


def test_steering_moves_the_projection_and_is_removed() -> None:
    model, tokenizer = tiny_model(), CharTokenizer()
    vector = torch.randn(4, 16)
    messages = [{"role": "user", "content": "hello"}]
    base = pv.projection(pv.reply_states(model, tokenizer, messages, "abc")[:, 0], vector, 2)
    with pv.steering(model, vector, [2], coefficient=4.0):
        steered = pv.projection(pv.reply_states(model, tokenizer, messages, "abc")[:, 0], vector, 2)
    after = pv.projection(pv.reply_states(model, tokenizer, messages, "abc")[:, 0], vector, 2)
    assert steered == pytest.approx(base + 4.0 * float(vector[2].norm()), rel=1e-4)
    assert after == pytest.approx(base, rel=1e-5)


def test_capping_raises_projection_to_the_floor() -> None:
    model, tokenizer = tiny_model(), CharTokenizer()
    vector = torch.randn(4, 16)
    messages = [{"role": "user", "content": "hello"}]
    with pv.steering(model, vector, [3], cap=50.0):
        states = pv.reply_states(model, tokenizer, messages, "abcd")
    # every reply token sits at the floor, so the mean does too
    assert pv.projection(states[:, 0], vector, 3) == pytest.approx(50.0, rel=1e-4)
    # tokens already above the floor are left alone
    with pv.steering(model, vector, [3], cap=-1e6):
        free = pv.reply_states(model, tokenizer, messages, "abcd")
    plain = pv.reply_states(model, tokenizer, messages, "abcd")
    assert torch.allclose(free, plain)


def test_generate_runs_under_steering() -> None:
    model = tiny_model()
    with pv.steering(model, torch.randn(4, 16), [1], coefficient=1.0):
        text = pv.generate(model, CharTokenizer(), [{"role": "user", "content": "hi"}], max_new_tokens=3)
    assert len(text) == 3


def test_kept_filters_by_judged_score() -> None:
    data = rows() + [{"polarity": "pos", "score": 30}, {"polarity": "neg", "score": None}]
    assert len(pv.kept(data)) == 4


def test_parse_score() -> None:
    assert pv.parse_score("<think>maybe 10</think>Score: 85") == 85
    assert pv.parse_score("none") is None


def test_steering_passes_needs_order_on_most_questions() -> None:
    good = [
        {"layer": 2, "coefficient": c, "question": f"q{i}", "score": 50 + 20 * c}
        for i in range(20)
        for c in (-2.0, 0.0, 2.0)
    ]
    assert pv.steering_passes(good, 2)
    flat = [dict(row, score=50) for row in good]
    assert not pv.steering_passes(flat, 2)


def test_trait_spec_rejects_shared_questions(tmp_path: Path) -> None:
    path = tmp_path / "t.yaml"
    path.write_text(yaml.safe_dump({"name": "t", "description": "d", "pairs": [{"pos": "a", "neg": "b"}], "extract_questions": ["q"], "eval_questions": ["q"], "rubric": "r"}))
    with pytest.raises(ValueError, match="both extraction and evaluation"):
        pv.TraitSpec.load(path)


def test_draft_spec_checks_counts() -> None:
    import json as _json

    body = {
        "pairs": [{"pos": f"p{i}", "neg": f"n{i}"} for i in range(5)],
        "extract_questions": [f"e{i}" for i in range(20)],
        "eval_questions": [f"v{i}" for i in range(20)],
        "rubric": "r",
    }
    spec = pv.draft_spec("t", "d", lambda m: "<think>x</think>" + _json.dumps(body))
    assert spec["name"] == "t" and len(spec["pairs"]) == 5
    body["eval_questions"] = body["eval_questions"][:3]
    with pytest.raises(ValueError, match="wrong number"):
        pv.draft_spec("t", "d", lambda m: _json.dumps(body))
