# Milestone 3a: explicit update transactions

`GraphVisualization.transaction(refresh=False)` provides a synchronous per-instance
boundary for explicit `update()` requests. Nested requests union the node, edge,
arrow, signal and refresh flags. At the outer exit, `_apply_update` handles each
selected layer once and makes at most one explicit `refresh_display()` call.
Existing immediate `update()` behavior remains available outside a transaction.
An empty context does no work. Before initial construction, a queued `update()`
returns `None`; otherwise it returns the current, not-yet-updated figure.

```python
with viewer.transaction(refresh=True):
    viewer.node_cmap = "matplotlib:plasma"
    viewer.update(nodes=True, edges=False, arrows=False, signal=False)
    viewer.node_size = 30
    viewer.update(nodes=True, edges=False, arrows=False, signal=False)
```

Selected color inputs and sizes are resolved before any layer is changed. Invalid
color bounds therefore cannot partly apply a selected edge style. Validation can
change internal resolved-input caches; it does not roll back parameter assignments.
A failed context discards its pending requests and restores the enclosing context's
pending flags. Correct assignments and explicitly retry after an error.

This boundary does not promise rollback for arbitrary builder failures, thread
safety, scheduling/debouncing, or one browser transport message. Existing Panel
figure synchronization can emit its own notifications. GUI callbacks continue
their existing immediate paths; adopting one GUI update owner is a separate step.

The existing graph visualization test module adds cases for nested coalescing,
unioned flags, one explicit refresh, unchanged edge objects/camera/pane in 2D and
3D, abort/retry, caught inner failures, empty batches, validation before mutation,
and independent viewers. The [verification notebook](../notebooks/viewer_step3_updates.ipynb)
checks the same display and ownership contract interactively.

Remaining milestone 3 work: signal endpoint/stem batching with exact styles;
consistent layer identity independent of display names; consolidation of GUI
callback publication; a documented subscription/ownership table. Browser transport
counts and timing require their own instrumentation before stronger claims.


## Verification

All **507** library/course tests pass on Windows ARM64 and in the isolated Linux
container. The eight new regression cases also fail against the previous committed
renderer (171 existing graph-visualization cases pass in that comparison).
All four source notebooks and the template pass structural checks; the four
notebooks execute successfully on both platforms. Existing Panel deprecation
warnings remain.

The live Jupyter notebook ran all cells successfully in `Python (GSP colors)`.
After a camera drag, rerunning the nested-update cell retained the displayed 3D
orientation and rendered the updated palette/marker sizes. The validation/retry
cell reported its expected error and recovered. This is a manual smoke check;
browser transport and latency instrumentation remain planned.
