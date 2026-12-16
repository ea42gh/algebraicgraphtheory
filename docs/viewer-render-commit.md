# Figure construction and render commitment

The viewer now treats synchronous rendering as preparation followed by validated
commit. Public method signatures remain compatible. This boundary covers basic
construction/update, renderer signal/position preparation, GUI full/partial
updates, GUI transactions and settings loads, including nested loads.

## What is committed

`create_figure` builds a local Plotly Figure, validates base layers, annotations,
layout, locked ranges and config preparation, then installs it. GUI rebuilds
extend that same boundary through renderer signals, GUI bars and final GUI
layout. A first failed construction leaves `fig` absent/None, so refresh cannot
expose a half-built initial graph.

Partial updates stage selected layer replacements, annotations, palette patches
and layout edits. All new traces and the candidate layout are validated before
mutating the displayed figure. Unaffected trace objects/point arrays retain their
identity. The implementation never deep-copies the complete Figure on every
update. Full construction deliberately creates a new figure; partial success
retains the original figure object.

The shared render-state boundary in `render_commit.py` stages small color/input/
scale dictionaries, per-channel category histories and shallow cache/index state.
Coordinate arrays and immutable color snapshots are referenced rather than
copied. Failure restores the preceding geometry, derived arrow specification,
color snapshots/category slots, cache keys/tokens, registry and figure reference.
New category values in a failed candidate do not consume historical slots.
The layer registry is rebuilt after the final successful commit, including GUI
bars and renderer signal layers.

Standalone `modify_pos` also retains its last accepted geometry when later edge
style preparation fails. Its input position candidate is committed only on
success; public renderer Params are separate immediate inputs. The existing
position validation and standalone edge-width preparation contracts remain;
review step 9 still addresses duplicate full-build width work.

## Input assignment and recovery policy

| State | On a render/validation failure |
| --- | --- |
| Public Params and explicit figure-size arguments, including nested Plotly styles | Remain assigned; inspect and correct the offending input. |
| Accepted runtime signal values | Remain assigned; the last usable figure may still show the preceding signal until a successful update. |
| Settings input assignments and runtime-signal clearing | Keep their documented immediate policies; a failed nested style does not roll back every input. |
| Derived color/category/cache/geometry/arrow state and figure | Retain the last accepted render state. |
| New category-history installation during settings load | Becomes effective only with a successful outer render. |
| Explicit close/disposal | Takes precedence; rollback cannot revive a disposed viewer. |

A late failure leaves figure identity, serialized figure contents, layers and the
cached pane's current object usable. `refresh_display()` redisplays the last
figure; it does not silently retry invalid pending styles. Figure JSON export
likewise remains the last complete figure. Saving settings describes current
inputs and is not an export of the last rendered pixels. Fix the pending input
and call `update()`/`create_figure()` or `gui.update(rebuild=True)` to retry.

`transaction()` remains a synchronous batching API, not an input-undo API.
GUI transactions now keep renderer-derived preparation and publication inside
the outer commit boundary. Nested `load_settings()` cannot publish early. Body
exceptions and failures at outer flush retain the last complete display and
derived state. A successful outer flush publishes once. An empty transaction
does not publish. No new render watcher or subscription is introduced.

## Panel publication and scope

The owned linked standalone Panel pane sees one complete successful partial
update. Plotly add/delete/move/relayout/restyle/update message hooks are temporarily
suppressed only during the validated live edit, restored exactly in `finally`,
and the owned pane is notified after cache/registry commitment. Explicit refresh
requests suppress that automatic notification and refresh once afterward. GUI
panes retain their existing sole publication owner and `link_figure=False`.
This adds a localized private Plotly/Panel hook boundary; existing lifecycle and
JavaScript checks pass, but supported-version CI remains review step 10.

This is validation atomicity within one synchronous viewer. It does not undo
external effects inside user callables, provide thread isolation, undo transport
or callback failures after successful commit, or promise recovery from arbitrary
process/memory failure. Callables must not reenter/mutate the viewer during
preparation. Direct private helper calls and direct edits to live Plotly objects
are outside the public entry-point guarantee.

Preparation has costs: bounded category-history copies, metadata/cache snapshots,
validation of changed traces/layout, and transient old/new changed layers during
commit. Normal partial edits avoid copying unrelated point arrays. No measured
latency/memory improvement is claimed; later performance gates must include this
correctness boundary. Existing structural benchmark regressions still pass.

See the [verification notebook](../notebooks/viewer_review_step7_atomic_render.ipynb),
[GUI ownership contract](viewer-gui-updates.md) and [review plan](viewer-review-followup-plan.md).
