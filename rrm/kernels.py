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
from dataclasses import dataclass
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

    def rate(self, store: Store, a: int, b: int, contents: Counter) -> float: ...

    def fire(self, store: Store, a: int, b: int, contents: Counter,
             rng: random.Random) -> Firing: ...


@dataclass
class Transport:
    """Move one child from one sibling to an adjacent sibling.

        a = A + {c},  b  ->  a' = A,  b' = b + {c}

    July's recommendation: non-idempotent, reversible, conserves leaves, needs
    no new primes. Open choices, all parameters:
      * precondition: a and b adjacent (share a child) -- `require_adjacent`
      * direction: uniformly random (relaxes determinism)
      * which child moves: uniform over the source's child copies
      * identical siblings (distance zero): banned by default, as in July
      * a source left empty is annihilated, so leaves are conserved exactly
        (the empty multiset counts as one leaf; keeping it would leak)
    """
    k: float = 1.0
    require_adjacent: bool = True
    allow_self: bool = False
    name: str = "transport"

    def rate(self, store, a, b, contents):
        if a == EMPTY or b == EMPTY:
            return 0.0
        if a == b and not self.allow_self:
            return 0.0
        if self.require_adjacent and not store.adjacent(a, b):
            return 0.0
        return self.k

    def fire(self, store, a, b, contents, rng):
        src, dst = (a, b) if rng.random() < 0.5 else (b, a)
        ch = store.children(src)
        c = rng.choice([x for x, m in ch.items() for _ in range(m)])
        ch[c] -= 1
        new_src = store.intern(ch)
        new_dst = store.intern(store.children(dst) + Counter({c: 1}))
        produced = [new_dst] if new_src == EMPTY else [new_src, new_dst]
        return Firing(self.name, [a, b], produced)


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
