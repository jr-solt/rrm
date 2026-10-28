import random
from collections import Counter

from rrm.kernels import Catalysed, Transport, container_catalyst
from rrm.store import EMPTY, Store


def soup(s):
    leaf1 = s.intern({EMPTY: 1})
    a = s.intern({EMPTY: 2, leaf1: 1})
    b = s.intern({EMPTY: 1, s.chain(2): 1})
    c = s.intern({s.chain(3): 1})          # shares nothing with a or b
    return a, b, c


def test_transport_conserves_leaves_and_respects_adjacency():
    s, rng = Store(), random.Random(0)
    a, b, c = soup(s)
    k = Transport()
    assert k.rate(s, a, b, Counter()) > 0
    assert k.rate(s, a, c, Counter()) == 0           # not adjacent
    assert k.rate(s, a, a, Counter()) == 0           # identical siblings banned
    for _ in range(200):
        f = k.fire(s, a, b, Counter(), rng)
        before = s.leaves(a) + s.leaves(b)
        after = sum(s.leaves(x) for x in f.produced)
        assert before == after
        assert EMPTY not in f.produced               # empty residue annihilated


def test_catalysis_steepness_and_leak():
    s = Store()
    a, b, _ = soup(s)
    base = Transport()
    assert container_catalyst(s, a, b) is None       # catalyst shape doesn't exist yet
    cat = s.intern({a: 1, b: 1})
    assert container_catalyst(s, a, b) == cat
    k = Catalysed(base, n=2, k0=0.01)
    assert k.rate(s, a, b, Counter()) == 0.01        # leak only
    assert k.rate(s, a, b, Counter({cat: 1})) == 0.01
    assert k.rate(s, a, b, Counter({cat: 4})) == 0.01 + 6   # C(4,2)
    f = k.fire(s, a, b, Counter({cat: 4}), random.Random(0))
    assert f.catalyst == cat and cat not in f.consumed
