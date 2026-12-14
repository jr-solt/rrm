# RRM — Relational Rewrite Model

<p align="center">
  <img src="docs/flow-reactor.gif" width="480" alt="The RRM dish as an open flow reactor: blobs of reaction-diffusion pattern fuse, pinch off, arrive with food and wash out">
</p>

**Metabolism-first artificial life on nested multisets.** Matter is only boxes inside boxes: the empty box, boxes of empty boxes, and so on (unordered rooted trees). A few stochastic moves shuffle the boxes. Each move is the reverse of another. The question is whether self-maintaining, heritable organisation can emerge from rules this small, and whether a cell's memory obeys the switch-capacity bound derived in the theory.

*Above:* the dish as an open flow reactor (food in, dilution out, well-mixed), drawn by [`art/grayscott.html`](art/grayscott.html). Each free box is one blob of Gray–Scott pattern. Engulfing fuses two blobs. Releasing a child pinches a lobe off.

## Papers

- **[Closure, Attractors and the Life Continuum](docs/closure-attractors-life-continuum.pdf)** (PDF). The theory behind the plan: propositions P1–P6, Theorems 1–3, the noise extension, and how templates ignite. Every prediction in [`PLAN.md`](PLAN.md) comes from here.
- **[When does template memory beat switch memory?](docs/template-vs-switch-memory.pdf)** (PDF). Switch capacity under a growth-law budget, the selective advantage a template needs to replace switches, and the ignition of templated replication. Stage 8 tests it.

The remaining `claude.ai` links (source chats in `NOTES.md` and `reference/`, and the cross-links between the two art views) are private. Everything needed to run and check the results is in this repo.

## Quick start

Python 3.10+.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # 33 tests, ~10 s
python experiments/stage1_flow.py        # Stage 1 gate, well-mixed
python experiments/spatial_stage1.py     # Stage 1 in a 2D box vs well-mixed
```

To watch the dish, open [`art/grayscott.html`](art/grayscott.html) (reaction-diffusion) or [`art/index.html`](art/index.html) (*Detailed Balance*, ink-wash night view) in a browser. Both run the same moves in JavaScript and have presets for the phases and the flow reactor. [`art/philosophy.md`](art/philosophy.md) explains them.

## The model

| Move | What it does | Reverse |
| --- | --- | --- |
| **Transport** | Moves one child from a box to a sibling box | Transport back |
| **Bud** | A box releases one of its children wrapped in a new box: `A + {c} → A, {c}` | Transport |
| **Unwrap** | A box releases one of its children bare: `A + {c} → A, c` | Engulf |
| **Engulf** | One box swallows a sibling: `a, b → a + {b}` | Unwrap |

Two kernel sets pass Stage 1. In the *free* set, transport ignores adjacency. In the *local* set, every move needs its participants to share a child before and after, so who meets whom is set by shape. Both keep firing without inflow, and neither has a quantity that moves one way only. The engulf rate sets the phase: condensed, fluid or evaporated.

On top of these:
- **Flow:** food shapes flow in and dilution removes objects.
- **Catalysis:** a move's rate can depend on a catalyst shape being present, with steepness `n` and leak `k0`.
- **Compartments:** a box's children are its contents, and a compartment divides at size `P`.
- **Space** (optional): objects are discs in a 2D box, and pair moves need contact.

**Ontology rule.** Interned IDs are bookkeeping, not physics. A kernel may test IDs for equality and use them as keys, but must never read their value, order them, or break ties with them. Any rule that needs an order must define one on the trees themselves.

## Layout

| Path | What it is |
| --- | --- |
| `rrm/store.py` | Hash-consed DAG of multisets. ID 0 is the empty multiset (a leaf). Union, shared part and removal, plus a Matula-number bridge for validation |
| `rrm/kernels.py` | Stochastic kernels: `Transport`, `Bud` (budding, or unwrap with `wrap=False`), `Engulf`, `Catalysed` |
| `rrm/sim.py` | Gillespie engine: compartments, food inflow, dilution, division, population cap |
| `rrm/spatial.py` | `SpatialWorld`: one compartment in a 2D box. Discs diffuse (D ∝ 1/r); pair moves need gap ≤ `reach`; events keep the centre of mass |
| `rrm/measure.py` | Firing rate, branching ratio, Hordijk–Steel max RAF, attractor counting, τ (positive-circuit hitting set), residence times |
| `rrm/legacy.py` | The July prototype's synchronous condensation, ported to the DAG; regression only |
| `reference/` | The July prototype (Matula oracle, gcd/lcm kernel, decisive test), verbatim |
| `experiments/` | One script per stage of the plan |
| `tests/` | Store vs Matula arithmetic, oracle equivalence, conservation and reversibility of kernels, engine, spatial world, instrumentation |
| `art/` | Browser views of the dish (p5.js) |
| `docs/` | The two papers as PDF, the README GIF, and the scripts that build them: [`make_gif.js`](docs/make_gif.js) and [`build_pdf.js`](docs/build_pdf.js) |

## Status

The full plan, with predictions and gates, is in [`PLAN.md`](PLAN.md); the theory behind it is in the [papers](#papers). Findings, newest first, are in [`NOTES.md`](NOTES.md).

| Stage | State |
| --- | --- |
| 0 Engine: DAG store, stochastic engine, flow, compartments, catalysis, instrumentation | Done |
| 1 Flow: does firing persist without being driven? | **Passes** with the free and local kernel sets. Five other kernel sets failed (coarsening, dust, runaway wrapping) |
| 1′ Space: same gate with contact-limited pairs | Keeps firing with no one-way drift. Space suppresses condensation: the dish stays a gas of small objects |
| 2 Closure: catalysis graph, max RAF, knockouts | Next, with the local set |
| 3–7 Growth and division, attractors, heredity, capacity, cost vs crosstalk | Planned |
| 8 Templates: templated joining | Designed (`NOTES.md`, 2026-11-03) |

## License

[MIT](LICENSE)
