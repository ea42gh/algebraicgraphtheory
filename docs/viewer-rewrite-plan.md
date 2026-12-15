# Graph viewer rewrite: investigation and implementation plan

Status: proposed design, based on the working tree investigated on 2026-12-15.
This document plans the implementation; it does not claim repaired rendering or
verified browser performance. Preserve the existing public API while implementing
the milestones below in `alg_graphs/alg_graphs/`. The original implementation is
a feature reference, not the destination for new code.

Publication note: this investigation describes the local checkout based on
`cfa8b30`. Remote `current` was later found to contain 24 newer commits through
`47a006f`, including GUI and state-machine changes. This plan is preserved on
`codex/viewer-baseline-review`; reassess it against the newer implementation
before merging or beginning its next milestone. See the
[milestone 1 review](viewer-step1-review.md) for implementation and test evidence.

## 1. Current state

There are two generations of the design:

- [Original renderer and GUI](../alg_graphs_orig/alg_graphs/visualize_with_plotly.py):
  a plain `GraphVisualization` creates figures; `PlotlyDisplay`, a Panel `Viewer`,
  provides Param controls. Its GUI has General, Styling, Arrows, Signal, and Camera
  tabs. It rebuilds the renderer and figure on each `view()` call.
- [Active renderer](../alg_graphs/alg_graphs/graphvisualization.py):
  `GraphVisualization` is itself a Panel `Viewer` with Param parameters, coordinate
  caches, trace builders, and partial-update methods. There is no separate GUI
  wrapper in the active package. Most update decorators declare dependencies
  without installing eager watchers, and the methods are not connected into one
  reliable update pipeline.
- [State machine](../alg_graphs/alg_graphs/state_transitions.py): a separate,
  exported asynchronous orchestration experiment. The graph renderer does not use
  it. `ExStateMachine.ipynb` demonstrates it with another class.
- [Color helpers](../alg_graphs/alg_graphs/assign_colors_and_sizes.py) and
  [conversion helpers](../alg_graphs/alg_graphs/color_conversions.py): public
  dictionary-based utilities. The new renderer mixes dictionary and array cache
  contracts, bypasses parts of numeric colormap resolution, and repeatedly
  converts some already-resolved colors.
- `PlotlyVisRewrite.ipynb` contains another renderer definition. Leave legacy
  notebooks intact; new demonstrations must import the installed library.

### Observed failures and design debt

| Area | Evidence in the current implementation | Required correction |
| --- | --- | --- |
| First display | `view()` calls missing `_create_figure()` | Make first display and explicit creation use the same path |
| Color cache | `_set_attribute_cache()` creates an ndarray; `convert_to_rgb_batch()` requires a dictionary and returns `{}` for arrays | Establish one internal array contract; retain dictionary helpers at the public boundary |
| Numeric colors | Dictionary/callable branches in cache construction skip the colormap path; dictionary numeric checks occur inside per-entity resolution | Resolve values once, then classify and normalize the whole channel once |
| Size/width caches | Cache setters store entity-keyed dictionaries; getter indexes them using array offsets | Use aligned numeric arrays internally |
| Entity identity | Type inference treats tuple labels as edges and reverses edge lookup even for directed graphs | Pass the entity domain explicitly; support tuple nodes and directed orientation |
| Signal colors | Setters reference undefined `signal_node_cmap` and `signal_edge_cmap`; the declared parameter is `signal_cmap` | Use one defined signal scale contract |
| Signal lifecycle | Initial figure omits signal traces; hiding a signal can reference unassigned `signal_traces` | Include signal layers in creation, update, hide, clear, and rebuild paths |
| Signal sizes | Signed values can produce negative sizes and line widths; rescale code treats an ndarray as a dictionary | Separate signed height/color from nonnegative magnitude encodings |
| Coordinates | Default spring layout is unseeded; 2D NumPy/list positions fail padding; empty graphs fail array indexing/reductions | Convert the complete position mapping into a validated `(n, d)` array |
| Validation | Mixed dimensions and nonfinite coordinates can pass the current checks; signal shape is checked mainly by length | Validate dimensions, finiteness, and shape before modifying state |
| Arrows | Edge trace creation mutates the figure and creates arrows; figure creation also creates arrows | Give every layer one owner; builders return traces without side effects |
| Updates | Colormaps, fonts, opacity, signal controls, and camera lack complete update wiring; `view()` creates a new pane | Install a complete invalidation map and keep one pane |
| Import behavior | Importing the state machine configures logging and may open/truncate `state_machine.log` | Library imports must have no file-writing or application logging configuration |
| Documentation/tests | Parameter table and tests include undeclared parameters and implementation-specific trace assumptions | Reconcile documented behavior with explicit compatibility tests |

Direct probes reproduced `AttributeError` for first `view()` and `set_signal()`,
`KeyError` for ordinary `create_figure()`, and `IndexError` for an empty graph and
2D NumPy position vectors. The complete library test run in this investigation
returned **60 passed, 179 failed, 1 error**. This is the current working-tree
baseline, not a count of independent bugs. Many rendering failures share cache
causes. The earlier setup report stopped after three failures.

The legacy tests also need review: their 2D fixture changes `_is_3d` after a 3D
layout was created; some require a scalar color per trace or one signal trace per
node. Such assertions would prevent useful batching. Preserve their visual and
numerical intent, replace internal-representation assumptions explicitly, and
report remaining failures without skipping them.

## 2. Feature inventory and completion criteria

Scope includes the original Plotly viewer, the active rewrite's declared features,
and the first viewer milestone in [viewer-plan.md](viewer-plan.md). It does not
include porting unrelated historical symbolic, Matplotlib, or PyGSP utilities.

| Feature | Current state | Target and acceptance criterion | Milestone |
| --- | --- | --- | --- |
| Graph identity and ordering | Explicit lists/maps, inconsistent use | Stable node/edge order; strings, nonconsecutive integers, tuple labels, isolates and empty graphs work | 1 |
| 2D/3D positions | Partial | Supplied tuple/list/array positions and seeded layouts; strict shape validation; explicit dimension switching | 1 |
| Nodes | Visibility, size, color, labels, font, outline width, symbol, opacity declared | Scalar, mapping, callable and array styles; labels independent of markers; supported-symbol validation per backend; restore configurable outline color from original renderer | 1–2 |
| Edges | Straight lines, color/width groups | Visibility, opacity, widths, explicit/numeric colors, dash styling, correct directed lookup; arbitrary exact styles remain available | 1–3 |
| Numeric/categorical colors | Inconsistent caches; colorbars incomplete | Independent node/edge/signal scale specifications; stable categories; valid labeled colorbars; shared scales on request | 2 |
| Signals | Partial elevated-marker/stem implementation | Node colorization, signed stems and endpoint markers, optional combination; raw-value hover; fixed or magnitude-based size/width; independent topology styling | 3 |
| Signal lifecycle | Incomplete | Set before/after figure creation; update, clear, hide/show, zero/all-equal/signed signals; no stale traces or layout changes | 3 |
| Directed arrows | 2D annotations and 3D cones, duplicate ownership | Source-to-target orientation, color matching, offset/head/shaft controls, automatic scaling, zero-length handling and no duplicate arrows | 3 |
| Layout controls | Only implicit default layout in active class | Seeded spring/random, circular, spectral, shell, spiral, Kamada–Kawai, planar-with-useful-error, ARF/Fruchterman–Reingold; custom positions and reset | 4 |
| Camera and viewport | Camera dictionary only | Pan/zoom/rotation persistence; perspective/orthographic; Cartesian and spherical controls; save/reset including mouse changes | 4 |
| GUI | Original tabbed GUI absent in active package | Persistent controls and plot; relevant controls enabled by mode; plot-only and controls-plus-plot composition; notebook and server use | 4 |
| Clone and comparison | Historical clone shares widgets/state | Independent viewers with identical positions, optional linked camera, input/output signals on the same numeric scale | 5 |
| Hover and selection | Basic labels/signal text | Stable node identity in events and raw signal hover; expose click/selection as composable state | 5 |
| Export | `go.Figure` output available in principle | Usable Plotly figure/HTML export; explain that exported controls requiring Python need a live kernel/server | 5 |
| Multiedges/self-loops | Pair-only edge representation | Keyed edge identities and visible curved parallel/reciprocal edges and loops, tangential arrows, aligned styles and tests | 5 |
| Public helper utilities | Existing exports and tests | Preserve imports and helper signatures; repair demonstrated defects without coupling helpers to Panel sessions | 1–5 |

Simple `Graph`/`DiGraph` correctness comes first. Until milestone 5 adds proper
geometry, explicitly reject unsupported loops/multigraphs rather than collapsing
edge identities or drawing misleading coincident edges. Rendering signed weights
does not imply the undirected nonnegative Laplacian assumptions apply to them.
Complex signals require an explicit real/imaginary/magnitude/phase projection;
reject silent conversion to real. Implement that projection option in milestone 5.

## 3. Architecture decisions

### Retain two public responsibilities

Keep `GraphVisualization(G, pos=None, fig_size=..., **params)` and its existing
`graph`, `modify_pos`, `set_signal`, `create_figure`, `view`, and `__panel__` entry
points. Preserve its current `Viewer` inheritance during the rewrite to avoid a
breaking change. It owns graph data, styles, computed arrays, and the figure;
computational helpers must also work without constructing widgets or serving a
document. Do not make GUI creation a prerequisite for figure export.

Add a separate `PlotlyDisplay(pn.viewable.Viewer)` GUI wrapper with a typed
reference to `GraphVisualization`. It creates controls and a stable layout once.
Controls bind to the renderer's Param state; they do not maintain a second copy
of node colors, signals, etc. An adapter may accept the original `PlotlyDisplay`
constructor arguments and translate them into renderer settings. This restores
the original separation while retaining the active public entry points.

Internally split input/style resolution, color scales, geometry, and Plotly layer
construction into small modules as each is implemented. Avoid adding another
public framework of model classes before the renderer works. Reuse an internal
graph snapshot across comparison views when useful, but never share panes,
widgets, watcher handles, or mutable camera dictionaries.

### Ordered arrays and explicit mutation

At input boundaries, resolve mappings and callables into arrays aligned to an
explicit entity list. Use integer endpoint arrays `(m, 2)` to gather coordinates
from an `(n, d)` position array. Signal stems are **node-indexed**, even though
they are drawn as lines. Never infer the domain from an entity's Python type or
from a substring in a parameter name.

Allow an optional explicit node order, defaulting to NetworkX insertion order,
and validate it as a permutation of the graph's nodes. Accept general callables
(including callable objects and partial functions), not just `FunctionType`.
Distinguish numeric `(n,)` color data from explicit `(n, 3)`/`(n, 4)` RGB(A) data;
document channel ranges instead of guessing from a three-element vector. Use
serializable internal IDs in Plotly event data and map them back to original
node labels, which may be arbitrary hashable Python objects.

Retain the public graph reference for compatibility. Document that external
NetworkX mutation is not automatically reactive. Provide explicit graph refresh
or replacement, increment a topology revision, and rebuild all dependent arrays.
No graph hashing or full topology scan on every color/slider update. Reorder or
remove nodes only through that boundary, validating or replacing attached
signals as part of the same transaction.

Copy accepted external arrays into owned buffers; array/dictionary mutation in
place is not an implicit change signal. Provide assignment/setter/refresh paths
that invalidate caches deliberately. Callables are evaluated once per affected
entity per invalidation, not on camera or opacity updates. An explicit refresh
handles callables whose closed-over external data changed.

### Update ownership

Replace the implicit chain of side-effecting lazy methods with one deterministic
transaction: validate inputs, mark dependent data dirty, resolve dirty caches in
dependency order, patch affected layers, then publish once. Keep the last valid
display when an update fails. Use Param batching for programmatic multi-setting
updates and an explicit batch context if sequential setters must coalesce.

Use a persistent Plotly figure and pane, stable layer identifiers/trace `uid`s,
and stable ordering of edge style groups. Update arrays/properties in place when
the layer structure is unchanged; rebuild the affected layer when dimension,
style grouping, or geometry changes. Trace builders must never mutate `self.fig`.
Visibility normally changes a layer's visibility instead of destroying its data.
Do not locate owned traces by human-readable name prefixes.

Use Param side-effect watchers for invalidation and pure return methods for
display. Create widgets after Param initialization. Coalesce UI updates on the
document thread; throttle expensive GUI sliders to release, with an explicit
live-preview option. Plain Python setters and figure export remain synchronous.
Keep `view()` idempotent and avoid event loops for ordinary style updates.

Do **not** make the generic `ParamStateMachine` a renderer dependency. The dirty
cache dependency graph has no need for a general asynchronous state machine.
Retain its export and triage its failing tests separately. If later layout work
runs in a worker, use a generation token to reject obsolete results and marshal
all figure/pane mutation onto the owning document thread; asynchronous scheduling
alone does not accelerate Python CPU work.

## 4. Colormaps and normalization

### Separate four stages

1. **Resolve values:** constant, mapping, ordered array, or callable becomes a
   numeric vector, categorical vector, or explicit color vector.
2. **Normalize:** determine bounds/center, clipping, missing-value handling, and
   optional transform, independently of palette choice.
3. **Resolve the palette:** produce immutable color stops/lookup table.
4. **Render:** use numeric Plotly colors where possible; sample explicit colors
   only for layers that require them.

Keep raw values for hover and comparisons. A colormap change must not reevaluate
an input callable, compute a layout, rebuild coordinates, or renormalize an
unchanged numeric domain. A range change must not reload the palette.

Prefer a numeric `marker.color` array plus `colorscale`, `cmin`, and `cmax` for
nodes and signal endpoints. Explicit colors also belong in one marker array;
grouping markers by color adds traces without improving this representation.
Keep literal colors intact where Plotly accepts them; do not convert every
string to RGB on every update. Preserve alpha in the renderer's new internal
path while retaining the established public conversion-helper behavior.

### Palette registry and bounded caching

Use explicit provider resolution: Plotly built-ins, Colorcet, and Matplotlib,
with documented precedence for existing names and optional `plotly:`, `colorcet:`
and `matplotlib:` prefixes. Recognize reversed palettes consistently and retain
original custom stops. Add explicit categorical color mappings so category
values are not confused with named CSS colors or numeric values.

For non-Plotly palettes, resolve the provider once and sample a vectorized lookup
table (proposed default 256 samples). Cache immutable stops/tables in a bounded
process-level LRU keyed by provider, canonical name or custom-stop content,
reversal, and resolution. A caller-owned mutable palette must be copied. Start
with at most 64 palette entries and expose cache clearing for development.
Data-dependent vectors, categories and bounds belong to the renderer/session,
not the global cache. Do not cache every frame or retain old signal arrays.

Fix the eager-fallback expression `cc.cm.get(cmap, plt.get_cmap(cmap))`: Python
evaluates the Matplotlib fallback even when Colorcet has the key. Resolve the
provider with explicit branches. Constant-value and nonconstant-value paths
must use the same palette validation and fallback policy. Avoid importing
`matplotlib.pyplot` merely to access colormaps; use the colormap registry.

Keep `assign_colors()` and `convert_to_rgb_batch()` as dictionary-based public
adapters around the shared normalization/palette machinery. Do not expand one
dictionary per rendering stage. Recognize NumPy numeric types explicitly; do not
classify values solely with `isinstance(value, (int, float))`.

### Scale semantics

- Independent node, edge and signal scale specifications include palette,
  bounds, optional center/transform, label/units, reversal, and missing color.
- For an update without explicit bounds, autoscale to finite data. Offer a
  frozen scale for animation and a joint scale for comparison. Never autoscale
  two comparison panes independently by default.
- For signed signals default to a diverging palette with symmetric bounds about
  zero; a nonnegative quantity may use a sequential palette. Explicit bounds win.
- Map a constant finite field to the palette midpoint with deterministic expanded
  bounds; define all-zero and empty/all-missing fields separately. No division by
  zero or NaN bounds. Reject infinities; permit NaNs only under an explicit
  missing-data policy. Reject nonfinite positions and initial signal inputs in
  the baseline; add optional signal missingness later with defined stem omission.
- Keep normalization for color independent of normalization for signal height,
  marker size, and width. A palette change cannot change geometry.
- A colorbar must describe the actual mapping. Categorical/literal CSS colors
  do not get a continuous colorbar. Multiple related layers share one color axis
  where supported. For explicitly sampled 2D line colors, supply a small,
  non-interactive scale carrier with the same bounds; verify it in the browser.
- Implement linear/fixed/symmetric scales first. Optional log or custom transforms
  need valid input-domain checks and ticks/hover in meaningful original units.
  A public `equalizer` callable runs once over the affected values per update;
  it must not be hidden inside per-entity color lookup.

## 5. Trace count and geometry strategy

Plotly markers accept per-point numeric or explicit colors. Its 2D `Scatter`
line color is scalar; `Scatter3d` can accept a numeric line-color array, while
line width is scalar in both. Installed-schema probes confirmed this distinction.
Use this backend capability difference deliberately:

| Layer | Planned representation | Cost/limitation |
| --- | --- | --- |
| Graph nodes | One marker/text trace per compatible backend/symbol layer | Independent of the number of colors |
| Signal endpoints | One marker trace with array color/size and raw-value hover | Independent of node count and color count |
| Uniform edges/stems | NaN-separated coordinate arrays, one line trace | Linear coordinate storage; no per-edge objects |
| Exact heterogeneous 2D edges/stems | Group by resolved color, width, dash and other trace-level properties | Up to one group per edge in the worst case |
| Numeric 3D edges/stems | Candidate per-vertex numeric line colors, grouped only by width/dash where needed | Repeat each segment's value at both ends; verify NaN breaks and no color leakage in browser |
| 2D arrows | Exact annotation path initially; evaluate batched arrowhead markers/segments later | Annotations remain O(m) objects; batching a Python list does not remove DOM/render cost |
| 3D arrows | Batched cones by compatible style; vectorized positions/directions | Cone color comes from vector magnitude, not arbitrary edge colors; exact color groups remain necessary |

Exact mode preserves requested styles and documents worst-case trace counts.
An opt-in fast mode quantizes numeric line colors and widths (initial candidates:
32 color bins and 4 width bins, at most 128 color/width groups per dash category).
Display the chosen approximation settings and use a matching discretized scale.
Categorical/literal colors stay exact unless a user explicitly requests a mapping.
Never silently round widths, recolor edges, hide labels/arrows, or downsample
topology. Expose trace counts and a performance hint when exact styling is costly.

Cache edge endpoints, directions and lengths separately from styles. Recompute
arrow geometry only for topology/position/arrow-geometry changes; recoloring
arrows may regroup a layer but must not recompute endpoints. Keep 2D pixel-based
annotation sizes distinct from 3D data-coordinate cone sizes. Add curved-edge
samples and tangent directions in milestone 5 without rewriting style resolution.

Use NumPy arrays throughout geometry and serialization where supported. Avoid
round trips through Python lists, repeated `astype`, repeated coordinate copying,
per-node Plotly constructors, and repeated scans of all values inside lookups.
Do not use `validate=False` as a substitute for fixing trace construction.

Default to `Scatter` for small 2D teaching graphs, `Scatter3d` for 3D; offer an
explicit `Scattergl` option after verifying symbol, text, dash and export parity.
Do not promise unlimited graph size or silently switch backends. Multiple WebGL
figures in a notebook can exhaust browser contexts.

## 6. Cache invalidation contract

Versions/dirty flags are instance-local. Keep the smallest useful current caches,
not unbounded histories or full duplicate figures. Invalidations flow downward.

| Input change | Recompute | Reuse |
| --- | --- | --- |
| Graph replacement/refresh or order | Entity indices, endpoints, applicable styles, geometry and layers | Immutable palette tables |
| Positions/layout/dimension | Coordinates, bounding box, arrow directions, stem geometry; affected layer types | Resolved styles, raw signals, palette and color bounds |
| Raw style vector/mapping/callable | That channel's values, domain if automatic, rendered styles/grouping | Topology and base coordinates |
| Palette/reversal | Stops and required sampled colors; line group membership if needed | Raw values, domain, geometry |
| Color limits/center/transform | That channel's scale mapping and line groups if needed | Resolved values, palette table, coordinates |
| Signal values | Signal domain if automatic, magnitude/height and signal geometry/styles; node colors only in colorization mode | Topology, graph positions, unrelated node/edge styling |
| Height scale | Signal endpoint/stem coordinates only | Colors, domains, topology and graph coordinates |
| Size/width scale | Marker sizes/line widths and affected line groups | Color and position caches |
| Opacity/font/labels/visibility | Relevant trace/layout properties only | All numerical geometry and scale caches |
| Camera/viewport/figure size | Layout only | All graph, signal and style arrays |
| Colorbar label/visibility | Colorbar layout only | Scale values and palette |

Instrument resolver calls, layout calls, geometry rebuilds, layer rebuilds, and
publish operations in development. Unit tests should assert these work boundaries.
Avoid per-update content hashing of large arrays to discover changes that the
public setter already knows occurred.

## 7. Signal and camera contracts

Accept a real signal of shape `(n,)` or `(n, 1)` and convert it to an owned `(n,)`
array. Reject other shapes; a mapping must cover the explicit node order.
For baseline inputs require finite values. Store and hover the raw signal.

For normalized stem height use `h = height_scale * x / max(abs(x))`, with zero
height for an all-zero field. Signed height encodes polarity; size and width use
`abs(x)` when magnitude-based. Keep the existing fixed-size/fixed-width flags and
scale-factor behavior when no direct override is provided.

The tests mention undeclared `signal_node_size` and `signal_edge_width`. Add
validated optional direct overrides (scalar/mapping/array/callable) in milestone
3: an explicit override takes precedence over the fixed/magnitude formula; `None`
uses that formula. Document precedence and test both paths. This makes the
formerly silent attribute assignments meaningful without ambiguous multiplication
of independent settings. Zero hides the relevant geometry rather than producing
invalid sizes. Signal opacity should have a defined independent parameter.

Keep topology coordinates unchanged when signals update. In 2D, stems rise along
the display y-axis; in 3D, along z. Document this convention and allow height to be
disabled for node-colorization-only mode. Signal colors can follow signal values
or an independent channel. Arrow visibility depends on both edge visibility and
the arrow toggle; undirected edge orientation is not a claimed graph direction.

Keep one pane, listen to `relayout_data`, and merge partial camera/axis updates
into per-viewer state. Use stable `layout.uirevision` and scene/axis revisions
across style and signal updates. Reset revisions only for explicit reset or a
documented incompatible view change. Prevent feedback loops between mouse state
and controls. Saving a camera deep-copies its complete state; resetting applies
it once. Spherical conversion must handle the origin. Clones receive new panes,
controls and watchers; linked cameras are an explicit option.

## 8. Performance evidence and measurement plan

A local synthetic probe used the installed NumPy 2.5.5, Plotly 6.9.0, Panel
1.11.2, Param 2.5.0, NetworkX 3.7, Matplotlib 3.11.2 and Colorcet 3.2.1.
It warmed Plotly with a tiny figure, then constructed 1,000 2D markers three
times per representation. It used 1,000 distinct explicit colors for the first
two cases and numeric values with Viridis and fixed bounds for the third.
Build time is the median; serialization was timed once on the final figure.

| Representation | Traces | Python build (ms) | `to_json` (ms) | JSON bytes |
| --- | ---: | ---: | ---: | ---: |
| One trace per distinct explicit color | 1,000 | 403.27 | 43.99 | 111,490 |
| One trace, explicit color array | 1 | 49.89 | 2.18 | 45,597 |
| One trace, numeric color array | 1 | 1.31 | 1.74 | 45,148 |

These are representation probes, not benchmarks of the broken active renderer,
network payload measurements, or evidence of browser frame rates. Palette-backed
RGB grouping may have fewer than 1,000 distinct colors. The result supports
testing numeric arrays and low trace counts; it does not establish a speed ratio
for the completed viewer.

Add a repeatable benchmark script with seeded sparse graphs at 100, 1,000 and
10,000 nodes, plus independently varied edge counts and style cardinalities.
Measure 2D/3D, labels on/off, arrows on/off, uniform/categorical/continuous styles,
constant and signed signals, exact and binned line modes. Record cold and warm
construction, palette resolution, normalization, geometry, Plotly validation,
serialization bytes/time, repeated update latency, and retained memory. Fix graph
positions when measuring style updates so layout cost is separate.

Measure browser completion on `plotly_afterplot` through the actual Panel transport,
including end-to-end slider-release-to-display latency and camera persistence.
Report hardware, browser, versions, graph size, trace/annotation counts and p50/p95
over repeated updates. Compare figure linking with dictionary-based pane patching
in the installed version before choosing a specialized transport. Reusing a Python
figure does not prove that the browser receives only the changed arrays.

Structural acceptance gates: uniform edges plus nodes use O(1) traces; signal
endpoints use one trace; uniform stems use one trace; palette/camera/opacity
updates do not evaluate input callables or run layouts; a transaction publishes
once; repeated updates do not accumulate traces, watchers or cache entries.
Use these in CI. Treat a warm p95 below 100 ms for a 1,000-node sparse teaching
graph without arrows as an initial local target to measure, not a CI assertion
or an achieved capability. Publish an empirically supported operating envelope.

## 9. Ordered implementation milestones

### 1 — Establish input and rendering correctness

- Add focused regressions for reproduced crashes, node ordering, tuple labels,
  directed edge lookup, empty/isolate graphs, and supplied 2D/3D arrays.
- Canonicalize arrays and domain-aware style resolution; fix cache contracts and
  first figure/view creation. Separate pure layer building from figure ownership.
- Preserve imports, signatures and graph-reference behavior. Remove import-time
  file logging without dropping `ParamStateMachine` from exports.
- Classify all baseline test failures into renderer defects, outdated assertions,
  and independent state-machine/helper defects. Repair assertions only with a
  recorded behavioral rationale; use valid position fixtures.
- Exit: graph figures and first Panel display work in 2D and 3D; focused tests and
  an initial notebook/browser display check pass; outstanding baseline failures
  remain enumerated.

### 2 — Implement the color pipeline and efficient node layers

- Introduce shared palette/normalization helpers, provider resolution, bounded
  palette cache, independent channel scales, categorical mappings and colorbars.
- Batch markers; support existing literal/mapping/callable/array inputs and
  preserve raw numeric values. Repair the public dictionary helper defects.
- Add counting tests for palette/value resolution and trace counts; create the
  repeatable representation benchmark before adding GUI controls.
- Exit: numeric/literal/categorical colors agree across accepted input forms;
  changing a palette changes only color presentation; browser colorbars match.

### 3 — Complete reactive signals, edges, and arrows

- Implement the invalidation transaction and persistent figure/pane updates.
- Add all signal modes and lifecycles, signed scaling, direct override precedence,
  color/geometry independence, and raw hover values.
- Batch line segments; implement exact and explicit fast styling modes. Validate
  3D numeric line colors in the browser before enabling that optimization.
- Fix arrow ownership, visibility dependencies, positioning/scaling and style
  matching. Retain the exact 2D annotation fallback.
- Exit: every declared visual parameter updates a displayed viewer; mixed batched
  changes publish once; no trace accumulation; positions and view survive updates.

### 4 — Restore the full GUI and camera/layout interactions

- Add/export `PlotlyDisplay` as a wrapper around the renderer; restore the original
  tabbed controls with stable widgets and a layout built once.
- Add seeded layout selection, custom/reset positions, plot size, projection,
  camera controls, save/reset and mouse/control synchronization.
- Keep standard Panel dependencies; a theme/template migration is not required
  for restoring the existing notebook component.
- Exit: live notebook and served-browser checks cover all tabs, two independent
  instances, keyboard-readable controls, 2D/3D transitions and viewport retention.

### 5 — Complete comparison, graph extensions and migration

- Add independent clone/shared-layout signal comparison and optional camera links.
- Add keyed multiedges, loops and reciprocal curves with tangent arrows; complex
  signal projections, selection state and documented export paths.
- Provide a cleared-output demonstration notebook importing the active package
  and a migration table for original `PlotlyDisplay` options. Replace the stale
  parameter reference with generated or checked active-API documentation.
- Finish remaining library test triage, including state-machine recovery/queue/
  watcher cleanup and helper correctness. Keep this track separate from rendering
  orchestration; do not hide failures to declare the viewer finished.
- Preserve the standalone state machine's advertised transition registration,
  ordered/parallel execution groups, priorities, retry/recovery, consistency
  validation, JSON configuration, reset and debugging functions. Define their
  contracts independently, reconcile conflicting state dictionaries/key names,
  balance queue bookkeeping on every exit path, and retain actual watcher handles
  for cleanup. JSON configuration must reference validated method names rather
  than attempting to serialize callable objects.
- Audit graph utility contracts separately: duplicate function definitions,
  random seeds, weighted diameter's use of unweighted periphery candidates,
  unreachable-node conventions and attribute/direction preservation on conversion.
  Passing current tests is not proof of those mathematical contracts.
- Exit: all feature inventory rows have numerical and interaction evidence;
  root integration, notebook validation/execution, and the complete library suite
  pass, or any unrelated pre-existing failure is explicitly documented as a
  release blocker. Benchmarks report the supported teaching workload.

## 10. Verification and references

For code milestones, use the existing root environment and checks in
[CONTRIBUTING.md](../CONTRIBUTING.md). Add browser interaction checks alongside
numerical tests; neither figure JSON nor headless notebook execution establishes
that widgets and camera interactions work. Test reconstruction/residuals for
spectral demonstrations instead of eigenvector signs.

Documentation/API sources checked for this plan:

- [Plotly Scatter reference](https://plotly.com/python/reference/scatter/): array
  marker colors, numeric scales, and scalar 2D line styling.
- [Plotly Scatter3d reference](https://plotly.com/python/reference/scatter3d/):
  numeric line colors and trace-level widths.
- [Plotly performance guide](https://plotly.com/python/performance/): NumPy array
  transport and WebGL limitations; evaluate installed-version behavior.
- [Plotly layout reference](https://plotly.com/python/reference/layout/#layout-uirevision):
  interaction persistence with `uirevision`.
- [Panel Plotly pane](https://panel.holoviz.org/reference/panes/Plotly.html):
  figure linking, events, array transport and patching options.
- [Param dependencies and watchers](https://param.holoviz.org/user_guide/Dependencies_and_Watchers.html):
  explicit update ownership and batched parameter changes.

Proposed defaults needing evaluation during implementation are palette-table
resolution/cache size, fast-mode bins, backend thresholds, and latency targets.
They are tunable performance choices, not changes to the mathematical values.
