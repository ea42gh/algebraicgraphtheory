# Viewer control ownership matrix

This inventory begins with the review's missing control routes. It is not a
claim that every public Param or settings field has completed the wider parity
audit. `GUI owner` means the existing request -> transaction -> flush -> publish
path. Reading `view()` does not render. Direct custom renderer styles outside
these exposed controls still use explicit `gui.update(...)`.

| Control / Params | Intent owner and dirty work | Applicable data / rendered effect | Verification status |
| --- | --- | --- | --- |
| Dense graph mode | Explicit renderer-control map -> GUI owner, full build | All graph layers; labels/sizing/stride/arrows and signal presentation honor Dense flags | Step 1 verified |
| Dense graph edge stride | Same, edges + arrows | Every Nth edge and its selected arrows when Dense is active | Step 1 verified |
| Dense hide node labels | Same, nodes | Labels hidden in Dense mode | Step 1 verified |
| Dense hide arrows | Same, arrows | Arrows hidden in Dense mode | Step 1 verified |
| Dense hide signal | Same, full build | Both signal APIs hidden in Dense mode; GUI derived graph presentation restores base | Step 1 verified |
| Dense reduce node size / node size | Same, nodes | Fixed Dense marker size or base node sizes | Step 1 verified |
| Show signal | Same, full build | Global visibility for GUI derived signal presentation and renderer endpoints/stems, retaining data | Step 1 verified |
| Fixed signal node size / node scalefactor | Same, signal | Renderer endpoints: uniform size or magnitude-proportional size | Step 1 verified |
| Fixed signal edge width / edge scalefactor | Same, signal | Renderer stems: uniform width or magnitude-proportional width | Step 1 verified |
| Signal node color / edge color | Same, signal | Renderer endpoint/stem colors; independent base graph styles | Step 1 verified |
| Signal height scalefactor | Same, signal | Renderer endpoint/stem displacement and locked bounds | Step 1 verified |
| Signal domain (`auto` / `node` / `edge`) | Existing GUI signal watcher -> GUI owner | Explicit domain, complete automatic inference, undirected canonical keys; runtime data excluded from settings | Step 5 verified; [contract](viewer-signal-domains.md) |
| Node/edge signal enable, colorize, height/width, bars, specific palettes | Existing GUI signal watcher -> GUI owner, full build | GUI show_signal payload; base/derived presentation and separate GUI bar helper | Existing tests; visibility verified in step 1 |
| GUI signal marker size / bar width | Existing GUI signal watcher -> GUI owner, full build | GUI bar endpoints and stems | Existing tests |
| Generic signal display option / palette | One guarded signal normalizer -> existing GUI owner | Node-only presets; explicit specifics win one notification batch, sequential edits apply in order; ineffective specific state skips rendering | Step 2 verified; [contract](viewer-signal-presets.md) |
| General layout/reset and dimension | Existing dependencies / owned dimension handler -> GUI owner | Base positions, dimensional controls and derived geometry | Step 6 verified: finite uniform positions, owned reset data, rejected layouts, empty dimension/control parity; derived-state/render commitment protected by step 7 |
| Nodes/Edges dedicated style widgets | Existing normalized handlers -> GUI owner, selected layers | Base graph node/edge/arrow styling | Existing tests; full dependency audit pending |
| Camera sliders / SAVE / RESTORE / drag | Existing camera intent and pane relayout adapter | Explicit camera changes or adopted frontend camera; style refresh retains view | Existing Python/JavaScript/manual tests; automated browser gate pending |
| Size/border/config controls | Existing size/config handlers -> GUI owner | Pane and figure dimensions/configuration | Existing tests; full persistence inventory pending |
| Settings download/upload | Existing save/load pipeline -> GUI owner | Schema 2 category history and complete explicit non-data inventory; shared typed conversions | R3/R4 complete; effective arrow snapshot independent of receiver history |

`GraphVisualization.set_signal` and GUI `show_signal` remain separate public
APIs with their existing normalization. Renderer endpoints and stems are indexed
in node order; GUI edge signals color/size actual graph edges. In a GUI, supply
renderer signal data inside `gui.transaction()` and publish using
`gui.update(nodes=False, edges=False, arrows=False, signal=True)`. GUI bar controls
apply to GUI payloads. This step does not merge or deprecate those APIs.

Every first-step route must be tested through its displayed Param widget
binding (Panel `Param.widget()` creates another linked widget) in both dimensions,
including nested batching, visibility restoration,
camera/geometry preservation, unrelated layer identity, independent viewers,
failed input/retry and disconnection at close. Later automated browser and
accessibility work follows the [quality plan](viewer-review-followup-plan.md).


Step 1 evidence: 53 added regression cases, 922 passing Python tests on both
platforms, 26 JavaScript tests, notebook execution and live 2D/3D controls.
See the [completed evidence log](viewer-review-followup-plan.md#step-1--completed-2026-12-15).
Settings load clears both runtime signal stores; ordinary hiding retains them.

The [settings inventory](viewer-settings-inventory.md) records all persisted fields,
derived/runtime exclusions and shared conversion rules. Loading synchronizes the
existing displayed controls; it never creates replacement linked Param widgets.

Rendering failures retain the last complete figure and derived state; GUI/nested
settings transactions publish after outer commitment. Public input assignments
remain immediate. See the [commit contract](viewer-render-commit.md).
