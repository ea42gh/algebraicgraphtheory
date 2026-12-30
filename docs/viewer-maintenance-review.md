# Independent review of the lifecycle maintenance pass

Reviewed exact head: **33edec538ee120b45db01f674fc82aac5356f34d**, with runtime/test/course implementation bab17bb. Compare the [maintenance plan](viewer-maintenance-plan.md), [implementation results](viewer-maintenance-results.md) and [ownership invariants](viewer-r172-r173-review.md#ownership-invariants-for-maintenance). This review changes documentation only; production, tests and notebooks remain unchanged.

## Findings

No production correctness or lifecycle regression was confirmed. The state simplification is justified. Two low-priority test-witness improvements remain; these are verification limitations, not reproduced runtime bugs.

### Native caller-frame survival is observed too late

In `tests/browser/test_controls.py:5686`, the maintenance probe disposes the owner before it queues the independent caller frame on line 5687. The counter therefore establishes that new caller scheduling works after close. It cannot establish that an already queued caller frame survives owned cancellation. The promoted Node test does cover a pre-existing independent frame, so the ownership property is not wholly untested.

The same post-cleanup pattern appears in adjacent R170/R172/R173 witnesses at lines 5479–5480, 5606–5607 and 5642. Some of those counters are legitimate recovery barriers; they should not be described as proof that pending caller work survives cleanup. Scope any follow-up across the witnesses that make that claim rather than fixing only the newest copy.

Queue a distinct unowned native frame before the owned cancellation/disposal operation. Await a separate native barrier afterward and assert that the pre-existing caller fires exactly once while owned pending/late work stays zero. Retain the post-close scheduling check where it has a separate recovery purpose. Use a sensitivity control that cancels the held caller; do not make a cancelled caller promise the sole barrier, which could hang instead of produce a precise assertion.

### The after-effect nested-observation case needs one earlier assertion

The new nested observation tests assert zero disconnects while the inner provider is executing (`slider_commits.test.cjs:453`) and check final cleanup. They do not assert the boundary immediately after the inner reconcile returns while the outer observation provider is still in flight (`:450`). That leaves the after-effect case less precise than its claim that every provider has returned before disconnection.

An isolated early-disconnect mutation changes the deferral checks to permit disconnect with one observation still in flight. The current before-effect case rejects it, but the after-effect case passes. Therefore the complete shipped suite already rejects this mutation; this is a gap in the individual after-effect witness, not evidence that the suite accepts the defect generally.

Adding `assert.equal(f.disconnects,0)` immediately after the nested reconcile returns makes both cases reject that mutation. Both tightened cases pass with the healthy implementation. These comparisons were run in isolated copies and do not modify shipped tests or production source. This is a small strengthening for a future test-only batch.

## Lifecycle state audit

The removed locals were genuine duplicates:

| State | Equivalence and retained behavior |
| --- | --- |
| disposed local → lifecycle.retired | Every previous write assigned both values together. The new record is internal per-view state, and all retirement reads use the same captured lifecycle object. The disposed Param and public close APIs remain unchanged. |
| closing local → lifecycle.closing | Both previous values bracketed the same terminal release scope and finally block. Reentrant terminal release and generation replacement retain the same gates. |
| observing counter → observingRoots.size | Same-root entry is guarded. Every observation adds its exact root before calling the provider and removes it in finally. There is no provider boundary between the former counter/set updates, so observable in-flight counts agree under the supported contract. |

Busy remains a depth count and ready remains a setup-commit flag. Binding acquisition/activation/retirement, frame acquisition/cancellation, observer uncertainty/reset and reconciliation serials remain separate. Those states should not be collapsed merely to reduce field count.

The lifecycle object remains a private controller record, not a public mutable extension API. The simplification does not add a supported route for callers to mutate phase fields. Saved callbacks and disposers capture their original record; replacing the view's current state does not retarget an old closure to a new generation.

Frame cancellation still retires first, fences only its exact ticket and clears the guard in finally. Success clears the current frame only if it still points to that ticket; failure retains owned retry state. Observation disconnection still waits for in-flight roots and retains attempted roots after provider failure. Independent release stages preserve and report errors. No callback namespace, root identity or scheduler failure contract is changed.

## Plan comparison

| Planned item | Review outcome |
| --- | --- |
| Promote all three probes and demonstrate sensitivity | Met: all three are in the existing shipped suite, with targeted isolated mutation controls. |
| Simplify only proven duplicate state | Met: three redundant scalars removed; distinct obligations retained. Source audit and paired bridge contract tests support the behavior-preserving claim. |
| Extend existing notebook/browser coverage | Substantially met: existing notebook extended and cleared, three native modes verified. Tighten pending-caller timing and the outer observation assertion as described above. |
| Both-stack qualification and publication | Local scope met and source-qualified. The new exact-head hosted matrix remains in progress at the recorded checkpoint. |
| Preserve floors, APIs, contracts and retired adapters | Met: no relevant changes or reintroduction found. |

## Hacks and remaining technical debt

No new framework override, global patch, registry, magic timeout, retried gesture or swallowed error was introduced. The zero-handle browser case translates a real native handle only inside its scoped test scheduler; it does not pretend the browser naturally allocated zero in that run. It is an appropriate controller contract test. The tests' cleanup fallback runs after the accepted snapshots and cannot turn a nonzero owned-work snapshot into a passing assertion.

Existing private view/child/shadow/noUi traversal, viewport/camera integration, tab wrappers/trusted factory compilation, Plotly source/layout/hook handling, binding teardown and widget compatibility remain adapter debt. Retired raw Bokeh size-dispatch/weak indexes, private displayed-widget lookup, redundant extraction copy and transport/GridBox patches remain deleted. No new Panel, Plotly or HoloViews defect is established. Deferred upstream candidates stay saved; no issue or PR is submitted.

Broad observation/view traversal still lacks representative cost budgets. The older rapid-camera timeout is unlocalized. Native Windows/macOS controls, spoken screen readers and physical GPU lifecycle remain separate qualification gates. State reduction alone establishes no measured latency or retained-memory improvement.

## Evidence and Actions checkpoint

[Actions 52808921276](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52808921276) targets exact 33edec5. The completed Node 22 job log confirms **1,068 passed**, zero failed/skipped. At the recorded checkpoint, both core jobs and all eight browser shards are still running, with no failed job reported; aggregate coverage awaits those jobs. No completed core/browser artifacts are available yet. Full hosted acceptance and artifact audit remain pending, separate from the successful predecessor.

Fresh local review checks pass all **1,068 shipped JavaScript tests** on Node 25.2.1. All **114 current bridge contract tests** also pass against the preceding 4e43096 script, demonstrating assertion parity across the refactor rather than claiming a new bug fix. Four recorded mutation controls were rerun: global cancellation guard, stale callback consumption and handle truthiness each fail one promoted test; premature observation disconnection fails both nested cases.

Additional isolated witness comparison: the one-observation-left disconnect mutation fails one existing case, fails both cases with the proposed earlier assertion, and both tightened cases pass healthy source. These are review probes, not committed acceptance tests or a production fix.

All 148 selected runtime/test/course/packaging/CI files match exact reviewed Git, the worktree and both containers after normalized text comparison. The implementation and qualification heads differ only in documentation. The previously recorded local 2,773 Python tests, 69 notebooks, 124 browser cases and package/wheel checks per stack remain correctly source-labelled baseline evidence; they were not relabelled as fresh full review runs. No changed runtime justifies repeating that identical full local matrix.

Generated logs and isolated copies stay ignored under build/quality/maintenance-review. The review does not modify production, tests, notebooks, dependency floors or APIs.

## Rating

**4.7/5 overall**, unchanged. Correctness 4.8, lifecycle/test confidence 4.7, maintainability 4.6, performance evidence 4.6 and compatibility qualification 4.7 average to 4.68, rounded to 4.7. The small test-witness gaps and pending hosted matrix limit confidence; no production defect warrants a larger downgrade. The maintainability improvement from the simplification is real and retained.

Improvement priorities are precise native ownership witnesses, measured observer/update p50/p95 and retained-memory budgets, a bounded investigation of the retained camera timeout, and supported public integration/deployed-platform evidence. More speculative state permutations or a general resource framework are not recommended by this review.

## Updated work estimate

The maintenance implementation is complete. There are **zero confirmed runtime fixes** and **two small test-witness improvements** from this review. Bundle the latter into one test-only change or the first profiling batch to avoid an extra full hosted workflow.

With the current prepared workspace and pinned environments, useful Codex planning budgets are:

| Local work | Codex session budget | Limit |
| --- | --- | --- |
| Tighten caller-frame and outer-observation witnesses | 20–40 minutes | Targeted regressions, sensitivity and both-stack notebook/browser verification; no runtime rewrite. |
| Matched profiling and performance/memory budget report | 45–90 minutes | Measure before choosing an optimization; representative workload/budget assumptions must be explicit. |
| One bounded measured optimization, if justified | 1–3 hours | Estimate again if the dominant cost requires a wider API/adapter change. |
| Retained camera timeout investigation | 60 minutes, capped | Seek a reproducible cause; re-estimate a fix after reproduction or record the blocker. |

This is roughly **3–6 hours of focused local Codex work across several sessions**, conditional on one bounded optimization being sufficient. Matched timing/allocation measurements must run without other heavy local work; concurrency is appropriate for independent validation, not competing timed benchmarks. Hosted CI runs and any newly discovered defects add time. These are session budgets, not a promised complete release schedule or a billing estimate. The observed 16-minute maintenance pass is not a scaling law for profiling/debugging.

Human engineer-day estimates in earlier reports remain historical planning context; the budgets above address work with Codex in the already prepared environment. Platform/AT/GPU checks require access and human interaction, and private adapter retirement depends on public API parity and upstream releases; those timelines remain separate and cannot be reliably bounded in local Codex hours.


## Witness timing follow-up

The [timing plan](viewer-witness-timing-plan.md) and [results](viewer-witness-timing-results.md) address the pre-existing caller-frame and outer-observation boundary findings. They also record the final predecessor Actions failure and the CSS-readiness correction. Earlier in-progress checkpoints above remain dated evidence. Production and packaging are unchanged by this follow-up.
