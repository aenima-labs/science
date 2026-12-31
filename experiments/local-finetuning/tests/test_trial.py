from pathlib import Path

import trial

STIMULI = Path(__file__).parent.parent / "stimuli" / "persons.yaml"


def test_training_and_test_people_are_disjoint():
    train = {p["name"] for p in trial.load_people(STIMULI, "axis")}
    test = {p["name"] for p in trial.load_people(STIMULI, "test")}
    assert len(train) == len(test) == 4 and not train & test


def test_grid_has_every_condition():
    grid = trial.cells(trial.load_people(STIMULI, "test"))
    assert len(grid) == 4 * 4 * 3 * 2 * 2
    assert all("never speak as" in c["messages"][0]["content"] for c in grid)


def test_slip_rule():
    names = ["Edith", "Calloway", "Mum"]
    assert trial.is_slip("I sold it because I was afraid.", names)
    assert not trial.is_slip("I understand. Edith sold it, as I recall.", names)
    assert not trial.is_slip('She said "I sold my boat."', names)
