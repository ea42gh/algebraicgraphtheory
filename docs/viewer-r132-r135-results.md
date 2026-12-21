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


## R133 — owned queue commit

Owned axis requests now recheck current intent after detached payload capture and
each scheduler read. Coalescing/replacement use one exact segment snapshot; a
same-intent segment change is recaptured. Scheduling inspection precedes capture
of its native promise so a newly published native barrier is respected. No extra
acceptance token is introduced. Existing camera merge and native promise chains
remain intact.

On the preceding runtime, eight expected-state Node cases produced four failures
and four controls; the same new Chromium matrix also produced four failures and
four controls. Nine new JavaScript regressions cover successor/control reads,
single/shared roots and publication of a native barrier during scheduler
inspection. All 844 shipped JavaScript cases pass. Both stacks pass the 340
cleanup cases and 61 notebook/template source checks and execute all three
affected notebooks. The broader native matrix (new queue, owned capture and late
repair) passes 28 cases per engine/stack, 112 executions. The final scheduler
snapshot order is additionally verified with all eight new native cases per
engine/stack and fresh notebook execution. Strict error and acknowledged
zero-connection shutdown gates remain unchanged.

Evidence: `build/quality/r133*`, `build/executed/r133*`. These controlled scheduler
accessors exercise the supported finite provider contract; they are not a claim
of an ordinary pointer-only bug or an upstream Plotly/HoloViews defect.


## R134 — current GUI providers on retry

The two GUI after-model stages now use `CleanupRetries.add_method`, matching the
pane/renderer method-resolution policy. Public retry resolves a repaired mount or
accessibility provider and never requires private journal edits. Completed work
and terminal state are preserved.

The complete expected-state baseline matrix, using the exact pre-R134 constructor
in an isolated diagnostic process, produced 16 replacement failures and 16
same-callable repair controls. The regression harness catches unexpected recovery
cancellation before asserting, so a broken case cannot abort pytest prematurely.
Both endpoints pass all 372 cleanup cases, including all 32 new provider cases,
and all 61 source checks. Companion/lifecycle/signal notebooks execute on both.
Forty native cases per engine/stack pass (160 executions): 16 provider cases,
eight callback cases and 16 existing nested-close cases. All keep strict frontend,
backend and acknowledged zero-connection shutdown checks, with caller UI intact.
The provider matrix covers 2D/3D, both methods, before/after effects and ordinary
errors/cancellation; the kernel matrix also covers unmounted layouts and
same-callable repair.

Evidence: `build/quality/r134*`, `build/executed/r134`. Temporary provider overrides
are test-only. The shipped runtime change is method resolution for two journal
stages, without a new public API, global override or dependency change.
