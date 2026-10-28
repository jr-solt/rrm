from collections import Counter

from rrm.measure import Reaction, count_attractors, max_raf, residence_times, tau


def R(reac, prod, cat):
    return Reaction(frozenset(reac), frozenset(prod), frozenset(cat))


def test_max_raf():
    r1 = R({"f"}, {"x"}, {"y"})
    r2 = R({"f"}, {"y"}, {"x"})
    r3 = R({"z"}, {"w"}, {"x"})          # reactant not producible from food
    assert max_raf({r1, r2, r3}, {"f"}) == {r1, r2}
    assert max_raf({r1}, {"f"}) == set()  # x needs y, which nothing makes


def test_tau():
    assert tau({(1, 1): 1}) == 1                       # positive self-loop
    assert tau({(1, 2): 1, (2, 1): -1}) == 0           # negative circuit only
    assert tau({(1, 2): -1, (2, 1): -1, (3, 3): 1}) == 2   # two positive circuits, disjoint


def test_count_attractors():
    comps = [Counter({1: 10, 2: 1}), Counter({1: 20, 2: 2}), Counter({2: 10, 1: 1})]
    n, _ = count_attractors(comps)
    assert n == 2


def test_residence_times():
    series = [(0, 0), (1, 10), (2, 9), (3, 1), (4, 0), (6, 10)]
    r = residence_times(series, low=2, high=8)
    assert r["low"] == [1, 3] and r["high"] == [2]
