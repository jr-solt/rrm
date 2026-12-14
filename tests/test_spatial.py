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


def test_engulf_keeps_host_in_place():
    s = Store()
    x = s.intern({EMPTY: 1, s.chain(1): 1})
    y = s.intern({s.chain(1): 1, s.chain(2): 1})
    w = SpatialWorld(s, [Engulf(k=1.0, require_adjacent=True)], Params(), Counter({x: 1, y: 1}),
                     SpaceParams(diffusion=0.0, box=20.0), seed=1)
    rx, ry = w.radius(x), w.radius(y)
    for b in w.bodies:                        # touching, mid-box
        b.x, b.y = (10.0, 10.0) if b.shape == x else (10.0 + rx + ry, 10.0)
    pos = {b.shape: (b.x, b.y) for b in w.bodies}
    w.run(50)
    e = next(e for e in w.log if e.kind == "engulf")
    (prod,) = e.firing.produced
    host = next(sh for sh in (x, y) if all(s.children(prod)[c] >= m for c, m in s.children(sh).items()))
    (body,) = w.bodies
    assert body.shape == prod
    assert (body.x, body.y) == pytest.approx(pos[host])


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
