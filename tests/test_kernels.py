import random
from collections import Counter

from rrm.kernels import Bud, Catalysed, Engulf, Transport, container_catalyst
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


def test_bud_and_unwrap_conserve_leaves():
    s, rng = Store(), random.Random(0)
    a, b, _ = soup(s)
    single = s.intern({a: 1})
    for wrap in (True, False):
        k = Bud(wrap=wrap)
        assert k.rate(s, single, Counter()) == 0         # A would be empty
        assert k.rate(s, EMPTY, Counter()) == 0
        assert k.rate(s, a, Counter()) > 0
        for x in (a, b):
            for _ in range(50):
                f = k.fire(s, x, Counter(), rng)
                assert len(f.produced) == 2
                assert sum(s.leaves(y) for y in f.produced) == s.leaves(x)


def internal(s, ids):
    return sum(s.nodes(i) - s.leaves(i) for i in ids)


def test_bud_adds_an_internal_node_and_keeps_the_child_pool():
    s, rng = Store(), random.Random(1)
    a, _, _ = soup(s)
    for _ in range(50):
        f = Bud().fire(s, a, Counter(), rng)
        assert internal(s, f.produced) == internal(s, [a]) + 1
        pool = sum((s.children(y) for y in f.produced), Counter())
        assert pool == s.children(a)


def test_unwrap_conserves_nodes():
    s, rng = Store(), random.Random(2)
    a, _, _ = soup(s)
    for _ in range(50):
        f = Bud(wrap=False).fire(s, a, Counter(), rng)
        assert sum(s.nodes(y) for y in f.produced) == s.nodes(a)


def test_engulf_conserves_leaves_and_nodes_and_reverses_unwrap():
    s, rng = Store(), random.Random(3)
    a, b, c = soup(s)
    k = Engulf()
    assert k.rate(s, EMPTY, EMPTY, Counter()) == 0
    assert k.rate(s, a, c, Counter()) > 0                 # no adjacency needed
    assert k.rate(s, a, a, Counter()) > 0                 # identical siblings allowed
    for x, y in [(a, b), (a, c), (a, a), (a, EMPTY), (EMPTY, b)]:
        for _ in range(20):
            f = k.fire(s, x, y, Counter(), rng)
            (z,) = f.produced
            assert s.leaves(z) == s.leaves(x) + s.leaves(y)
            assert s.nodes(z) == s.nodes(x) + s.nodes(y)
    # every unwrap product pair can be engulfed back into the original
    for _ in range(20):
        host, guest = Bud(wrap=False).fire(s, a, Counter(), rng).produced
        assert s.intern(s.children(host) + Counter({guest: 1})) == a
        assert k.rate(s, host, guest, Counter()) > 0


def test_adjacent_bud_releases_only_repeated_children():
    s, rng = Store(), random.Random(4)
    leaf1 = s.intern({EMPTY: 1})
    a = s.intern({EMPTY: 2, leaf1: 1})                  # only EMPTY is repeated
    b = s.intern({EMPTY: 1, leaf1: 1})                  # nothing repeated
    k = Bud(require_adjacent=True)
    assert k.rate(s, b, Counter()) == 0
    assert k.rate(s, a, Counter()) == 2 / 3              # 2 of 3 child copies allowed
    for _ in range(20):
        rest, bud = k.fire(s, a, Counter(), rng).produced
        assert bud == leaf1 and s.adjacent(rest, bud)    # {EMPTY} released, A still holds EMPTY


def test_two_sided_transport_bars_moves_that_break_adjacency():
    s = Store()
    x, y = s.intern({EMPTY: 1}), s.chain(2)
    a = s.intern({x: 1, y: 1})
    b = s.intern({x: 1})
    # moving x from a to b leaves {y} and {x, x}: no shared child, barred
    mv = Transport(two_sided=True).moves(s, a, b)
    assert (a, b, x, 0.25) not in mv and (a, b, y, 0.25) in mv
    assert Transport(two_sided=True).rate(s, a, b, Counter()) < Transport().rate(s, a, b, Counter())


def local_kernels():
    return [Transport(two_sided=True, allow_self=True), Bud(require_adjacent=True),
            Bud(wrap=False, require_adjacent=True), Engulf(require_adjacent=True)]


def test_local_kernel_set_is_reversible_move_by_move():
    """Every firing of the local set has its exact reverse allowed."""
    from rrm.sim import Params, World
    s = Store()
    leaf1 = s.intern({EMPTY: 1})
    food = [s.intern({EMPTY: 2}), s.intern({EMPTY: 1, leaf1: 1}), s.intern({leaf1: 2}),
            s.intern({EMPTY: 1, s.chain(2): 1})]
    T, B, U, E = local_kernels()
    w = World(s, [T, B, U, E], Params(), [Counter({f: 6 for f in food})], seed=5)
    w.run(t_end=200, max_events=1500)
    fired = [e.firing for e in w.log if e.firing is not None]
    assert {f.kernel for f in fired} == {"transport", "bud", "unwrap", "engulf"}
    def same(xs, ys):
        return Counter(xs) == Counter(ys)
    for f in fired:
        if f.kernel == "transport" and len(f.produced) == 2:
            p, q = f.produced
            outs = [[s.remove(src, s.intern({c: 1})), s.union(dst, s.intern({c: 1}))]
                    for src, dst, c, _ in T.moves(s, p, q)]
            assert any(same(o, f.consumed) for o in outs)
        elif f.kernel == "transport":                     # annihilating: reverse is a bud
            (z,) = f.produced
            outs = [[s.remove(z, s.intern({c: 1})), s.intern({c: 1})] for c in B.releasable(s, z)]
            assert any(same(o, f.consumed) for o in outs)
        elif f.kernel == "bud":
            rest, wrapped = f.produced
            assert any(src == wrapped and dst == rest for src, dst, *_ in T.moves(s, rest, wrapped))
        elif f.kernel == "unwrap":
            rest, c = f.produced
            assert E.rate(s, rest, c, Counter()) > 0
        else:                                             # engulf
            (z,) = f.produced
            assert any(same([s.remove(z, s.intern({g: 1})), g], f.consumed)
                       for g in U.releasable(s, z))
