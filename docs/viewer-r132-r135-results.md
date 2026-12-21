# R132–R135 results

Ordered scope: [plan](viewer-r132-r135-plan.md); independent 4.4/5 baseline:
[review](viewer-r128-r131-review.md). Runtime baseline `effc844`.

## Hosted entry checkpoint

Follow-up [50694289331](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50694289331)
is for `effc844`. Both compatibility jobs (2,348 Python tests per endpoint, all
notebooks and fresh editable/isolated wheel smoke) and all 835 JavaScript checks
passed. Browser jobs were still running when local remediation started. Preserve
their eventual outcome before the first remediation push; intermediate local
checks are not a substitute for the full hosted matrix.

## R132 — exact callback retirement

Each mount keeps the exact Document/callback release until successful removal or
observed absence. Failed registration rollback and late registration after
reentrant disposal retain the same obligation, even without a live root entry.
Callback completion contributes to pane/parent acknowledgement. Foreign callbacks
are preserved. Original errors/cancellation remain visible; after-effect retry
observes absence rather than invoking a failed setter again.

The initial expected-state regression matrix on `effc844` produced six failures
and six after-effect controls. The final 24 new Python cases cover public pane,
renderer and GUI close, registration rollback and late registration, before/after
effects, ordinary errors and cancellation. Both pinned stacks pass all 340 cleanup
cases and all 61 notebook/template source checks. The new companion, lifecycle
and signal notebooks execute on each endpoint. Eight native 2D/3D cases pass in
each Chromium/WebKit/stack combination (32 executions) with strict frontend,
backend and acknowledged zero-connection shutdown checks. The unchanged camera
and viewport JavaScript suites pass all 758 cases.

The source notebooks are cleared. Raw logs/JUnit/executed copies remain ignored
under `build/quality/r132*` and `build/executed/r132-final`. Browser fault
instrumentation is test-only; no global production monkeypatch or dependency
bounds change was introduced.
