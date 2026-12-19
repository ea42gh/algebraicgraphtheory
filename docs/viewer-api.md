# Viewer API, ownership and migration

Release audit, 2026-12-16. Install from root `pyproject.toml`; use installed
`alg_graphs` imports. Both classes support direct and wildcard package imports.
`__all__` is explicit and unique; no dynamic `eval` lookup is needed. Other
existing root algorithm/color/state-machine exports remain available and are
covered by their existing tests; this audit focuses on the viewer.

## Public entry-point matrix

| Entry point | Ownership / commitment | Data, persistence and compatibility |
| --- | --- | --- |
| `GraphVisualization(...)` | Basic renderer; creates ordered graph/geometry state, lazy about displayed signal layers. | Keep graph topology/entity order stable for its lifetime; create a new viewer for a different topology. Finite real uniform 2D/3D positions; `position_dimension` supplies empty-graph intent. |
| `GraphVisualization.graph` | Read-only graph reference. | The graph is caller-owned; mutating its topology behind cached indices is unsupported. |
| `GraphVisualization.modify_pos` | Validates and stages geometry; one ordered edge-style preparation. | Optional `dimension`; failure retains committed geometry. Not a graph archive or topology replacement API. |
| `GraphVisualization.create_figure` | Builds/validates a candidate figure before commitment. | Existing panes need `refresh_display`; recognized style kwargs remain accepted. Params/input assignments remain immediate on rendering failure. |
| `GraphVisualization.set_signal` | Node-ordered finite real samples, copied/normalized by renderer; endpoints/stems use its signal styles. | Runtime data; separate from GUI graph node/edge payloads. In a GUI use its transaction and explicit update as below. |
| `GraphVisualization.arrow_spec` | Detached effective cumulative arrow settings. | Runtime patches accumulate; GUI settings save complete effective values independently of receiver history. |
| `GraphVisualization.refresh_color_values` | Explicitly refreshes source snapshots; optional category reset. | Needed after in-place source/callable changes; palette/limit edits otherwise reuse immutable inputs. Category history is bounded by palette capacity. |
| `GraphVisualization.transaction` | Nested preparation coalesces dirty layers; optional refresh. | Derived state/display roll back on failure, not public assignments or callable external effects. |
| `GraphVisualization.update` | Selected node/edge/arrow/signal layers commit atomically. | Explicit `refresh=True` refreshes once. Retains unrelated trace/array identities when applicable. |
| `GraphVisualization.view`, `GraphVisualization.refresh_display`, `GraphVisualization.__panel__` | Owned stable camera-preserving pane; refresh required after standalone edits. | Use the owned pane for serialization/camera compatibility. Arbitrary external Plotly panes keep upstream behavior. |
| `GraphVisualization.closed`, `GraphVisualization.close` | Terminal idempotent disposal; closed mutating public entry points reject use. | Release owned buffers/hooks/models; preserve caller graph and shared parent views/documents. |
| `GraphVisualization.debug` | Diagnostic print helper. | Output formatting is not a stable serialization API. |
| `GraphVisualizationGUI(...)` | GUI owns its basic renderer, controls and figure publication. | Explicit graph order, 2D/3D positions; no background graph downloads/layout randomness in course examples. |
| `GraphVisualizationGUI.view`, `GraphVisualizationGUI.__panel__` | Stable row; reading the view does no rendering. | Multiple mounts remain separately owned; cleanup does not destroy a caller's enclosing view. |
| `GraphVisualizationGUI.update` | Sole GUI dirty-work/commit/publication owner. | Use selected flags for custom renderer edits; `rebuild=True` reconstructs all layers. |
| `GraphVisualizationGUI.transaction` | Nested edits union requests and publish after outer commitment. | Keep runtime/data assignments immediate; same synchronous rollback limits as renderer. |
| `GraphVisualizationGUI.show_signal` | GUI graph-domain payload with `signal_target=auto/node/edge`. | Canonical undirected edges; preserves directed reciprocal identities. Color/width/height/bars are reversible overrides, not renderer base Params. |
| `GraphVisualizationGUI.save_settings`, `GraphVisualizationGUI.load_settings` | Shared dictionary/path/download/upload conversion and one load publication. | Schema 2 plus versionless/schema-1 migration; both signal stores cleared on load. See the complete inventory below. |
| `GraphVisualizationGUI.custom_layout` | Uses current registered layout selector to produce owned positions. | Selection/load alone is not a serialized position archive. Registered callables only; settings do not import/eval a function name. |
| `GraphVisualizationGUI.spherical_to_cartesian`, `GraphVisualizationGUI.set_view_point_from_params` | Coordinate helper and explicit camera intent. | Finite camera inputs expected; drag adoption, explicit revision, SAVE/RESTORE remain separate intents. |
| `GraphVisualizationGUI.closed`, `GraphVisualizationGUI.close` | Terminal idempotent disposal of GUI-owned resources and child renderer. | Existing callers retain signatures; explicit close is recommended before discarding a long-lived notebook display. |
| `GraphVisualizationGUI.clear_debug_log`, `GraphVisualizationGUI.debug_state_snapshot`, `GraphVisualizationGUI.debug_camera_report`, `GraphVisualizationGUI.debug_loop_traces` | Optional diagnostics, not update owners. | File/UI diagnostic failures are best effort; debug schema/text is not settings or a stable public storage format. |

Declared Param fields are enumerated by the
[settings inventory](viewer-settings-inventory.md), including exact conversions
and exclusions; [controls](viewer-control-matrix.md) records GUI routes. A
regression requires every directly declared project Param to be classified and
every directly defined public viewer method/property to appear here. Inherited
Panel framework machinery is not a new project API promise.

For GUI renderer signals/custom styles, use:

```python
with gui.transaction():
    gui.vis.set_signal(samples_in_node_order)
    gui.update(nodes=False, edges=False, arrows=False, signal=True)
```

Direct edits of `gui.vis` outside exposed control routes require an explicit
GUI update. No extra unscoped render watcher is introduced to guess intent.

## Signal migration and compatibility names

- `alg_graphs.graphvisualization_gui.graph_signal` remains the same callable
  re-exported from `alg_graphs.gui_signals.graph_signal`. Its argument signature,
  graph order, unit-normalized signed stems, hover, 2D/3D and literal/numeric
  marker policy are preserved. Private `_graph_signal`, `_signal_geometry` and
  `_signal_bar_traces` imports are also retained in the GUI module.
- GUI bars and renderer endpoints/stems deliberately remain separate APIs.
  Generic GUI display/palette fields are node-only presets; explicit specifics
  win a shared batch. See [presets](viewer-signal-presets.md) and
  [domains](viewer-signal-domains.md). No deprecation/removal is introduced.
- Private `_old_create_signal_traces` now delegates to the active owned/batched
  builder; its obsolete per-node trace count, negative marker sizes and old
  normalization are not preserved. `_rescale_signal_positions` delegates through
  the atomic selected signal update instead of stale synthetic caches. Method
  names remain for private callers; new code uses public `set_signal`/`update`.
- Base node/edge control assignment shares one helper. Param validation errors
  identify the field, retain display and do not retry or render old state;
  unexpected failures propagate once. Existing numeric widget rounding/clamping,
  layer selection, palette gate and GUI publication ownership remain unchanged.
- Required Plotly import failures retain their original cause. Other import
  failures propagate; they are not mislabeled as a missing dependency. Public
  packages/dependency bounds are unchanged.

## Settings and migration routes

| Route / input | Behavior | Evidence |
| --- | --- | --- |
| Dictionary save/load | Detached finite JSON-native fields, shared typed conversions. | Table-driven all-field tests, mixed graph identities and receiver histories. |
| Filesystem path | Same schema/conversion, preflight before write; file I/O errors propagate. | Path/upload/download regressions and package smoke. |
| General download/upload | Same save/load implementation, keyboard file download, real JSON upload. | Both-dimension browser workflows; malformed upload gives persistent named alert. |
| Versionless/schema 1 | Existing legacy migration, defaults and absent-field policies. | Legacy and history-independent arrow/category regressions. |
| Schema 2 | Validated category order/fingerprint and complete effective arrows. | Receiver-history matrices, palette/capacity/type failure checks. |
| Unknown/excluded GUI/renderer keys | Ignored as documented; no transient action replay. | Declared-Param inventory and settings tests. |
| Runtime data | Graph/order/positions/labels, both signal payloads, caches, handles and transient selection are excluded. | Load explicitly clears both signal stores; resupply data after restoring styles. |
| Rendering failure | Last committed figure/derived state remains usable; accepted input assignments can remain changed. | Atomic commit and GUI recovery tests, including nested settings loads. |

An invalid settings upload is handled as user input; direct Python API errors
remain exceptions. This is validation atomicity, not a thread-safe transaction,
rollback of arbitrary user callables, transport delivery guarantee or recovery
from process/memory failure. Do not mutate/reenter the viewer from preparation
callbacks. Numerical/color/position limits and the remaining compatibility,
accessibility/performance release gates are in the [release audit](viewer-release-audit.md).

For finite numeric color domains whose endpoint difference overflows, native
Plotly markers use bounded normalized coordinates. Raw values remain in hover
and `trace.meta.raw_color_values`; colorbar ticks show the raw domain and
selection indices remain unchanged. Other domains keep raw `marker.color`.
Unrepresentable automatic centered/constant domains raise before commitment;
explicit finite increasing limits can be supplied instead.


## Follow-up ownership contracts

The host application/notebook calls `pn.extension('plotly')` and decides whether
optional notifications are enabled. Constructing/closing viewers changes neither
notification nor throttling policy; inline validation remains available.

`gui.param.trigger('SAVE')` and `gui.param.trigger('RESTORE')` invoke the same
owned commands as the camera buttons. SAVE uses accepted command/relayout state;
raw rejected transport snapshots are not authoritative.

Node/edge palette controls retain typed values behind display labels. They offer
the curated names and one current custom slot, not a growing palette library.
Loading a new custom palette replaces that slot. Public `gui.view()` Row append,
replace and removal of application children preserve the owned accessibility
service. Preserve the viewer's internal children when replacing application
content; `close()` is the lifecycle API. See the [follow-up results](viewer-followup-plan.md).


Committed public renderer style edits now synchronize their manual controls through
`gui.update()`. Numeric mixed/automatic inputs show a placeholder; entering a
number explicitly replaces the source uniformly. Data-driven color pickers are
read-only until **Use uniform node/edge/text color** is selected. Synchronization
does not execute callables, coerce per-entity data to scalar defaults, or publish
another figure. Controls describe base styles; active signal overrides remain
owned by Signal controls. Invalid pending edits do not replace the committed
projection. See [boundary remediation](viewer-boundary-plan.md).


## Numeric and lifecycle boundaries

Settled frontend camera interactions identify their view, command revision and
sequence, so a new drag can be accepted immediately after a command without
accepting an old/replayed snapshot. Legacy untagged relayout events retain their
compatibility guard. A standalone returned pane remains reusable when its caller
edits an enclosing layout; close removes only the owned plot/service, preserving
caller content. Closed renderer dictionaries do not alias mutable class defaults.

Settings explicitly convert supported NumPy scalar families to native finite JSON
values and reject unsupported/unrepresentable values with fielded errors. Arrow
patches validate their canonical float values and rendered sizes before commitment;
size combinations whose arithmetic cannot remain finite reject instead of exporting
nulls. Correct pending inputs and update to recover the previous valid display.
Camera coordinate/radius normalization validates finite candidates and uses scaled
norms for tiny/large float64 values. This does not promise WebGL rendering at every
float64 magnitude. See [boundary evidence and remaining gates](viewer-boundary-plan.md).


Opaque scalar literal colors share the renderer's CSS parser, including HSL and
percentage RGB. Alpha literals retain an RGB preview in a disabled picker and
require an explicit uniform replacement; scalar categorical strings remain data.
Control projection suppresses feedback only from the source widget being written.
External observers can queue semantic GUI/renderer/other-control updates through
the existing publication owner, which finishes projection before flushing them.


Generated curve/loop/tangent, arrow coordinate and locked scene-range arithmetic
must remain finite before figure commitment. Scaled norms preserve representable
large directions; unrepresentable derived geometry raises and retains the last
valid display/derived state. This is a backend arithmetic contract, not a promise
that browser/GPU rendering supports every float64 coordinate. Source/canonical
arrow inputs and ordinary sizing formulas retain their documented semantics.


Masked standalone signal samples are unsupported missing data and raise ValueError
before changing accepted signal state. Fully unmasked NumPy MaskedArray vectors
are treated as complete finite data and copied. Hidden masked storage never
participates in normalization; correct the sample vector and call update to
publish valid recovery.


Mounted controls keep accessible names synchronized with their current labels.
Literal validation decorations are separate status/error semantics. Raw Bokeh
sliders use live model titles; direct Bokeh edits in a notebook require Panel's
public pn.io.push_notebook utility, as for other direct model updates. Owned label,
model-title and active-tab subscriptions are released on retirement or disposal.


Named palette providers, names and `_r` reversal suffixes resolve without regard
to case (for example, `PLOTLY:VIRIDIS_R`). Explicit `reverse=True` toggles the
resolved direction. Synthetic reversal remains available for live registered maps
that have no separate reversed registry entry; canonical names and color-content
cache keys preserve palette reuse.


Weighted shortest paths normalize examined NumPy integer costs to exact Python integers without rewriting graph attributes. Named costs must be finite nonnegative reals (missing means one; named None rejects); callable None hides an edge. Nonrepresentable floating path lengths raise ValueError. Validation follows the single-source search and does not pre-scan unreachable components.


Owned signal literal editors delegate parsing/type conversion to Panel and retain caller labels independently of parser status decorations. Accessibility receives explicit literal-validation metadata; words such as `(invalid)` in labels never determine validity. Cleared/retired input semantics restore only attributes owned by the viewer, preserving later caller edits.


Nested control ownership follows list- or mapping-valued layout `objects` parameters, including FlexBox, GridBox, Accordion and GridSpec. Removal/replacement releases the viewer label/status subscriptions without waiting for an unrelated control edit; caller subscriptions are preserved.


Owned action buttons retain native keyboard focus across framework label/type rerenders. Their per-view render adapter restores only the same action when native focus falls to the document, preserves caller focus/hooks, reinstalls owned focus styling if the native root is cleared, and releases its hook on retirement/close. Primary and saved-success colors ship in the button model; no custom Tab navigation is introduced.

Native tab headers retain identity across child-only publications/remounts.
A per-root lifetime owns scoped adapters on the viewer's descendant/containing
Tabs; changed header metadata still uses native rendering. Temporary hiding keeps
containing bindings alive, while close releases them even when hidden. Shared
hosts retain other viewers' ownership. Caller callbacks/hooks and sibling tabs
remain untouched. Supported Panel versions own native child-update serialization,
including retained caller handles; the header adapter never wraps child updates.
Custom native views retain responsibility for their own update contract.
See [tab reliability and ownership](viewer-webkit-tab-reliability.md).


### Construction-time parent edits

Assemble caller contents before initial root construction whenever possible.
After a parent is mounted, direct Column/Row/Tabs/GridBox/GridSpec acquisition
supports an observer adding caller controls to the same primary parent while the
viewer builds. Reuse is limited to the staged public model and exact primary
parent; independent pending parents remain rejected. A failed Tabs acquisition
should be removed and readded to release its caller-owned tab cache before retry.

ReactiveHTML parents such as FlexBox do not implement Panel's native rerender
handshake. Reentrant acquisition there raises an explicit RuntimeError and rolls
back the viewer, even if the nested callback catches the first error. The caller's
Python contents are preserved. After that construction callback returns, retry
with parent.param.trigger('objects'), or remove/readd the failed item. Both caller
and viewer models then build normally. Do not retrigger inside the same callback.
Accordion's intermediate Cards are not qualified for construction-time parent
mutation: populate before construction or edit after it returns. Ordinary mounting
and subsequent controls/edits in all these containers remain supported. This limit
does not restrict normal GUI control edits after the view has mounted.


### Camera update backlog

Owned GUI camera controls mark absolute scalar camera snapshots as coalescible.
One unstarted contiguous camera segment retains one promise and a fixed-size field
map; later values overwrite matching fields and retain disjoint fields. An active
operation can finish. Native render boundaries, generic relayouts and Cartesian
viewport work preserve their order and separate segments. Retirement cancels the
pending snapshot. The last accepted state still reaches every shared live view.

Generic pane relayout commands remain ordered by default, including camera
commands. Opt-in payloads with nested objects, annotation operations, unknown keys
or nonfinite fields also retain generic ordering. Linked FigureWidget delivery
continues through Panel. This policy bounds obsolete viewer camera work; it does
not promise a bounded queue for an arbitrary ordered-command producer, a byte
memory budget or the full interaction-latency target.


### Frontend retirement failures

Viewport retirement stops new work separately from completing cleanup. It clears
all pending owned payloads, releases an active generation's viewport-setting
flag, attempts method/message restoration independently, then reports failures.
Native removal is attempted even when retirement fails; combined failures remain
observable. The exact disposer remains available while another stage needs retry.
A saved disposer retries incomplete stages without restoring over later owners;
fully completed retirement is idempotent. This internal retry contract does not
reopen a terminal public close() or promise to repair a failed native dependency
removal itself. Caller controls remain independent of viewer teardown.


Terminal native removal also clears Panel 1.11's rendered flag before purge, so
already queued style/resize callbacks return without calling Plotly on a purged
container. This flag is not changed by live adapter retirement/replacement. It is
a localized compatibility boundary: Panel's native remove does not invalidate
that guard. Remove the assignment only after an upstream native implementation
passes the same queued-style and cleanup-fault browser histories on both endpoints.
No resize method, global prototype or exception handler is replaced in production.
