# GUI update ownership

GUI control callbacks now request layers through `_request_gui_update`.
`_flush_gui_updates` is the synchronous, per-instance owner: it chooses one
renderer update for unioned layer flags, or one full build when required, then
calls `_publish_figure` once. Node/edge/arrow refresh methods remain compatibility
wrappers. Signal parameters have one watcher route. Reading `view()` returns a
stable layout and performs no render work.

```python
with gui.transaction():
    gui._node_size_widget.value = 24
    gui._edge_width_widget.value = 3

# Custom renderer edits also have an explicit GUI-owned entry point.
gui.vis.node_size = 30
gui.update(nodes=True, edges=False, arrows=False, signal=False)
```

Nested transactions merge requests. Full rebuilds dominate partial flags and
delegate fresh size/width cache preparation to renderer construction. Assignments are immediate;
exceptions discard queued requests without rolling back parameters. Invalid
selected color inputs propagate their validation error before publication, and
owner guards are reset so corrected work can proceed. Transactions are synchronous
batching boundaries, not thread-safety, rollback or asynchronous scheduling APIs.
Use `gui.update(rebuild=True)` to retry GUI-level signal/layout preparation after
an aborted batch; selected layer flags suffice for custom renderer style edits.

The GUI's camera-preserving pane uses `link_figure=False`: mutations in renderer
helpers cannot implicitly publish intermediate figures. Only the GUI publisher
assigns/triggers the displayed object. It also owns configuration, size and border
updates. Numeric feedback suppresses GUI callbacks while still synchronizing
rounded values to widgets. Settings load now publishes once synchronously, without
figure cloning or delayed repeat flushes. Layout changes have one dependency route.

Explicit camera controls retain a lightweight relayout path. The pane adapter
sends relayout messages for unlinked figures; an explicit camera revision prevents
a retained drag snapshot from overriding a requested camera change. Style edits
reuse the same revision, preserving the frontend drag even when Python relayout
notifications are absent. Existing GUI camera normalization and save/restore
semantics remain in place.

Ownership does not imply a single transport packet or browser frame: one complete
publication can update several Bokeh properties. Signal preparation still uses a
full rebuild, and the historical GUI signal-bar helper remains separate from the
renderer signal batches. [Stable layer identities and imperative subscription ownership](viewer-layers-subscriptions.md)
now follow this milestone. Full lifecycle teardown and
measured browser/memory budgets remain on the roadmap.

The [verification notebook](../notebooks/viewer_step4_gui_updates.ipynb) includes
counted publications, nested style edits, signal/settings/size checks and the live
Nodes, Edges, Signal, Camera and dimension controls. Regression tests cover the
same routes, failure/retry, view identity, independent viewers, numeric feedback,
unchanged layers/camera and explicit camera delivery without figure publication.


## Verification

The new regressions add 23 cases, including all numeric feedback controls. Final
checks include the complete Python suite on Windows and Linux, the JavaScript
camera suite, course notebook execution and source/wheel packaging.

The live notebook's counter advanced once for rounded node-size and edge-width
edits, node color/palette, arrow visibility, signal bars/colorization, grouped
styles, dimension switches and layout selection. Camera radius changed through
relayout without increasing that counter. A dragged camera survived node, edge
and signal changes; the selected tab and pane stayed in place. Explicit camera
changes remained effective on subsequent style edits. Settings and size checks
also execute in the notebook. These are manual integration observations, not
browser latency or single-network-packet guarantees.


Final validation: **548 Python tests pass on Windows and Linux**, **15 camera
JavaScript tests pass**, and all six notebooks execute on both platforms. A
comparison with the preceding commit reproduced two publications for a signal
change followed by reading the view; the new owner produces one.

One final run exposed an existing unseeded diameter-test fixture that occasionally
created a disconnected graph. The fixture now uses a fixed seed and asserts its
connected precondition; graph algorithms were unchanged. Existing Panel widget
deprecation warnings remain.

| Responsibility | Owner |
| --- | --- |
| Widget intent and normalized feedback | GUI control handlers |
| Queued layers, nested transactions and rebuild selection | `_flush_gui_updates` |
| Numerical values, geometry and selected layers | `GraphVisualization` |
| Complete displayed figure, config, size and border | `_publish_figure` |
| Explicit camera transport, including deferred requests | GUI camera path and pane relayout adapter |
| Frontend drag snapshot and event listener cleanup | Camera-preserving plot view |
| Stable control/pane layout | Cached `view()` result |

The following [ownership milestone](viewer-layers-subscriptions.md) now records
and disconnects imperative subscriptions. [Lifecycle disposal](viewer-lifecycle.md)
now adds a terminal `close()` API using those ownership boundaries.


## Reversible GUI signal styling

Signal color/width preparation now installs private effective overrides on the
renderer. Its public style Params remain base inputs, so settings and ordinary
style controls do not capture or overwrite signal presentation. Base edits made
while a signal override is enabled become visible when that override is disabled
or the signal is removed. Node/edge color and edge width switches are independent.
Active signals are validated before replacing the current display. See
[correctness step 2](viewer-correctness-plan.md#step-2--completed-2026-12-15)
and its [verification notebook](../notebooks/viewer_correctness_signal_styles.ipynb).


Renderer construction now owns full color/size/width/arrow preparation; GUI full
builds no longer call private size/width setters as a workaround. See
[correctness step 6](viewer-correctness-plan.md#step-6--completed-2026-12-15)
and the [basic-renderer verification notebook](../notebooks/viewer_correctness_construction.ipynb).


## Derived node signal geometry

`node_signal_height` displaces nodes along y in 2D and z in 3D, without an
implicit dimension switch. Displacement is
`node_signal_height_scale * signal / max(abs(signal))`; all-zero signals produce
zero displacement. Height is independent of colorization and bar visibility.
The scale is the maximum absolute displacement in layout units.

The GUI's `pos` remains the base layout. Signal preparation derives renderer
positions once, so nodes, edges and arrows use the same geometry. Disabling
height or node signals, or removing signal data, restores the latest base
positions. When height and bars are enabled together, bars connect the base
layout to the elevated nodes. With height off, bars keep their existing
unit-normalized independent height. Raw signal values remain in hover text.

The existing full-update owner handles height/scale changes and publishes once.
Base/tip arrays are shared during preparation; six cached bar bounds keep locked
3D scenes inclusive during partial style updates. The presentation snapshot
owns these bounds and disposes them through the existing close path. See
[correctness step 7](viewer-correctness-plan.md#step-7--completed-2026-12-15)
and the [elevation verification notebook](../notebooks/viewer_correctness_elevation.ipynb).


## Dimension transition ownership

Assigning `force_3d`, using `param.update`, clicking either dimension button and
loading settings share one dimension preparation path. Its GUI transaction
converts base positions, applies dimension-specific arrow defaults and updates
camera/symbol/selection controls before one full publication. Lifting appends
z=0; projection discards z. Signal elevation is then derived from that base
layout. Ordinary transitions retain the signal object and adopted camera;
settings explicitly restore their saved camera and clear runtime signals.
A same-value Param assignment does not rebuild. The lifecycle-owned dimension
subscription is removed by `close()`.

See [correctness step 8](viewer-correctness-plan.md#step-8--completed-2026-12-15)
and the [dimension notebook](../notebooks/viewer_correctness_dimensions.ipynb).


## Category-history settings

Schema 2 settings preserve ordered category slots per renderer channel, including
categories absent from the current input. Save snapshots categorical values in
entity order without mutating runtime registries. Load validates history and
palette compatibility before installing replacement registries and publishing
through the existing owner. Schema 1/versionless files migrate in current entity
order. Normal updates do not serialize or fingerprint colors. See the
[settings guide](viewer-settings.md) and
[category-settings notebook](../notebooks/viewer_correctness_category_settings.ipynb).


## Exposed renderer controls

Dense and renderer endpoint/stem widgets now have an explicit dependency map
into the existing GUI owner. They also respond to direct Param edits through
that same map. Other custom renderer edits keep their explicit `gui.update`
contract. Multi-Param events and nested GUI transactions still publish once.
See the [control matrix](viewer-control-matrix.md) for all 15 declared routes.

`show_signal=False` and Dense mode with `dense_graph_hide_signal=True` hide GUI
signal-derived node/edge color, width, elevation and bars, plus renderer
endpoints/stems. The base graph is restored; runtime data is retained for showing
again. Endpoint/stem controls apply to renderer signal data, while GUI bar
controls retain their separate style API. Full GUI rebuilds restore active
renderer signal layers after lazy basic construction. Loading settings explicitly
clears both runtime signal stores before rebuilding.

Dense edge stride now selects the same edge indices for 2D annotations and 3D
cones as for edge lines. Layer-specific updates preserve unrelated traces and
camera intent. The owned subscriptions disconnect on close. See
[review step 1](viewer-review-followup-plan.md#step-1--completed-2026-12-15) and
its [verification notebook](../notebooks/viewer_review_step1_controls.ipynb).
The other review corrections and quality gates remain planned.


## Node signal presets

The generic signal mode/palette Params now act as node-only compatibility
presets. A single guarded signal watcher normalizes them into node colorization,
bar and palette fields before requesting the existing GUI owner. Specific fields
explicitly present in one notification batch win even when unchanged; sequential
edits apply in order. Constructors and settings use that same precedence. Loaded
preset/specific widgets are synchronized, while custom combinations remain valid.
When effective specific state is unchanged, generic edits skip publication and
palette resolution. The subscription's changed-only override is local to this
signal watcher; lifecycle disposal remains owned. See the
[preset contract](viewer-signal-presets.md) and
[verification notebook](../notebooks/viewer_review_step2_signal_presets.ipynb).


## Settings ownership and conversions

An explicit [field inventory](viewer-settings-inventory.md) now drives save and
load together, including Dense controls, renderer signal styles and visibility,
interaction configuration and the registered layout choice. Typed conversions
and category history validate before runtime signal clearing. Loading updates
existing displayed Param widgets under the GUI load guard, preserves positions
when restoring a layout name, and publishes once. It does not construct extra
linked widgets or grow their callback ledger. See the
[settings notebook](../notebooks/viewer_review_step3_settings.ipynb) and
[step 3 evidence](viewer-review-followup-plan.md#step-3--completed-2026-12-16).

Arrow settings export the complete effective specification; import normalizes
legacy partial patches against defaults independently of receiver history.
An absent arrow field retains receiver choices. Runtime patch semantics remain
cumulative. See the [arrow settings contract](viewer-settings.md#cumulative-arrow-settings)
and [arrow notebook](../notebooks/viewer_review_step4_arrow_settings.ipynb).


## Explicit GUI signal domains

The existing signal watcher now honors `signal_target` (`auto`, `node`, `edge`)
and exposes it as Signal domain. A shared pure resolver validates complete
payloads and canonicalizes reversed undirected keys before presentation gates.
`show_signal` rejects bad candidates before assignment; direct runtime mutations
are checked again at refresh. Directed reciprocals and tuple node identities
remain distinct. Domain and payload changes can share one GUI transaction;
channel enables and the renderer endpoint/stem API remain independent. See the
[domain contract](viewer-signal-domains.md) and
[verification notebook](../notebooks/viewer_review_step5_signal_domains.ipynb).


## Finite positions and empty dimension intent

Shared coordinate validation now runs before GUI coercion/layout assignment and
before renderer position/geometry commit. Valid uniform 2D/3D inputs are copied;
invalid z values cannot disappear during projection. Full GUI builds pass
explicit dimension metadata, including empty graphs. Empty views stay blank,
and `force_3d`, renderer dimension, camera availability, box selection and symbol
controls agree. A failed layout preserves active positions; a failed dimensional
candidate restores the previous dimension selection. Direct `gui.pos` assignment
is checked on full refresh and can recover through valid data or Reset layout.
See the [position contract](viewer-positions.md) and
[verification notebook](../notebooks/viewer_review_step6_positions.ipynb).


## Atomic render and publication boundary

Full construction builds a candidate Figure through base layers, renderer
signals, GUI bars and final layout. Partial updates stage changed layers/layout
while retaining unrelated trace objects and arrays. Derived geometry, color/
category histories, cache state and the layer registry commit only after valid
rendering. GUI transactions and nested settings loads publish after their outer
commit; failures publish nothing and keep the last complete pane object. Param
and accepted runtime input assignments remain immediate and require correction
before retry. See the [render commit contract](viewer-render-commit.md) and
[verification notebook](../notebooks/viewer_review_step7_atomic_render.ipynb).


## Literal signal-bar legends

Constant-color GUI bars explicitly disable continuous scales and omit palette/
colorbar metadata. Numeric graph-node scales remain independent. Signed geometry,
gaps and raw hover are preserved. See the [legend contract](viewer-bar-legends.md)
and [verification notebook](../notebooks/viewer_review_step8_bar_legends.ipynb).
