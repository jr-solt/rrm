# Notes and findings

Newest first.

## 2026-12-14 — Space: partners must touch

`rrm.spatial.SpatialWorld` puts the top-level objects of one compartment on a 2D box as discs (radius ∝ √leaves) that diffuse (D ∝ 1/r), reflect off the walls and don't overlap. Pair channels (transport, engulf) exist only for pairs whose gap is ≤ `reach`; unary ones (bud, unwrap) as before. Events keep the centre of mass, mass = leaves: a merger lands at the mass-weighted centre (a small host engulfing a big guest travels most of the way), a split pushes the pieces apart in inverse proportion to mass. Motion is operator-split: positions are frozen for `dt`, Gillespie runs on the contact list, then one Brownian step. Seeded and chunking-invariant. Catalysis still reads the whole box (not yet local).

`experiments/spatial_stage1.py`, local set, closed, 64 leaves, k = 0.1, t < 200, seeds 0–2:

| | firing per window | objects | internal | depth | one-way |
|---|---|---|---|---|---|
| well-mixed | 24 → 14 | 32 → 3–7 | 72 → 34–42 | 3 → 6–14 | none |
| spatial (box 30, reach 0.5) | ~20, flat | 32 → 42–49 | 72 → 59–68 | 3 → 3 | none |

Every pair event's gap is ≤ 0.50. Space keeps firing and shows no monotone, but it suppresses condensation: engulf needs contact, and a giant meets few partners per unit time, so the dish stays a gas of small objects instead of collapsing into a few deep ones. Box size now plays the role ENGULF_K played (an inverse density).

## 2026-11-03 — Theory: how templates ignite (Test 13), and what it asks of Stage 8

From the doc ([Closure, Attractors and the Life Continuum](https://claude.ai/artifact/Y9TLjNDQijGDKB4UKb6eZh), section "Extension: how templates ignite"). Test 13 is a mean-field templated-ligation model outside this repo: binary strands, each made on its complement, copying rate ∝ (pair concentration)^n, building blocks supplied by metabolism.

- **A template is a switch indexed by sequence.** n = 1 gives no memory (the best copier always wins). With n > 1, each sequence is its own stable state, and every state costs the same, so Theorem 1's cost ceiling doesn't apply. Memory reaches 0.88 bits per nucleotide (the maximum at L = 8) when every sequence copies alike, and 0.38 / 0.67 / 0.86 at n = 1.5 / 2 / 3 when folding strands copy worse.
- **Supply switches copying on; a bias picks the winner.** No winner appears from uniform untemplated synthesis (first-order transition). With untemplated synthesis at 1% of supply biased 100× toward one pair, copying ignites and that pair wins, though it copies about half as well as the best. A metabolic state's composition gets written into a sequence.
- **Memory resists improvement.** A better template needs 18–41% of the incumbent's mass to take over at n = 1.5–3.
- Fidelity: tolerable error per position ≈ 0.45–0.65 / L, like Eigen at s ≈ 1.

Also new in the doc since 10-31: Theorem 3′ in two cases (copier kept by metabolism vs written in the template; Test 11) and the selective advantage derived from the growth law (Test 12: s ≈ 0.01–0.16, not 1–10, which tightens the crossover 5–60×).

**For Stage 8 (PLAN.md updated).** The template rule should be templated joining: a shape catalyses the joining of pieces that match its complement, with steepness n set by catalyst multiplicity, the same mechanism as `Catalysed`. Then measure bits per node of the stable repertoire, ignition against supply and a food bias, and the invasion threshold of a better template. RRM's open shape space makes "how evenly are shapes copied" a measurement rather than an assumption.

## 2026-11-02 — Locality kept: two-sided adjacency

Question: does free transport lose emergent locality? Yes. Without adjacency, everything in a compartment can react with everything; who interacts with whom no longer depends on shape. But adjacency wasn't the problem. The problem was checking it only *before* a move. A move could break adjacency, and then its reverse was barred.

**Fix: check the pair rule on both sides of every move.**
- `Transport(two_sided=True)`: adjacent before and after. The annihilating move is exempt, because its reverse is a bud.
- `Bud(require_adjacent=True)`: the two products must be adjacent. For budding, that means only a child held at least twice is released.
- `Bud(wrap=False, require_adjacent=True)` + `Engulf(require_adjacent=True)`: unwrap and engulf both need the pair adjacent.
- `allow_self=True` on transport, because a bud of `{c, c}` gives identical siblings.

A barred move is removed, not redistributed: every allowed move keeps its unconstrained rate. `tests/test_kernels.py::test_local_kernel_set_is_reversible_move_by_move` checks every firing of a run for an allowed exact reverse.

**Result: stationary at every engulf rate tried.** Closed compartment, 64 leaves, t = 1000, three seeds:

| k_engulf | Objects | Internal | Depth | Bare leaves | Firing / unit | Shapes made |
| --- | --- | --- | --- | --- | --- | --- |
| 1.0 | 1–4 | 74–87 | 7–16 | 0 | ≈ 2 | 900–1,100 |
| 0.3 | 1–6 | 50–70 | 6–17 | 0 | ≈ 5 | 2,800–3,300 |
| 0.1 | 3–8 | 25–42 | 5–14 | 0 | ≈ 14 | 5,700–6,100 |
| 0.03 | 4–11 | 11–19 | 3–6 | 0 | ≈ 34 | 5,200–5,800 |

Compared with free transport:
- **No dust phase.** A bare leaf is never adjacent to anything, so no move can make one or use one. Low engulf rates give a lively soup of 4–11 small objects instead of a cloud of bare leaves.
- **Fewer, smaller objects** at the same rate: adjacency gates engulf.
- **Engulf and unwrap fire in near 1:1 balance** in every run (e.g. 1,125 vs 1,139). This is consistent with stationarity, but detailed balance was not tested.
- **Stage 1 script** (engulf k = 0.1, t < 400): passes. Firing per 50 units dips to 8–10 and recovers; 2,400–3,000 shapes made; child pool changes.
- **Catalysis**, same probe as for free transport: 61–78 of about 3,150 catalysed firings (1.9–2.4%) have their catalyst present, 3–8 distinct catalysts used. Same order as free transport (1.6–2.0%, 5–7).

**What's local now.** Every move needs its participants to share a child before and after. The interaction graph comes from the shapes again, and every move is reversible.

**Next.** Stage 2 with the local set at engulf k = 0.1. Free transport stays as the comparison case.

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
## 2026-10-28 — Engulf: the first kernel set that changes the child pool and stays stationary

Added `Engulf` (`a, b → a + {b}`), the exact reverse of unwrap. It conserves leaves and nodes and needs a non-empty host. A bare leaf can be engulfed, which closes unwrap's leaf sink. Unwrap can release any child next to any remainder, so engulf has no adjacency precondition and allows identical siblings. Also added a duplicate-only bud, now `Bud(require_adjacent=True)` (see below). `python experiments/stage1_flow.py`, closed compartment, 64 leaves, t < 400, engulf k = 0.1, three seeds:

| Kernels | Firing per 50 units, start → end | Internal nodes | Max depth | Verdict |
| --- | --- | --- | --- | --- |
| transport + unwrap + engulf | 9–15 → 4–5 | 72 → 3–4, never rises | 3 → 2 | fails: dust (17–21 bare leaves of 20–24 objects) |
| transport + bud + unwrap + engulf | 9–11 → 0–1 | 72 → 192–236 | 3 → 40–47 | fails: runaway wrapping into 1–2 deep objects |
| **free transport** + bud + unwrap + engulf | 27–32 → 11–35 | 72 → 25–29 | 3 → 6–11 | **passes, child pool changes** |

"Free transport" is `Transport(require_adjacent=False, allow_self=True)`.

**Correction to the previous entry.** I wrote that budding is "the exact reverse of transport's annihilating move". It is as a move, but adjacent transport can undo a bud only if A still holds a copy of c. Otherwise the bud is irreversible, and an engulf afterwards locks in one more wrapper. That is the runaway in row 2. Adjacent transport isn't reversible on its own either: moving the only shared child breaks adjacency. The T + bud result stands, because the conserved child pool kept adjacency common.

**Two fixes tried.**
- **Bud only duplicated children** (now `Bud(require_adjacent=True)`) with one-sided transport: fails. At engulf k = 0.1 internal nodes still drift up (71 → 122 by t = 1000) and firing decays. That's expected, since transport's own irreversibility remains.
- **Drop transport's adjacency precondition**: works. Every move now has its reverse: transport ↔ itself, annihilating transport ↔ bud, unwrap ↔ engulf. Stationary to t = 1000 at engulf k = 0.1 and 0.3. Seed 0 dips to 11–15 per 50 units over t = 200–400 and recovers, so that's fluctuation, not trend.

**Engulf k is a density knob.** Engulf is a pair rate (∝ n²) and unwrap a per-object rate (∝ n), so k_engulf works like an inverse volume. Free set, t = 1000:

| k_engulf | Objects | Internal | Depth | Bare leaves | Firing / unit |
| --- | --- | --- | --- | --- | --- |
| 1.0 | 1–4 | 76–102 | 17–39 | 0–2 | ≈ 2 (condensed) |
| 0.3 | 2–8 | 64–81 | 9–21 | 0–3 | ≈ 8 |
| 0.1 | 10–18 | 21–32 | 4–11 | 5–13 | ≈ 21 (fluid) |
| 0.03 | 37–54 | 3–10 | 2–5 | 34–52 | ≈ 25 (evaporated) |

With every move reversible and no energy function, the rate constants alone set the equilibrium, and it's a condensation transition, not a fixed point. This is still equilibrium, not metabolism. But unlike T + bud, the reachable shape space is now open: 2,600–3,600 distinct shapes in a closed run to t = 400, against about 1,000 for T + bud, all regroupings of three child species.

**Stage 2 precondition, checked.** Flow reactor with `Catalysed(free Transport, k0=1)` + bud + unwrap + engulf, three seeds, t = 40: 34–42 distinct catalyst shapes `{a, b}` get interned (only 5–7 are ever present when their pair fires), and 49–78 of 3,100–3,855 catalysed firings (1.3–2%) happen with their catalyst present in the compartment. Under T + bud the count was 0. The leak dominates, but there is now a catalysis graph to extract.

**Cost.** Free transport drops the only relational precondition in transport, which was July's choice. Specificity now has to come entirely from catalysis, which is consistent with PLAN.md (context-freedom → catalysis) but is a real change of model.

**Next.** Stage 2 with the free set at engulf k = 0.1: log catalysed reactions in the flow reactor, extract the max RAF and seed it. With catalysis this rare, expect a small or empty RAF at k0 = 1; lowering the leak is the first knob. `Copy` remains the alternative if no RAF forms.

## 2026-10-28 — Stage 1 rerun: unwrap fails, budding passes but only regroups

Added `Bud` (`rrm/kernels.py`), a unary kernel, with engine support for unary kernels. The note's move `a = A + {c} → A, c` turned out to be two different moves, so both are in, behind `wrap`:

- **unwrap** (`wrap=False`): `A + {c} → A, c`
- **budding** (`wrap=True`): `A + {c} → A, {c}`

Both conserve leaves and need A non-empty. `python experiments/stage1_flow.py`, closed compartment, 64 leaves, t < 200, three seeds:

| Kernels | Firing, first → last window | Objects | Quantities that only moved one way | Outcome |
| --- | --- | --- | --- | --- |
| transport | 33–47 → 0–2 | 32 → 1–2 | objects, internal nodes (falling) | coarsens (seed 0 halts at t = 172) |
| transport + unwrap | 40–46 → 0 | 32 → 64 | internal nodes (falling), free leaves (rising) | grinds to dust, halts at t = 22–29 |
| transport + bud | 62–98 → 58–74 | 32 → 11–16 | none | stationary; checked to t = 1000 |

**Why unwrap fails.** Unwrap conserves materialised nodes. Transport's annihilating move (`{c}, b → b + {c}`) destroys a wrapper. So with unwrap, internal nodes can only fall. Unwrap also frees bare leaves (c = `.`), and no move can absorb one. It's July's fission again.

**Why budding passes.** Budding is the exact reverse of transport's annihilating move, and transport's other move reverses itself. Every move can be undone, so no quantity is forced one way. `internal − objects` is a conserved invariant (40 here), not a monotone.

**But budding passes only on the gate's wording.** Neither transport nor budding ever edits a child. They only move children of top-level objects between boxes. So the **child pool is conserved exactly**: the multiset of children of all top-level objects (checked in every run). Consequences, derived rather than measured:
- Max depth is fixed. Every reachable shape is a multiset over the food's child species: `.`, `{.}` and `{{.}}` for the current food. The "non-food shapes at steady state" (71–87% in the flow reactor) are new groupings, not new structure.
- Closed firing is a coagulation–fragmentation equilibrium. It is not metabolism.
- With `container_catalyst`, Stage 2 would find **no catalysed reaction at all**. The catalyst `{a, b}` can exist only if a and b are child species. Of those, `.` can't react, and `{.}` and `{{.}}` aren't adjacent. Checked: in the flow reactor with `Catalysed(Transport(), k0=1)` + `Bud`, three seeds, 0 of about 19,000 firings found an existing catalyst shape.
- Strictly, closed transport + bud is not non-terminating. A state where every object has one child is absorbing: identical siblings are banned, and distinct singletons aren't adjacent. That state needs 64 objects against a typical 10–25, and was never seen.

**Principle.** Every move needs its reverse in the kernel set, or the unpaired move drives a monotone quantity. Transport's annihilating move pairs with budding. Unwrap needs **engulf** (`a, b → a + {b}`), which is also the first move that would change the child pool. A reversible move set gives equilibrium in a closed compartment. Only the flow boundary can then drive the system away from it, which is the intended division of labour.

**Instrumentation.** `measure.census` and `monotone_report` now track candidate monotone quantities directly. `firing_rate` used to close with a partial window, which biased the last rate low; `t_end=` now returns complete windows only. The earlier Transport conclusion is unaffected.

**Next.** Stage 2 is pointless while the child pool is conserved. Two candidates: engulf, paired with unwrap (minimal and reversible; tests depth novelty), or `Copy` (λ-calculus entry below; creates structure from food). Recommendation: engulf + unwrap + transport + bud first, then `Copy`.

## 2026-10-28 — λ-calculus lens: Mossio–Longo–Stewart and Combinatory Chemistry

Question: should the RRM flow be recast in λ-calculus, following Mossio, Longo & Stewart (MLS)? **Answer: use it to interpret RRM and to design kernels, not as the substrate.** No code changed.

**What MLS did** (J. Theor. Biol. 257:489–498, 2009). They write Rosen's (M,R) loop in untyped λ-calculus: `B = f A`, `f = Φ B`, `Φ = β f`, closed by Rosen's choice `β = B`. Substituting gives `f = ((f A) f)(f A)`. With `G = λx.((x A) x)(x A)` the solution is `f = Y G`, so `B = Y G A` and `Φ = (Y G A)(Y G)`. These terms come from secondary sources (Abramsky et al. 2025, arXiv:2508.11423) and were checked by hand. The HAL PDF was behind bot protection, so the original wording was not read. MLS is an existence result with a domain-theory reading. No simulation or code was found. Vincent, Sabbagh & Gapenne (*Intellectica*, 2022) reportedly solve Rosen's equations in Haskell. **Unverified**: the site was down.

**Three connections to RRM.**

1. **July theorem ≈ strong normalisation.** Every term of the simply typed λ-calculus has a normal form, and in the linear λ-calculus every β-step shrinks the term. That is the monotone quantity again, the same one behind `Transport`'s coarsening. MLS's solution needs Y: self-application, untypable, no normal form. So closure exists only in the non-normalising fragment. This independently supports PLAN.md's rule "never accept normal forms".
2. **Duplication creates objects, and must be paid for.** β copies its argument (`(λx.xx)M → MM`). `Transport` has no counterpart, which is why it can't create objects. Copying breaks leaf conservation unless the copy is built from material that is already there. Kruszewski & Mikolov's Combinatory Chemistry (arXiv:2003.07916, 2103.08245) does this: combinator reductions draw copies from the reactor and release discarded arguments. Their minimal self-reproducer takes three `A`s from the environment, uses two to copy itself and metabolises the third. This is RRM's boundary-only relaxation of conservation in another substrate. **Candidate kernel `Copy`:** build a duplicate of x from food leaves in the same compartment, with leaves conserved inside. It is also Stage 8's template rule.
3. **Stage 2 already measures closure.** In chemical terms, MLS's closure to efficient causation means every catalyst is produced inside, by reactions catalysed from inside. That is the Hordijk–Steel RAF condition in `measure.py`. MLS's replication clause (β closes back on B) adds nothing beyond requiring every RAF reaction to be catalysed by a member.

**Why not swap the substrate for λ-terms.**
- **It has been done.** That is AlChemy and Combinatory Chemistry, already noted as prior work (2026-07-22). July's S/K substrate did not self-organise under naive rules.
- **Ordering and names.** Application is ordered, and binders need names or de Bruijn indices: extrinsic order, against the ontology rule. Encoding order intrinsically (Kuratowski pairs, `chain` for indices) is possible but loses the Matula arithmetic.
- **Context-freedom.** β-reduction fires on a redex alone, so catalysis would have to be bolted on anyway.

**Next.** Unchanged: unwrap/budding, then rerun Stage 1. After that, add `Copy` (point 2) and track object count. Unwrap only splits; `Copy` creates new structure, so the two test different things.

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
