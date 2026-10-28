"""Store arithmetic must match Matula arithmetic exactly (July: "build 3, validate against 1")."""
import random
import sys
from math import gcd
from pathlib import Path

import pytest

from rrm.store import EMPTY, Store, from_matula, to_matula

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "reference"))
oracle = pytest.importorskip("matula_oracle")


def random_tree(store, rng, depth):
    if depth == 0 or rng.random() < 0.25:
        return EMPTY
    return store.intern({random_tree(store, rng, depth - 1): rng.randint(1, 2)
                         for _ in range(rng.randint(1, 3))})


def test_basics():
    s = Store()
    assert s.intern({}) == EMPTY
    one = s.intern({EMPTY: 1})
    assert s.intern({EMPTY: 1}) == one          # hash-consing
    c3 = s.chain(3)
    assert (s.leaves(c3), s.depth(c3), s.nodes(c3)) == (1, 3, 4)
    two = s.intern({EMPTY: 2})
    assert s.leaves(two) == 2 and s.depth(two) == 1
    assert s.lookup({two: 5}) is None


def test_matula_round_trip_and_arithmetic():
    s, rng = Store(), random.Random(1)
    trees = {random_tree(s, rng, 3) for _ in range(60)} - {EMPTY}
    trees = [t for t in trees if to_matula(s, t) < 10**12][:40]
    assert len(trees) > 10
    for t in trees:
        n = to_matula(s, t)
        assert from_matula(s, n) == t
        assert s.leaves(t) == oracle.leaves(n)
        assert s.nodes(t) == oracle.nodes(n)
        assert s.depth(t) == oracle.depth(n)
    for a in trees:
        for b in trees:
            na, nb = to_matula(s, a), to_matula(s, b)
            assert to_matula(s, s.union(a, b)) == na * nb          # union = product
            g = s.shared(a, b)
            assert to_matula(s, g) == gcd(na, nb)                 # shared = gcd
            assert s.adjacent(a, b) == (gcd(na, nb) > 1)
            assert to_matula(s, s.remove(a, g)) == na // gcd(na, nb)
