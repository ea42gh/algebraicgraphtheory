# Stable layers and subscription ownership

Renderer traces now carry `meta.alg_graphs = {owner, layer, slot}` and a matching
CSS-safe Plotly `uid` including the trace type. Each renderer owns a random namespace for its lifetime. Layer/slot
IDs survive partial updates, hide/show, and figure reconstruction in that renderer;
2D/3D trace types receive distinct UIDs so Plotly cannot reuse an incompatible
rendering module. Separate renderers cannot claim each other's layers. Slots describe rendering
batches, not permanent edge membership: regrouping styles can change their contents.
Display names remain unchanged and editable. Point `customdata` still contains
ordered node indices. Applications must preserve the reserved metadata/IDs on owned
traces. Untagged application traces are external, even with colliding names.

Replacement inspects current metadata, rather than saved indices or names, so
application reordering cannot invalidate ownership. The diagnostic registry also
uses metadata. This costs linear work in trace count, without scanning graph
points, copying position buffers, or adding palette mappings. Metadata adds a small
constant payload per trace; exact line batching still determines trace count.
No browser latency or memory budget has been established by this change.

2D annotations lack trace metadata/UID fields. Their reserved `templateitemname`
contains the renderer namespace, arrow layer and slot. `visible=True` explicitly
renders these template override entries without requiring a matching template.
Their existing `name` remains editable. Arrow refresh appends to retained external
annotations instead of replacing all annotations. The separate historical GUI
signal-bar trace is tagged `gui_signal`; renderer endpoints/stems use
`signal_nodes`/`signal_edges`. Full GUI layout/dimension/signal rebuilds still create
new figures and intentionally discard application overlays. Applications requiring
overlays across full rebuilds must reapply them after publication.

## Subscription contract

| Resource | Owner and removal |
| --- | --- |
| GUI signal watcher, widgets, buttons, renderer observers | Per-GUI `_subscriptions`; exact Param Watcher handles |
| Height/width Bokeh callbacks | Same ledger; `_OwnedBokeh` tracks Panel dispatch wrapper identity |
| Displayed pane relayout observer | Separate per-GUI `_pane_subscriptions` ledger |
| Param/Panel declared dependencies and internal widget links | Framework-managed; not removed by the imperative ledger |
| Frontend camera listeners | Existing camera view adapter; removed with that view |

`_install_watchers()` is idempotent. `_disconnect_watchers()` removes imperative
registrations in reverse order, preserves external observers, and can be called
again. Installation failure releases already installed handles and permits retry.
Reconnect reuses the same controls and pane while the viewer is open. These
helpers remain private; use the [public `close()` API](viewer-lifecycle.md) for
complete, terminal disposal.

Panel wraps raw Bokeh callbacks when mounting notebook comms. `_OwnedBokeh` keeps
an explicit weak identity index of its dispatch functions and wraps callbacks
registered after mounting with the current document/comm context. Cleanup unwraps
only indexed dispatch functions, stopping at the exact caller callback, including
its decorators. Disconnect compares the resulting callable by identity with the
owned handler, preserving external decorators of the same underlying function.
Copying wrapper metadata with `functools.wraps` does not transfer ownership. This uses Panel's private callback
wrapper hook and Bokeh callback registry; mounted regression/browser checks must
be repeated when upgrading Panel/Bokeh. A Bokeh pane's raw model remains tied to
its document; simultaneous mounting of that same model in multiple documents is
not a newly supported API. Slider value feedback no longer removes/re-adds a raw
handler: changing `value` cannot fire the read-only `value_throttled` property.

Renderer initialization now calls Param's initializer before entering event
suppression. Suppressing events on an uninitialized instance had leaked batching
state through class fallback storage, silently suppressing observers in later
renderers. A regression verifies event delivery across successive GUI instances.

## Verification

The [notebook](../notebooks/viewer_step5_layers_subscriptions.ipynb) checks renamed
layers, a colliding application overlay, stable IDs/node order, counted
publications and external callbacks during repeated reconnects. Unit regressions
cover 2D/3D reorder/rename/hide/show, foreign renderer overlays, arrow annotations,
repeated watcher installation, external observers, mounted Bokeh dispatch,
installation failure/retry and successive-instance Param event delivery.

[Lifecycle disposal](viewer-lifecycle.md) now implements full disposal, session
teardown and retention checks. Imperative callbacks weakly reference their owner
and become inert after close. The ledger retains their handlers until disconnected.
Future background tasks require cancellation; measured browser/memory budgets remain open.


Live Jupyter verification exercised repeated reconnects before and after mounting,
node size/color, edge width, arrow visibility/scale, height, dimension switches,
signal palette requests, and camera radius/save/restore. The colliding magenta
overlay survived partial edits and disappeared on a full rebuild as specified.
Signed bars rendered with a colorbar and survived reconnect/node edits; a dragged
3D camera was preserved. The final signal run counted one publication each for
loading bars, reconnect/edit, and each 2D/3D transition. No additional rendering
errors appeared during the corrected UID run; old console entries belonged to
the rejected colon-ID experiment and its teardown.

Browser checks caught two issues that numerical tests alone missed: notebook
Bokeh dispatch wrappers must retain removable identity, and Plotly UIDs must be
CSS-safe (colorbar selectors embed them). Regression tests now cover both
structural contracts. Core identity and duplicate-install regressions were also
run against the preceding commit and failed as expected.


Final validation: **561 Python tests pass on Windows and Linux** (13 additional
cases), **15 JavaScript camera tests pass**, and all **seven notebooks** execute
on both platforms. Source/wheel packaging succeeds. Source notebooks remain
cleared; executed copies and build artifacts are ignored. Existing Panel widget
and Python event-loop deprecation warnings remain. These local runs do not claim
remote CI or complete dependency-range compatibility.


## Selected edge and arrow updates

An edge-only update preserves excluded arrows exactly, including their color,
geometry and visibility. Hiding lines with `edges=True, arrows=False` intentionally
leaves existing arrows visible. Select `arrows=True` to apply current arrow/edge
visibility, inherited color or geometry. Ordinary GUI edge controls request
both layers; GUI layout and dimension changes rebuild the figure. Applications
using explicit selected-layer updates must include each affected layer. See
[correctness step 4](viewer-correctness-plan.md#step-4--completed-2026-12-15)
and its [verification notebook](../notebooks/viewer_correctness_edge_layers.ipynb).


[Callback ownership verification](../notebooks/viewer_correctness_callback_ownership.ipynb)
checks decorated property/event observers after repeated close, precise
subscription removal and a surviving independent viewer. See
[correctness step 5](viewer-correctness-plan.md#step-5--completed-2026-12-15).
