"""
Option A -- gcd/lcm kernel.

    (a, b)  |->  (gcd(a,b), lcm(a,b))

fired on sibling values a,b that are a REDEX:  gcd(a,b) > 1  and neither
divides the other (if one divides the other the map is a no-op).

Pairing: mutual unique maximal-gcd partner among redex candidates.
Ties fire nothing.  Self-pairs are automatically inert (gcd(a,a)=lcm(a,a)=a),
so no anti-self clause is needed.

Claims to test:
  L conserved   (min+max = e+f, linear functional on exponents)
  N conserved   (same argument, +2 from the two roots)
  depth non-increasing
  fixed point = every node's children form a divisibility chain
"""
from math import gcd
from functools import lru_cache
from sympy import factorint, prime, primepi
import sys

sys.setrecursionlimit(100000)
PRIME_CAP = 5_000_000


@lru_cache(maxsize=None)
def P(k):
    if k > PRIME_CAP:
        raise OverflowError(f"p_{k}")
    return int(prime(k))


@lru_cache(maxsize=None)
def kids(n):
    return {int(primepi(p)): e for p, e in factorint(n).items()}


def build(ch):
    out = 1
    for c, e in ch.items():
        out *= P(c) ** e
    return out


@lru_cache(maxsize=None)
def leaves(n):
    return 1 if n == 1 else sum(e * leaves(a) for a, e in kids(n).items())


@lru_cache(maxsize=None)
def nodes(n):
    return 1 if n == 1 else 1 + sum(e * nodes(a) for a, e in kids(n).items())


@lru_cache(maxsize=None)
def depth(n):
    return 0 if n == 1 else 1 + max(depth(a) for a in kids(n))


def is_redex(a, b):
    if a == 1 or b == 1:
        return False
    g = gcd(a, b)
    return g > 1 and g != a and g != b


def pair_up(ch):
    """ch: value -> multiplicity. Returns (pairs, leftover)."""
    vals = sorted(v for v in ch if v != 1)
    best = {}
    for a in vals:
        cand = {}
        for b in vals:
            if b != a and is_redex(a, b):
                cand.setdefault(gcd(a, b), []).append(b)
        if cand:
            m = max(cand)
            if len(cand[m]) == 1:
                best[a] = cand[m][0]
    left = dict(ch)
    pairs = []
    for a in vals:
        b = best.get(a)
        if b is not None and best.get(b) == a and a < b:
            if left[a] > 0 and left[b] > 0:
                pairs.append((a, b))
                left[a] -= 1
                left[b] -= 1
    return pairs, {v: c for v, c in left.items() if c > 0}


def rewrite(n):
    if n == 1:
        return 1
    ch = kids(n)
    pairs, left = pair_up(ch)
    new = {}

    def add(v, k=1):
        new[v] = new.get(v, 0) + k

    for a, b in pairs:
        add(gcd(a, b))
        add(a * b // gcd(a, b))
    if pairs:                       # node is active: children not recursed
        for v, e in left.items():
            add(v, e)
    else:                           # quiescent: recurse
        for v, e in left.items():
            add(rewrite(v), e)
    return build(new)


def chain_stats(n):
    """count nodes total / nodes whose children form a divisibility chain"""
    tot = act = 0
    stack = [n]
    seen = set()
    while stack:
        m = stack.pop()
        if m == 1 or m in seen:
            continue
        seen.add(m)
        tot += 1
        ch = kids(m)
        p, _ = pair_up(ch)
        if p:
            act += 1
        stack.extend(ch)
    return tot, act


def run(n0, steps, label):
    print(f"\n=== {label} ===")
    n = n0
    L0, N0, D0 = leaves(n), nodes(n), depth(n)
    seen = {}
    for t in range(steps):
        tot, act = chain_stats(n)
        print(f" t={t:>3} L={leaves(n):>4} N={nodes(n):>5} dep={depth(n):>3} "
              f"arity={sum(kids(n).values()):>3} nonchain-nodes={act}/{tot} "
              f"digits={len(str(n))}")
        if n in seen:
            print(f"  CYCLE period {t - seen[n]}")
            return
        seen[n] = t
        try:
            nn = rewrite(n)
        except OverflowError as e:
            print(f"  WALL: needed {e}")
            return
        if nn == n:
            print("  FIXED POINT")
            break
        n = nn
        assert leaves(n) == L0, f"L LEAK {leaves(n)} vs {L0}"
        assert nodes(n) == N0, f"N LEAK {nodes(n)} vs {N0}"
        assert depth(n) <= D0, f"DEPTH GREW {depth(n)} vs {D0}"
    # verify fixed point == divisibility chains everywhere
    tot, act = chain_stats(n)
    print(f"  final: nonchain-nodes={act}/{tot}  L={leaves(n)} N={nodes(n)} dep={depth(n)}")
    return n


if __name__ == "__main__":
    for k in (8, 14, 20):
        soup = 1
        for i in range(1, k + 1):
            soup *= prime(i)
        run(soup, 60, f"primorial({k})  children=1..{k}")
