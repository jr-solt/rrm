"""Spatial engine: one compartment as a 2D box, pair reactions only on contact.

The well-mixed engine (sim.py) lets any two siblings react. Here every
top-level object is a disc in a square box, and a pair kernel can fire only
between two objects whose gap is at most `reach`. Unary kernels, inflow and
outflow are unchanged. Reaction partners are therefore neighbours.

Model, all of it a design choice (SpaceParams):
  * radius r = radius_per_leaf * sqrt(leaves): area grows with material, an
    intrinsic property of the tree, so the ontology rule holds
  * motion: Brownian, diffusion D = diffusion / r (Stokes-Einstein-like),
    reflecting walls, then excluded volume (overlaps relaxed pairwise)
  * operator splitting: positions are frozen for `dt` of simulation time while
    reactions fire (Gillespie over the contacts of that frozen state), then
    every object moves once. The run only stops on these boundaries, so a seed
    gives the same history however run() is chunked
  * products keep the centre of mass, mass = leaves (conserved, intrinsic):
    two bodies that become one (engulf, transport that empties its source) sit
    at their mass-weighted centre, so the larger one barely moves whichever is
    host; a transport keeps each side in place; a unary firing splits along a
    random axis into touching pieces, the lighter one moving further
  * inflow: food placed uniformly at random; outflow: a random object removed
  * catalysis (Catalysed) still reads the whole box's contents, not the neighbourhood

One compartment only: division and the chemostat cap are not supported.
"""
from __future__ import annotations

import math
import random
from collections import Counter
from dataclasses import dataclass, field

from .kernels import Kernel
from .sim import Compartment, Event, Params
from .store import Store


@dataclass
class SpaceParams:
    box: float = 30.0               # side of the square
    reach: float = 0.5              # contact: gap between discs <= reach
    diffusion: float = 0.3          # D = diffusion / radius
    dt: float = 0.05                # motion step, in simulation time
    radius_per_leaf: float = 1.0
    relax_iters: int = 4            # excluded-volume passes per motion step


@dataclass
class Body:
    shape: int
    x: float
    y: float
    uid: int


@dataclass
class SpatialEvent(Event):
    gap: float | None = None        # pair firings: distance between the partners' edges
    uids: tuple[int, ...] = ()      # bodies consumed
    born: tuple[int, ...] = field(default_factory=tuple)   # bodies produced


class SpatialWorld:
    def __init__(self, store: Store, kernels: list[Kernel], params: Params,
                 contents: Counter, space: SpaceParams | None = None, seed: int = 0) -> None:
        if params.divide_at or params.max_compartments != 1:
            raise ValueError("SpatialWorld has one compartment: no division or cap")
        self.store = store
        self.kernels = kernels
        self.p = params
        self.sp = space or SpaceParams()
        self.rng = random.Random(seed)
        self.t = 0.0
        self._steps = 0
        self.next_move = self.sp.dt
        self._uid = 0
        self.bodies: list[Body] = []
        for shape, m in sorted(contents.items()):           # storage order: bookkeeping only
            for _ in range(m):
                self.bodies.append(self._place_random(shape))
        self._relax()
        self.log: list[SpatialEvent] = []
        self.keep_log = True

    # -- geometry ------------------------------------------------------------
    def radius(self, shape: int) -> float:
        return self.sp.radius_per_leaf * math.sqrt(self.store.leaves(shape))

    def _new(self, shape: int, x: float, y: float) -> Body:
        b = Body(shape, x, y, self._uid)
        self._uid += 1
        self._clamp(b)
        return b

    def _place_random(self, shape: int) -> Body:
        r, L = self.radius(shape), self.sp.box
        return self._new(shape, self.rng.uniform(r, L - r), self.rng.uniform(r, L - r))

    def _clamp(self, b: Body) -> None:
        r, L = self.radius(b.shape), self.sp.box
        lo, hi = min(r, L / 2), max(L - r, L / 2)
        b.x = min(max(b.x, lo), hi)
        b.y = min(max(b.y, lo), hi)

    def gap(self, a: Body, b: Body) -> float:
        return math.hypot(a.x - b.x, a.y - b.y) - self.radius(a.shape) - self.radius(b.shape)

    def _relax(self) -> None:
        """Push overlapping discs apart, each moving in proportion to the other's area."""
        n = len(self.bodies)
        for _ in range(self.sp.relax_iters):
            moved = False
            for i in range(n):
                a = self.bodies[i]
                ra = self.radius(a.shape)
                for j in range(i + 1, n):
                    b = self.bodies[j]
                    rb = self.radius(b.shape)
                    dx, dy = b.x - a.x, b.y - a.y
                    d = math.hypot(dx, dy)
                    over = ra + rb - d
                    if over <= 0:
                        continue
                    if d < 1e-9:                             # coincident: split along a random axis
                        ang = self.rng.uniform(0, 2 * math.pi)
                        dx, dy, d = math.cos(ang), math.sin(ang), 1.0
                    wa = rb * rb / (ra * ra + rb * rb)
                    a.x -= dx / d * over * wa
                    a.y -= dy / d * over * wa
                    b.x += dx / d * over * (1 - wa)
                    b.y += dy / d * over * (1 - wa)
                    moved = True
            for b in self.bodies:
                self._clamp(b)
            if not moved:
                break

    def _move(self) -> None:
        for b in self.bodies:
            s = math.sqrt(2 * self.sp.diffusion / self.radius(b.shape) * self.sp.dt)
            b.x += self.rng.gauss(0.0, s)
            b.y += self.rng.gauss(0.0, s)
            L, r = self.sp.box, self.radius(b.shape)
            for attr in ("x", "y"):                          # reflecting walls
                v = getattr(b, attr)
                if v < r:
                    v = 2 * r - v
                elif v > L - r:
                    v = 2 * (L - r) - v
                setattr(b, attr, v)
        self._relax()

    # -- bookkeeping -----------------------------------------------------------
    def contents(self) -> Counter:
        return Counter(b.shape for b in self.bodies)

    @property
    def comps(self) -> list[Compartment]:
        """Well-mixed view of the box, so rrm.measure works unchanged."""
        return [Compartment(self.contents(), 0)]

    def leaves(self) -> int:
        return sum(self.store.leaves(b.shape) for b in self.bodies)

    def contacts(self) -> list[tuple[int, int]]:
        n, reach = len(self.bodies), self.sp.reach
        return [(i, j) for i in range(n) for j in range(i + 1, n)
                if self.gap(self.bodies[i], self.bodies[j]) <= reach]

    # -- dynamics ----------------------------------------------------------------
    def _channels(self, contents: Counter):
        s = self.store
        unary = [k for k in self.kernels if k.arity == 1]
        pair = [k for k in self.kernels if k.arity == 2]
        for i, b in enumerate(self.bodies):
            for k in unary:
                r = k.rate(s, b.shape, contents)
                if r > 0:
                    yield r, ("unary", k, i, None)
        if pair:
            for i, j in self.contacts():
                a, b = self.bodies[i].shape, self.bodies[j].shape
                for k in pair:
                    r = k.rate(s, a, b, contents)
                    if r > 0:
                        yield r, ("pair", k, i, j)
        if self.p.inflow > 0 and self.p.food:
            yield self.p.inflow, ("inflow", None, None, None)
        if self.p.outflow > 0 and self.bodies:
            yield self.p.outflow * len(self.bodies), ("outflow", None, None, None)

    def _contains(self, x: int, y: int) -> bool:
        cx = self.store.children(x)
        return all(cx[c] >= m for c, m in self.store.children(y).items())

    def _overlap(self, x: int, y: int) -> int:
        cx, cy = self.store.children(x), self.store.children(y)
        return sum((cx & cy).values())

    def _fire_pair(self, k, i: int, j: int, contents: Counter) -> SpatialEvent:
        A, B = self.bodies[i], self.bodies[j]
        gap = self.gap(A, B)
        f = k.fire(self.store, A.shape, B.shape, contents, self.rng)
        if len(f.produced) > 2:
            raise RuntimeError("pair firing with more than two products")
        if len(f.produced) == 1:                              # a merger: at the centre of mass
            ma, mb = self.store.leaves(A.shape), self.store.leaves(B.shape)
            (p,) = f.produced
            placed = [self._new(p, (ma * A.x + mb * B.x) / (ma + mb), (ma * A.y + mb * B.y) / (ma + mb))]
            self.bodies = [b for n, b in enumerate(self.bodies) if n not in (i, j)] + placed
            return SpatialEvent(self.t, f.kernel, 0, firing=f, gap=gap, uids=(A.uid, B.uid),
                                born=tuple(b.uid for b in placed))
        # two products: each takes the place of the consumed body it most resembles, one
        # whose children it contains first (transport's destination), then overlap
        slots, placed = [A, B], []
        score = lambda p, q: (self._contains(p, q.shape), self._overlap(p, q.shape))
        for p in sorted(f.produced, key=lambda p: max(score(p, A), score(p, B)), reverse=True):
            best = max(slots, key=lambda q: score(p, q))
            slots.remove(best)
            placed.append(self._new(p, best.x, best.y))
        self.bodies = [b for n, b in enumerate(self.bodies) if n not in (i, j)] + placed
        return SpatialEvent(self.t, f.kernel, 0, firing=f, gap=gap, uids=(A.uid, B.uid),
                            born=tuple(b.uid for b in placed))

    def _fire_unary(self, k, i: int, contents: Counter) -> SpatialEvent:
        A = self.bodies[i]
        f = k.fire(self.store, A.shape, contents, self.rng)
        if len(f.produced) == 1:
            placed = [self._new(f.produced[0], A.x, A.y)]
        elif len(f.produced) == 2:                            # split touching, centre of mass kept
            p, q = f.produced
            mp, mq = self.store.leaves(p), self.store.leaves(q)
            ang = self.rng.uniform(0, 2 * math.pi)
            d = self.radius(p) + self.radius(q)
            ux, uy = math.cos(ang), math.sin(ang)
            fp, fq = d * mq / (mp + mq), d * mp / (mp + mq)
            placed = [self._new(p, A.x - ux * fp, A.y - uy * fp), self._new(q, A.x + ux * fq, A.y + uy * fq)]
        else:
            raise RuntimeError("unary firing with more than two products")
        self.bodies = self.bodies[:i] + self.bodies[i + 1:] + placed
        return SpatialEvent(self.t, f.kernel, 0, firing=f, uids=(A.uid,),
                            born=tuple(b.uid for b in placed))

    def _interval(self) -> int:
        """Fire reactions with positions frozen until the next motion boundary, then move."""
        n = 0
        while True:
            contents = self.contents()
            chans = list(self._channels(contents))
            total = sum(r for r, _ in chans)
            if total > 0:
                tau = self.rng.expovariate(total)
                if self.t + tau < self.next_move:
                    self.t += tau
                    x = self.rng.random() * total
                    for r, (kind, k, i, j) in chans:
                        x -= r
                        if x <= 0:
                            break
                    if kind == "pair":
                        ev = self._fire_pair(k, i, j, contents)
                    elif kind == "unary":
                        ev = self._fire_unary(k, i, contents)
                    elif kind == "inflow":
                        b = self._place_random(self.rng.choice(self.p.food))
                        self.bodies.append(b)
                        ev = SpatialEvent(self.t, "inflow", 0, born=(b.uid,))
                    else:
                        b = self.bodies.pop(self.rng.randrange(len(self.bodies)))
                        ev = SpatialEvent(self.t, "outflow", 0, uids=(b.uid,))
                    if self.keep_log:
                        self.log.append(ev)
                    n += 1
                    continue
            # no event before the boundary (memoryless: the next interval redraws)
            self.t = self.next_move
            self._steps += 1
            self.next_move = (self._steps + 1) * self.sp.dt     # by index: no float drift
            self._move()
            return n

    def run(self, t_end: float, max_events: int = 10**7) -> int:
        """Advance whole motion steps until t >= t_end. Returns events fired."""
        n = 0
        while self.t < t_end and n < max_events:
            n += self._interval()
        return n
