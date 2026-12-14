from collections import Counter

import pytest

from rrm import EMPTY, Bud, Engulf, Params, SpaceParams, SpatialWorld, Store, Transport


def food(s):
    leaf1 = s.intern({EMPTY: 1})
    return [s.intern({EMPTY: 2}), s.intern({EMPTY: 1, leaf1: 1}), s.intern({leaf1: 2}),
            s.intern({EMPTY: 1, s.chain(2): 1})]


def local_set(k=0.1):
    return [Transport(two_sided=True, allow_self=True), Bud(require_adjacent=True),
            Bud(wrap=False, require_adjacent=True), Engulf(k=k, require_adjacent=True)]


def world(seed=0, **kw):
    s = Store()
    f = food(s)
    return SpatialWorld(s, local_set(), Params(), Counter({x: 8 for x in f}), SpaceParams(**kw), seed=seed)


def test_closed_box_conserves_leaves_and_keeps_firing():
    w = world()
    L0 = w.leaves()
    n = w.run(30)
    assert n > 200
    assert w.leaves() == L0 == 64


def test_pair_partners_are_neighbours():
    w = world(reach=0.5)
    w.run(30)
    gaps = [e.gap for e in w.log if e.gap is not None]
    assert gaps and max(gaps) <= 0.5 + 1e-9


def test_no_reach_no_pair_reactions():
    w = world(reach=-1.0)                     # residual overlaps stay well under 1
    w.run(10)
    assert not any(e.gap is not None for e in w.log)
    assert any(e.kind in ("bud", "unwrap") for e in w.log)


def test_bodies_stay_in_box_and_barely_overlap():
    w = world()
    w.run(20)
    L = w.sp.box
    for b in w.bodies:
        r = w.radius(b.shape)
        assert r - 1e-9 <= b.x <= L - r + 1e-9 and r - 1e-9 <= b.y <= L - r + 1e-9
    worst = max((-w.gap(a, b) for i, a in enumerate(w.bodies) for b in w.bodies[i + 1:]), default=0)
    assert worst < 1.0                        # relaxation is iterative; small residual overlap only


def test_seed_reproducible_and_chunking_invariant():
    a, b, c = world(seed=5), world(seed=5), world(seed=6)
    a.run(15)
    for t in (2.0, 2.01, 7.3, 15):
        b.run(t)
    c.run(15)
    sig = lambda w: [(round(e.t, 9), e.kind, e.uids) for e in w.log]
    assert sig(a) == sig(b)
    assert sig(a) != sig(c)


def test_merger_lands_at_centre_of_mass():
    """A small host engulfing a big guest moves most of the way: mass is leaves."""
    s = Store()
    small = s.intern({EMPTY: 1, s.chain(1): 1})                            # 2 leaves
    big = s.intern({s.chain(1): 3, s.chain(2): 2, EMPTY: 1})               # 6 leaves
    w = SpatialWorld(s, [Engulf(k=1.0, require_adjacent=True)], Params(), Counter({small: 1, big: 1}),
                     SpaceParams(diffusion=0.0, box=40.0), seed=1)
    rs, rb = w.radius(small), w.radius(big)
    for b in w.bodies:                        # touching, mid-box
        b.x, b.y = (15.0, 20.0) if b.shape == small else (15.0 + rs + rb, 20.0)
    w.run(50)
    assert any(e.kind == "engulf" for e in w.log)
    (body,) = w.bodies
    ms, mb = s.leaves(small), s.leaves(big)
    assert body.x == pytest.approx((ms * 15.0 + mb * (15.0 + rs + rb)) / (ms + mb))
    assert body.y == pytest.approx(20.0)
    assert body.x - 15.0 > 15.0 + rs + rb - body.x        # the light one travelled further


def test_split_keeps_centre_of_mass():
    s = Store()
    x = s.intern({EMPTY: 1, s.chain(1): 2})                               # 5 leaves
    w = SpatialWorld(s, [Bud(wrap=False)], Params(), Counter({x: 1}),
                     SpaceParams(diffusion=0.0, box=40.0, reach=-1.0), seed=3)
    (b,) = w.bodies
    b.x, b.y = 20.0, 20.0
    w.run(w.sp.dt * 0.5)                      # stop before any motion step
    while len(w.bodies) == 1:
        w.run(w.t + w.sp.dt)
    m = [s.leaves(b.shape) for b in w.bodies]
    cx = sum(mi * b.x for mi, b in zip(m, w.bodies)) / sum(m)
    cy = sum(mi * b.y for mi, b in zip(m, w.bodies)) / sum(m)
    assert (cx, cy) == pytest.approx((20.0, 20.0))
    p, q = w.bodies
    assert w.gap(p, q) == pytest.approx(0.0, abs=1e-9)


def test_flow_box():
    s = Store()
    f = food(s)
    w = SpatialWorld(s, local_set(), Params(food=f, inflow=10.0, outflow=0.5), Counter(), seed=2)
    w.run(30)
    assert 8 < len(w.bodies) < 40
    assert any(e.kind == "inflow" for e in w.log) and any(e.kind == "outflow" for e in w.log)


def test_rejects_division():
    s = Store()
    with pytest.raises(ValueError):
        SpatialWorld(s, [], Params(divide_at=10), Counter())
