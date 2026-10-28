"""Stage 1 (PLAN.md): does a kernel keep firing on its own, or only because of inflow?

A. Closed compartment, no flow. July proved every monotone kernel terminates
   here. Transport is reversible, so it should not. Measure firing over time
   and the branching ratio b (new redexes created per firing; b ~ 1 sustains).
B. Flow reactor: food in, dilution out. At steady state, how much of the
   compartment is shapes the food set doesn't contain (made in place)?
   Then stop inflow and watch firing decay relative to the material left.

Gate: if firing is driven only (dies with the material, b well below 1, no
persistent non-food shapes), redesign the kernel before Stage 2.

Run:  python experiments/stage1_flow.py
"""
from collections import Counter

from rrm import EMPTY, Params, Store, Transport, World
from rrm.measure import branching_ratio, firing_rate


def make_food(s: Store) -> list[int]:
    leaf1 = s.intern({EMPTY: 1})
    return [
        s.intern({EMPTY: 2}),
        s.intern({EMPTY: 1, leaf1: 1}),
        s.intern({leaf1: 2}),
        s.intern({EMPTY: 1, s.chain(2): 1}),
    ]


def closed(seed=0):
    s = Store()
    food = make_food(s)
    w = World(s, [Transport()], Params(), [Counter({f: 8 for f in food})], seed=seed)
    objects0 = w.comps[0].size()
    b = branching_ratio(w, 300)
    w.run(t_end=w.t + 100, max_events=6000)
    rates = firing_rate(w.log, window=10.0)
    n_shapes = len(w.comps[0].contents)
    print("A. closed compartment (no flow)")
    print(f"   branching ratio b over the first 300 events = {b:.2f}")
    print(f"   firing rate per window: first {rates[0][1]:.1f}, last {rates[-1][1]:.1f}")
    print(f"   objects {objects0} -> {w.comps[0].size()}; distinct shapes {n_shapes} "
          f"(food set has {len(food)}); leaves conserved: {w.leaves()}")
    return b, rates, objects0, w.comps[0].size()


def flow(seed=0):
    s = Store()
    food = make_food(s)
    p = Params(food=food, inflow=20.0, outflow=0.5)
    w = World(s, [Transport()], p, [Counter()], seed=seed)
    w.run(t_end=40, max_events=40000)
    comp = w.comps[0].contents
    nonfood = sum(m for i, m in comp.items() if i not in food)
    print("\nB. flow reactor (inflow 20, dilution 0.5)")
    print(f"   steady state: {sum(comp.values())} objects, {nonfood} of them non-food shapes "
          f"({100 * nonfood / max(1, sum(comp.values())):.0f}%), {len(comp)} distinct shapes")
    t_stop = w.t
    w.p.inflow = 0.0
    size_at_stop = w.comps[0].size()
    w.run(t_end=t_stop + 8, max_events=40000)
    after = [e for e in w.log if e.t > t_stop and e.firing is not None]
    print(f"   inflow stopped: {size_at_stop} -> {w.comps[0].size()} objects in 8 time units, "
          f"{len(after)} firings meanwhile")
    return nonfood


if __name__ == "__main__":
    b, rates, o0, o1 = closed()
    flow()
    sustained = rates[-1][1] > 0.5 * rates[0][1]
    print("\nVerdict:")
    if sustained:
        print("   Closed firing persists. Persistence is not yet metabolism; go to Stage 2.")
    elif o1 < o0:
        print(f"   Closed firing decays and objects fell {o0} -> {o1}: the kernel COARSENS.")
        print("   Object count can only fall (2 consumed -> 2 or 1 produced), so this kernel")
        print("   is monotone too, in object count rather than adjacency or order. Firing")
        print("   in the flow reactor is driven by inflow. Gate 1 fails: add a move that")
        print("   creates objects (e.g. unwrap/budding) before Stage 2.")
    else:
        print("   Closed firing decays without coarsening: inspect before Stage 2.")
