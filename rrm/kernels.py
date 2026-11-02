"""Stochastic pair kernels.

A kernel acts on two sibling objects a, b inside one compartment. It gives a
propensity (rate) for one unordered pair of copies, and when chosen it returns
what is consumed and what is produced. The engine (sim.py) handles timing.

Two relaxations of the July constraint set live here:
  * determinism   -- firing is random; directions and choices are sampled
  * context-freedom -- `Catalysed` lets a rule's rate depend on a third object
                       in the same compartment (the catalyst)

Every design choice that is genuinely open is a parameter or a pluggable
function, with the July/plan default and a note saying it is a choice.
"""
from __future__ import annotations

import random
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from math import comb
from typing import Protocol

from .store import EMPTY, Store


@dataclass
class Firing:
    kernel: str
    consumed: list[int]
    produced: list[int]
    catalyst: int | None = None


class PairKernel(Protocol):
    name: str
    arity: int                   # 2

    def rate(self, store: Store, a: int, b: int, contents: Counter) -> float: ...

    def fire(self, store: Store, a: int, b: int, contents: Counter,
             rng: random.Random) -> Firing: ...


class UnaryKernel(Protocol):
    name: str
    arity: int                   # 1

    def rate(self, store: Store, a: int, contents: Counter) -> float: ...

    def fire(self, store: Store, a: int, contents: Counter,
             rng: random.Random) -> Firing: ...


Kernel = PairKernel | UnaryKernel


def _shares(x: Counter, y: Counter) -> bool:
    """Adjacency on child multisets (store.adjacent without interning)."""
    return any(c in y for c in x)


@dataclass
class Transport:
    """Move one child from one sibling to an adjacent sibling.

        a = A + {c},  b  ->  a' = A,  b' = b + {c}

    July's recommendation: non-idempotent, conserves leaves, needs no new
    primes. Open choices, all parameters:
      * precondition: a and b adjacent (share a child) -- `require_adjacent`
      * direction: uniformly random (relaxes determinism)
      * which child moves: uniform over the source's child copies
      * identical siblings (distance zero): banned by default, as in July
      * a source left empty is annihilated, so leaves are conserved exactly
        (the empty multiset counts as one leaf; keeping it would leak)

    `two_sided`: the pair precondition must also hold after the move, so the
    reverse move is always allowed. One-sided adjacency is not reversible:
    moving the only shared child breaks adjacency (NOTES.md, 2026-10-28). The
    annihilating move is exempt; its reverse is `Bud(require_adjacent=True)`.
    Barred moves are removed, not redistributed: each allowed move keeps the
    rate it has without the constraint, k / (2 * width(src)).
    """
    k: float = 1.0
    require_adjacent: bool = True
    allow_self: bool = False
    two_sided: bool = False
    name: str = "transport"
    arity: int = 2
    _cache: dict = field(default_factory=dict, repr=False, compare=False)

    def _ok(self, a: Counter, b: Counter) -> bool:
        if not a or not b:
            return False
        if a == b and not self.allow_self:
            return False
        return not self.require_adjacent or _shares(a, b)

    def moves(self, store, a, b) -> list[tuple[int, int, int, float]]:
        """Allowed moves (src, dst, child, weight); weights sum to rate / k."""
        key = (id(store), a, b)
        if key in self._cache:
            return self._cache[key]
        ca, cb = store.children(a), store.children(b)
        out = []
        if self._ok(ca, cb):
            for src, dst, cs, cd in ((a, b, ca, cb), (b, a, cb, ca)):
                w = sum(cs.values())
                for c, m in cs.items():
                    if self.two_sided:
                        s_after, d_after = cs - Counter({c: 1}), cd + Counter({c: 1})
                        if s_after and not self._ok(s_after, d_after):
                            continue
                    out.append((src, dst, c, m / (2 * w)))
        self._cache[key] = out
        return out

    def rate(self, store, a, b, contents):
        if not self.two_sided:
            if a == EMPTY or b == EMPTY:
                return 0.0
            if a == b and not self.allow_self:
                return 0.0
            if self.require_adjacent and not store.adjacent(a, b):
                return 0.0
            return self.k
        return self.k * sum(w for *_, w in self.moves(store, a, b))

    def fire(self, store, a, b, contents, rng):
        if self.two_sided:
            mv = self.moves(store, a, b)
            src, dst, c, _ = rng.choices(mv, weights=[w for *_, w in mv])[0]
            ch = store.children(src)
        else:
            src, dst = (a, b) if rng.random() < 0.5 else (b, a)
            ch = store.children(src)
            c = rng.choice([x for x, m in ch.items() for _ in range(m)])
        ch[c] -= 1
        new_src = store.intern(ch)
        new_dst = store.intern(store.children(dst) + Counter({c: 1}))
        produced = [new_dst] if new_src == EMPTY else [new_src, new_dst]
        return Firing(self.name, [a, b], produced)


@dataclass
class Bud:
    """Release one child of an object as a new sibling.

        wrap=True  (budding):  a = A + {c}  ->  A, {c}
        wrap=False (unwrap):   a = A + {c}  ->  A, c

    Both conserve leaves and need A non-empty (a has at least two child copies);
    with A empty the move would leave an empty residue (a leaf leak) or, when
    budding, reproduce a unchanged.

    The two differ in what they conserve:
      * budding creates one internal node. Its reverse is transport's
        annihilating move ({c}, A -> A + {c}), which adjacent transport allows
        only if A still holds c.
      * unwrap conserves nodes; its reverse is `Engulf`. Unwrap can free bare
        leaves (c = EMPTY).

    `require_adjacent`: release c only if the two products are adjacent, so the
    adjacent reverse move is always allowed. For budding that means c occurs
    at least twice in a; for unwrap, A and c share a child. Barred releases are
    removed, not redistributed: each allowed one keeps rate k / width(a).
    Identical products ({c, c} -> {c}, {c}) need allow_self on the reverse.
    """
    k: float = 1.0
    wrap: bool = True
    require_adjacent: bool = False
    arity: int = 1

    @property
    def name(self) -> str:
        return "bud" if self.wrap else "unwrap"

    def releasable(self, store, a) -> list[int]:
        """Child copies that may be released (one entry per copy)."""
        ch = store.children(a)
        if sum(ch.values()) < 2:
            return []
        out = []
        for c, m in ch.items():
            if self.require_adjacent:
                rest = ch - Counter({c: 1})
                if not (m >= 2 if self.wrap else _shares(rest, store.children(c))):
                    continue
            out += [c] * m
        return out

    def rate(self, store, a, contents):
        if not self.require_adjacent:
            return self.k if store.width(a) >= 2 else 0.0
        return self.k * len(self.releasable(store, a)) / max(1, store.width(a))

    def fire(self, store, a, contents, rng):
        ch = store.children(a)
        c = rng.choice(self.releasable(store, a))
        ch[c] -= 1
        released = store.intern({c: 1}) if self.wrap else c
        return Firing(self.name, [a], [store.intern(ch), released])


@dataclass
class Engulf:
    """One sibling becomes a child of another: the reverse of unwrap.

        a, b  ->  a + {b}

    Conserves leaves and nodes; the host a must be non-empty (EMPTY + {b} would
    lose a's leaf). b may be EMPTY, so free leaves are absorbed again. Unwrap
    can release any child next to any non-empty remainder, so for every unwrap
    to have its reverse, engulf has no adjacency precondition and allows
    identical siblings by default. Pair `require_adjacent=True` here with
    `Bud(wrap=False, require_adjacent=True)`: then both sides of every
    unwrap/engulf are adjacent. Host and guest are chosen uniformly.
    """
    k: float = 1.0
    require_adjacent: bool = False
    allow_self: bool = True
    name: str = "engulf"
    arity: int = 2

    def rate(self, store, a, b, contents):
        if a == EMPTY and b == EMPTY:
            return 0.0
        if a == b and not self.allow_self:
            return 0.0
        if self.require_adjacent and not store.adjacent(a, b):
            return 0.0
        # one direction is barred when one side is EMPTY; halve so each
        # allowed (host, guest) direction has rate k / 2
        return self.k if EMPTY not in (a, b) else self.k / 2

    def fire(self, store, a, b, contents, rng):
        if a == EMPTY:
            host, guest = b, a
        elif b == EMPTY:
            host, guest = a, b
        else:
            host, guest = (a, b) if rng.random() < 0.5 else (b, a)
        return Firing(self.name, [a, b], [store.intern(store.children(host) + Counter({guest: 1}))])


# -- catalysis -----------------------------------------------------------------

CatalystRule = Callable[[Store, int, int], "int | None"]


def container_catalyst(store: Store, a: int, b: int) -> int | None:
    """Placeholder relational rule: the pair (a, b) is catalysed by an object
    that contains both reactants as children, i.e. {a, b}. It names the
    catalyst by structure only, never by ID value. Returns None if that shape
    does not exist anywhere yet (then nothing can catalyse the pair).

    THIS IS A DESIGN DECISION, NOT A RESULT. Replace it freely."""
    return store.lookup(Counter({a: 1}) + Counter({b: 1}))


@dataclass
class Catalysed:
    """Wrap a kernel so its rate depends on a catalyst present in the compartment.

        rate = base_rate * (k0 + kcat * C(m_cat, n))

    m_cat = multiplicity of the catalyst among the compartment's contents.
    n     = copies of the catalyst required (steepness; C(m, n) is the number
            of ways to pick them -- the multiset-native mass-action term)
    k0    = leak: rate with no catalyst at all
    The catalyst is not consumed.
    """
    base: PairKernel
    rule: CatalystRule = container_catalyst
    n: int = 1
    k0: float = 0.0
    kcat: float = 1.0
    arity: int = 2

    @property
    def name(self) -> str:
        return f"cat[{self.base.name},n={self.n}]"

    def _cat(self, store, a, b):
        return self.rule(store, a, b)

    def rate(self, store, a, b, contents):
        r = self.base.rate(store, a, b, contents)
        if r == 0.0:
            return 0.0
        c = self._cat(store, a, b)
        m = contents.get(c, 0) if c is not None else 0
        return r * (self.k0 + self.kcat * comb(m, self.n))

    def fire(self, store, a, b, contents, rng):
        f = self.base.fire(store, a, b, contents, rng)
        f.kernel = self.name
        f.catalyst = self._cat(store, a, b)
        return f
