"""Instrumentation for the test plan (PLAN.md).

  firing_rate        events per unit time, by kind, in windows       (stage 1)
  census /
  monotone_report    candidate monotone quantities over a run        (stage 1)
  redex_count /
  branching_ratio    new redexes created per firing (July's b)       (stage 1)
  max_raf            Hordijk-Steel maximal RAF of a reaction set     (stage 2)
  reactions_from_log empirical reaction network from a run           (stage 2)
  count_attractors   distinct steady compositions across runs        (stage 4)
  tau                fewest nodes breaking every positive circuit    (stage 4)
  residence_times    flip times of a bistable quantity               (stages 5-6)
"""
from __future__ import annotations

import itertools
from collections import Counter, defaultdict
from dataclasses import dataclass

from .sim import Event, World
from .store import EMPTY


# -- stage 1 ---------------------------------------------------------------------
def firing_rate(log: list[Event], window: float, kinds: set[str] | None = None,
                t_end: float | None = None):
    """[(window_start, rate)] for events whose kind is in `kinds` (None = all kernels).

    Without t_end the last window is partial (it ends at the last event), so
    its rate is biased low. With t_end, exactly the complete windows in
    [0, t_end) are returned, zero after the system halts."""
    sel = [e.t for e in log if (e.firing is not None if kinds is None else e.kind in kinds)]
    if t_end is not None:
        counts = [0] * int(t_end // window)
        for t in sel:
            if t < len(counts) * window:
                counts[int(t // window)] += 1
        return [(i * window, n / window) for i, n in enumerate(counts)]
    if not sel:
        return []
    out, t0, n = [], 0.0, 0
    for t in sel:
        while t >= t0 + window:
            out.append((t0, n / window))
            t0, n = t0 + window, 0
        n += 1
    out.append((t0, n / window))
    return out


def census(world: World, ci: int) -> dict[str, int]:
    """Candidate monotone quantities of compartment ci. Transport alone was
    monotone in `objects`; unwrap is suspected monotone in `internal` and
    `free_leaves`. Leaves are conserved by construction and listed as a check."""
    s, comp = world.store, world.comps[ci].contents
    items = list(comp.items())
    adj = 0
    for x, (a, ma) in enumerate(items):
        for b, mb in items[x + 1:]:
            if s.adjacent(a, b):
                adj += ma * mb
        if s.adjacent(a, a):
            adj += ma * (ma - 1) // 2
    return {
        "objects": sum(comp.values()),
        "leaves": sum(m * s.leaves(i) for i, m in items),
        "internal": sum(m * (s.nodes(i) - s.leaves(i)) for i, m in items),
        "free_leaves": comp.get(EMPTY, 0),
        "max_depth": max((s.depth(i) for i in comp), default=0),
        "shapes": len(comp),
        "adjacent_pairs": adj,
    }


def monotone_report(series: list[dict[str, int]]) -> dict[str, tuple[int, int]]:
    """For each quantity, (steps where it rose, steps where it fell). A quantity
    with zero in either slot moved in one direction only: a candidate monotone."""
    out = {}
    for key in series[0]:
        vals = [d[key] for d in series]
        up = sum(1 for x, y in zip(vals, vals[1:]) if y > x)
        down = sum(1 for x, y in zip(vals, vals[1:]) if y < x)
        out[key] = (up, down)
    return out


def redex_count(world: World, ci: int) -> int:
    """Redexes (objects or copy-pairs) in compartment ci with nonzero rate under any kernel."""
    return sum(1 for _ in world._kernel_channels(world.comps[ci]))


def branching_ratio(world: World, events: int) -> float:
    """Mean (redexes after - redexes before + 1) over kernel firings: the number
    of redexes each firing creates, counting the one it consumed. b < 1 dies
    out, b ~ 1 sustains, b > 1 blows up. Advances the world by `events` events."""
    ratios = []
    for _ in range(events):
        before = [redex_count(world, i) for i in range(len(world.comps))]
        uids = [c.uid for c in world.comps]
        ev = world.step()
        if ev is None:
            break
        if ev.firing is None or ev.compartment not in uids:
            continue
        ci = next(i for i, c in enumerate(world.comps) if c.uid == ev.compartment)
        ratios.append(redex_count(world, ci) - before[uids.index(ev.compartment)] + 1)
    return sum(ratios) / len(ratios) if ratios else float("nan")


# -- stage 2 ---------------------------------------------------------------------
@dataclass(frozen=True)
class Reaction:
    reactants: frozenset
    products: frozenset
    catalysts: frozenset


def reactions_from_log(log: list[Event]) -> set[Reaction]:
    out = set()
    for e in log:
        f = e.firing
        if f is not None and f.catalyst is not None:
            out.add(Reaction(frozenset(f.consumed), frozenset(f.produced), frozenset({f.catalyst})))
    return out


def closure(food: set, reactions) -> set:
    cl = set(food)
    changed = True
    while changed:
        changed = False
        for r in reactions:
            if r.reactants <= cl and not r.products <= cl:
                cl |= r.products
                changed = True
    return cl


def max_raf(reactions, food: set) -> set:
    """Hordijk & Steel (2004): repeatedly drop reactions whose reactants are not
    all producible from the food set, or that have no producible catalyst."""
    R = set(reactions)
    while True:
        cl = closure(food, R)
        keep = {r for r in R if r.reactants <= cl and (r.catalysts & cl)}
        if keep == R:
            return R
        R = keep


# -- stage 4 ---------------------------------------------------------------------
def count_attractors(compositions: list[Counter], tol: float = 0.15):
    """Cluster normalised composition vectors by L1 distance (greedy). Returns
    (number of clusters, representatives)."""
    reps: list[dict] = []
    for c in compositions:
        tot = sum(c.values()) or 1
        v = {k: m / tot for k, m in c.items()}
        for r in reps:
            keys = set(v) | set(r)
            if sum(abs(v.get(k, 0) - r.get(k, 0)) for k in keys) < tol:
                break
        else:
            reps.append(v)
    return len(reps), reps


def tau(signed_edges: dict[tuple[int, int], int]) -> int:
    """Fewest nodes that break every positive circuit of a signed digraph.
    signed_edges[(u, v)] = +1 or -1 for u -> v. Brute force: small graphs only."""
    import networkx as nx
    G = nx.DiGraph()
    for (u, v), s in signed_edges.items():
        G.add_edge(u, v, s=s)
    pos = []
    for cyc in nx.simple_cycles(G):
        sgn = 1
        for u, v in zip(cyc, cyc[1:] + cyc[:1]):
            sgn *= G[u][v]["s"]
        if sgn > 0:
            pos.append(set(cyc))
    if not pos:
        return 0
    nodes = list(G.nodes)
    for k in range(1, len(nodes) + 1):
        for S in itertools.combinations(nodes, k):
            if all(c & set(S) for c in pos):
                return k
    return len(nodes)


# -- stages 5-6 --------------------------------------------------------------------
def residence_times(series: list[tuple[float, float]], low: float, high: float):
    """Times spent in the high and low states of a bistable quantity, with
    hysteresis: a state switches only on crossing the opposite threshold."""
    state, since = None, None
    res = defaultdict(list)
    for t, x in series:
        new = "high" if x >= high else "low" if x <= low else state
        if new != state:
            if state is not None:
                res[state].append(t - since)
            state, since = new, t
    return dict(res)
