# Viewer implementation review — ad98f9e

Historical review of `ad98f9e`. Current implementation work and evidence are in
the [review follow-up and quality plan](viewer-review-followup-plan.md).


Reviewed 2026-12-15 on codex/viewer-colormap-pipeline. Production source remained unchanged.

## Assessment

**3.0 / 5 stars.** The nine corrective milestones have useful semantic regression
coverage, but feature parity is still incomplete. Actual control actions, complete
settings snapshots, invalid-input recovery and unsupported dependency combinations
need further work before a teaching release.

The assessment uses functional suitability, reliability, performance,
maintainability, verification, compatibility and interaction criteria. These are
informed by ISO/IEC 25010:2023's product-quality framework
(https://www.iso.org/standard/78176.html); the star scores are an engineering judgment,
not a score defined by that standard. Security/safety certification was outside
this local viewer review; there is no basis to assign a broad security rating.

| Criterion | Stars / 5 | Evidence |
| --- | ---: | --- |
| Functional correctness/completeness | 2.5 | Core geometry and recent fixes work; visible controls and complete settings still fail. |
| Reliability and lifecycle | 3.0 | Owned subscriptions, idempotent close and collection tests are strong; invalid position/construction paths can corrupt active state. |
| Performance efficiency | 3.5 | Bounded immutable palette cache, native numeric markers, exact line grouping and measured optimization; redundant edge preparation and unmet browser tail target remain. |
| Maintainability | 3.0 | Explicit owners and extracted helpers improve structure; two large classes, overlapping signal APIs, broad exception handling and private framework hooks remain. |
| Verification | 3.5 | 869 Python and 26 JavaScript tests pass; new probes expose missing widget, history and failure-path coverage. Browser interactions remain manual. |
| Compatibility | 2.0 | CI has one Python 3.12 environment and no minimum/current dependency matrix despite broad declared ranges. |
| Interaction/accessibility | 2.0 | Dead/misleading controls and a false signal scale; keyboard, accessible labels and focus/error states lack a release check. |

## Verification performed

- Fresh complete Python suite: **869 passed on Windows and 869 passed on Linux**.
- Fresh shipped camera/benchmark JavaScript tests: **26 passed**.
- Inspected renderer, GUI, palette/value resolution, settings, subscriptions,
  lifecycle, camera adapter, benchmark instrumentation, tests, CI and roadmap.
- Independent executable probes under build/review inspected actual trace data,
  figure identity, publication counts and settings contents.
- A fresh Linux notebook/browser session confirmed Dense and Show-signal widget
  defects and the misleading GUI signal colorbar. The temporary review kernel
  was shut down afterward.
- Prior milestone notebook executions were inspected; all 18 notebooks were not
  reexecuted during this review. Existing Panel deprecation warnings remain.
- No new timing benchmark was run. Performance discussion below distinguishes
  current structural evidence from previously documented workstation timings.

## Findings, ordered by priority

### R1 — P1: renderer-bound GUI controls have no publication owner

Locations: graphvisualization_gui.py:735, :743, :813 and :896.

The Signal and Dense tabs expose pn.Param widgets bound directly to renderer
Params. The GUI's owned renderer subscriptions handle arrow/UI parity and a few
config fields, but do not route these signal/dense edits to a selected-layer
update. Renderer dependency annotations are not watching these changes.

Reproduction: change `gui.tab_dense.widget("dense_graph_mode").value = True`.
The Param becomes true, publication count remains zero, and actual node mode is
still `markers+text` despite hide-labels being enabled. The browser shows the same
stale graph. Changing the visible Show signal widget to false also publishes
zero times. GUI signal bars remain present even after an explicit full rebuild,
because their preparation/insertion ignores the renderer show_signal flag.

Impact: visible controls promise effects that do not occur. Dense reductions can
fail to engage when the user needs them most, and signal visibility is untruthful.

Fix boundary: give every exposed control an explicit update route through the
existing GUI owner, and define visibility across both signal APIs. Do not restore
an unrestricted second rendering watcher. Add tests that change actual pn.Param
widgets, then assert publication and trace semantics in both dimensions, including
hide/show and dense dependencies. Repeat the browser sequence.

### R2 — P2: generic signal mode/palette controls rebuild without doing anything

Locations: graphvisualization_gui.py:160, :163, :411, :817 and :2895.

`signal_display_option` and GUI `signal_cmap` appear in the Signal tab and request
full rebuilds. `_signal_presentation` reads the node/edge-specific flags and
palettes instead, so these controls do not select a representation or palette.
With bars initially false, selecting `show_vertical_bars` leaves zero bars and an
identical figure JSON. Changing generic signal_cmap from viridis to hot also
leaves identical rendered output.

Fix boundary: specify whether these are compatibility aliases or independent
options, then normalize their intent once into the node/edge presentation path.
If deprecated, preserve compatibility and document a migration; do not silently
remove the public Params. Test actual dropdown changes and rendered values,
not just the assignment or render count. Avoid needless full rebuilds for no-ops.

### R3 — P2: settings omit visible non-data options

Locations: graphvisualization_gui.py:1914 and :2106.

The explicit save/load field lists omit Dense options and several renderer-signal
options. Source-to-fresh-view JSON probes lose the following valid scalar settings:

| Setting | Source | Fresh loaded viewer |
| --- | --- | --- |
| dense_graph_mode | true | false |
| dense_graph_edge_stride | 3 | 1 |
| show_signal | false | true |
| signal_height_scalefactor | 7 | 1 |
| fixed_signal_node_size | false | true |
| literal signal_node_color | red | default light blue |

Schema 2 correctly snapshots categorical signal color inputs, but equivalent
literal signal styles remain omitted. This is separate from the documented
noncategorical callable/mapping/array portability limitations: these examples
are portable scalar settings.

Fix boundary: create a reviewed inventory of persisted non-data fields and an
explicit exclusion list. Centralize conversions so save and load do not drift.
Use table-driven round-trips into a differently configured receiver, checking
actual rendering after a signal is supplied as well as Param values and controls.

### R4 — P2: saving the last arrow patch loses effective arrow settings

Locations: graphvisualization.py:428 and graphvisualization_gui.py:1970.

Arrow options intentionally use patch semantics, starting from the previous
resolved `_arrow_spec`. Settings serialize only the latest public `arrow_params`
dictionary. Apply `{"head_size": 3}`, explicitly update arrows, then apply
`{"arrow_opacity": 0.4}` and update again. The displayed source retains head_size
3, but saved JSON contains only the opacity patch. A fresh receiver loads head_size
1.5. Loading onto a receiver with other previous arrow patches can also inherit
receiver-specific values that the saved file never specified.

Fix boundary: persist a complete effective arrow specification or maintain a
normalized cumulative public settings representation. Restore it deterministically
rather than applying a partial saved patch onto arbitrary receiver history. Test
multiple successive patches, fresh and previously edited receivers, and rendered
2D annotations/3D cone sizing.

### R5 — P2: GUI signal bars display a scale unrelated to their colors/data

Locations: graphvisualization_gui.py:34, :45 and :56.

The helper sets constant marker color `darkred` while also installing a continuous
colorscale and colorbar without numeric marker samples or explicit limits. With
raw signal [1, -2, 0] and node colorization disabled, the browser still shows a
continuous Signal scale (visible ticks extending to 4), although the bar markers
are constant-colored. Thus the legend does not explain the encoded quantity.

Fix boundary: suppress the continuous scale for literal-color bars, or provide
aligned numeric endpoint values and explicit domain through the shared color
pipeline. Maintain [base, tip, gap] alignment and raw hover values. Test the
actual color/scale contract for both dimensions, hidden node colorization and
negative/constant/zero data; check the browser scale after rendering.

### R6 — P2: explicit signal target is ignored when node labels resemble edges

Locations: graphvisualization_gui.py:141 and :2895.

Signal domain is inferred by checking node keys first, then edge keys. The public
`signal_target` Param is not used. For a graph with nodes 0, 1, (0,1) and edge
(0,1), `signal_target="edge"` plus `show_signal({(0,1): 2})` is treated as a partial
node signal and fails with a missing node-value error. The payload is a complete,
valid signal for the graph's only edge. Reversed keys on undirected edges are
also not recognized by the inference check, unlike renderer edge mappings.

Fix boundary: honor an explicit domain selector and define legacy/automatic
inference, including ambiguous tuple labels and undirected canonicalization.
Test colliding node/edge-shaped keys, separate channel enable flags, complete
payload validation and directed reciprocal keys.

### R7 — P2: position validation silently accepts NaN/Inf coordinates

Locations: graphvisualization.py:271, :293 and :451.

`_validate_pos` checks only container types, node keys and coordinate lengths.
`modify_pos` commits the new mapping before conversion and bounds computation.
A NaN x coordinate is accepted without error; `update()` publishes a node trace
with that NaN and replaces the last valid graph. Nodes/edges can silently vanish.
Unconvertible coordinate values can instead fail after the mapping has already
been stored. Signal elevation's finite check does not protect the basic renderer
or inactive-height routes.

Fix boundary: validate finite real coordinates and dimension policy into owned
candidate arrays before committing position state, caches or geometry. Preserve
the last valid figure and geometry on failure. Cover NaN, Inf, complex/nonnumeric,
mixed dimensions, empty and isolated graphs, followed by recovery.

### R8 — P2: construction failure can replace the last valid figure with a partial one

Location: graphvisualization.py:1517.

Although presentation values are prepared first, `create_figure` assigns
`self.fig = go.Figure()` before trace and layout validation completes. Setting
`node_textfont={"size": -1}` and calling create_figure raises Plotly ValueError
after replacing the previous figure; the retained renderer figure contains only
an edge trace. A later refresh/export can expose that partial result. Existing
invalid size/color tests exercise earlier validation and do not cover this stage.

Fix boundary: construct and validate a candidate figure locally, committing it
and related cache/registry state only after success. Extend failure tests across
node marker/text, edge, arrow, signal and layout validation; assert figure identity,
rendered layers and subsequent refresh behavior, not merely that an error occurs.

### R9 — P2: GUI full rebuild resolves callable edge widths twice

Locations: graphvisualization_gui.py:2950; graphvisualization.py:338 and :771.

GUI `_build_figure` calls `modify_pos`, which resolves edge widths, then
`create_figure`, whose preparation resolves them again. A graph with two edges
invokes an edge-width callable four times for one full build. The new step-6
ownership regression counts node-size calls but does not check edge-width calls.

Impact: redundant O(E) Python callback work on signal/dimension/full refreshes,
and inconsistent results for callbacks with state or external side effects. One
publication does not imply one preparation.

Fix boundary: separate position preparation from presentation resolution or pass
one prepared snapshot through full construction. Preserve standalone modify_pos
compatibility deliberately. Add per-edge evaluation-count tests for constructors,
full GUI builds and recovery, then benchmark the affected full-update workload.

## Release gaps and lower-priority observations

- `.gitlab-ci.yml:1` runs one Python 3.12 dependency environment. The declared
  Python >=3.11, Panel >=1.5,<2, Param >=2.1,<3 and Plotly >=5.24,<7 ranges are
  not established by that job. Private Panel/Bokeh hooks in subscriptions,
  lifecycle and camera integration make minimum/current jobs material.
- The last documented guarded 3D RTT p95 is 160.0 ms against a provisional
  100 ms goal (docs/viewer-performance.md:537). Those are historical workstation
  observations, not measurements rerun for this review. Native/GPU retained
  memory and a broader workload/platform envelope remain open.
- Keyboard, label association, focus/error presentation and automated browser
  workflow checks are missing. Browser snapshots show unnamed checkboxes whose
  text labels are separate; an accessibility audit should establish associations
  rather than relying on pointer-driven checks and positional locators.
- Empty GUI construction with force_3d=True produces force_3d=True and enabled
  camera controls, but renderer `_is_3d=False`, because dimensionality is inferred
  from positions with no entries. Define the empty-graph policy and test it.
- There are overlapping GUI and renderer signal APIs, unused compatibility
  controls and a large legacy `_old_create_signal_traces` body. A public API and
  control/entry-point/settings matrix would expose drift before implementation.
- Exception swallowing is extensive in control synchronization. It should be
  narrowed where a failure affects correctness, while compatibility fallbacks
  need named conditions and tests. Counting exception handlers alone is not a
  defect, but silent synchronization failures reduce diagnosability.

## Strengths retained

- Per-viewer signal overrides preserve base inputs; geometry elevation does not
  feed back into the base layout. Recent signed/zero/restoration tests inspect
  actual node/edge/arrow/bar data and counts.
- Dimension assignment/button/settings paths share a transaction owner and
  lifecycle-owned subscription. Camera transport remains isolated and tested.
- Category registries, mixed number/string identities, bounded palette tables and
  versioned categorical settings are substantially better defined and tested.
- Trace ownership uses metadata rather than display names. Callback cleanup now
  distinguishes owned wrappers from application decorators, with collection
  and independent-viewer evidence.
- Benchmarks retain mixed results and distinguish Python work, browser roundtrip,
  RSS/tracemalloc and optional heap observations. They do not claim a solved
  browser tail or total native/GPU accounting.

## Follow-up order

1. Close the exposed-control update and signal visibility gaps (R1/R2); add a
   complete control-to-owner map and actual-widget/browser regression coverage.
2. Finish deterministic settings snapshots (R3/R4) and explicit signal domains
   (R6), preserving existing migration compatibility.
3. Fix input/figure commit boundaries (R7/R8), including valid recovery.
4. Correct signal legends (R5), then eliminate duplicate full-build preparation
   (R9) and measure the resulting work reduction.
5. Add minimum/current CI and automated browser/accessibility release checks;
   resume latency work using the documented workload and budgets.

These are review recommendations, not changes made during this review. No new
production commit or push was necessary.
