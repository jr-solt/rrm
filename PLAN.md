# RRM test plan

Exported from the **RRM test plan** section of [Closure, Attractors and the Life Continuum](https://claude.ai/artifact/Y9TLjNDQijGDKB4UKb6eZh), where the theory behind each prediction lives (propositions P1–P6, Theorems 1–3, the noise extension).

The theorem can be tested only after the substrate has three things the July prototype lacked: inflow, catalysis and randomness. These settle the design fork left open in July (which constraint to relax): **relax conservation at the boundary, context-freedom and determinism; never accept normal forms.**

- **Conservation → flow.** P1: a conservative system with monotone rules terminates — RRM's own normalisation result. Keep leaf count conserved inside; inject food subtrees and remove material at the boundary.
- **Context-freedom → catalysis.** Closure and positive loops need rules whose firing depends on a third subtree being present.
- **Determinism → noise.** Flip times, inheritance under noise and the size scaling all need stochastic firing.

## Mapping

Tree nesting gives compartments for free: a node is a container; its children multiset is its contents.

| Theorem quantity | RRM realisation | Code |
| --- | --- | --- |
| Molecule | A subtree (interned DAG node) | `Store` |
| Species | A distinct subtree shape (interned ID) | `Store.intern` |
| Cell | A node whose children multiset is its contents | `Compartment` |
| Cell size P | Objects in a compartment at division | `Params.divide_at` |
| Food Φ_in | Fixed food subtrees injected into compartments | `Params.food`, `Params.inflow` |
| Dilution, outflow | Random removal; compartment division | `Params.outflow` |
| Catalysis aᵢⱼ | A rule fires only when a catalyst subtree is present | `Catalysed`, `container_catalyst` |
| Steepness n | Catalyst copies required, C(m, n) | `Catalysed.n` |
| Leak k⁰ | Rate with no catalyst | `Catalysed.k0` |
| Switch on / off | A self-catalysing shape at high / low multiplicity | (Stage 4) |
| Noise F | Stochastic firing; random partition at division | `World` |
| Template, error u | Templated joining: a shape catalyses the joining of pieces matching its complement, with per-node error | (Stage 8) |

## Stages and gates

Each gate must pass before later stages mean anything.

| Stage | Test | Prediction | Measure | Gate |
| --- | --- | --- | --- | --- |
| 1 Flow | Each kernel closed, then with food inflow and dilution | Firing is driven, not self-sustaining, unless the kernel is non-monotone in every quantity | Firing over time closed; monotone quantities (object count, adjacency); non-food shapes at steady state | Driven only → redesign the kernel |
| 2 Closure | Extract the catalysis graph; Hordijk–Steel max RAF; seed a compartment with it | A seeded RAF self-maintains; cutting any loop kills it | RAF size; growth; survival after knockout | No RAF → no organism |
| 3 Growth and division | Fission at size P | Balanced growth; interdivision time → ln2/μ | Growth rate; division intervals | — |
| 4 Attractors | Linear (n = 1) vs second-order (n ≥ 2) catalysis; vary leak | n = 1: one steady composition. n ≥ 2, low leak: two or more, never above 2^τ | Distinct steady compositions from ~100 starts; τ; loop gain | Fewer than 2 → no memory; stop |
| 5 Heredity and selection | Push into the other attractor; then a fixed-size noisy population | State persists across divisions only with n ≥ 2; faster attractor takes over faster than drift | Generations until forgotten; takeover vs no-selection control | — |
| 6 Capacity | N independent switch modules; vary P, leak, persistence T | Patterns = Σ_{k<K} C(N,k); capacity ∝ P/(F·ln NT); each halving of leak adds a fixed number of bits | Viable stable patterns; flip time vs copy number; capacity vs P, leak, T | — |
| 7 Cost vs crosstalk | Let modules share subtree shapes | The real bound is the smaller of the cost and specificity limits | Capacity with and without shared shapes; **burden**: drop in one module's on-probability when another is added at fixed food (Theorem 1 caps it near K/N); **crosstalk**: P(A and B) − P(A)·P(B) across compartments | — |
| 8 Templates | Templated joining: a shape catalyses the joining of pieces that match its complement, with steepness n and per-node error u; feed food with and without a bias toward one shape | n = 1: no shape memory; n > 1: each shape a stable state at equal cost; a food bias picks which shape ignites; templates beat switches iff Theorem 3′ holds | Bits per node of the stable repertoire; ignition vs supply and bias; maintained information vs u, both modes | — |

**What RRM can answer that the literature can't:** Stage 7. The cost limit (Gyorgy 2019; Theorem 1 here) and the crosstalk limit (Huntley, Murugan & Brenner 2016) are each published but never compared in one system. RRM's open-ended space of shapes makes crosstalk unavoidable.

Both Stage 7 metrics come from [Restrepo Sierra et al. 2026](https://doi.org/10.1038/s41467-026-69531-9), a 6-gene synthetic cell in vesicles. Adding the DNA-copying module cut lipid-making vesicles from 38% to 18% (burden). Both modules co-occurred in 8.5% of vesicles against 7.2% expected if independent (crosstalk ≈ 0).

## Status

| Step | State |
| --- | --- |
| Step zero: repo, DAG store, stochastic engine, flow, compartments, catalysis hook, instrumentation | Done |
| Stage 1 with `Transport` | **Gate failed: coarsens** (see NOTES.md) |
| Stage 1 with transport + unwrap (`Bud(wrap=False)`) | **Gate failed: grinds to dust** |
| Stage 1 with transport + budding (`Bud`) | Gate passes on its wording, but the child pool is conserved: regrouping only, no new structure (see NOTES.md) |
| Stage 1 with transport + unwrap + engulf | **Gate failed: dust** (internal nodes only fall) |
| Stage 1 with transport + bud + unwrap + engulf | **Gate failed: runaway wrapping** (adjacent transport can't always undo a bud) |
| Stage 1 with free transport (no adjacency) + bud + unwrap + engulf | **Gate passes; child pool changes.** Every move has its reverse; stationary to t = 1000; engulf k sets condensed / fluid / evaporated phase. Catalyst present in 1–2% of catalysed firings (see NOTES.md) |
| Stage 1 with local (two-sided adjacency) transport + bud + unwrap + engulf | **Gate passes; child pool changes; locality kept.** Every move has its reverse; stationary to t = 1000 at every engulf k tried; no dust phase |
| Stage 2 with the local set, engulf k = 0.1 (free set as comparison) | Next |
