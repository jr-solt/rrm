"""Event-driven stochastic engine (Gillespie): compartments, flow, division.

Ontology mapping (see PLAN.md):
  * a compartment is a node; its contents multiset is its children
  * food is injected into compartments (inflow, the relaxed boundary of
    conservation); every object is removed at rate `outflow` (dilution)
  * a compartment that reaches `divide_at` objects splits its contents by
    random partition into two daughters
  * above `max_compartments` a random compartment is removed (chemostat)

Inside a compartment, kernels conserve leaves exactly; only inflow, outflow and
compartment removal change the total. That is the boundary-only relaxation.

Performance: propensities are recomputed in full every event, O(C * K * n^2).
Fine for exploration at tens of objects per compartment; incremental
propensity caching is the first optimisation to make.
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field

from .kernels import Firing, Kernel
from .store import Store


@dataclass
class Params:
    food: list[int] = field(default_factory=list)  # food IDs, sampled uniformly
    inflow: float = 0.0          # food objects per unit time, per compartment
    outflow: float = 0.0         # removal rate per object
    divide_at: int | None = None
    max_compartments: int = 1


@dataclass
class Compartment:
    contents: Counter
    uid: int
    parent: int | None = None
    born: float = 0.0

    def size(self) -> int:
        return sum(self.contents.values())


@dataclass
class Event:
    t: float
    kind: str                    # kernel name | "inflow" | "outflow" | "divide" | "cull"
    compartment: int             # uid
    firing: Firing | None = None
    daughters: tuple[int, int] | None = None


class World:
    def __init__(self, store: Store, kernels: list[Kernel], params: Params,
                 compartments: list[Counter], seed: int = 0) -> None:
        self.store = store
        self.kernels = kernels
        self.p = params
        self.rng = random.Random(seed)
        self.t = 0.0
        self._next_uid = 0
        self.comps = [self._new(c) for c in compartments]
        self.log: list[Event] = []
        self.keep_log = True

    def _new(self, contents: Counter, parent: int | None = None) -> Compartment:
        c = Compartment(Counter(contents), self._next_uid, parent, self.t)
        self._next_uid += 1
        return c

    # -- bookkeeping -----------------------------------------------------------
    def leaves(self) -> int:
        L = self.store.leaves
        return sum(m * L(i) for c in self.comps for i, m in c.contents.items())

    def node_id(self, comp: Compartment) -> int:
        """The compartment as a tree node: intern its contents."""
        return self.store.intern(comp.contents)

    # -- propensities --------------------------------------------------------
    def _kernel_channels(self, comp: Compartment):
        """(propensity, (kernel, a, b)) for every live redex; b is None for unary kernels."""
        items = sorted(comp.contents.items())   # storage-order iteration only
        unary = [k for k in self.kernels if k.arity == 1]
        pair = [k for k in self.kernels if k.arity == 2]
        for x in range(len(items)):
            a, ma = items[x]
            for k in unary:
                r = k.rate(self.store, a, comp.contents)
                if r > 0:
                    yield r * ma, (k, a, None)
            if not pair:
                continue
            for y in range(x, len(items)):
                b, mb = items[y]
                copies = ma * (ma - 1) // 2 if a == b else ma * mb
                if copies == 0:
                    continue
                for k in pair:
                    r = k.rate(self.store, a, b, comp.contents)
                    if r > 0:
                        yield r * copies, (k, a, b)

    def _channels(self):
        for ci, comp in enumerate(self.comps):
            for r, payload in self._kernel_channels(comp):
                yield r, ("kernel", ci, payload)
            if self.p.inflow > 0 and self.p.food:
                yield self.p.inflow, ("inflow", ci, None)
            if self.p.outflow > 0 and comp.size() > 0:
                yield self.p.outflow * comp.size(), ("outflow", ci, None)

    # -- dynamics ------------------------------------------------------------
    def step(self) -> Event | None:
        chans = list(self._channels())
        total = sum(r for r, _ in chans)
        if total <= 0:
            return None
        self.t += self.rng.expovariate(total)
        x = self.rng.random() * total
        for r, (kind, ci, payload) in chans:
            x -= r
            if x <= 0:
                break
        comp = self.comps[ci]
        if kind == "kernel":
            k, a, b = payload
            f = (k.fire(self.store, a, comp.contents, self.rng) if b is None
                 else k.fire(self.store, a, b, comp.contents, self.rng))
            comp.contents.subtract(f.consumed)
            comp.contents.update(f.produced)
            comp.contents = +comp.contents
            ev = Event(self.t, f.kernel, comp.uid, firing=f)
        elif kind == "inflow":
            comp.contents[self.rng.choice(self.p.food)] += 1
            ev = Event(self.t, "inflow", comp.uid)
        else:
            obj = self.rng.choice([i for i, m in comp.contents.items() for _ in range(m)])
            comp.contents[obj] -= 1
            comp.contents = +comp.contents
            ev = Event(self.t, "outflow", comp.uid)
        self._record(ev)
        if self.p.divide_at and comp.size() >= self.p.divide_at:
            self._divide(ci)
        return ev

    def _divide(self, ci: int) -> None:
        parent = self.comps[ci]
        a, b = Counter(), Counter()
        for i, m in parent.contents.items():
            for _ in range(m):
                (a if self.rng.random() < 0.5 else b)[i] += 1
        da, db = self._new(a, parent.uid), self._new(b, parent.uid)
        self.comps[ci:ci + 1] = [da, db]
        self._record(Event(self.t, "divide", parent.uid, daughters=(da.uid, db.uid)))
        while len(self.comps) > self.p.max_compartments:
            gone = self.comps.pop(self.rng.randrange(len(self.comps)))
            self._record(Event(self.t, "cull", gone.uid))

    def _record(self, ev: Event) -> None:
        if self.keep_log:
            self.log.append(ev)

    def run(self, t_end: float, max_events: int = 10**7) -> int:
        n = 0
        while self.t < t_end and n < max_events:
            if self.step() is None:
                break
            n += 1
        return n
