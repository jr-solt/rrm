"""July condensation rewrite, ported to the DAG store.

Synchronous, global, deterministic -- exactly the oracle's semantics. Kept only
to validate the store against the Matula oracle (tests/test_oracle_equivalence.py)
and as a regression record of the normalisation result. Not the engine.

The oracle breaks ties and picks "maximal gcd" using the integer order of Matula
numbers. That order is intrinsic to the trees but expensive to compute, so here
it is injected as `order_key`. Any production rule needing an order must choose
an intrinsic one explicitly (see NOTES.md, "Ontology rule").
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable

from .store import EMPTY, Store

OrderKey = Callable[[int], int]


def pair_up(store: Store, children: Counter, key: OrderKey,
            min_depth: int = 1, allow_self: bool = True):
    vals = list(children)
    left = Counter(children)
    pairs: list[tuple[int, int]] = []

    if allow_self:
        for a in vals:
            if children[a] < 2 or a == EMPTY or store.depth(a) < min_depth:
                continue
            if any(b != a and store.shared(a, b) == a for b in vals):
                continue  # tie
            k = children[a] // 2
            pairs += [(a, a)] * k
            left[a] -= 2 * k

    avail = [v for v in vals if left[v] > 0 and v != EMPTY]
    best: dict[int, int] = {}
    for a in avail:
        cand: dict[int, list[int]] = {}
        for b in avail:
            if b == a:
                continue
            g = store.shared(a, b)
            if g != EMPTY and store.depth(g) >= min_depth:
                cand.setdefault(g, []).append(b)
        if not cand:
            continue
        m = max(cand, key=key)
        if len(cand[m]) == 1:
            best[a] = cand[m][0]

    for a in avail:
        b = best.get(a)
        if b is not None and best.get(b) == a and key(a) < key(b):
            if left[a] > 0 and left[b] > 0:
                pairs.append((a, b))
                left[a] -= 1
                left[b] -= 1

    return pairs, +left


def condense_step(store: Store, i: int, key: OrderKey,
                  min_depth: int = 1, allow_self: bool = True) -> int:
    """One synchronous condensation rewrite of the whole tree rooted at i."""
    if i == EMPTY:
        return EMPTY
    children = store.children(i)
    pairs, left = pair_up(store, children, key, min_depth, allow_self)
    new: Counter = Counter()
    if not pairs:
        for a, e in children.items():
            new[condense_step(store, a, key, min_depth, allow_self)] += e
        return store.intern(new)
    for a, b in pairs:
        g = store.shared(a, b)
        for r in (store.remove(a, g), store.remove(b, g)):
            if r != EMPTY:
                new[r] += 1          # residue kept; empty residue annihilated
        new[store.intern({g: 2})] += 1   # condensate {g, g}
    for a, e in left.items():
        new[condense_step(store, a, key, min_depth, allow_self)] += e
    return store.intern(new)
