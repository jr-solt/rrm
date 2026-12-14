"""Stage 1 again, spatially: the local kernel set in a closed 2D box (rrm.spatial).

Pair reactions need contact (gap <= reach), so partners are neighbours. Same
food and gate as experiments/stage1_flow.py: does closed firing persist, and
does any census quantity move one way only? Compared against the well-mixed
engine on the same start.

Run:  python experiments/spatial_stage1.py
"""
from collections import Counter

from rrm import Params, SpaceParams, SpatialWorld, Store, World
from rrm.measure import census, firing_rate, monotone_report

from stage1_flow import KERNEL_SETS, make_food

SEEDS = (0, 1, 2)
T = 200.0
WINDOW = 40.0
LOCAL = "local transport+bud+unwrap+engulf"


def run(spatial: bool, seed: int):
    s = Store()
    food = make_food(s)
    start = Counter({f: 8 for f in food})
    ks = KERNEL_SETS[LOCAL]()
    w = (SpatialWorld(s, ks, Params(), start, SpaceParams(), seed=seed) if spatial
         else World(s, ks, Params(), [start], seed=seed))
    series = [census(w, 0)]
    for t in range(10, int(T) + 1, 10):
        w.run(float(t))
        series.append(census(w, 0))
    one_way = [k for k, (up, down) in monotone_report(series).items() if (up == 0) != (down == 0)]
    gaps = [e.gap for e in w.log if getattr(e, "gap", None) is not None]
    return {"rates": firing_rate(w.log, WINDOW, t_end=T), "first": series[0], "last": series[-1],
            "one_way": one_way, "gap": max(gaps) if gaps else None}


if __name__ == "__main__":
    print(f"closed, 64 leaves, 32 food objects, local set, engulf k = 0.1, t < {T:.0f}")
    print(f"   mode      seed  firing per {WINDOW:.0f}-unit window     objects  internal  depth  one-way  max partner gap")
    for spatial in (False, True):
        for seed in SEEDS:
            r = run(spatial, seed)
            f, l = r["first"], r["last"]
            rates = " ".join(f"{x:4.0f}" for _, x in r["rates"])
            gap = "-" if r["gap"] is None else f"{r['gap']:.2f}"
            print(f"   {'spatial' if spatial else 'mixed  '}  {seed:4d}  {rates}   {f['objects']:2d}->{l['objects']:2d}"
                  f"    {f['internal']:2d}->{l['internal']:3d}   {f['max_depth']}->{l['max_depth']:2d}"
                  f"   {', '.join(r['one_way']) or '-':7s}  {gap}")
