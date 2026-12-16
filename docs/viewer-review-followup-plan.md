# Viewer review follow-up and quality plan

Baseline: `ad98f9e`, reviewed 2026-12-15. The [review](viewer-review-ad98f9e.md)
rates the delivered implementation **3/5**. Its fresh verification passed 869
Python tests on Windows and Linux and 26 JavaScript tests, while independent
widget/browser and failure probes reproduced additional gaps. The earlier
[nine-step correction log](viewer-correctness-plan.md) remains historical evidence
for its tested cases. This document is the active implementation queue.

## Delivery sequence

Each step gets failing semantic regressions before implementation, relevant
notebook/browser verification, an evidence log and a separate commit. Preserve
public entry points, explicit entity order, shared immutable palettes and owned
subscriptions. Do not equate one publication with one preparation or transport
packet. No additional unscoped render watcher is permitted.

| Step | Finding / goal | Implementation boundary | Acceptance evidence | Status |
| --- | --- | --- | --- | --- |
| 1 | R1: renderer-bound controls lack an update owner | Map every exposed Dense and renderer-signal Param to explicit dirty layers in the existing GUI owner. Define global signal visibility across GUI-derived presentation and renderer endpoint/stem layers. Keep runtime data while hidden. | Actual pn.Param widget actions in 2D/3D change actual traces and publish once; grouped edits coalesce; dense stride/labels/arrows/sizing and hide/show work; camera, independent viewers, unaffected layers and close remain correct. Notebook and live browser checks. | Complete; evidence below |
| 2 | R2: generic signal mode/palette controls are no-ops | Decide and document compatibility-alias semantics, normalize intent once into node/edge presentation, preserve public Params and provide migration guidance for any deprecation. | Actual dropdown actions change bars/colorization/palette as specified; mixed generic/specific edits have deterministic precedence; one publication and no unnecessary palette resolution. | Complete; evidence below |
| 3 | R3: settings omit visible options | Establish a complete non-data persistence inventory with explicit exclusions and shared save/load conversion definitions. Include portable literal signal styles and Dense controls. | Table-driven round-trips into differently configured receivers preserve Params, widgets and rendered state after data supply; legacy/schema-2 compatibility and file/upload checks. | Complete; evidence below |
| 4 | R4: arrow patches lose effective settings | Persist a complete effective arrow specification, or a normalized cumulative representation, with deterministic loading independent of receiver history. | Successive patches survive JSON into fresh and previously edited receivers; actual 2D annotations and 3D cone sizing match; schema migration tested. | Complete; evidence below |
| 5 | R6: explicit signal domains ignored | Honor an explicit domain with documented legacy/automatic inference; canonicalize undirected keys without conflating directed reciprocal edges or tuple node labels. | Colliding node/edge-shaped keys, reversed undirected keys, complete payload validation and independent channel enables in Python, notebook and browser. | Complete; evidence below |
| 6 | R7: invalid positions corrupt active state | Validate finite real candidate coordinates and dimensional policy before storing positions/caches. Define empty-graph dimensional behavior. | NaN/Inf/complex/nonnumeric/mixed dimensions fail before active geometry changes; valid recovery, isolates and empty 2D/3D graphs agree with controls. | Complete; evidence below |
| 7 | R8: failed construction commits partial figures | Build and validate a candidate figure before committing figure/registry/cache state; keep assignment-versus-rollback policy explicit. | Failures in node, edge, arrow, signal and layout validation preserve figure identity and layers; refresh/export and subsequent recovery remain correct. | Complete; evidence below |
| 8 | R5: GUI bars show an unrelated continuous scale | Suppress scales for literal colors or route aligned numeric endpoint data and explicit limits through the shared color pipeline. | No misleading colorbar for constant-color bars; negative/zero/constant data, gaps and raw hover agree in 2D/3D and live browser display. | Complete; evidence below |
| 9 | R9: repeated edge-width preparation | Separate geometry preparation from presentation resolution or pass a prepared snapshot into full construction; preserve standalone modify_pos behavior deliberately. | Callable counts per node and edge across constructors, GUI rebuilds and recovery; rerun affected full-update benchmarks with matched workloads and no concurrent heavy work. | Complete; evidence below |
| 10 | Compatibility score | Add separate minimum/current Python/Panel/Param/Plotly CI environments and package/import smoke checks. Pin reproducible constraints for test environments without treating one environment as the full support range. | Supported-version jobs pass; private-hook boundaries and incompatibilities documented; source/wheel imports verified. | Implemented; local checks pass; hosted quota blocked |
| 11 | Interaction and verification scores | Add automated browser workflows for actual controls, keyboard operation, associated labels, visible focus/errors, camera and settings; retain numerical checks independently. | All tabs and dimensions have a control-to-owner test map; no unnamed or keyboard-inoperable critical controls; error messages identify the offending input; screenshots/interaction assertions cover legends. | Implemented; local checks pass; hosted quota blocked |
| 12 | Performance and memory score | Reprofile after correctness; optimize only measured costs. Keep exact style semantics, browser/source/export consistency and explicit opt-in approximation. Extend native/browser/GPU and long-run lifecycle accounting. | Reproducible warm p50/p95, defined teaching workload and hardware; target p95 <100 ms or documented supported exceptions; bounded traces/watchers/tasks/history and retained-memory trends. | Implemented; local checks pass; latency/GPU limits documented |
| 13 | Maintainability and release audit | Extract cohesive helpers when they remove repeated state/conversion logic; audit legacy signal code and exception fallbacks; finish public API/migration and entry-point/settings matrices. | No API removals without migration; unchanged semantic/ownership tests; named compatibility fallbacks; clean package/docs/notebook checks and explicit remaining limitations. | Implemented; local checks pass; release gates documented |

Dependencies: steps 1/2 establish control semantics for step 3. Step 4 extends
that persistence inventory. Steps 5–7 harden preparation/commit boundaries before
legend/performance work. Steps 10/11 can start once control contracts stabilize;
step 12 follows corrected behavior. Maintainability work is incremental and must
not become a wholesale rewrite during an individual correction.

## Quality targets and rating policy

Ratings use the review's engineering rubric, informed by
[ISO/IEC 25010:2023](https://www.iso.org/standard/78176.html). The standard does not
assign these stars. Completing code changes alone does not award a higher score;
reassess against observed behavior and evidence after the associated gates pass.

| Criterion | Review baseline | Target | Evidence required to reassess |
| --- | ---: | ---: | --- |
| Functional correctness/completeness | 2.5/5 | >=4/5 | R1–R6 resolved; every exposed control has specified applicable data, owner, effect and persistence policy; actual-widget and browser parity. |
| Reliability/lifecycle | 3/5 | >=4/5 | R7/R8 fixed; invalid input preserves usable state and can recover; repeated mount/update/close, independent viewers and collection across supported environments. |
| Performance efficiency | 3.5/5 | >=4/5 | R9 counts fixed and measured; supported workload/latency envelope, structural budgets and long-run memory evidence, with exceptions stated. |
| Maintainability | 3/5 | >=4/5 | Single update/persistence ownership definitions, reduced duplicate preparation, clear API contracts and tested private-framework boundaries. |
| Verification | 3.5/5 | >=4.5/5 | Render-semantic tests plus actual-widget/browser workflows, failure/history matrices, minimum/current CI and packaging/notebook execution. |
| Compatibility | 2/5 | >=4/5 | Minimum/current dependency jobs and target-platform evidence establish published ranges; migration and package checks pass. |
| Interaction/accessibility | 2/5 | >=4/5 | Working controls, truthful legends, keyboard navigation/labels/focus/error checks, stable cameras and readable raw-value hover. |

An overall **4/5** requires no unresolved high-priority control/correctness gaps
and completion of the relevant compatibility/interaction release gates. **5/5**
is a longer-term aspiration requiring broader platform/workload evidence,
sustained regression protection and complete documented support; it is not
promised by this queue or by a particular test count. The current score remains
3/5 until reassessment. No security/safety certification is claimed.

## Step 1 design contract

The existing GUI transaction/flush/publish path remains the sole publisher.
An explicit renderer-control dependency map adds only the currently exposed
Dense and renderer-signal Params. Multi-Param events union their dirty layers;
subscriptions are disconnected through the existing lifecycle ledger.

`show_signal=False`, or Dense mode with `dense_graph_hide_signal=True`, hides
GUI signal-derived node/edge colors, widths, elevation and bars, plus renderer
endpoints/stems. Hiding retains the original runtime data and base styles;
showing reapplies the current settings. Dense visibility does not discard or
renormalize graph mathematics. Other Dense changes select nodes, edges and/or
arrows explicitly. Signal endpoint/stem style controls use the renderer signal
API; GUI bar styles retain their existing separate controls. A full GUI build
must restore any active renderer signal layers after lazy basic construction.
The generic signal mode/palette compatibility policy is step 2, and complete
settings persistence is step 3.

See the [control ownership matrix](viewer-control-matrix.md) for precise routes,
applicable inputs, dependencies and pending audits.

## Evidence log

### Step 1 — completed 2026-12-15

A declared 15-Param renderer-control map now routes Dense and endpoint/stem
widgets to the existing GUI request/flush/publish owner. Selected work is scoped
to nodes, edges+arrows, arrows or signal where possible. Global visibility and
Dense-mode/signal-gate changes request a full build because GUI color/width/
elevation overrides can change graph geometry and presentation. Multi-Param
notifications and nested transactions merge their requests. Subscriptions remain
per-viewer and are disconnected through the existing lifecycle ledger.

The global/Dense visibility gates suppress both signal APIs and restore the base
graph without discarding data. Full GUI builds restore active renderer endpoints
and stems after the basic renderer's lazy construction. Settings load explicitly
clears both runtime signal stores before rebuilding, preserving its documented
data-exclusion contract. This safeguard does not complete the later settings
field inventory (step 3).

Actual-widget tests also exposed a 2D arrow-stride mismatch: line traces and 3D
cones used selected edge indices, while 2D annotations still visited all edges.
2D annotations now use the same original selected indices, retaining correct
geometry for the remaining arrows. No approximation or graph-data mutation is
introduced; Dense stride is still an explicit user choice.

Verification:

- **53 new cases**: 41 actual-widget/ownership cases initially failed on the
  baseline; six further edge-domain visibility cases also reproduce failures
  against the baseline GUI in an isolated import. Four direct renderer
  stride/geometry cases reproduced two 2D failures, while two 3D cases already
  passed. Two runtime-clear cases failed before their settings-load safeguard.
  Assertions inspect actual node/edge/arrow/bar/endpoint/stem geometry and styles,
  visibility, preserved data/base inputs, one publication, nested notifications,
  unrelated layer identities, camera, validation/retry, independent viewers and
  repeated close/disconnection.
- Final **922 Python tests** pass on Windows and Linux; **26 JavaScript tests**
  pass. Existing Panel widget deprecation warnings remain.
- All **19 source notebooks** execute on Windows; ordered diagnostics contain
  no assertion or traceback. The new
  [control verification notebook](../notebooks/viewer_review_step1_controls.ipynb)
  executes in the container project kernel. After the final runtime-clear
  safeguard, the new control notebook and category-settings notebook were
  reexecuted on Windows and the control notebook on Linux. Source outputs are
  cleared and Python kernel metadata is portable.
- Live project-kernel/browser checks in 2D and 3D cover Dense mode, label/arrow/
  signal hide options, stride, fixed Dense sizing and base-size restoration;
  Show signal hides/restores all signal presentation and base positions; actual
  endpoint/stem color, fixed/magnitude sizing, width and height controls change
  rendered output. Counter/geometry checks pass after updates settle. A dragged
  3D orientation survives a height change. The generic mode/palette controls
  and misleading GUI bar colorbar remain explicitly deferred to steps 2 and 8.

There is no new browser latency or memory improvement claim. The overall rating
remains the review baseline **3/5**, pending the broader gates and reassessment.
Step 2 below completes the generic signal mode/palette compatibility policy.
The other correction and quality gates remain planned.


### Step 2 — completed 2026-12-16

The historical generic controls now normalize node-only presets into the existing
specific presentation fields. `colorize_node` enables node colorization and
turns GUI bars off; `show_vertical_bars` does the reverse. The palette preset
copies to `node_signal_cmap`. Widget labels identify this node scope. No public
Param name, default or accepted value was removed, and no deprecation is needed.
Edge enables/palettes/widths, node elevation, renderer endpoint/stem settings and
global/Dense visibility remain independent. GUI bars retain their literal style
and their legend correction remains step 8.

Explicit specific fields win within one notification batch, including unchanged
assignments and either keyword order. Sequential edits apply in order, and a
same-value generic assignment can intentionally reapply its preset. Constructor
kwargs and settings use that same precedence. Legacy generic-only settings now
normalize; schema-2 custom combinations survive because explicit specifics win.
The affected loaded widgets synchronize with the resulting state. The settings
schema remains 2; the wider field inventory is still step 3. See the
[preset contract](viewer-signal-presets.md) for examples and migration semantics.

One guarded signal watcher requests the existing GUI transaction/flush owner.
Its owned subscription observes unchanged assignments to preserve explicit-input
precedence; other subscriptions retain their changed-only defaults. Normalizing
specific values cannot recursively publish. Ineffective specific state skips
rebuild, publication and palette resolution; effective changes use one existing
full preparation and shared immutable palettes. No new per-node cache or browser
protocol is introduced, and no new latency improvement is claimed.

Verification:

- **27 new regression cases** inspect actual mode/palette dropdown effects,
  rendered numeric values/palette identity/bar layers, specific-widget feedback,
  single publication, explicit same-value/batch-order precedence, sequential and
  nested intent, no-op palette-resolution avoidance, constructor/legacy/settings
  behavior, edge independence, validation/retry, hidden state and close/viewer
  isolation. The initial run had **26 failures and one passing explicit-specific
  constructor/settings case** on the preceding implementation.
- Full **949 Python tests** pass on Windows and Linux; **26 JavaScript tests**
  pass. Existing Panel deprecation warnings remain.
- All **20 source notebooks** execute on Windows; ordered diagnostics contain
  no assertion or traceback. The new
  [preset notebook](../notebooks/viewer_review_step2_signal_presets.ipynb) also
  executes in the container project kernel. Source outputs remain cleared with
  portable Python metadata.
- Live Jupyter/browser checks cover mode and palette dropdowns in 2D and 3D,
  combined specific rendering, one counter increment per effective edit,
  preservation through JSON reload, reapplication of selected presets, hidden
  intent/restoration and independent edge palette state. A dragged 3D orientation
  survives a palette change. Numeric trace/palette/bar assertions run through
  the notebook's inspection controls after rendering settles.

Steps 3–13 remain planned. Next is the complete non-data settings inventory and
shared save/load conversions (R3). The overall rating remains the review baseline
3/5 pending wider acceptance evidence and reassessment.


### Step 3 — completed 2026-12-16

A complete explicit non-data field registry and exclusion inventory now drive
both export and import. The shared conversions replace separate GUI/renderer
save and load lists. They cover all seven Dense options, renderer signal
visibility, fixed/proportional endpoint and stem styles/scales, automatic and
screen-normalized arrow sizing flags, lasso/Plotly configuration and registered
layout choices. Portable arrays, tuple limits, palettes and nested dictionaries
are copied consistently. Existing category-history semantics and preset-specific
precedence remain intact. See the [complete inventory](viewer-settings-inventory.md)
for every field, exclusion and conversion boundary.

Loading restores the registered layout choice without running its algorithm or
changing positions. It clears both runtime signal stores, synchronizes existing
displayed controls and publishes once. An explicit reciprocal-edge separation
choice survives curvature-widget synchronization; older files missing that flag
retain the curvature-derived fallback. Null legacy renderer border aliases
remove receiver overrides so GUI fallbacks take effect.

Browser checks exposed an incomplete Python assertion: `pn.Param.widget()`
constructs another linked widget instead of returning the displayed instance.
Synchronization now uses Panel's existing widget map, and regressions assert
those actual instances, stable identities and callback counts over repeated
loads. This private compatibility boundary is documented for step 10. Legacy
Python dictionary loads also retain entity-keyed colors, including numeric and
tuple keys; portable save rejects unsupported non-string keys rather than
silently changing graph identities. No JSON or palette fingerprint work enters
the ordinary update path.

Verification:

- **62 new regression cases** cover the inventory, both dimensions, actual
  displayed widget values, rendered Dense reduction and signal styles after
  fresh data, single publication, stable pane/layout/positions, legacy/schema-2
  partial settings, file/download/upload, malformed-field preflight, copy
  isolation, nullable border resets, reciprocal flags and subscription growth.
  The initial 54-case run reproduced **51 failures** before implementation.
  Browser verification then exposed the displayed-widget issue described above;
  the final tests use the mounted instances rather than fresh linked widgets.
- Final **1,011 Python tests pass on Windows and Linux**. Both JavaScript suites
  pass (**26 tests**). Existing Panel deprecation warnings remain.
- All **21 source notebooks execute on Windows**; ordered diagnostics contain
  no assertion or traceback. The new
  [settings notebook](../notebooks/viewer_review_step3_settings.ipynb) also
  executes in the container project kernel. Source outputs are cleared and
  kernel metadata remains portable.
- Live browser checks with a fresh project kernel cover 2D and 3D Dense stride
  and node sizing, actual numeric edits, restored Dense checkboxes, fixed-size
  flags, orange endpoints/blue stems, proportional scales and height, global
  signal visibility, runtime clearing and data resupply. General shows the
  restored `circular_layout` selector while original path positions remain.
  The 2D lasso mode is present under restored interaction configuration.
  General download -> disturb -> upload restores the 3D settings and clears
  runtime signal; supplying data restores the saved rendered styles. Independent
  2D state remains unchanged. Jupyter required a fresh kernel connection after
  restart; the final live checks used that fresh connection and passed.

Step 4 remains next: persist effective cumulative arrow settings independently
of receiver patch history. Nested Plotly construction rollback and broader
compatibility/accessibility gates also remain open. The overall rating remains
**3/5** pending reassessment against the plan's quality gates.


### Step 4 — completed 2026-12-16

A pure arrow-spec normalizer now owns the six supported defaults and validation
rules for both runtime patch preparation and settings conversion. Runtime
`arrow_params` assignments remain cumulative. Save combines accepted accumulated
state with the current public patch into a complete six-field snapshot without
mutating either. All file/dictionary/download/upload routes use that conversion.
Load normalizes a present arrow dictionary against defaults, independently of
receiver history. The normalized full dictionary then replaces all six effective
choices through the existing GUI update owner and one publication.

Schema 2 is retained: older readers already accept a complete known-key patch.
Versionless/schema-1/schema-2 partial arrow dictionaries fill missing fields from
defaults, because historical files cannot recover earlier patches that were
never saved. An explicit empty dictionary resets to defaults on load, while an
omitted field retains the receiving viewer's cumulative choices. Runtime empty
patches continue retaining their history. Unknown keys keep warning/ignore
compatibility and do not enter normalized snapshots. Recognized invalid arrow
fields fail before runtime signals or active settings are changed. Opacity
feedback reads effective state when an imported partial file omits arrows.

Verification:

- **35 new regression cases** cover successive disjoint patches into fresh and
  previously edited receivers in both dimensions, complete JSON export, exact
  annotation/cone comparisons, opacity widget feedback, subsequent patches,
  copy isolation, partial/empty/absent field migration across all three accepted
  schema forms, filesystem/download/upload routes, unknown keys, deferred
  valid/invalid export and malformed scalar/container preflight. The initial
  27-case run reproduced **24 failures** before implementation.
- Final **1,046 Python tests pass on Windows and Linux**; both JavaScript suites
  pass (**26 tests**). Existing Panel deprecation warnings remain.
- All **22 source notebooks execute on Windows** without assertion or traceback.
  The new [arrow-settings notebook](../notebooks/viewer_review_step4_arrow_settings.ipynb)
  also executes in the container project kernel. Source outputs are cleared and
  kernel metadata remains portable.
- Live browser checks in both dimensions disturb complete receiver arrow state,
  restore the cumulative snapshot and inspect actual Edge controls and arrows.
  The 2D annotation restores offset 0.73, head size 2.4, width 2.3, style 5 and
  opacity 0.35. Hiding via the actual Show arrows checkbox and restoring settings
  shows the arrow again. The 3D cone restores the same offset/head factor with
  sizeref 0.040820 for the fixed fixture. Actual opacity edits and later
  opacity-only patches preserve placement and sizing; checking the independent
  2D viewer after 3D edits confirms isolation. Notebook assertions independently
  check annotation coordinates/shaft/style and cone coordinates/size formula.

Step 5 is next: explicit signal domains and canonical undirected keys. General
figure-construction rollback, compatibility/accessibility and measured
performance gates remain open. The overall rating remains **3/5** until a
reassessment against those gates.


### Step 5 — completed 2026-12-16

The GUI now honors explicit `signal_target="node"` and `"edge"` selections and
exposes the selector as Signal domain. New viewers default to `auto`, preserving
ordinary historical inference while requiring a complete matching domain:
complete node keys first, otherwise complete graph edge keys. Tuple shape alone
never decides a domain. Existing stored `node`/`edge` choices are now explicit;
users who intend inference can select `auto`. Older software does not recognize
the new selector value; this sharing limitation is documented.

One pure resolver validates constructor data, show_signal candidates and legacy
direct signal assignments at presentation refresh. Undirected reverse keys map
to the stored graph edge orientation without sorting heterogeneous labels.
Loops remain stable; duplicate orientations are rejected even with equal sample
values. Directed reciprocal samples remain distinct. All selected entities must
have exactly one finite real numeric scalar; missing/extra keys, non-mappings,
complex/nonscalar values, booleans, numeric strings and nonfinite samples fail.
Empty payload behavior follows the exact selected entity set.

Candidate show_signal validation precedes runtime assignment, so invalid input
retains both the previous accepted data and figure. Refresh validation precedes
channel enables, style flags and global/Dense visibility gates. Disabling a
channel cannot turn malformed data into valid data. Accepted input mappings and
graph order are preserved; private presentation mappings use canonical keys.
Independent node/edge enable flags and the separate node-indexed renderer
endpoint/stem API retain their contracts. No render watcher, subscription or
per-update JSON conversion was added. Explicit edge resolution avoids a node
scan; broader performance profiling remains step 12.

Verification:

- **70 new regression cases** cover explicit/automatic domains with colliding
  tuple node/edge keys in both dimensions; reversed undirected keys with mixed
  node labels and loops; directed reciprocal orientation; complete validation
  under six visibility/enable/style conditions; constructor/manual refresh;
  empty and edgeless graphs; rejected sample types; recovery and prior runtime/
  figure preservation; actual displayed selector/channel-enable widgets; grouped
  single publication and settings round-trip. The first 56 cases reproduced
  **54 failures** before implementation.
- Final **1,116 Python tests pass on Windows and Linux**. Both JavaScript suites
  pass (**26 tests**). Existing Panel deprecation warnings remain.
- All **23 source notebooks execute on Windows** with no notebook error outputs
  or Python traceback. Windows emitted one native ZeroMQ connection-reset
  diagnostic (`signaler.cpp:345`) during the environment notebook despite the
  successful execution result. Targeted reruns of the environment and new domain
  notebooks both pass without that diagnostic; it is recorded rather than hidden.
  The new [signal-domain notebook](../notebooks/viewer_review_step5_signal_domains.ipynb)
  also executes in the container project kernel. Source outputs are cleared and
  kernel metadata remains portable.
- Live browser checks in 2D and 3D select explicit edge/auto domains using the
  actual dropdown, render reversed undirected edge data despite a colliding
  tuple node label, and independently toggle node/edge enable checkboxes. Node
  disable leaves edge signal active; edge disable restores literal base styles.
  A complete node payload colors the tuple-labelled isolate correctly and
  restores base edge color. Duplicate aliases fail while the edge channel is
  disabled; NaN node input fails while globally hidden. Both retain accepted
  data/figure and recover. The independent 2D view remains unchanged during 3D
  edits. Notebook assertions also verify directed reciprocal values separately.

The [domain contract](viewer-signal-domains.md) records migration, validation,
empty-domain behavior, duplicate-key policy and the existing direct-Param
assignment-versus-display policy. General rollback remains step 7. Step 6 is
next: finite real position validation and empty-graph dimensional policy.
Compatibility/accessibility/performance gates remain open, and the overall
rating stays **3/5** pending reassessment.


### Step 6 — completed 2026-12-16

A shared position candidate helper validates exact node coverage, uniform 2D/3D
vectors and finite real numeric scalars, then creates owned float tuples/XYZ
arrays in graph node order. Booleans, numeric strings, complex coordinates,
nested/nonscalar values and mixed dimensions are rejected. GUI coercion validates
before padding or projection, including any z coordinate that would otherwise
be discarded. Caller mutations cannot corrupt stored/reset coordinate copies.

The basic renderer prepares candidate node/edge arrays, edge indices, bounds,
scene span and average edge length before committing position state or cache
invalidation. Unrepresentable derived geometry fails before commit. Stable
hypot/scaled-mean calculations avoid unnecessary squared-distance overflow.
Existing edge-style preparation semantics remain intact; general style/figure
construction rollback is still step 7, and duplicate width work is still step 9.
Malformed renderer position updates now raise clear ValueError rather than the
old warning/return behavior. The private Boolean validation probe delegates to
the shared rules.

Empty dimensions are explicit: standalone `pos={}` starts in 2D, omitted renderer
positions retain the historical 3D default-layout intent, and the new
`position_dimension=2/3` constructor keyword makes intent explicit. Empty
`modify_pos({})` retains the active dimension; `dimension=2/3` changes it.
Nonempty explicit metadata must match coordinate vector lengths. GUI force_3d
remains authoritative, including empty graphs, and is passed explicitly into
renderer construction/geometry. Empty views contain no fake graph traces and
hide fallback Cartesian axes. A selected 3D empty view stores scene/camera
intent; there is no geometry to realize or rotate in WebGL.

GUI layout/reset and dimensional candidates validate before acceptance; rejected
layouts preserve GUI/renderer geometry, and rejected dimensional candidates
restore the previous force_3d selection. Full refresh checks direct gui.pos
assignments before renderer mutation; invalid direct data stays assigned until
replaced or reset, consistent with the documented ordinary-attribute policy.
No new Param, render watcher or subscription is introduced. Settings still
exclude position data; GUI force_3d persists empty dimension intent.

Verification:

- **90 new regression cases** cover constructor/modify rejection for NaN/Inf,
  complex/text/bool/nested values, malformed mappings/shapes, exact node coverage,
  mixed dimensions, owned NumPy/mapping inputs and heterogeneous node order;
  unchanged array/cache/index/figure state plus valid recovery; derived-overflow
  rejection; explicit/default empty renderer dimensions and transitions; invalid
  dimension metadata; GUI validation before projection; rejected layouts and
  dimension candidates; owned reset geometry with isolates; direct full-refresh
  recovery; and empty GUI button/Param/settings transitions from both modes
  with explicit or omitted positions. The initial 72-case run reproduced
  **71 failures** before implementation.
- Final **1,206 Python tests pass on Windows and Linux**. Both JavaScript suites
  pass (**26 tests**). Existing Panel deprecation warnings remain.
- All **24 source notebooks execute on Windows** without assertion or traceback
  diagnostics. The new
  [position notebook](../notebooks/viewer_review_step6_positions.ipynb) also
  executes in the container project kernel. Source outputs are cleared and
  kernel metadata remains portable.
- Live browser checks cover populated 2D/3D views with an isolate, rejection of
  NaN positions and invalid layout candidates, valid fixed layout selection,
  reset, and actual dimensional buttons with coherent node trace geometry.
  Both empty views switch each way while staying blank, with one publication
  per transition. Actual Nodes tabs restrict/restore symbols by dimension;
  Camera SAVE/RESTORE controls are disabled in empty 2D and enabled in empty 3D.
  Empty layout/reset operations retain the selected dimension, and independent
  populated views remain unchanged.

See the [position contract](viewer-positions.md) for precise API, ownership,
compatibility and recovery boundaries. Step 7 is next: atomic figure construction
and state commitment on rendering failures. Compatibility/accessibility and
performance/memory gates remain open; the overall rating stays **3/5** pending
reassessment. Coordinate preflight/copying costs remain part of the later
geometry/update profiling workload; no speed claim is made here.


### Step 7 — completed 2026-12-16

Full construction now builds/validates a local Plotly Figure before installing
it. GUI full builds extend the same render boundary through position/style
preparation, renderer signals, GUI bars and final GUI layout. Selected updates
stage changed layers, annotations, numeric palette edits and layout, validating
all candidates before mutating the existing figure. Partial success retains
unaffected trace objects and point arrays rather than copying the whole Figure.

A shared synchronous render-state boundary stages color/scale/input snapshots,
bounded per-channel category histories and shallow cache/index metadata. It
restores derived geometry, accepted arrow spec, caches/tokens, registry and
figure reference on failure. Failed category assignments do not consume slots.
Registry commitment follows the final layers, including signal/bar layers. A
first failed construction leaves no partial figure for refresh to expose.
Standalone position/signal style preparation uses the same boundary. Explicit
close wins over rollback and cannot be undone by restoring disposed state.

GUI transactions and nested settings loads defer publication through their
outer render commit. Neither a body exception nor failed outer flush publishes
a candidate. Public Params, explicit size arguments and accepted runtime input
assignments remain immediate; settings retain their runtime-signal clearing
policy. Correct those inputs and retry. The owned linked standalone Panel pane
receives one complete successful partial update; transient Plotly message-hook
suppression restores both installed callbacks and class fallback exactly. GUI
panes keep their existing single publisher and link_figure=False contract.

Verification:

- **55 new regression cases** cover actual late Plotly font/style errors across
  full and selected update routes in both dimensions; injected edge/node/arrow/
  signal/layout construction failures; first construction, invalid figure-size
  layout, GUI full/partial/settings and late signal/bar/final-layout errors;
  figure/layer identity and serialized content, geometry, cache tokens, category
  history and registry preservation; successful retry/refresh/export semantics;
  linked-pane complete notification; signal style commitment; nested GUI/settings
  success/body/render failures; disposal precedence; and exact Plotly hook
  restoration. An isolated import of baseline f013a2b reproduced failures in
  **all first 46 semantic cases**, after correcting initial test inputs that
  Param rejected before rendering and a 3D symbol that intentionally falls back.
- Final **1,261 Python tests pass on Windows and Linux**. Existing ownership,
  trace-identity, structural benchmark and lifecycle checks pass. Both
  JavaScript suites pass (**26 tests**). Existing Panel deprecation warnings
  remain. The first broad run caught a candidate-first 3D range regression;
  the lock helper now validates the explicit candidate even without an existing
  figure, and all prior range tests pass.
- All **25 source notebooks execute on Windows**. The final
  [atomic-render notebook](../notebooks/viewer_review_step7_atomic_render.ipynb)
  also executes in the container project kernel and was rerun on Windows after
  the final nested-load/fixture changes. Source outputs are cleared and kernel
  metadata remains portable. Windows emitted one native ZeroMQ socket diagnostic
  (`signaler.cpp:345`, error 10038) while the environment notebook still completed;
  it is recorded separately from notebook assertions. A targeted environment
  rerun passes without that diagnostic. No notebook error outputs are hidden.
- Live final-code/project-kernel checks in 2D and 3D exercise failure buttons for
  full/partial/signal/layout paths, assert no publication on failure and one on
  recovery, inspect retained complete graph/arrows/stems, and verify normal edge
  width/arrow-scale controls afterward. A dragged 3D canvas keeps its view through
  failure and recovery. The independent 2D view remains usable and unchanged by
  3D failures. Final notebook cells also assert no premature publication inside
  nested settings transactions before data resupply and one outer commit.

The [render commit contract](viewer-render-commit.md) records precise state/input,
publication and private-hook boundaries. Atomicity covers synchronous validation,
not thread isolation, arbitrary user callable side effects, process/memory failure
or external transport/callback errors after successful commit. Metadata/history
copies and changed-layer staging have costs; no latency/memory improvement is
claimed. Later performance gates must include them. Step 8 is next: truthful
GUI bar legends. Step 9 (duplicate width preparation), dependency compatibility,
accessibility and performance/memory gates remain open. The overall rating stays
**3/5** until reassessment.


### Step 8 — completed 2026-12-16

Literal GUI bar markers now explicitly set showscale=False and omit colorscale
and colorbar metadata. Existing dark-red stems/endpoints, width/size, signed
normalization and raw hover remain unchanged. Explicit connectgaps=False keeps
independent stem separators. Standalone graph_signal follows the literal policy,
including arrays of literal names; its existing numeric customization path stays
available. No new numeric GUI-bar mode or public Param was added. Numeric graph
node legends remain independent and meaningful, with their own palette/limits.

Verification: **24 new cases** cover GUI/standalone bars, both dimensions, signed,
zero and positive/negative constant values, geometry, separators/raw hover,
palette edits, visibility, settings/data resupply and failed-payload preservation,
plus existing numeric customization. All initial **22 cases failed** before the
fix. An older preset test was corrected to assert literal bars have no palette
metadata rather than expecting the misleading scale.

Final **1,285 Python tests pass on Windows and Linux**, **26 JavaScript tests**
pass, and **26 source notebooks execute on Windows**. The new
[legend notebook](../notebooks/viewer_review_step8_bar_legends.ipynb) also executes
in the container. Live project-kernel/browser checks cover zero/constant/signed
samples in 2D/3D, palette edits, bars-only mode without a colorbar and a separately
labelled numeric graph-node scale with explicit limits. Actual endpoint hover
shows the raw negative sample -2. Source outputs are cleared and kernel metadata
is portable. See the [legend contract](viewer-bar-legends.md).

Step 9 follows separately: remove repeated full-build width preparation and
measure matched workloads. The overall rating remains **3/5** pending the wider
quality gates; this correction makes no measured latency claim.


## Step 9 completed: single full-build presentation pass (2026-12-16)

Renderer initialization and GUI full construction now prepare geometry without
resolving a discarded edge style snapshot. `create_figure` owns the full-build
presentation pass. Public `modify_pos` retains one edge-color/width pass and
its atomic boundary, without resolving node sizes. No new public Params or
persistent callable cache were introduced. Signal overrides resolve effective
widths without calling the base source; hiding them restores one base pass.

Evidence:

- Ten added regression cases cover both dimensions, explicit mixed node order,
  stateful width/node-size callback counts in constructor/create/modify paths,
  one edge-color pass, GUI failure rollback and fresh retry, one publication,
  effective signal widths and the counted benchmark. The original constructor,
  normal full-build and benchmark count checks fail against the duplicate path.
- Linux: 1,295 Python tests pass. Windows full run: 1,294 pass, with the existing
  concurrency-speed test measuring 92.84 ms against its 90 ms bound during
  concurrent validation; its isolated rerun passes. No skip or threshold change.
  Both shipped JavaScript suites pass (26 tests).
- All 27 source notebooks execute on Windows; the final new notebook also runs
  in the project Linux kernel. Source outputs remain cleared. Actual notebook
  buttons exercise base/signal widths, complete rebuilds and dimension recovery.
- Matched full-GUI Python measurements use 1,000 nodes/2,000 edges, eight exact
  styles and seven warm samples with no concurrent heavy work. Width calls drop
  from 4,000 to 2,000 per build. Median changes range from 0.8% to 14.7%; two
  synthetic-work p95 values regress, so no universal latency claim is made.
- Existing live 2D/3D benchmark edits, full-node reference, Panel comparison,
  echoes, close and export pass. These are frontend smoke/latency observations,
  not matched complete-GUI before/after measurements. Method, all four Python
  result rows, browser timings and limitations are in
  [performance results](viewer-performance.md#review-step-9-one-presentation-pass-per-full-gui-build-2026-12-16).

Steps 1–9 are complete. Four planned steps remain: dependency compatibility CI
(step 10), automated browser/accessibility coverage (11), further performance
and memory work (12), and maintainability/release audit (13). The recorded
3/5 rating is unchanged pending those broader release criteria.


## Step 10 implemented: compatibility and package imports; hosted quota blocked (2026-12-16)

The GitLab pipeline now has two required matrix jobs, with pinned official
Python image digests and complete Linux dependency snapshots. Both install from
the root with pinned build tools and disabled build isolation, run the complete
Python and notebook checks, build a source distribution and its wheel, and check
installed-source and isolated wheel imports from outside the checkout. Artifacts
include installed versions, JUnit, smoke reports and distributions. The separate
26-test JavaScript job remains. No allowed failures or compatibility skips.

- Minimum: Python 3.11.18, Panel 1.7.5, Param 2.1.0, Plotly 5.24.0, NumPy 1.26.0,
  SciPy 1.12.0, NetworkX 3.2 and Bokeh 3.5.2.
- Current: Python 3.15.3, Panel 1.11.2, Param 2.5.0, Plotly 7.2.0, NumPy 2.5.5,
  SciPy 1.18.1, NetworkX 3.7 and Bokeh 3.10.2.
- Both clean Linux ARM64 endpoints pass 1,300 tests and execute all 27 notebooks.
  Fresh wheel/core-only installs pass pip checks, import every active module,
  read both JavaScript assets, construct/update 2D/3D Bokeh models, preserve
  numeric markers, round-trip settings and close twice. Source/wheel core
  dependency versions match, and import origins prove wheel isolation.
- Five added regression cases cover CI constraint/job contracts, wrong import
  origins, installed smoke, linked-pane numeric refresh and detached serialization
  containers with shared NumPy buffers. The three initial CI/smoke regressions
  fail before implementation; the new nested-container check fails on the
  previous pane adapter, and minimum execution reproduces the linked-pane case.
- The old Panel 1.5.0 minimum fails 16 existing tests. The supported bound is now
  1.7.5, which includes the upstream throttled Param binding fix. Tests simulate
  committed frontend numeric edits on stored widgets, rather than assuming old
  Panel synchronizes `widget.value` and `value_throttled`. No viewer callback
  ownership or throttling policy was changed.
- The minimum notebook run caught nested marker arrays being removed by Panel
  serialization. The owned pane now copies trace list/dict containers while
  retaining NumPy buffer identity. Plotly's supported upper bound expands to
  `<8` after the current 7.2.0 checks; its 5.24 minimum remains.
- Fresh browser notebooks at both endpoints pass first-drag retention through
  reverse/endpoint refresh, deliberate reset, then another drag and signal
  hide/show. Both JavaScript suites pass (26 tests); five focused new regressions
  also pass in the existing Windows Python 3.14.2 / Plotly 6.9.0 environment.

[Compatibility policy, private-hook inventory, reproduction and results](viewer-compatibility.md)
record the constraints, exclusions and upstream failure evidence. These two
endpoints do not prove every dependency combination, intermediate Python series,
OS or frontend version. Unauthenticated CI lint returned HTTP 403. After pushing
code commit `3d9323f`, GitLab accepted the configuration and created both matrix
jobs and the JavaScript job in
[pipeline 3209355848](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209355848).
Every job failed before a runner started with `ci_quota_exceeded`; hosted execution
and its artifacts remain blocked. Retry once CI quota or an eligible runner is
available. No skips or allowed failures were added to hide this limitation.

Three implementation steps remain, plus this external hosted-execution gate: automated browser/accessibility coverage (11), further
performance and memory work (12), and maintainability/release audit (13). The
recorded overall 3/5 rating remains pending those broader release criteria.


## Step 11 implemented: browser interactions and accessibility (2026-12-16)

Required browser jobs now reuse both compatibility endpoints with separately
pinned optional Playwright/axe tooling. Forty real-browser cases per endpoint
cover every tab in 2D/3D, WCAG 2/2.1 A/AA axe scans, native keyboard reachability,
names and visible focus, actual node/edge/arrow/Dense/palette geometry, truthful
legends, persistent validation/recovery, dimension changes, first-drag camera
retention, keyboard camera save/restore, settings downloads/uploads and PNGs.
Browser cases are explicitly invoked with `--ui`; required CI does so. Course
execution does not download browsers. Failure reports/traces/screenshots and
axe/legend evidence are archived; no rule exclusions or allowed failures.

A per-mount semantic adapter owns labels, ARIA tabs and keyboard behavior,
focus styles and scoped observers/listeners. Replaced roots and disposed views
release resources; Node regressions verify ownership/coalescing. Persistent
escaped errors identify inputs and retain usable display state. Browser testing
also fixed late orbit snapshots and destroyed initializer data at session close.
Live notebook checking found an additional Jupyter callback exception interrupted
alert delivery: only active owned frontend events now finish without rethrow;
direct Python calls still raise, including under the same Bokeh document.

Evidence and the tab-to-owner map are in
[browser coverage and limits](viewer-browser-accessibility.md). The new cleared
notebook executes in the running course project kernel and verifies actual
keyboard tabs/focus, styles, named errors/recovery, 2D camera disabling, first-drag
3D retention, keyboard SAVE/radius/RESTORE and settings download/upload. The
original settings-input test expected an empty name; its assertion now requires
`Load settings`, matching the intended accessible input.

Both endpoint stacks pass 1,309 Python cases and all 28 notebook executions;
fresh source/wheel builds and isolated imports include all three JavaScript
assets and pass 2D/3D model/settings/cleanup smoke. All 33 shipped JavaScript tests
pass. Each endpoint passes 40 browser cases plus four final error/settings
rechecks after the notebook correction; all requested axe scans report zero
violations, with no rule exclusions. See the coverage document for tooling
versions, artifact locations and the initial unnamed-input assertion correction.

Two implementation steps remain: performance/memory accounting (12), then
maintainability/release audit (13). Hosted execution for steps 10/11 remains a
separate external gate when CI quota is unavailable. The overall rating stays
**3/5**; desktop Chromium and axe evidence does not establish full accessibility
conformance, every platform/dependency mix, or the remaining performance targets.


Implementation commit `a4d891e` is pushed. GitLab accepted its configuration
(`yaml_errors=null`) and expanded all five required jobs in
[pipeline 3209654898](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209654898).
Every job failed before a runner started with `ci_quota_exceeded`. No hosted
browser/package/test checks ran or produced artifacts. Local evidence remains
as recorded; restore quota or an eligible runner and retry this external gate.


## Step 12 implemented: profiled commitment and memory costs (2026-12-16)

The dominant measured linked 3D palette cost was full layout/template
reconstruction during atomic commitment, even for an unchanged camera patch.
The commit path now validates matching supplied branches without rebuilding the
whole existing layout. Changed/invalid patches retain full candidate validation,
ordered override/clear semantics and rollback. Templates/layout identity and
unaffected geometry remain stable; figure exports and linked pane results agree
with the full validation reference. GUI int/float camera normalization is covered.

The measured 1,000-node/eight-style Windows GUI Python p50 changes from
51.63 to 18.92 ms in 3D, with p95 61.23 to 32.12 ms. A separate 30-edit tracing
pass reduces the 3D transient peak from 11.50 to 2.51 MiB. The unchanged 2D GUI
control and sequential-run variance prevent a universal speedup claim. The first
strict-type gate produced no improvement and remains in the raw evidence.
The hardware notebook/browser median improves (3D 162.15 to 146.15 ms), but p95
worsens (194.80 to 237.05 ms). This is an explicit exception to the 100 ms p95
target, not a passed latency gate.

Python memory coverage now includes 20 mounted cycles per dimension, each with
32 edits, size changes and rebuilds. Trace/model/watcher/category/callback counts
stay stable, pending work remains empty, and all tracked owned objects collect
after close plus harness-owned Document detachment. Native RSS grows and is
reported separately from traced allocations and weak-reference collection.
The optional Chromium driver separates timing from forced-GC memory sampling,
records heap/DOM/server-RSS observations and close/hook/canvas state, and explicitly
reports GPU allocation bytes/native renderer RSS as unavailable. The browser
regression runs this real protocol at a small size in both required UI jobs.

Both compatibility endpoints pass 1,323 Python tests, all 28 notebook executions,
41 actual-browser cases and fresh source/wheel import/model/settings/cleanup
smoke checks. All 33 shipped JavaScript tests pass. No numeric/time threshold
was relaxed and no compatibility/accessibility skip was introduced. The updated
performance notebook includes mounted ownership/RSS checks and reproducible
long-run commands; source outputs remain cleared.

See [step 12 methodology and complete results](viewer-performance.md#review-step-12-atomic-layout-cost-and-extended-memory-accounting-2026-12-16)
for raw-report locations, exact workloads/hardware, unsuccessful intermediate
results, browser tails, memory domains and supported exceptions. **One
implementation step remains: step 13, maintainability/release audit.** Hosted
runner quota, the unmet end-to-end tail target and direct native/GPU profiling
remain explicit release limitations; the overall recorded rating stays 3/5.


Implementation commit `cbb7ffd` was pushed. GitLab accepted its configuration
(`yaml_errors=null`) and expanded all five required jobs in
[pipeline 3209802041](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209802041).
All five failed before a runner started with `ci_quota_exceeded`; no hosted tests,
benchmarks or artifacts were produced. Local results above remain the evidence.
Restore quota or an eligible runner, then retry; no skips, allowed failures or
pipeline suppression were added to hide the external gate.


## Step 13 implemented: maintainability and release audit (2026-12-16)

The [release audit](viewer-release-audit.md) closes this numbered implementation
queue and records verified scope separately from release readiness. The complete
[public API/migration matrix](viewer-api.md), [controls](viewer-control-matrix.md)
and [settings inventory](viewer-settings-inventory.md) now agree. A public-method
inventory regression and the existing declared-Param classification protect
against undocumented additions. Historical plan text no longer instructs a
restart from an obsolete commit or an alternate active queue.

Focused cleanup preserves public methods and import paths: explicit unique
package exports include both viewers; GUI signed bar/geometry helpers move to a
cohesive module with compatibility aliases; old per-node signal construction and
rescaling names delegate to the active batched/atomic paths. Node/edge controls
share one assignment-and-request helper. Rejected Param values no longer retry
and publish stale state; unexpected errors propagate once. The lazy Plotly import
error retains its cause instead of raising NameError after Python clears an
except target. No public entry point is removed; settings schema and dependency bounds are unchanged.

The baseline reproduces eleven failures in export/control/helper/signed-signal
cases, one import-cause failure and two rescale ownership failures. Final tests
add the public-method documentation drift gate, preserving both signal APIs,
raw order/geometry, failed-state protection and successful publication. Two
additional browser cases check actual node/edge styles after signal recovery and
settings download/upload. The new cleared audit notebook runs in both pinned
stacks and in the project kernel; its live reject/recover/settings controls,
keyboard fields/tabs and dragged 3D camera/SAVE/RESTORE were exercised.

The fallback audit records 132 broad handlers across the active package,
including 97 in the GUI. Named policies, warnings/default compatibility and
remaining observability debt are explicit; this is not a blanket claim that
all catches are safe. Source/wheel smoke also checks every public export and
imports the new helper module without checkout/path injection.

All thirteen implementation steps are complete locally. Hosted runner quota,
broader target-platform/engine/screen-reader evidence, the unmet browser p95
budget, native/GPU memory profiling and further catch/GUI decomposition remain
release limitations in the audit. No production release/tag/license choice is
made here, and the overall recorded release rating remains 3/5 pending those
gates. Final execution totals and the new hosted pipeline observation are in
the audit, rather than implied by queue completion.


Final local release checks: both pinned Linux endpoints and Windows ARM64 Python
3.14.2 pass all 1,338 Python cases. Both Linux endpoints execute all 29 notebooks,
pass all 43 real-browser cases and fresh source/wheel/core-only import smoke.
All 33 shipped JavaScript cases pass. New helper imports, both public exports,
settings/controls, failure recovery and lifecycle checks remain intact. Relative
links in the updated active documentation resolve; source notebooks remain clear.


Implementation commit `5b14450` is pushed. GitLab accepted the configuration
(`yaml_errors=null`) and expanded both compatibility jobs, both browser jobs and
the JavaScript job in [pipeline 3209940013](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209940013).
All five failed before a runner started with `ci_quota_exceeded`; no hosted tests
or artifacts were produced. Local results remain the recorded evidence. Restore
quota or an eligible runner and retry the required jobs. No skips, allowed
failures or pipeline suppression were introduced to conceal this external gate.
