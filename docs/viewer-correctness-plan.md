# Viewer correctness implementation plan

Review baseline: `056c2f4` (2026-12-15). This is the historical corrective work queue
for the nine reproduced review findings. Historical milestone evidence remains
valid for its tested scope; it does not establish feature completeness. Complete
these acceptance checks before further browser-latency optimization.

All nine corrective implementations are complete for their tested cases, with evidence below.
The active queue is the [review follow-up and quality plan](viewer-review-followup-plan.md)
for the subsequent review of `ad98f9e`.
The compatibility, accessibility and performance release gates remain open.

## Delivery sequence

| Step | Review finding | Implementation | Acceptance evidence | Status |
| --- | --- | --- | --- | --- |
| 1 | GUI signal bars connect unrelated nodes and misalign hover | Insert explicit gaps between stems in both dimensions; align hover with every coordinate; retain one owned GUI signal trace and existing signed, maximum-absolute normalization. Handle empty input. | Assert each finite segment belongs to one node, raw values/labels match both endpoints, signed/zero/single/empty cases, and repeated GUI updates/hide/show preserve ownership. Execute a verification notebook and inspect 2D/3D bars and hover in the browser. | Complete; evidence below |
| 2 | Disabling signals leaves derived styles installed | Separate base node/edge presentation from signal-derived color/width overrides. Compute effective styles per update without overwriting base inputs; define style edits while a signal is active. | Enable/disable/colorization/width/removal transitions restore base colors, palettes and widths; settings and ordinary style controls agree; failed signal input preserves last valid display. | Complete; evidence below |
| 3 | Arrow controls leave stale resolved specifications | Resolve arrow parameters in the explicit renderer update owner before arrow construction; avoid a second render watcher. Validate options consistently for construction and updates. | Inspect actual 2D annotation/3D cone opacity and geometry after control and Python changes; one GUI publication; camera and unrelated layers preserved. | Complete; evidence below |
| 4 | Edge-only refresh removes an excluded arrow layer | Respect selected-layer flags when replacing edges. If geometry changes require arrow invalidation, request that dependency explicitly in the update owner. | Width/color edge-only refresh retains arrow identity/data; requested edge+arrow changes update both; test hide/show and reciprocal/self-loop cases in 2D/3D. | Complete; evidence below |
| 5 | Cleanup unwraps application callback decorators | Identify owned dispatch wrappers explicitly and remove/unwrap only those. Preserve exact caller callback objects and their order. Audit both change and event callbacks and registration-time unwrapping. | Decorated callbacks execute decorator and body after cleanup; repeated close, mounted/unmounted models, external observers and independent viewers remain correct; retention checks still pass. | Complete; evidence below |
| 6 | Public figure construction uses stale size/width caches | Resolve selected presentation inputs in a consistent preparation stage before constructing traces. Preserve documented lazy signal behavior and the public constructor/create_figure entry points. | Inspect actual marker sizes and edge widths for kwargs and prior Param edits; cover scalar/mapping/array/callable inputs, repeated construction and invalid-input recovery. | Complete; evidence below |
| 7 | Node signal height controls do nothing | Define elevation as a derived presentation offset with documented scale/normalization and 2D behavior. Apply it through the signal preparation owner without changing caller positions; restore on disable/removal. | Signed/zero signals and height scale affect rendered positions as documented; graph arrays stay aligned; dimensional transitions, bars and settings agree. | Complete; evidence below |
| 8 | Python force_3d differs from GUI transition | Route Param, button and settings changes through one dimension-transition owner inside the existing transaction boundary. Preserve dimension-specific defaults and camera semantics. | Direct assignment, button and settings produce matching positions, scatter/scatter3d types and control state; one publication per transition; repeated toggles preserve signal identity and camera policy. | Complete; evidence below |
| 9 | Settings round-trip reassigns category colors | Persist ordered category-to-slot assignments per channel in versioned settings. Validate registry/palette compatibility before applying; explicitly migrate older settings without history. | JSON round-trip after category additions/removals retains exact colors, including node/edge channels; malformed/future schemas fail clearly; legacy settings have deterministic migration tests. | Complete; evidence below |

Step 2 establishes the base/derived presentation boundary used by step 7.
Steps 3 and 4 share the renderer invalidation owner. Step 9 follows the style and
dimension fixes so its round-trip matrix exercises the corrected behavior.
Each step is independently reviewable; do not silently fold later features into
step 1. Keep public APIs, trace ownership and palette caching intact.

## Cross-cutting completion gates

- Add regressions before fixes and verify they fail on the preceding code.
  Assert rendered trace/annotation semantics, not just assigned Param values or
  publication counts. Use nonconsecutive/string labels and explicit node order.
- Maintain a feature matrix across Python, GUI controls and JSON settings for
  colors/scales, sizes, signals, arrows, dimensions, camera and cleanup. Link
  each completed row to its semantic tests and notebook/browser evidence.
- Every viewer step needs the relevant Python suite plus affected notebook and
  browser interactions. Run the full Python suite and JavaScript camera tests
  before committing; clear notebook outputs. Record observed limitations.
- After correctness steps, add minimum/current Python/Panel/Param/Plotly CI jobs,
  API/migration documentation and keyboard/label/focus checks. Dependency ranges
  are unverified until their jobs pass; one local environment is insufficient.
- Keep the 100 ms browser p95 goal, long-run/native/GPU memory accounting and
  narrower publication protocol open. Resume optimization only with a measured
  bottleneck and semantic/model consistency regressions.

## Step 1 design boundary

The GUI helper currently normalizes displacement by maximum absolute signal;
the renderer has a different signal configuration API. Preserve these semantics
and the helper signatures in this fix. A single trace with `[base, tip, None]`
triples avoids inter-node lines with O(n) coordinates and constant trace count.
Repeat raw-value hover text at the two real endpoints and leave gaps empty.
Show the node label alongside its value. Do not introduce per-node palette work
or merge the two signal APIs before their normalization/ownership contract is
specified in the follow-up signal work.

## Verification log

### Step 1 — completed 2026-12-15

- `graph_signal` now builds independent `[base, tip, None]` stems in graph order
  for 2D and 3D. Both endpoints carry the node label and unnormalized signal;
  separator hover text is empty. Empty graphs return no traces. Signed and
  all-zero normalization, styling arguments, stable layer identity and one
  owned GUI signal trace are preserved. No additional palette resolution occurs.
- Ten parameterized regressions in
  `alg_graphs/tests/test_graphvisualization_gui.py` cover signed, zero, single
  and empty inputs, mixed node labels, mapping order, actual trace dimensions,
  coordinates, hover alignment and repeated refresh/hide/show without trace
  accumulation or graph movement. All ten fail with the original helper and
  pass after the fix; the focused tests also pass in the Linux container.
- Full Windows validation: **654 Python tests pass**, **26 JavaScript tests
  pass**. Existing Panel deprecation warnings remain. All ten source notebooks
  validate with cleared outputs and execute on Windows; the final signal-bar
  notebook also executes in the running Linux container.
- [Verification notebook](../notebooks/viewer_correctness_signal_bars.ipynb):
  numerical geometry/refresh checks precede display so they do not depend on
  asynchronous browser frame delivery. This is not a frontend assertion for
  unpaced bursts of updates. Executed copies stay under ignored `build/`.
- Live container/Jupyter browser check: separate positive, negative and zero
  samples in 2D/3D, readable node/raw-value hover (including 2D node 17 = -2 and
  3D right = 1), 3D Signal-tab hide/show, and dimension button transitions.
  The 3D example uses compact positions and an angled camera. Individual
  control interactions were checked after rendering settled.

The broader compatibility/accessibility/performance release gates remain pending. Step 1 itself only corrected signal bars; the later steps below
restore base signal styles and implement node elevation.


### Step 2 — completed 2026-12-15

The GUI prepares a private renderer presentation-override mapping instead of
assigning signal data to public node/edge style Params. Color resolution and
width preparation consume the effective inputs; the existing update owner,
palette cache and layer replacement paths remain responsible for rendering.
The mapping is replaced on a full signal preparation and cleared by `close()`.
No extra watchers or publication paths were introduced. Palette-only and other
partial updates reuse the current prepared signal snapshot.

Contract:

- Public renderer colors, modes, palettes and widths always describe base
  styles. GUI controls and settings likewise retain base inputs.
- Enabled signal colorization overrides color, mode (numeric) and palette;
  enabled edge width mapping overrides only width. Existing renderer numeric
  limits/centering and GUI width normalization remain unchanged.
- Editing base styles through ordinary controls or `gui.vis` while an override
  is enabled updates the base. The active override continues to render until
  disabled/removed; then the latest base style appears. Use `gui.update(...)`
  after direct renderer edits, as before.
- Settings retain base presentation and signal-control flags. Runtime signal
  data remain caller-owned inputs and are not serialized; loading settings
  continues to clear the runtime signal.
- Active signal preparation requires a finite scalar per graph entity. Missing,
  nonnumeric, nonfinite or nonscalar active samples fail before installing an
  override or replacing the displayed figure. Correct the signal and retry.
  The existing dictionary-domain inference and `allow_signal` control/refresh
  gate remain unchanged; broader signal API cleanup is outside this step.

Verification:

- Seventeen new cases reproduced the old implementation's defects before the
  fix. Two additional cases cover categorical base restoration/registry and
  deferred edge edits/settings/close. Tests assert actual trace colors/widths,
  2D/3D disable/remove paths, independent overrides, Python/control edits,
  settings round trips, validation failure and recovery. Two older tests now
  inspect rendered presentation rather than asserting destructive Param edits.
- **673 Python tests** and **26 JavaScript tests** pass on Windows. The complete
  GUI suite also passes in the Linux container (**154 cases**). Existing Panel
  deprecation warnings remain.
- All **11 source notebooks** validate with cleared outputs and execute on
  Windows. The new [signal-style notebook](../notebooks/viewer_correctness_signal_styles.ipynb)
  covers model checks before display, settings and failure recovery, then live
  2D nodes/3D edges with removal/restoration controls.
- Live container/Jupyter checks using **Python (GSP colors)** verified node
  removal/restoration and colorization, independent edge color/width switches,
  edge removal/restoration and preservation of a dragged 3D camera. The default
  container kernel stalled live updates during this check; selecting the project
  kernel resolved it. Portable source notebook metadata remains `python3`.

The next implementation step is arrow-specification refresh (step 3).


### Step 3 — completed 2026-12-15

`create_figure` and arrow-selected `update` now resolve `arrow_params` before
mutating figure layers. The resolver is explicit, without a render watcher.
Known options are validated into a candidate specification before committing
it, so invalid input leaves the last valid spec and figure intact. Unknown
keys retain the warning-and-ignore behavior. Options remain patches: omitted
keys retain their previously resolved values.

| Option | Accepted values | Rendering |
| --- | --- | --- |
| `arrow_opacity` | finite number in [0, 1] | 2D annotation and 3D cone opacity |
| `offset_fraction` | finite number in [0, 1] | Straight-edge placement; existing reciprocal/self-loop policies remain |
| `head_size` | finite number >= 0.3 | 2D head scale; 3D cone size relative to default 1.5 |
| `shaft_length` | finite number >= 0 | 2D shaft length in layout units |
| `arrow_width` | finite number >= 0.1 | 2D annotation width |
| `style` | integer 0–8 | 2D Plotly arrowhead style |

Low 2D scale factors clamp the resulting annotation head/width at Plotly's
minimum sizes. Default 3D cone sizing is unchanged; the previously unused,
documented `head_size` now multiplies cone sizing by `head_size / 1.5`.
Boolean and string values are not accepted as numeric arrow options.

Notebook execution additionally exposed two arrow-control feedback defects:
Param batches deliver multiple events, and programmatic widget synchronization
could write rounded/sanitized values back into Python parameters. The existing
synchronizer now accepts event batches and uses the existing callback-suppressed
control setter. Direct Python input therefore reaches validation unchanged;
GUI transactions still publish once.

Verification:

- **49 new regression cases** cover fresh opacity/placement through creation
  and update, actual 2D head/style/shaft/width, 3D head scaling, invalid domains
  at all entry points, atomic spec/figure preservation and retry, patch/minimum
  size behavior, settings round trips, graph-layer/camera preservation, one
  publication, batched events and feedback precision. The stale-spec,
  batch-notification and feedback failures were reproduced before their fixes.
- **722 Python tests** and **26 JavaScript tests** pass on Windows. The Linux
  renderer/GUI suites pass **439 cases**. Existing Panel deprecation warnings
  remain. All **12 source notebooks** execute on Windows; the new notebook
  also executes in the container's project kernel.
- [Arrow verification notebook](../notebooks/viewer_correctness_arrows.ipynb):
  model checks run before display; interactive 2D/3D views provide the ordinary
  opacity/scale controls plus direct-edit placement/head-size buttons. Source
  outputs remain cleared; executed artifacts stay under ignored `build/`.
- Live Jupyter/browser checks using **Python (GSP colors)** confirm 2D/3D
  opacity 1 -> 0.2 -> 1, fresh 2D placement, the 3D scale control and head-size
  growth. A dragged 3D camera and graph geometry remain stable through arrow
  edits. The notebook uses a smaller initial 3D scale for readable cones.

The next implementation step is respecting excluded arrow layers during
edge-only refresh (step 4); that separate defect remains pending.


### Step 4 — completed 2026-12-15

The edge updater now replaces only owned edge traces. It no longer removes
2D arrow annotations or 3D cone traces. Arrow refresh remains the sole owner
of arrow replacement; no new invalidation watchers or publication paths were
introduced, and edge caching/palette handling remain unchanged.

Contract:

- `update(nodes=False, edges=True, arrows=False, signal=False)` changes only
  edges. Existing arrow objects, identities, data, color, positions and
  visibility stay unchanged, including when `show_edges` becomes false.
- To synchronize arrow color/geometry/visibility, explicitly include
  `arrows=True`. An arrow-selected update respects both `show_edges` and
  `show_arrows`. Custom geometry edits must select the affected layers.
- Ordinary GUI edge controls already request edges and arrows together;
  layout/dimension changes request full builds. Their coordinated hide/show
  behavior therefore remains intact. Custom GUI-owned updates honor the
  caller's selected flags and publish once.

Verification:

- **18 new regression cases** cover 2D/3D, cached/uncached edges, width/color
  edits, straight/reciprocal/self-loop geometry, arrow object/data preservation,
  graph/foreign-overlay/camera preservation, repeated line-only hide/show,
  explicit arrow refresh, stable identities after recreation and geometry edits.
  The initial 16 cases failed on the preceding implementation. One legacy
  hide-both test now explicitly selects both layers rather than relying on an
  edge updater to delete another layer.
- **740 Python tests** and **26 JavaScript tests** pass on Windows. The affected
  renderer/GUI/additional-coverage suites pass **558 cases** in Linux. Existing
  Panel deprecation warnings remain.
- All **13 source notebooks** execute on Windows; the new
  [edge-layer notebook](../notebooks/viewer_correctness_edge_layers.ipynb) also
  executes in the container's project kernel. Numerical checks precede display;
  interactive buttons assert unchanged arrow snapshots after line-only edits.
  Sources retain cleared outputs; executed copies stay under ignored `build/`.
- Live Jupyter/browser checks using **Python (GSP colors)** confirm retained
  2D arrowheads and 3D cones during edge color/width edits and line-only hiding,
  explicit arrow refresh/removal/restoration, and ordinary GUI Show edges
  hide/show of both layers. The diagram and camera remain stable on style edits.

The first Windows notebook pass completed all 13 notebooks and exited 0 but
emitted a native ZeroMQ socket assertion. An ordered rerun completed all 13
notebooks plus the template, exited 0, and emitted no assertion or traceback.
The diagnostic log is retained locally under ignored
`build/review/edge-layer-notebooks-rerun.log`; no checks were skipped.
The next implementation step is preserving caller-owned callback decorators
during cleanup (step 5).


### Step 5 — completed 2026-12-15

`_OwnedBokeh` now records the exact dispatch functions it creates in a weak
identity index. Property/event cleanup unwraps only those functions, stopping at
the caller's exact callable. `watch_change` disconnection uses the same boundary
before comparing with its owned registration. Arbitrary `__wrapped__` chains no
longer establish ownership. Copying metadata with `functools.wraps` does not mark
an application decorator as owned; callable objects need no hashing or function
metadata support.

The weak index contains no strong callback, document, model or viewer references.
It does not retain dispatch closures. Existing close/idempotence, registration
order, dispatch context and independent-viewer contracts remain intact. This is
the existing Panel/Bokeh private-hook compatibility boundary, not a new public
subscription API or simultaneous cross-document raw-model mounting capability.

Verification:

- **26 new cases** cover property and event callbacks, nested decorators, exact
  identity/order/body execution, registrations before/after mount, repeated
  cleanup, decorated owned registrations before/after mount, cleanup/disconnect
  order, external decorators of an owned callback's base, copied dispatch
  metadata, unhashable callable observers, wrapper collection and GUI collection
  while caller-retained callback/model objects survive. The initial 20 cases
  reproduced 18 failures before the fix; two unmounted GUI-close cases already
  passed. The six additional cases cover ownership/retention boundaries.
- **766 Python tests** and **26 JavaScript tests** pass on Windows. The complete
  GUI suite passes **189 cases** in the Linux project environment. Existing
  Panel deprecation warnings remain.
- All **14 source notebooks** execute on Windows; ordered diagnostics report no
  assertion or traceback. The new
  [callback-ownership notebook](../notebooks/viewer_correctness_callback_ownership.ipynb)
  also executes in the container project kernel. It includes exact-adapter
  checks, collection checks and a live parent containing two independent GUIs.
  Probe buttons become available after close to enforce the test sequence.
  Source outputs remain cleared; generated execution artifacts stay in `build/`.
- Live Jupyter/browser checks using **Python (GSP colors)** confirm close twice,
  preserved callback identities, property decorator -> body and event decorator
  -> body after closure, no revival of the closed GUI, and successful updates
  through the surviving GUI's ordinary node-size control.

The next implementation step is resolving stale size/width caches in public
figure construction (step 6).


### Step 6 — completed 2026-12-15

`create_figure` now prepares fresh node-size and edge-width caches alongside
colors and arrow specifications before replacing the figure. Existing-figure
updates use the same selected presentation preparation helper. First-time
`update` delegates preparation to construction, avoiding duplicate dimension
function evaluation. The GUI's redundant explicit size/width preparation was
removed; its existing geometry preparation through `modify_pos` is unchanged.

Dimension contract:

- Scalar sizes/widths, dictionaries, one-dimensional arrays and existing function
  inputs are supported. Arrays must exactly match `node_list`/`edge_list` length
  and order. All resolved dimensions must be finite, nonnegative real values;
  zero is valid. Invalid dimensions raise an attribute-specific `ValueError`
  before replacing the last valid figure; correcting the input permits retry.
- Dictionary node keys are exact, including tuple node labels. Reversed edge
  keys are accepted only for undirected graphs. Missing entries retain node
  size 15 / edge width 2. Directed reciprocal edge widths remain independent.
- The existing warning/default fallback for exceptions raised by dimension
  functions is retained. Newly returned invalid values fail dimension validation.
- Parameter assignments are immediate, not rolled back by validation errors.
  Construction still returns a new figure; call `refresh_display` to publish it
  to an existing renderer pane. Public entry points and lazy signal construction
  behavior remain unchanged; no new camel-case alias is introduced.

Performance/ownership: scalar dimensions validate once, then fill the cache
without per-entity attribute lookup. Non-scalar validation is linear and bounded
by the input size. No palette resolution or render watcher was added. GUI full
builds resolve node-size functions once per node and publish once; first-time
renderer `update` evaluates dimension functions once per entity. This is not a
new measured browser latency claim.

Verification:

- **33 new cases** cover fresh kwargs and prior Param edits in 2D/3D for scalar,
  mapping, array and function inputs; repeated construction; nonfinite/negative/
  wrong-shape/nonnumeric failures and recovery; tuple node labels; directed and
  reversed-undirected mappings; zeros/defaults; callable warning behavior;
  first-update evaluation counts; and GUI preparation/publication ownership.
  The initial 30 cases produced 29 failures before the fix; the existing
  first-update evaluation-count behavior was retained.
- **799 Python tests** and **26 JavaScript tests** pass on Windows. The affected
  renderer/GUI/additional-coverage suites pass **617 cases** in Linux. All
  **15 source notebooks** execute on Windows; ordered diagnostics report no
  assertion or traceback. Existing Panel deprecation warnings remain.
- [Construction verification notebook](../notebooks/viewer_correctness_construction.ipynb)
  uses the basic renderer directly, without GUI cache-setter compensation.
  Numerical and live browser checks cover uniform kwargs, ordered arrays and
  invalid-input display preservation in both dimensions. The notebook also
  executes in the container's project kernel; source outputs remain cleared.

The next implementation step is implementing node signal elevation controls
(step 7).


### Step 7 — completed 2026-12-15

Node signal elevation is now derived geometry: offset each node along y in 2D
or z in 3D by `height_scale * signal / max(abs(signal))`. An all-zero signal
has zero displacement. Scale is finite and nonnegative, with zero valid; active
signals require one finite real scalar per node. Height works independently of
colorization and bars. Edge signals do not change node positions.

The GUI retains its base positions and passes derived positions to the renderer.
Edges and arrows follow those positions. Rebuilds do not accumulate offsets;
disabling height or node signals, or removing data, restores the latest base
layout. Caller position mappings and independent viewers remain unchanged.
When height and bars are both enabled, stems start at the base layout and end at
the displaced nodes, retaining raw-value hover text. With height disabled, bars
retain their existing independent unit-normalized displacement. No implicit
dimension switch is introduced. Settings save height/scale flags, while runtime
signal data remains excluded under the existing settings policy.

Preparation shares one base/tip array pair for elevation and bars. Six cached
bar-bound values let locked 3D ranges include the full stems after partial style
updates without rescanning their coordinates. The existing private presentation
snapshot owns these values and clears them on close. No additional render
watcher, publication owner or per-node palette resolution was introduced. This
is not a measured latency improvement claim.

Verification:

- **24 new regression cases** cover signed/zero signals, zero/nonzero scale,
  explicit mixed-label node order, actual node/edge/arrow/bar geometry, repeated
  builds, disable/removal restoration, dimensional button transitions, settings
  flags, one publication per scale change, locked bounds after partial updates,
  invalid input/display preservation, latest base layouts and viewer isolation.
  The initial 18 cases reproduced 14 failures before implementation; four
  zero-displacement cases already passed. An additional NumPy complex-scalar
  probe reproduced silent imaginary-part loss before explicit real validation.
- **823 Python tests** and **26 JavaScript tests** pass on Windows. The affected
  renderer/GUI suites pass **540 cases** in the Linux project environment.
  Existing Panel deprecation warnings remain. All **16 source notebooks**
  execute on Windows; ordered diagnostics report no assertion or traceback.
- The [elevation notebook](../notebooks/viewer_correctness_elevation.ipynb)
  executes in the container project kernel and provides numerical checks plus
  exact-scale, toggle, removal and restoration controls. Committed outputs are
  cleared and the source kernel metadata remains portable Python.
- Live Jupyter/browser checks confirm 2D y coordinates change from
  `[0.3, -0.25, 0]` to `[0.6, -0.85, 0]`, and 3D z coordinates from
  `[0.3, -0.6, 0]` to `[0.6, -1.2, 0]` when scale doubles. Signal removal
  restores the base coordinates. Ordinary Signal-tab height and enable
  checkboxes restore/reapply geometry; dimension buttons project and rederive
  the graph. Edges/arrows and independent stems remain displayed after updates.
  These checks do not establish direct `force_3d` Param parity (step 8).

At completion of step 7, the remaining corrective work was steps 8 and 9;
both are completed below. Broader release gates remain open as listed above.


### Step 8 — completed 2026-12-15

One lifecycle-owned `force_3d` Param subscription now calls the dimension
preparation owner. Buttons assign that Param; settings reuse the same owner
while their final publication is inhibited. Conversion, arrow defaults and
camera/symbol/selection control synchronization occur in a GUI transaction.
The existing update owner publishes once after preparation. In particular,
arrow-scale feedback can no longer publish an intermediate dimensional state.
The redundant intermediate renderer geometry conversion was removed; full
construction applies the derived signal geometry once.

The established projection policy remains: lift x,y with z=0; project 3D to
x,y, discarding z. Constructor dimensional coercion remains unchanged. Ordinary
transitions retain runtime signal identity and the adopted camera. Settings
retain their documented saved-camera and runtime-signal-clearing behavior, and
explicit saved arrow scale overrides the dimension default. Same-value Param
assignments do nothing; close disconnects the owned subscription. No new pane,
category mapping or camera revision protocol was added.

Verification:

- **11 new cases** exercise assignment, `param.update`, button and settings from
  both dimensions; actual node trace types/positions; button labels, camera
  availability, selection, symbol choices and arrow defaults; camera retention;
  nested signal/style transactions, repeated switches and close. Eight cases
  failed before the fix, including two duplicated-publication button cases;
  settings and same-value/closed behavior already passed.
- **834 Python tests** and **26 JavaScript tests** pass on Windows. The 11 new
  cases also pass in Linux. All **17 source notebooks** execute on Windows;
  ordered diagnostics report no assertion or traceback. Existing Panel
  deprecation warnings remain.
- The [dimension notebook](../notebooks/viewer_correctness_dimensions.ipynb)
  executes in the container project kernel. Live browser checks cover all four
  routes: the publication counter advances once per transition, rendered
  scatter/scatter3d and controls agree, and a dragged 3D orientation returns
  after Python projection/lifting. Source outputs are cleared.

Step 9 below completes the category-history settings correction. Compatibility,
accessibility and performance release gates remain open.


### Step 9 — completed 2026-12-15

GUI settings now write schema 2 with ordered per-channel category histories and
canonical palette fingerprints. Slot order includes categories no longer shown.
Node, edge, signal-endpoint and signal-stem registries remain independent and
renderer-owned. Categorical inputs become portable ordered snapshots, including
NumPy scalars, mapping values and callable results; graph identities, positions
and functions themselves are not serialized. Mixed numeric/string sequences now
retain scalar identities rather than being promoted to NumPy strings.

Load validates schema, history shape/keys/scalars/duplicates, palette fingerprint
and combined category capacity before applying settings or clearing signals.
It replaces registries, invalidates owned resolved snapshots and lets the existing
GUI owner publish once. Inactive histories survive; explicit category resets
still intentionally reassign slots. Schema 1 and versionless files migrate with
fresh registries in current entity order, independent of receiver history. They
cannot recover historical assignments absent from the source file. Unsupported
versions fail before application. See the [schema/migration guide](viewer-settings.md)
for palette-editing and partial-validation boundaries.

Performance/ownership: save/load copy histories and snapshot current categorical
values in linear time. Fingerprinting is bounded by the palette's maximum 4096
stops and runs only on explicit save/load. The normal update path keeps the
existing immutable palette cache and bounded per-viewer registries; no JSON work,
render watcher, shared registry or retained callable is added. Close still clears
the owned histories. This is not a measured latency claim.

Verification:

- **35 new cases** cover exact rendered node/edge colors in both dimensions;
  hidden/new category slots, dimension changes and viewer isolation; all four
  channel histories; NumPy/mapping snapshots and integer/string distinction;
  base categorical styles under active numeric GUI signal overrides; inactive
  history and explicit reset; path/download/upload routes; custom palettes and
  canonical aliases; deterministic legacy migration; malformed metadata and
  future/noninteger versions preserving current display/state. The initial
  27 settings cases all failed before implementation. Two mixed-list/tuple
  probes separately reproduced NumPy string promotion; an object-array probe
  already passed. Five further cases cover snapshot/reset and file/palette routes.
- **869 Python tests** and **26 JavaScript tests** pass on Windows. The affected
  GUI/color suites pass **312 cases** in Linux. Existing Panel deprecation
  warnings remain.
- All **18 source notebooks** execute on Windows; the new
  [category-settings notebook](../notebooks/viewer_correctness_category_settings.ipynb)
  also executes in the container project kernel. The full Windows run emitted
  the previously observed native ZeroMQ socket assertion near the performance
  notebook despite completing every notebook without a Python traceback. This
  diagnostic is retained in the review log, rather than treated as a clean run.
  The affected performance notebook and new settings notebook were rerun with
  ordered logging; both completed without an assertion or traceback. Source
  outputs remain cleared, with portable Python metadata.
- Live Jupyter/browser checks verify category additions, hidden-category returns,
  exact-color reload, palette-mismatch rejection without display replacement,
  Python dimension changes, and ordinary Nodes/Edges palette edits followed by
  restoration of the saved palette and colors in 2D and 3D.

No corrective steps remain in this nine-finding queue. The cross-cutting release
gates above remain open; this completion does not certify dependency ranges,
keyboard/focus accessibility or the browser p95/memory targets.
