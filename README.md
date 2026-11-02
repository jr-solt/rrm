# RRM — Relational Rewrite Model

Metabolism-first artificial life on hereditarily finite multisets (unordered rooted trees). The goal is a substrate in which self-maintaining, heritable organisation emerges from a minimal rewrite rule, and in which the switch-memory capacity theorem can be tested.

- **Theory and results:** [Closure, Attractors and the Life Continuum](https://claude.ai/artifact/Y9TLjNDQijGDKB4UKb6eZh)
- **What to test, in order:** [`PLAN.md`](PLAN.md)
- **History and findings so far:** [`NOTES.md`](NOTES.md)

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # 24 tests, ~10 s
python experiments/stage1_flow.py        # Stage 1 gate
```

## Layout

| Path | What it is |
| --- | --- |
| `rrm/store.py` | Hash-consed DAG of multisets. ID 0 is the empty multiset (a leaf). Union, shared part (Matula gcd) and removal (Matula division), plus a Matula bridge for validation |
| `rrm/kernels.py` | Stochastic kernels: `Transport` (pair), `Bud` (unary: budding, or unwrap with `wrap=False`), `Engulf` (pair: the reverse of unwrap), and `Catalysed` (rate depends on a catalyst in the compartment: steepness `n`, leak `k0`) |
| `rrm/sim.py` | Gillespie engine: compartments (a node whose children are its contents), food inflow, dilution, division, population cap |
| `rrm/measure.py` | Firing rate, branching ratio, Hordijk–Steel max RAF, attractor counting, τ (positive-circuit hitting set), residence times |
| `rrm/legacy.py` | July's synchronous condensation ported to the DAG; regression only |
| `reference/` | July's Matula oracle, Option A (gcd/lcm) and the decisive test, recovered verbatim |
| `experiments/` | One script per PLAN stage |
| `tests/` | Store vs Matula arithmetic; DAG condensation vs oracle trajectories; kernel conservation; engine; instrumentation |

## Ontology rule

Interned IDs are bookkeeping, not physics. A kernel may test IDs for equality and use them as keys, but must never read their value, order them, or break ties with them. Any rule needing an order must define an intrinsic one on the trees.

## Status

Step zero is done: the engine is stochastic, open at the boundary, and supports catalysis and compartments. Stage 1 has run with seven kernel sets (`NOTES.md`, 2026-10-28 to 2026-11-02). Two pass and also change the child pool, both built from transport + bud + unwrap + engulf. In the *free* set transport ignores adjacency. In the *local* set every move must keep its participants adjacent before and after. Both are reversible move by move and stationary, but only the local set keeps shape-defined locality and has no dust phase. Next step: Stage 2 (catalysis graph, max RAF) with the local set.
