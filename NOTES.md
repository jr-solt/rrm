# Notes and findings

Newest first.

## 2026-10-31 — Restrepo Sierra et al. 2026: a 6-gene synthetic cell

[Restrepo Sierra, Ramirez Gomez, van Tongeren, Sierra Heras, Danelon (2026)](https://doi.org/10.1038/s41467-026-69531-9), *Nat Commun* 17:2727. Vesicles running PURE (purified E. coli protein-making machinery) with a 9.6 kb linear genome of 6 genes: φ29 polymerase and terminal protein (the genome copies itself), and 4 Kennedy-pathway enzymes that make the membrane lipid phosphatidylserine (PS) from supplied oleoyl-CoA and glycerol-3-phosphate.

| Result | Value |
| --- | --- |
| Vesicles imaged | ~34,000 |
| Both modules active | 8.5% (~30% with a plasmid-derived template) |
| DNA only / PS only / neither | 31% / 10% / 51% |
| DNA amplification | ~10×, whole genome |
| PS share of membrane | ~0.7% mean, up to ~7% |
| Growth, division | None, none |
| Evolution | One sort-and-recover cycle (cell sorter + PCR, run by the experimenters) |

**Bearing on our work.**

- **Not closed (Rosen).** The genome makes 6 of roughly 100 protein types in the vesicle. Ribosomes, energy supply and precursors are supplied. Part of f and the DNA copying are encoded; Φ is entirely external.
- **P1, closed systems halt.** Both modules plateau after ~6 h: a batch with no inflow, i.e. our Stage 1 failure in wet form.
- **Noise at small P.** Random loading of a few copies per vesicle sets each vesicle's outcome, not an attractor.
- **Budget without crosstalk.** Adding the DNA genes cuts PS-active vesicles from 38% to 18%; DNA-active fall only from 45% to 40%. Yet both co-occur in 8.5% of vesicles against 7.2% if independent (40% × 18%). Theorem 1's budget term, qualitatively.
- **Template regime by import.** A proofreading phage polymerase (insertion discrimination 10⁴–10⁶ before proofreading; [Esteban, Salas, Blanco 1993](https://pubmed.ncbi.nlm.nih.gov/8428945/), *J Biol Chem* 268:2719). Consistent with u < u*; silent on the crossover.
- **Novelty.** Unaffected: nothing on switch capacity, the crossover or the P/Nₑ thresholds.

**Taken into PLAN.md, Stage 7:** burden (drop in one module's on-probability when another is added at fixed food) and crosstalk (P(A and B) − P(A)·P(B) across compartments).

## 2026-10-28 — Stage 1 result: `Transport` coarsens

`python experiments/stage1_flow.py`, three seeds:

| Seed | Objects (closed) | Firing rate, first → last window | Branching ratio b, first 300 events |
| --- | --- | --- | --- |
| 0 | 32 → 2 | 32.8 → 0.9 | 1.04 |
| 1 | 32 → 3 | 47.2 → 2.1 | 1.08 |
| 2 | 32 → 3 | 35.2 → 3.7 | 1.04 |

Leaves stay exactly conserved (64). In the flow reactor ~70% of objects at steady state are non-food shapes, but they wash out once inflow stops: firing is driven.

**Why.** A transport event consumes two objects and produces two, or one when the source is emptied (the empty residue is annihilated to conserve leaves). Nothing ever splits an object, so object count is non-increasing. Transport is reversible in shape but monotone in number, so it coarsens into a few giants. It's July's theorem again, in a quantity July didn't check.

**Lesson for instrumentation.** b ≈ 1 over a short window missed a slow monotone decline. Track candidate monotone quantities (object count, adjacency, depth) directly.

**Next.** Pair transport with a move that creates objects. The natural candidate is *unwrap/budding*: `a = A + {c} → A, c` as siblings (leaves conserved when A is non-empty). That is the inverse of transport's merging. Transport plus unwrap has no obvious monotone quantity. Check that by measuring, then rerun Stage 1. This echoes July's remark that "A and B compose": one conservative move, one generative move.

## 2026-10-28 — Step zero

Repo created from the July prototype. Engine made stochastic, open at the boundary (food inflow, dilution), compartmentalised (a node's children are its contents), with a catalysis hook. July's condensation was ported to the DAG and reproduces the Matula oracle's trajectories exactly: freeze at t = 2, 2, 4 for primorial(8, 14, 20), leaves conserved (`tests/test_oracle_equivalence.py`).

## 2026-07-24 — Normalisation theorem ([chat](https://claude.ai/chat/55432ee7-c266-4291-8abb-86820b6bb4b7))

- Substrate: HF multisets, Matula–Göbel encoded (union = product, nesting = prime-indexing, leaf count L additive and conserved).
- **Condensation** `(a,b) → (a/g, b/g, {g,g})`: leaves conserved exactly, but `gcd(a/g, b/g) = 1` identically, so every firing destroys its own precondition. Freezes at t = 2–4.
- **Option A, gcd/lcm**: conserves L and N, but idempotent, so it is a sorting procedure that halts. It needed p₃₀,₇₆₉,₂₀₀ (the oracle wall), contrary to the claim that it wouldn't.
- **Fission**: monotonically grinds structure into dust.
- **Theorem:** any monotone kernel on a conservative, binary, symmetric, deterministic system is strongly normalising. Minimality is what forces monotonicity.
- **Branching ratio** of redexes: b < 1 dies, b ≈ 1 sustains, b > 1 blows up. All three kernels had b ≈ 0.
- **Transport** recommended: move a child between siblings, non-idempotent, reversible, no new primes.
- **Open fork:** which constraint to relax. Settled 2026-10-28 by the framework: conservation at the boundary, context-freedom and determinism; never accept normal forms (PLAN.md).

## 2026-07-22 — Five substrates, AlChemy reconstruction ([chat](https://claude.ai/chat/bb8a7b24-ac11-4258-9b94-ae7b54f7a775))

About 24 experiments across five substrates: numeric tags on a graph, S/K combinators, spatial combinators, coloured relation composition, a node–edge graph with a store. Invariant across four of them: closed self-maintaining organisations always exist algebraically but never self-organise as dynamical attractors under naive rules. What finally worked was **blind overproduction** (the store: continuous random births, most culled), which independently reconstructed the AlChemy flow reactor (Fontana & Buss 1994). The whole arc is preempted by the AlChemy → Chemical Organisation Theory → Combinatory Chemistry lineage. Synthesis kept: "choice vs closure". FINDINGS*.md and PROCESS_MAP.md live in that chat.

## Ontology rule

Interned IDs are observationally inert: equality and dictionary keys only. No reading values, no ordering, no tie-breaking by ID. The July oracle broke ties by Matula integer order, which is intrinsic but expensive; `rrm/legacy.py` takes it as an injected `order_key` for validation only.
