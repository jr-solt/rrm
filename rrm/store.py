"""Hash-consed DAG of hereditarily finite multisets.

Every distinct subtree (an unordered rooted tree = an HF multiset) is interned
once and gets an integer ID. ID 0 is the empty multiset: a leaf, "matter".

ONTOLOGY RULE: IDs are bookkeeping, not physics. Kernels may test IDs for
equality and use them as dictionary keys, but must never read their numeric
value, order them, or break ties with them. A rule that does is reintroducing
the extrinsic identity the model rejects. (The canonical key below sorts by ID
internally; that is storage, not dynamics.)

Multiset arithmetic, matching the Matula-Goebel encoding:
    union (Matula: product)          -> add multiplicities
    shared part (Matula: gcd)        -> per-child minimum
    remove part (Matula: division)   -> subtract multiplicities
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from functools import lru_cache

Children = Mapping[int, int]   # child ID -> multiplicity

EMPTY = 0


class Store:
    def __init__(self) -> None:
        self._key_to_id: dict[tuple[tuple[int, int], ...], int] = {(): EMPTY}
        self._children: list[tuple[tuple[int, int], ...]] = [()]
        self._leaves: list[int] = [1]
        self._depth: list[int] = [0]
        self._nodes: list[int] = [1]

    # -- interning ---------------------------------------------------------
    def intern(self, children: Children) -> int:
        """ID of the multiset with these children (zero/negative counts dropped)."""
        key = tuple(sorted((c, m) for c, m in children.items() if m > 0))
        i = self._key_to_id.get(key)
        if i is not None:
            return i
        for c, _ in key:
            if not 0 <= c < len(self._children):
                raise KeyError(f"unknown child id {c}")
        i = len(self._children)
        self._key_to_id[key] = i
        self._children.append(key)
        self._leaves.append(sum(m * self._leaves[c] for c, m in key))
        self._depth.append(1 + max(self._depth[c] for c, _ in key))
        self._nodes.append(1 + sum(m * self._nodes[c] for c, m in key))
        return i

    def lookup(self, children: Children) -> int | None:
        """ID of this multiset if it already exists, else None (does not intern)."""
        return self._key_to_id.get(tuple(sorted((c, m) for c, m in children.items() if m > 0)))

    def __len__(self) -> int:
        return len(self._children)

    # -- structure ---------------------------------------------------------
    def children(self, i: int) -> Counter:
        return Counter(dict(self._children[i]))

    def leaves(self, i: int) -> int:
        """L: number of empty-multiset leaves. Additive over union."""
        return self._leaves[i]

    def depth(self, i: int) -> int:
        return self._depth[i]

    def width(self, i: int) -> int:
        """Child copies (with multiplicity)."""
        return sum(m for _, m in self._children[i])

    def nodes(self, i: int) -> int:
        """Materialised tree nodes (not DAG nodes)."""
        return self._nodes[i]

    # -- multiset arithmetic ----------------------------------------------
    def union(self, a: int, b: int) -> int:
        return self.intern(self.children(a) + self.children(b))

    def shared(self, a: int, b: int) -> int:
        """Matula gcd: per-child minimum. EMPTY means a and b share nothing."""
        return self.intern(self.children(a) & self.children(b))

    def remove(self, a: int, part: int) -> int:
        """Matula a / part. Raises if part is not contained in a."""
        ca, cp = self.children(a), self.children(part)
        if any(ca[c] < m for c, m in cp.items()):
            raise ValueError("part not contained in a")
        return self.intern(ca - cp)

    def adjacent(self, a: int, b: int) -> bool:
        """Siblings are adjacent iff they share at least one child (Matula gcd > 1)."""
        ca = dict(self._children[a])
        return any(c in ca for c, _ in self._children[b])

    # -- construction helpers -----------------------------------------------
    def chain(self, depth: int) -> int:
        """Unary chain {{...{0}...}} of the given depth."""
        i = EMPTY
        for _ in range(depth):
            i = self.intern({i: 1})
        return i

    def pretty(self, i: int, max_depth: int = 4) -> str:
        if i == EMPTY:
            return "."
        if max_depth == 0:
            return "<*>"
        parts = []
        for c, m in self._children[i]:
            parts += [self.pretty(c, max_depth - 1)] * m
        return "(" + "".join(sorted(parts)) + ")"


# -- Matula-Goebel bridge (validation only; needs sympy, hits the nth-prime wall) --
def to_matula(store: Store, i: int, cap: int = 6_000_000) -> int:
    from sympy import prime

    @lru_cache(maxsize=None)
    def enc(j: int) -> int:
        out = 1
        for c, m in store._children[j]:
            k = enc(c)
            if k > cap:
                raise OverflowError(f"nth-prime wall: p_{k}")
            out *= int(prime(k)) ** m
        return out

    return enc(i)


def from_matula(store: Store, n: int) -> int:
    from sympy import factorint, primepi

    if n == 1:
        return EMPTY
    return store.intern({from_matula(store, int(primepi(p))): e
                         for p, e in factorint(n).items()})
