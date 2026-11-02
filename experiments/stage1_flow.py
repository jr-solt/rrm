"""Stage 1 (PLAN.md): does a kernel keep firing on its own, or only because of inflow?

Kernel sets, built up from Transport alone (failed 2026-10-28: coarsens):
  unwrap    a = A + {c} -> A, c        bud     a = A + {c} -> A, {c}
  engulf    a, b -> a + {b}            (the reverse of unwrap)
"free transport" drops Transport's adjacency precondition and allows identical
siblings, so every move has its reverse. "local" keeps adjacency but checks it
on both sides of every move, which also gives every move its reverse (NOTES.md). Engulf is a
pair rate (~n^2) against unwrap's per-object rate (~n), so ENGULF_K acts like
an inverse volume: high condenses into giants, low evaporates into bare leaves.

A. Closed compartment, no flow. July proved every monotone kernel terminates
   here. Measure firing over time, the branching ratio b, and candidate
   monotone quantities directly (rrm.measure.census): a quantity that only
   ever moves one way is a monotone, and the kernel set is suspect.
   Also checks the child pool (multiset of children of top-level objects).
B. Flow reactor: food in, dilution out. At steady state, how much of the
   compartment is shapes the food set doesn't contain (made in place)?
   Then stop inflow and watch the material wash out.

Gate: if firing is driven only (dies with the material, a monotone quantity,
no persistent non-food shapes), redesign the kernel before Stage 2.

Run:  python experiments/stage1_flow.py
"""
from collections import Counter

from rrm import EMPTY, Bud, Engulf, Params, Store, Transport, World
from rrm.measure import branching_ratio, census, firing_rate, monotone_report

KERNEL_SETS = {
    "transport": lambda: [Transport()],
    "transport+unwrap": lambda: [Transport(), Bud(wrap=False)],
    "transport+bud": lambda: [Transport(), Bud()],
    "transport+unwrap+engulf": lambda: [Transport(), Bud(wrap=False), Engulf(k=ENGULF_K)],
    "transport+bud+unwrap+engulf": lambda: [Transport(), Bud(), Bud(wrap=False),
                                            Engulf(k=ENGULF_K)],
    "free transport+bud+unwrap+engulf": lambda: [
        Transport(require_adjacent=False, allow_self=True), Bud(), Bud(wrap=False),
        Engulf(k=ENGULF_K)],
    "local transport+bud+unwrap+engulf": lambda: [
        Transport(two_sided=True, allow_self=True), Bud(require_adjacent=True),
        Bud(wrap=False, require_adjacent=True), Engulf(k=ENGULF_K, require_adjacent=True)],
}
ENGULF_K = 0.1
SEEDS = (0, 1, 2)
T_CLOSED = 400.0
WINDOW = 50.0


def make_food(s: Store) -> list[int]:
    leaf1 = s.intern({EMPTY: 1})
    return [
        s.intern({EMPTY: 2}),
        s.intern({EMPTY: 1, leaf1: 1}),
        s.intern({leaf1: 2}),
        s.intern({EMPTY: 1, s.chain(2): 1}),
    ]


def child_pool(w: World, ci: int = 0) -> Counter:
    """Multiset of the children of every top-level object in compartment ci."""
    out = Counter()
    for i, m in w.comps[ci].contents.items():
        for c, k in w.store.children(i).items():
            out[c] += m * k
    return out


def closed(kernels, seed):
    s = Store()
    food = make_food(s)
    w = World(s, kernels(), Params(), [Counter({f: 8 for f in food})], seed=seed)
    pool0 = child_pool(w)
    series = [census(w, 0)]
    b = branching_ratio(w, 300)              # advances the world 300 events
    series.append(census(w, 0))
    while w.t < T_CLOSED:
        if w.step() is None:
            break
        series.append(census(w, 0))
    return {
        "b": b, "rates": firing_rate(w.log, window=WINDOW, t_end=T_CLOSED), "made": len(s),
        "first": series[0], "last": series[-1], "moves": monotone_report(series),
        "halted": w.t < T_CLOSED, "pool_conserved": child_pool(w) == pool0, "t": w.t,
    }


def flow(kernels, seed):
    s = Store()
    food = make_food(s)
    p = Params(food=food, inflow=20.0, outflow=0.5)
    w = World(s, kernels(), p, [Counter()], seed=seed)
    w.run(t_end=40, max_events=40000)
    comp = w.comps[0].contents
    total = sum(comp.values())
    nonfood = sum(m for i, m in comp.items() if i not in food)
    t_stop, n_stop = w.t, len(w.log)
    w.p.inflow = 0.0
    w.run(t_end=t_stop + 8)
    after = sum(1 for e in w.log[n_stop:] if e.firing is not None)
    return {"objects": total, "nonfood": nonfood, "shapes": len(comp),
            "after": after, "size_after": w.comps[0].size()}


def one_way(moves):
    """Quantities that changed and only ever moved one way."""
    return [k for k, (up, down) in moves.items() if (up == 0) != (down == 0)]


def report(name):
    print(f"\n=== {name} ===")
    print(f"A. closed compartment (no flow), 64 leaves, 32 food objects, t < {T_CLOSED:.0f}")
    print(f"   seed  b(300)  firing per {WINDOW:.0f}-unit window          objects  internal  "
          "depth  free  made  one-way")
    runs = [closed(KERNEL_SETS[name], seed) for seed in SEEDS]
    for seed, r in zip(SEEDS, runs):
        f, l = r["first"], r["last"]
        ow = one_way(r["moves"])
        halt = f"  HALTED at t={r['t']:.0f}" if r["halted"] else ""
        series = " ".join(f"{x:3.0f}" for _, x in r["rates"])
        print(f"   {seed:4d}  {r['b']:6.2f}  {series}  {f['objects']:2d}->{l['objects']:2d}"
              f"   {f['internal']:2d}->{l['internal']:3d}  {f['max_depth']}->{l['max_depth']:2d}"
              f"  {l['free_leaves']:4d}  {r['made']:4d}  {', '.join(ow) or '-'}{halt}")
    r0 = runs[0]
    invariant = [k for k, (u, d) in r0["moves"].items() if u == d == 0]
    print(f"   never moved (seed 0): {', '.join(invariant)}; "
          f"internal - objects: {r0['first']['internal'] - r0['first']['objects']} -> "
          f"{r0['last']['internal'] - r0['last']['objects']}; "
          f"child pool conserved: {all(r['pool_conserved'] for r in runs)}")
    print("B. flow reactor (inflow 20, dilution 0.5), t = 40, then inflow stopped for 8")
    for seed in SEEDS:
        fl = flow(KERNEL_SETS[name], seed)
        print(f"   seed {seed}: {fl['objects']} objects, {fl['nonfood']} non-food "
              f"({100 * fl['nonfood'] / max(1, fl['objects']):.0f}%), {fl['shapes']} shapes; "
              f"after stop: {fl['objects']} -> {fl['size_after']} objects, "
              f"{fl['after']} firings")
    return runs


def verdict(name, runs):
    # the first window is the transient from the food start; compare against the second
    sustained = all(r["rates"][-1][1] > 0.5 * r["rates"][1][1] and not r["halted"] for r in runs)
    monotone = sorted({k for r in runs for k in one_way(r["moves"])})
    if sustained and not monotone:
        out = (f"{name}: closed firing persists and no quantity is one-way. "
               "Gate 1 passes on its wording.")
        if all(r["pool_conserved"] for r in runs):
            out += ("\n      But the child pool is conserved exactly: the kernels only regroup a fixed"
                    "\n      multiset of children into new boxes, so nothing new forms below the top"
                    "\n      level. Stationary firing here is equilibrium, not metabolism.")
        return out
    if monotone:
        return (f"{name}: one-way quantities {', '.join(monotone)}"
                + ("" if sustained else "; closed firing decays or halts") + ". Gate 1 fails.")
    grown = [r["last"]["internal"] / r["first"]["internal"] for r in runs]
    if min(grown) > 2:
        return (f"{name}: internal nodes run away (x{min(grown):.1f}-{max(grown):.1f}): wrapping"
                " accumulates into a few deep objects and firing dies. Gate 1 fails.")
    return f"{name}: closed firing decays with no one-way quantity found: inspect."


if __name__ == "__main__":
    results = {name: report(name) for name in KERNEL_SETS}
    print("\nVerdict:")
    for name, runs in results.items():
        print("   " + verdict(name, runs))
