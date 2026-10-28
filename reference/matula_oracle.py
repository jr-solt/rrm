"""
Relational Rewrite Model -- Matula oracle.

State: a single positive integer n.
  n encodes an unordered rooted tree (HF multiset) by Matula-Goebel:
     1            <-> the empty multiset  (a leaf, "matter")
     prod p_{a_i} <-> node with children a_i (multiplicity = prime exponent)

Rewrite: CONDENSE.  For sibling values a,b with g = gcd(a,b) > 1:
     p_a * p_b  |->  p_{a/g} * p_{b/g} * p_{(p_g)^2}
  i.e. the shared substructure is removed from both and deposited as a single
  new sibling whose child-multiset is {g, g}.
  Residue 1 (full collapse, a == g) is ANNIHILATED, not kept, so that leaves
  are exactly conserved.

Pairing: a and b fire iff each is the other's UNIQUE maximal-gcd partner.
  Ties fire nothing.  Identical siblings are interchangeable, so a value with
  multiplicity e contributes floor(e/2) self-pairs (g = a, both residues 1).
  No ordering, no labels, no scheduler.

Quiescence: a node with no firing pair recurses into its children unchanged.
"""

from math import gcd
from sympy import factorint, prime, primepi
from functools import lru_cache
import sys

sys.setrecursionlimit(10000)

PRIME_CAP = 2_000_000  # refuse to compute p_k beyond this; the oracle's wall


@lru_cache(maxsize=None)
def P(k):
    if k > PRIME_CAP:
        raise OverflowError(f"nth-prime wall: needed p_{k}")
    return prime(k)


@lru_cache(maxsize=None)
def kids(n):
    """child multiset of n: prime INDEX -> multiplicity"""
    return {int(primepi(p)): e for p, e in factorint(n).items()}


@lru_cache(maxsize=None)
def leaves(n):
    """L: total count of empty-multiset leaves. Additive: L(mn)=L(m)+L(n)."""
    if n == 1:
        return 1
    return sum(e * leaves(a) for a, e in kids(n).items())


@lru_cache(maxsize=None)
def nodes(n):
    """N: total tree nodes (materialised, not DAG-shared)."""
    if n == 1:
        return 1
    return 1 + sum(e * nodes(a) for a, e in kids(n).items())


@lru_cache(maxsize=None)
def depth(n):
    if n == 1:
        return 0
    return 1 + max(depth(a) for a in kids(n))


def pair_up(children, min_depth=1, allow_self=True):
    """children: dict value -> multiplicity.
    Returns (list of (a,b) firing pairs, dict of leftover children)."""
    vals = sorted(children)
    left = dict(children)
    pairs = []

    # self-pairs: multiplicity >= 2 means a's best partner is itself (gcd = a,
    # maximal possible) -- unless some sibling b also achieves gcd(a,b) = a,
    # which is a tie and fires nothing.
    for a in vals:
        if not allow_self or children[a] < 2 or a == 1:
            continue
        if depth(a) < min_depth:
            continue
        if any(b != a and gcd(a, b) == a for b in vals):
            continue  # tie
        k = children[a] // 2
        pairs += [(a, a)] * k
        left[a] -= 2 * k

    # cross-pairs among values with at least one copy remaining
    avail = [v for v in vals if left.get(v, 0) > 0 and v != 1]
    best = {}
    for a in avail:
        cand = {}
        for b in avail:
            if b == a:
                continue
            g = gcd(a, b)
            if g > 1 and depth(g) >= min_depth:
                cand.setdefault(g, []).append(b)
        if not cand:
            continue
        m = max(cand)
        if len(cand[m]) == 1:
            best[a] = cand[m][0]

    for a in avail:
        b = best.get(a)
        if b is not None and best.get(b) == a and a < b:
            if left[a] > 0 and left[b] > 0:
                pairs.append((a, b))
                left[a] -= 1
                left[b] -= 1

    return pairs, {v: c for v, c in left.items() if c > 0}


def rewrite(n, min_depth=1, allow_self=True):
    if n == 1:
        return 1
    children = kids(n)
    pairs, left = pair_up(children, min_depth, allow_self)

    if not pairs:  # quiescent here: recurse
        out = 1
        for a, e in children.items():
            out *= P(rewrite(a, min_depth, allow_self)) ** e
        return out

    out = 1
    for (a, b) in pairs:
        g = gcd(a, b)
        for r in (a // g, b // g):
            if r > 1:
                out *= P(r)          # residue kept
            # r == 1 -> annihilated (conserves L exactly)
        out *= P(P(g) ** 2)          # condensate {g, g}
    for a, e in left.items():
        out *= P(rewrite(a, min_depth, allow_self)) ** e
    return out


def firings(n, min_depth=1):
    if n == 1:
        return 0
    children = kids(n)
    pairs, left = pair_up(children, min_depth)
    if not pairs:
        return sum(e * firings(a, min_depth) for a, e in children.items())
    return len(pairs) + sum(e * firings(a, min_depth) for a, e in left.items())


def run(n0, steps=40, min_depth=1, label=""):
    print(f"\n=== {label}  min_depth={min_depth} ===")
    print(f"{'t':>3} {'L':>5} {'N':>7} {'dep':>4} {'fire':>5} {'digits':>7}")
    n = n0
    seen = {}
    L0 = leaves(n)
    for t in range(steps):
        f = firings(n, min_depth)
        print(f"{t:>3} {leaves(n):>5} {nodes(n):>7} {depth(n):>4} "
              f"{f:>5} {len(str(n)):>7}")
        if n in seen:
            print(f"  CYCLE: t={t} repeats t={seen[n]} (period {t-seen[n]})")
            return
        seen[n] = t
        if f == 0:
            print("  QUIESCENT: fixed point reached")
            return
        try:
            n = rewrite(n, min_depth)
        except OverflowError as e:
            print(f"  ORACLE WALL at t={t}: {e}")
            return
        assert leaves(n) == L0, f"LEAK at t={t}: {leaves(n)} != {L0}"
    print("  (still running)")


if __name__ == "__main__":
    # canonical soup: primorial -> children are exactly the trees 1..k
    k = 8
    soup = 1
    for i in range(1, k + 1):
        soup *= prime(i)
    print(f"soup = product of first {k} primes = {soup}")
    print(f"children = {sorted(kids(soup))}")
    run(soup, steps=30, min_depth=1, label=f"primorial({k})")
