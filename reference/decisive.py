"""
Decisive test from July: is the gcd/lcm KERNEL inert, or only the pairing rule?

1. Permissive random maximal matching over all redex pairs -- deliberately drops
   determinism and permutation-invariance to measure the kernel's ceiling.
2. n-ary componentwise sort -- the natural non-binary generalisation.

July result: both freeze within a few steps. The kernel itself is inert.
"""
from option_a import *
from math import gcd
from sympy import prime
import random, itertools

def redexes(ch):
    vals=[v for v in ch for _ in range(ch[v]) if v!=1]
    out=[]
    for i in range(len(vals)):
        for j in range(i+1,len(vals)):
            if is_redex(vals[i],vals[j]): out.append((vals[i],vals[j]))
    return out

def greedy_rewrite(n, rng):
    """PERMISSIVE matching: random maximal matching over all redex pairs.
       Sacrifices determinism/permutation-invariance on purpose, to measure
       the ceiling of what the KERNEL can do independent of the pairing rule."""
    if n==1: return 1
    ch=dict(kids(n)); rx=redexes(ch); rng.shuffle(rx)
    used={}; new={}
    def take(v):
        if ch.get(v,0)-used.get(v,0)>0: used[v]=used.get(v,0)+1; return True
        return False
    fired=0
    for a,b in rx:
        if take(a):
            if take(b):
                g=gcd(a,b); new[g]=new.get(g,0)+1
                l=a*b//g; new[l]=new.get(l,0)+1; fired+=1
            else: used[a]-=1
    for v,e in ch.items():
        rem=e-used.get(v,0)
        if rem>0:
            w = v if fired else greedy_rewrite(v,rng)
            new[w]=new.get(w,0)+rem
    return build(new)

for k in (14,20,26):
    soup=1
    for i in range(1,k+1): soup*=prime(i)
    rng=random.Random(0); n=soup; L0,N0=leaves(soup),nodes(soup)
    hist=[]
    for t in range(200):
        try: nn=greedy_rewrite(n,rng)
        except OverflowError as e: print(f"k={k} WALL t={t} {e}"); break
        if nn==n:
            print(f"k={k}: FROZEN at t={t}  L={leaves(n)}(={L0}) N={nodes(n)}(={N0}) dep={depth(n)}")
            break
        n=nn; assert leaves(n)==L0 and nodes(n)==N0
    else: print(f"k={k}: still active after 200")

# n-ary componentwise sort: the natural non-binary generalisation
def sortsort(n):
    if n==1: return 1
    ch=kids(n); vals=[v for v in ch for _ in range(ch[v])]
    primes=sorted({p for v in vals if v>1 for p in factorint(v)})
    if len(vals)<2 or not primes:
        new={}
        for v,e in ch.items(): new[sortsort(v)]=new.get(sortsort(v),0)+e
        return build(new)
    mat=[[factorint(v).get(p,0) for p in primes] for v in vals]
    cols=[sorted(col) for col in zip(*mat)]
    out={}
    for r in range(len(vals)):
        v=1
        for c,p in enumerate(primes): v*=p**cols[c][r]
        out[v]=out.get(v,0)+1
    return build(out)

print("\nn-ary componentwise sort (no pairing, no ties, no matching):")
for k in (14,20):
    soup=1
    for i in range(1,k+1): soup*=prime(i)
    n=soup
    for t in range(30):
        nn=sortsort(n)
        if nn==n: print(f"  k={k}: fixed point at t={t}, L={leaves(n)} N={nodes(n)}"); break
        n=nn
