# Active viewer plan

Current corrective work and remaining release gates are tracked in the [review remediation plan](viewer-remediation-plan.md).

The thirteen-step review implementation queue is complete locally; the
[release audit](viewer-release-audit.md) is the current readiness record, with
[API/migration](viewer-api.md), [controls](viewer-control-matrix.md), and
[settings](viewer-settings-inventory.md) inventories. Hosted quota, platform,
accessibility and performance/GPU limitations remain explicit release gates.
The [review follow-up plan](viewer-review-followup-plan.md) records each step.

## Historical implementation evidence

The earlier correctness plan/milestones below describe their dated snapshots;
they are not instructions to restart from an old commit or an alternate active
queue. Preserve the active `alg_graphs` package and public entry points.

Milestone 2 implements a shared color pipeline with ordered input values,
separate normalization, bounded immutable palette caching and one graph marker
trace. Its numerical, cache, GUI and settings tests pass; the notebook and live
browser check verify display behavior. See [milestone 2](viewer-milestone2.md)
for results and measured construction/payload tradeoffs.

Milestone 3a now provides [explicit nested update transactions](viewer-milestone3.md).
[Milestone 3b](viewer-milestone3b.md) now batches signal endpoints/stems and routes
signal assignments through the update transaction. The
[renderer camera reset](viewer-camera-refresh.md) is now fixed and checked in the
browser. [GUI update ownership](viewer-gui-updates.md) now consolidates partial
updates, signal rebuilds and pane publication. [Stable layer identities and subscription ownership](viewer-layers-subscriptions.md)
now protect partial updates and imperative callbacks. [Lifecycle disposal](viewer-lifecycle.md) now adds terminal, idempotent `close()`
APIs, final-view/session cleanup and collection checks.
[Reproducible performance and memory benchmarks](viewer-performance.md) now separate
Python stages, browser roundtrips and repeated close-cycle retention. The first
24-workload matrix and live 2D/3D notebook measurements are recorded. Browser p95
exceeds the provisional 100 ms target; optimization and broader operating-envelope
validation remain open alongside dependency/API compatibility gates.

The first [benchmark-driven update optimization](viewer-performance.md#update-optimization-array-payloads)
now removes repeated list validation with array payloads. Matched 10,000-node
edge-update p95 falls 54% in 2D and 59% in 3D; mounted GUI node-update p95 falls
76% and 81%. Browser gains are smaller and 3D p95 is mixed. CSS/grouping,
publication, frontend scheduling and the interaction target remain open.

The next [browser latency profile](viewer-performance.md#browser-latency-optimization-unchanged-nan-buffers)
found redundant NaN-separated geometry transfers. The local pane now preserves
equal float source buffers, with a zero-transfer regression budget and an opt-in
same-view Panel comparison. In that run, browser p95 improves 19% in 2D and 6% in
3D; most remaining 3D time precedes rendering. Narrower style publication and
kernel/comm scheduling are the next investigation, with the 100 ms target open.

[Guarded palette callbacks](viewer-performance.md#guarded-palette-callback-optimization)
now reuse numeric node traces for eligible GUI palette edits and avoid unchanged
camera/revision validation. Callback phase timing and a same-view full-rebuild
reference isolate the renderer work. Median 3D latency improves, while p95 remains
close to the reference. The complete pane snapshot protocol is retained; narrower
wire restyles require model/snapshot consistency evidence before implementation.
