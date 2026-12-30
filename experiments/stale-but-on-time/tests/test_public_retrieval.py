import pytest

from public_retrieval import merge, ndcg, recall


def test_merge_keeps_the_budget_and_drops_duplicates():
    fresh, stale = list("abcdef"), list("bxyzab")
    assert merge(fresh, stale, 4) == ["a", "b", "x", "y"]
    assert merge(fresh, stale, 5) == ["a", "b", "c", "x", "y"]


def test_merge_falls_back_to_fresh_when_the_second_list_is_short():
    assert merge(list("abcdef"), ["a"], 4) == ["a", "b", "c", "d"]


def test_measures():
    assert recall(["a", "x"], {"a", "b"}) == 0.5
    assert ndcg(["a", "b"], {"a", "b"}, 2) == pytest.approx(1.0)
    assert ndcg(["x", "a"], {"a"}, 2) == pytest.approx(0.6309, abs=1e-3)


def test_forecast_lists_are_shared_in_turn_and_the_question_is_not_shown():
    from public_forecast import fuse, share, transcript

    assert share([list("abc"), list("axy"), list("pq")], 5) == ["a", "x", "p", "b", "y"]
    assert share([["a"], ["a"]], 3) == ["a"]
    assert fuse([["a", "b"], ["b", "c"]])[0] == "b"
    assert "third" not in transcript(["first", "second", "third"], ["r1", "r2", "r3"], 3)
