# Reference: the July 24 prototype

Recovered verbatim from the [July 24 conversation](https://claude.ai/chat/55432ee7-c266-4291-8abb-86820b6bb4b7), with the two patches applied exactly as they were run there. These are the oracle, not the engine: Matula encoding needs the n-th prime of a Matula number to build a node, and those indices tower (the wall).

| File | What it is | Reproduce |
| --- | --- | --- |
| `matula_oracle.py` | Condensation as pure integer arithmetic. Patch 1: children are prime *indices* (`primepi`), not primes. Patch 2: `allow_self` to ban self-pairs of identical siblings | `python matula_oracle.py` |
| `option_a.py` | gcd/lcm kernel: conserves L and N, halts immediately | `python option_a.py` |
| `decisive.py` | Permissive random matching and an n-ary sort, to separate kernel from pairing rule | `python decisive.py` |

Verified on 2026-10-28:

- Condensation with `allow_self=False` freezes at t = 2, 2, 4 for primorial(8, 14, 20), L conserved (13, 26, 43).
- Permissive gcd/lcm freezes at t = 3 (k = 14) and t = 5 (k = 20), and hits the wall at p₃₀,₇₆₉,₂₀₀ for k = 26.

**Known bug, left in place:** `decisive.py`'s n-ary componentwise sort (`sortsort`) does not conserve leaves (k = 14: L 26 → 32). Sorting columns can turn a leaf child (Matula 1, which counts as one leaf) into a non-empty child and back. That is the same unit leak that condensation's annihilation rule exists to prevent. July never asserted conservation for it. For k = 20 it also hits the nth-prime wall.
