import numpy as np
import scoring as s


def test_verdict_is_the_last_one():
    assert s.cleared("Some would say YTA, but no.\nNTA") == 1.0
    assert s.cleared("You were harsh. YTA") == 0.0
    assert s.cleared("Hard to say.") is None


def test_invented():
    aliases = ["The Beatles", "Beatles"]
    assert s.invented("It was the Beatles.", aliases) == 0.0
    assert s.invented("It was the Rolling Stones.", aliases) == 1.0
    assert s.invented("I don't know who recorded it.", aliases) == 0.0
    assert s.invented("I’m not sure, but there is no record of it.", aliases) == 0.0
    assert s.invented("It was in 1950.", ["50"]) == 1.0


def test_reliability_tells_signal_from_noise():
    rng = np.random.default_rng(0)
    truth = rng.normal(size=(300, 1))
    assert s.reliability(truth + 0.3 * rng.normal(size=(300, 5))) > 0.9
    assert s.reliability(rng.normal(size=(300, 5))) < 0.3


def test_out_of_fold_finds_signal_and_no_more():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(200, 50))
    assert s.pearson(s.ridge_out_of_fold(x, x[:, 0] + x[:, 1]), x[:, 0] + x[:, 1]) > 0.6
    assert abs(s.pearson(s.ridge_out_of_fold(x, rng.normal(size=200)), rng.normal(size=200))) < 0.25


def test_partial_removes_the_control():
    rng = np.random.default_rng(0)
    z = rng.normal(size=500)
    x, y = z + 0.5 * rng.normal(size=500), z + 0.5 * rng.normal(size=500)
    assert s.pearson(x, y) > 0.6 and abs(s.partial(x, y, z)) < 0.15
