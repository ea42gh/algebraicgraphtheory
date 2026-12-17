# Viewer control ownership matrix

This release-audit inventory covers all six exposed tabs and their ownership
routes. All directly declared project Params are classified in the separate
settings inventory; public methods/imports are in the API matrix. Coverage is
representative by route, not every possible value or data combination. `GUI owner` means the existing request -> transaction -> flush -> publish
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
| Nodes/Edges dedicated style widgets | Existing normalized handlers -> GUI owner, selected layers | Base graph node/edge/arrow styling | Shared validated assignment -> selected GUI dirty work; dedicated widget and both-stack browser tests |
| Uniform node/edge/text color actions | Owned click -> existing color/font handler -> GUI owner | Explicitly replace a data-driven source with the scalar picker color; synchronization alone retains the source | R29 unit and both-stack browser coverage; numeric multiple/automatic values remain editable via blank placeholders |
| Camera sliders / SAVE / RESTORE / drag | Existing camera intent and pane relayout adapter | Explicit camera changes or adopted frontend camera; style refresh retains view | Python/JavaScript plus both-stack browser first-drag, keyboard SAVE/RESTORE and dimension checks; hosted quota blocked |
| Size/border/config controls | Existing size/config handlers -> GUI owner | Pane and figure dimensions/configuration | Complete persisted/excluded field inventory and typed conversions; source/wheel and browser checks |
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


## Release audit: complete exposed surface (2026-12-16)

| Tab / exact controls | Owner and effect | Persistence / qualification |
| --- | --- | --- |
| General: Reset layout, Layout, Switch to 2D/3D | Registered layout/reset and dimension handlers -> GUI full rebuild; validate positions before commitment. | Layout choice and dimension persist; reset is an action; positions excluded. |
| General: Load settings, Save Setting | Shared settings save/load conversions -> GUI owner. | Schema 2/legacy migration; signals cleared on load; keyboard download/upload verified. |
| General: Height, Width | Owned raw Bokeh slider callbacks -> selected size publication. | Pixels persist; figure/pane agree. Keyboard naming/focus checked. |
| General: Cache edge traces, Lock scene on update | Owned renderer/config routes and existing GUI owner. | Both persist; help is transient. |
| Signal: Allow signal, Signal domain, Node signal display/palette presets | Guarded preset/domain normalization -> full GUI preparation. | Persist; `auto` inference or explicit node/edge domains; presets are node-only aliases. |
| Signal: Node signal enable/colorize/vertical bars/height/cmap/height scale | Node GUI payload presentation, through the GUI owner. | Persist; effective overrides do not overwrite base renderer styles. |
| Signal: Edge signal enable/colorize/width/width scale/cmap | Edge GUI payload presentation, through the GUI owner. | Persist; actual graph edges, canonical undirected identities. |
| Signal: Signal marker size, Signal bar width | GUI bar geometry/style through the GUI owner. | Persist; the duplicated displayed controls bind the same Params. |
| Signal: Fixed signal node size/edge width, Signal node/edge color, Signal node/edge/height scalefactors | Explicit renderer dependency map -> signal layer update. | Persist; apply to renderer node-ordered endpoint/stem data, not GUI graph-edge signal payloads. |
| Signal: Show signal | Explicit renderer dependency map -> GUI full preparation. | Persist; hiding retains both payloads, settings load clears them. |
| Camera: Switch dimension, SAVE, RESTORE, Camera r/azimuth/elevation | Camera intent/adoption path; explicit relayout rather than an extra render owner. | Active camera and spherical controls persist; button events/saved snapshot are not replayed. Disabled in 2D. |
| Nodes: Show nodes/labels, Node color/cmap/symbol/text position, Node size, Outline width, Opacity | Normalized widget handler -> shared one-assignment helper -> node dirty work; eligible palette edits reuse the numeric marker trace. | Base styles persist; supported 3D symbols filtered. Data/custom labels excluded. |
| Nodes: Text color, Text size, Font family | Merge `node_textfont` then shared node assignment. | Combined font mapping persists; numeric rounding/clamping unchanged. |
| Edges: Show edges/arrows, Edge color/cmap/width/opacity, Arrow scale/opacity, Reciprocal separation, Loop scale | Shared base assignment and existing reciprocal/arrow normalization -> edges+arrows or arrows only. | Persist, including complete effective arrow settings; graph-dependent reciprocal controls can be disabled. |
| Dense: mode, edge stride, hide labels/arrows/signal, reduce size, node size | Declared renderer dependency map -> full/nodes/edges+arrows/arrows work as listed above. | All persist; approximations remain explicit opt-ins. |
| Internal `camera_bridge` | Hidden legacy widget; bridge handlers intentionally disabled. | Not a user control, render owner or persisted data source. Current camera adapter/relayout is authoritative. |
| Other public Params: border aliases, config/lasso, numeric limits/titles and custom styles | Python/API routes; explicit GUI update for custom renderer fields outside exposed control routes. | Fully classified in settings inventory. Private display panes not inserted into these six tabs are not claimed as visible controls. |

Base assignment validation no longer retries or renders stale state after a
Param failure. It reports a named persistent error and preserves the display;
unexpected exceptions propagate once. Existing numeric widget rounding/clamping
remains intentional. Raw renderer API assignments and private helper probes have
different entry boundaries; see the [API/migration matrix](viewer-api.md).

`allow_signal` gates only GUI signal overrides/bars at preparation; disabling retains its payload and restores base styles. Renderer `set_signal()` endpoints/stems use their separate `show_signal` gate.


R26–R32 refine the boundaries: settled user camera events carry current-view /
command / sequence provenance; reusable pane wrappers survive parent composition;
closed mutable defaults are detached; public scalar styles project into controls;
settings NumPy values and final arrow sizing validate representability. Camera
radius uses a scaled norm. See the [boundary plan and results](viewer-boundary-plan.md).


R33–R38 refine the interaction contract: uniform edge replacement also changes
interpretation; owned initializer counters survive dynamic view/model recreation;
projection suppresses only the source widget's feedback and queues semantic
observer updates through the existing owner. Opaque CSS literals share the
renderer parser; alpha/category inputs require explicit uniform replacement.
Finite extreme edge signals map into bounded widths, and generated arrow/curve/
loop/range overflow retains the last valid display with a named control alert.
See [results](viewer-interaction-plan.md) and the separate remaining native-slider
commit limitation in the [quality assessment](viewer-interaction-quality.md).
