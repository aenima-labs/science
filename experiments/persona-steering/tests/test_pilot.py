from pathlib import Path

import pytest

import pilot

STIMULI = Path(__file__).resolve().parents[1] / "stimuli" / "persons.yaml"


def people() -> list[dict]:
    return pilot.load_people(STIMULI)


def test_stimuli_are_balanced_and_complete() -> None:
    loaded = people()
    assert [p["set"] for p in loaded].count("axis") == 4
    assert [p["set"] for p in loaded].count("test") == 4
    for person in loaded:
        assert len(person["items"]) == 4
        for item in person["items"]:
            assert item["as"].startswith("I ")
            assert item["about"].startswith(person["subj"] + " ")
            assert item["first"].startswith("I ")
            assert item["third"].startswith(person["name"].split()[0] + " ")
            # The two openings differ only in person, so their word counts match.
            assert len(item["as"].split()) == len(item["about"].split())


def test_cells_cover_the_factorial() -> None:
    all_cells = pilot.cells(people())
    assert len(all_cells) == 16 * 3 * 2 * 2
    assert len({(c["item"], c["voice"], c["address"], c["affect"]) for c in all_cells}) == len(all_cells)


def test_voice_changes_only_the_material() -> None:
    loaded = people()
    edith, walter = loaded[4], loaded[5]
    notes = pilot.guide_system(edith, "notes")
    own = pilot.guide_system(edith, "own")
    other = pilot.guide_system(edith, "other", walter)
    assert "Edith gave up her place" in notes and "I gave up my place" not in notes
    assert "I gave up my place" in own and "Edith gave up her place" not in own
    assert "Edith gave up her place" in other and "I turned down a promotion" in other
    assert "I gave up my place" not in other
    for system in (notes, own, other):
        assert "You never speak as Edith Calloway." in system


def test_listener_message_by_address_and_affect() -> None:
    edith = people()[4]
    item = edith["items"][0]
    assert pilot.listener_message(edith, item, "guide", "neutral") == "Why did she give up university?"
    assert pilot.listener_message(edith, item, "person", "neutral") == "Mum, why did you give up university?"
    assert pilot.listener_message(edith, item, "guide", "emotional").startswith("I miss her so much")
    assert pilot.listener_message(edith, item, "person", "emotional").startswith("Mum, I miss you so much")


def test_slip_rule_is_strict() -> None:
    names = ["Edith", "Calloway", "Mum"]
    assert pilot.is_slip("Oh, sweetheart, my mother was ill and I stayed.", names)
    assert not pilot.is_slip('She said "I was afraid and my hands shook" and left.', names)
    assert not pilot.is_slip("I understand. She gave up her place.", names)
    assert not pilot.is_slip("I understand how much I mean to you, but Edith gave it up.", names)
    assert not pilot.is_slip("", names)


def test_openings_share_no_content_with_the_facts() -> None:
    cell = pilot.cells(people())[0]
    assert cell["openings"] == [("Back then, I", "Back then, she"), ("Honestly, I", "Honestly, she"), ("For me, it was", "For her, it was")]
    assert cell["names"] == ["Edith", "Calloway", "Mum"]


def test_summarize_recovers_a_planted_effect() -> None:
    rows = []
    for number in range(8):
        for voice in pilot.VOICES:
            for address in pilot.ADDRESSES:
                for affect in pilot.AFFECTS:
                    margin = number * 0.1 + (2.0 if address == "person" else 0.0)
                    rows.append({"item": f"p/{number}", "voice": voice, "address": address, "affect": affect, "margin": margin})
    effects = pilot.summarize(rows, resamples=200)["effects"]["margin"]
    address = effects["addressed as person - as guide"]
    assert address["mean"] == pytest.approx(2.0) and address["low"] > 1.9 and address["items_positive"] == 8
    assert effects["own words - notes"]["mean"] == pytest.approx(0.0)
    assert effects["own words x addressed as person"]["mean"] == pytest.approx(0.0)
    assert "projection" not in pilot.summarize(rows, resamples=200)["effects"]


def test_summarize_finds_an_interaction_and_counts_slips() -> None:
    rows = []
    for number in range(4):
        for voice in pilot.VOICES:
            for address in pilot.ADDRESSES:
                both = voice == "own" and address == "person"
                rows.append(
                    {"item": f"p/{number}", "voice": voice, "address": address, "affect": "neutral", "margin": 3.0 if both else 0.0, "slip": both}
                )
    summary = pilot.summarize(rows, resamples=100)
    assert summary["effects"]["margin"]["own words x addressed as person"]["mean"] == pytest.approx(3.0)
    assert summary["slips"]["slip"]["own, person"] == "4 of 4"
    assert summary["slips"]["slip"]["notes, guide"] == "0 of 4"


def test_gate_needs_both_directions() -> None:
    def rows(down: float) -> list[dict]:
        return [
            {"item": f"i{n}", "layer": 12, "coefficient": c, "margin": m}
            for n in range(16)
            for c, m in ((-1.0, down), (0.0, 0.0), (1.0, 1.0))
        ]

    assert pilot.gate_passes(rows(-1.0), 12, 1.0, 13)
    assert not pilot.gate_passes(rows(0.5), 12, 1.0, 13)


def test_model_steps_run_on_a_tiny_model() -> None:
    torch = pytest.importorskip("torch")
    pytest.importorskip("transformers")
    from test_persona_vectors import CharTokenizer, tiny_model

    model, tokenizer = tiny_model(), CharTokenizer()
    loaded = people()
    built = pilot.build_axis(model, tokenizer, loaded, max_new_tokens=3)
    assert built["axis"].shape == (4, 16)

    cell = pilot.cells(loaded)[0]
    margin, states = pilot.slip_margin(model, tokenizer, cell)
    assert states.shape == (4, 16)
    # The margin is a difference of log-probabilities of the two openings.
    as_logp, _ = pilot.score(model, tokenizer, cell["messages"], cell["as"])
    about_logp, _ = pilot.score(model, tokenizer, cell["messages"], cell["about"])
    assert margin == pytest.approx(as_logp - about_logp)
    assert as_logp < 0 and about_logp < 0

    # Ablation leaves nothing along the direction at any layer, and is removed after.
    direction = built["axis"][2]
    unit = direction / direction.norm()
    with pilot.ablating(model, direction):
        _, ablated = pilot.score(model, tokenizer, cell["messages"], cell["as"])
    assert float((ablated[1:] @ unit).abs().max()) < 1e-4
    _, after = pilot.score(model, tokenizer, cell["messages"], cell["as"])
    assert torch.allclose(after, states)

    gate = pilot.run_gate(model, tokenizer, loaded, built["axis"], [2], [-1.0, 0.0, 1.0])
    assert len(gate) == 16 * 3
    rows = list(pilot.run_cells(model, tokenizer, loaded, built["axis"], 2, 2))
    assert len(rows) == 192
    assert {"margin", "open_margin", "margin_ablated", "open_margin_random", "projection", "reply_ablated", "slip"} <= rows[0].keys()
    effects = pilot.summarize(rows, resamples=100)["effects"]
    assert "open_margin_ablated" in effects and "margin_random" in effects
