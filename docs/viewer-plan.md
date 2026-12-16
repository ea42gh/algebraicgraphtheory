# Active viewer plan

The active queue is now the [review follow-up and quality plan](viewer-review-followup-plan.md)
for `ad98f9e`, with the [control ownership matrix](viewer-control-matrix.md).
The earlier correction/milestone records below remain historical evidence.


The active corrective queue is the [viewer correctness plan](viewer-correctness-plan.md),
covering the nine findings from the review of `056c2f4`. Functional acceptance
checks take priority over additional latency optimization. All nine corrections
are implemented and verified; the cross-cutting compatibility, accessibility
and performance release gates remain open.

Continue development from remote `current` at `47a006f`. This version already
contains `GraphVisualizationGUI`, cache helpers, dense rendering controls,
reciprocal/self-loop geometry and a refactored state machine. Preserve these
features while adding the next color/rendering milestone.

See the [quality roadmap](viewer-quality-roadmap.md) for the long-term lifecycle,
performance, compatibility and interaction requirements and their acceptance
criteria. The earlier plan and milestone-1 review on
`codex/viewer-baseline-review` apply to its older local snapshot.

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
