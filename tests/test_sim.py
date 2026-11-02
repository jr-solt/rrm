from collections import Counter

from rrm.kernels import Bud, Transport
from rrm.sim import Params, World
from rrm.store import EMPTY, Store


def food(s):
    return [s.intern({EMPTY: 2}), s.intern({EMPTY: 1, s.chain(1): 1}), s.intern({s.chain(1): 2})]


def test_closed_compartment_conserves_leaves():
    s = Store()
    f = food(s)
    w = World(s, [Transport()], Params(), [Counter({f[0]: 5, f[1]: 5, f[2]: 5})], seed=3)
    L0 = w.leaves()
    n = w.run(t_end=50, max_events=3000)
    assert n > 100
    assert w.leaves() == L0


def test_inflow_outflow_balance():
    s = Store()
    f = food(s)
    w = World(s, [], Params(food=f, inflow=20.0, outflow=1.0), [Counter()], seed=1)
    w.keep_log = False
    samples, t_next = [], 5.0
    while w.t < 400:
        w.step()
        if w.t >= t_next:
            samples.append(w.comps[0].size())
            t_next += 1.0
    mean = sum(samples) / len(samples)
    assert 17 < mean < 23                           # Poisson mean inflow/outflow = 20


def test_division_partitions_and_culls():
    s = Store()
    f = food(s)
    w = World(s, [Transport()], Params(food=f, inflow=5.0, divide_at=30, max_compartments=4),
              [Counter({f[0]: 10})], seed=2)
    w.run(t_end=200, max_events=20000)
    divs = [e for e in w.log if e.kind == "divide"]
    assert divs
    assert len(w.comps) <= 4
    assert all(c.size() < 30 for c in w.comps)


def test_unary_kernel_in_closed_compartment():
    s = Store()
    f = food(s)
    w = World(s, [Transport(), Bud()], Params(), [Counter({f[0]: 5, f[1]: 5, f[2]: 5})], seed=4)
    L0 = w.leaves()
    w.run(t_end=20, max_events=3000)
    kinds = {e.kind for e in w.log}
    assert {"transport", "bud"} <= kinds
    assert w.leaves() == L0
