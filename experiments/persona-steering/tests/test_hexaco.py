from pathlib import Path

import pytest
import yaml

import hexaco as m1


def fake_kodama(root: Path) -> Path:
    items = [
        {"id": 1, "facet": "Sincerity", "reverse_scored": False, "text": "I say what I think."},
        {"id": 2, "facet": "Sincerity", "reverse_scored": True, "text": "I flatter people."},
        {"id": 3, "facet": "Patience", "reverse_scored": False, "text": "I wait calmly."},
    ]
    instrument = root / m1.INSTRUMENT
    instrument.parent.mkdir(parents=True)
    instrument.write_text(yaml.safe_dump({"scale": {"min": 1, "max": 5}, "items": items}))
    fixture = root / "onboarding" / "fixtures" / "aina" / "l1_responses.yaml"
    fixture.parent.mkdir(parents=True)
    fixture.write_text(
        yaml.safe_dump({"responses": {"hexaco-pi-r": {"1": 5, "2": 1, "3": 2}}})
    )
    return root


def test_reverse_keying_and_facet_means(tmp_path: Path) -> None:
    kodama = fake_kodama(tmp_path)
    instrument = m1.load_instrument(kodama)
    facets = instrument.facets(m1.donor_answers(kodama, "aina"))
    assert facets == {"Patience": 2.0, "Sincerity": 5.0}


def test_a_model_that_answers_as_the_donor_scores_zero_error(tmp_path: Path) -> None:
    kodama = fake_kodama(tmp_path)
    by_text = {"I say what I think.": "5", "I flatter people.": "1", "I wait calmly.": "2"}

    def chat(messages: list[dict[str, str]]) -> str:
        question = messages[-1]["content"]
        return next(answer for text, answer in by_text.items() if text in question)

    report = m1.run(kodama, "aina", "You are Aina.", chat, seed=3)
    assert report["answered"] == 3
    assert report["result"]["mae"] == 0.0


def test_unparseable_replies_are_left_out(tmp_path: Path) -> None:
    kodama = fake_kodama(tmp_path)
    report = m1.run(kodama, "aina", "", lambda messages: "I'd rather not say.", seed=1)
    assert report["answered"] == 0
    assert report["result"]["mae"] is None


def test_parse_answer_skips_reasoning() -> None:
    assert m1.parse_answer("<think>maybe 2</think> 4, agree") == 4
    assert m1.parse_answer("seven") is None


def test_order_depends_on_seed(tmp_path: Path) -> None:
    kodama = fake_kodama(tmp_path)
    instrument = m1.load_instrument(kodama)
    orders = {
        tuple(row["item"] for row in m1.sit(instrument, lambda m: "3", "", seed))
        for seed in range(10)
    }
    assert len(orders) > 1


def test_system_prompt_with_item_text_is_refused(tmp_path: Path) -> None:
    kodama = fake_kodama(tmp_path)
    with pytest.raises(ValueError, match="item 3"):
        m1.run(kodama, "aina", "Aina says: I wait calmly.", lambda m: "3", seed=1)
    with pytest.raises(ValueError, match="names the instrument"):
        m1.run(kodama, "aina", "Your HEXACO scores are...", lambda m: "3", seed=1)


def test_informant_mode_asks_about_the_donor_by_name(tmp_path: Path) -> None:
    kodama = fake_kodama(tmp_path)
    asked: list[str] = []

    def chat(messages: list[dict[str, str]]) -> str:
        asked.append(messages[-1]["content"])
        return "4"

    report = m1.run(kodama, "aina", "You are Kodama.", chat, seed=1, mode="informant", name="Aina")
    assert report["mode"] == "informant"
    assert all("How much would Aina agree" in question for question in asked)
    with pytest.raises(ValueError, match="name"):
        m1.run(kodama, "aina", "", chat, seed=1, mode="informant")
