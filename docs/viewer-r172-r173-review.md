# Independent review of R172–R173

Reviewed exact head: **4e43096294ad671529190f46914291b6c1ee6908**, with runtime/test/course source 165436e. This review changes documentation only. Compare the [implementation plan](viewer-r172-r173-plan.md), [results](viewer-r172-r173-results.md), [native lifecycle contract](viewer-lifecycle.md#native-slider-scheduler-contract) and [adapter retirement register](viewer-upstream-retirement.md).

## Findings and plan comparison

**No new actionable correctness or lifecycle regression was confirmed. R172 and R173 are closed within their stated native scheduler contract.** No additional numbered remediation set is warranted by this review. Remaining improvement work is listed below separately from defects.

| Planned item | Review outcome | Evidence |
| --- | --- | --- |
| R172: fence only the ticket being cancelled | Met | cancelling is attached to the exact ticket, checked before the provider call and reset in finally. Reentry cannot cancel that ticket recursively. |
| R172: retain failure/recovery and newer-ticket ownership | Met | Provider errors remain reported and unfinished ownership remains retryable. Successful cancellation clears frame only if it still points to that ticket. Newer independent tickets are not blocked by a global guard. |
| R172: preserve callers, observation and terminal generations | Met | No callback namespace, observation protocol, acquisition phase or generation gate changes. Adjacent cleanup/remount/camera checks and the hosted matrix pass. |
| R173: define acquisition scope without adding machinery | Met | Native request returns its handle or fails without queuing work. Production changes are comments/documentation; tests pin existing recovery and safety behavior. |
| R173: distinguish logical safety from physical completion | Met | Unsupported effect-then-throw wrappers are clearly excluded from physical completion. Late callbacks cannot reconcile or consume a newer ticket. Unknown opaque handles are not guessed. |
| Ordered verification and publication | Met | cc90a54 precedes 165436e. Both steps have both-stack notebook/browser evidence. Final source qualification and one batch publication lead to exact-head hosted success. |

### Cancellation ownership

The new guard addresses the reproduced reentry gap with minimal state: one per-ticket flag rather than an installation-wide busy return. Retirement precedes cancellation, so a dequeued callback cannot resume owned reconciliation. Acquisition in progress defers physical cancellation until the provider returns a handle. The cancellation finally block clears the guard on success and failure, permitting explicit repair. Comparing ticket identity before clearing the current frame protects a newer ticket created during provider reentry.

The enclosing lifecycle busy/closing gates still prevent replacement installation while a prepared acquisition, reconciliation or terminal cleanup is in flight. Observer and callback cleanup remain independent stages; cancellation failure cannot skip their release. Saved callbacks and obsolete generation disposers retain their own ownership. Caller callbacks/frames remain outside that ownership.

Three fresh review-only positive probes passed: cancellation of a newer independent ticket while the older cancellation is still in flight; an old callback consumed during cancellation followed by provider failure and creation of a newer frame; and a zero-valued handle. The first deliberately exercises several distinct tickets and verifies one cancellation per ticket, preventing a global guard from appearing correct. The second verifies an old callback cannot clear its replacement after failure. The third guards against introducing a truthiness test for opaque handles. These complement the committed before/after-effect, recovery, caller and dequeued-old/new-ticket cases.

### Scheduler contract

The contract choice is appropriate for the actual production path, which uses native requestAnimationFrame/cancelAnimationFrame rather than a public pluggable scheduler API. R173 does not pretend to physically cancel work whose provider queued it and withheld its handle. This is a scope clarification with explicit out-of-contract safety tests, rather than a hidden fallback or a claim that the opaque-handle case was physically fixed.

Supported no-effect request failures propagate their original error, release the prepared ticket and permit later requests. Reentry during supported acquisition failure is covered through reconciliation, disposal and notification. The unsupported tests deliberately show a queued callback at close and only certify logical inertness. Source comments, lifecycle documentation, notebook inspection and results agree about that distinction. The private native complete check must not be presented as a general physical-acknowledgement API. Python close likewise remains a disposal request rather than a cross-language physical acknowledgement.

R173's positive tests are not described as failing-before-fix regressions: no production behavior was changed for that item. R172's eight sensitive cases do fail against the preceding script; its four notification controls remain positive. No test skip or unsupported-provider expectation conceals a known native regression.

## Remaining issues and hacks

No new framework override, global patch, registry, magic timeout, gesture retry or suppressed exception was introduced. R172 is application resource ownership logic. R173 is a documented boundary for the existing native API, not an upstream Panel/Plotly workaround.

Existing maintenance boundaries remain real:

- Private view/child/shadow/noUi traversal and Python widget model identities in the native release bridge.
- Private viewport methods/promise ordering and camera capture/inertia ownership.
- Tab-header wrappers and trusted factory compilation, including CSP qualification.
- Plotly source equality/layout/hook handling, private binding/model teardown and LiteralInput/null conversion compatibility.
- Application ARIA/keyboard/theme repair code where public widget behavior lacks parity.

Previously retired raw Bokeh size-dispatch subclasses, weak dispatch indexes, private displayed-widget lookup, redundant extraction copy and transport/GridBox patches remain deleted. This review establishes no new upstream library defect. Deferred Panel candidates remain saved; no upstream issue or PR is submitted. HoloViews is not the active rendering path.

The meaningful remaining risks are state-machine maintenance cost, broad observation/view traversal cost without representative budgets, the older unlocalized rapid-camera timeout and incomplete deployed-platform evidence. These are existing workstreams, not newly reproduced R172/R173 regressions. Green rapid-camera histories do not explain the retained intermittent timeout. Native Windows/macOS controls, spoken screen readers and physical GPU lifecycle remain unqualified by Linux software-rendered browser tests.

## Ownership invariants for maintenance

| Resource/phase | Invariant to preserve |
| --- | --- |
| Frame acquisition | Publish the ticket before requesting its handle; retire on close; release a returned late handle. |
| Frame delivery | Consume only the matching ticket; retired or replaced callbacks perform no reconciliation. |
| Frame cancellation | Fence only that ticket while the provider runs; clear the flag in finally; retain unfinished ownership on failure. |
| Installation replacement | Reuse a live owner; replace a retired owner only after every owned resource is released and no phase is in flight. |
| Callback binding | Prepare before registration, activate only after all registrations commit, retire before release, remove only the owned namespace. |
| Observation | Distinguish attempted and confirmed roots; disconnect late effects after close/reset; retain retry ownership and independent release on error. |
| Discovery | An incomplete inventory cannot retire unvisited live bindings; a superseded inventory cannot confirm stale roots. |
| Completion | Apply only within supported provider contracts; distinguish logical retirement, handle release and cross-language physical acknowledgement. |

This audit/table covers the documentation part of the planned invariant work. Any code simplification should demonstrate fewer independent states or clearer transitions while preserving these invariants and focused tests. Splitting a small state machine into a generic resource framework is not a goal. Promote the three compact review probes into the existing suite during maintenance if useful; they do not justify another urgent fix cycle.

## Exact-source hosted and local evidence

[Actions 52785828250](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52785828250) passes **all twelve jobs at exact 4e43096**. The completed artifacts and job log were independently inspected:

- Both core lanes pass 2,773 Python tests with zero failures/errors/skips; 69 exact-source notebooks execute with every nonempty code cell run and no error outputs.
- Minimum/current Python and runtime versions match their pinned constraints; core environments lack optional browser extras. Source and isolated-wheel smoke pass 2D/3D with one GUI publication each.
- All 35 Python/JavaScript wheel assets and the 4,611-byte README equal exact Git source.
- Hosted Node 22 logs show 1,063 passed JavaScript tests, zero failed/skipped.
- All eight browser shards pass 554 cases each: **4,432 actual executions**, zero failures/errors/skips, 4,432 closed/error-free frontend receipts and clean acknowledged connections=0 backend shutdown.
- Independent and embedded coverage receipts match exact source and actual JUnit identities. All four 1,108-case lanes have disjoint/full 554/554 coverage. Independent recomputation equals the hosted aggregate summary.

Fresh local review checks pass all **1,063 shipped JavaScript tests** on Node 25.2.1 plus the three separate positive review probes. All 148 selected committed runtime/test/course/CI files match exact Git, the worktree and both containers. Review probes do not alter production/container source. The prior local 88 browser executions per stack and 32-packet companion inspections remain correctly source-labelled baseline evidence, not newly rerun review executions. Hosted execution provides the fresh full notebook/browser matrix for this exact source; repeating that unchanged matrix locally is unnecessary.

Generated downloads, reports and probes stay ignored under build/quality/r172-r173-review. The review does not modify runtime, tests, notebooks, dependency floors or public APIs.

## Rating and updated remaining estimate

**4.7/5**, unchanged. Correctness 4.8, lifecycle/failure handling 4.8, maintainability 4.5, performance evidence 4.6 and compatibility qualification 4.8 average to 4.7. Exact-head hosted acceptance is now complete. A higher overall score still depends on public integration paths, measurable representative performance/memory and deployed-platform qualification, rather than additional synthetic fault permutations.

No corrective code work remains for R172/R173, and this review adds no new blocking fix. For one engineer familiar with the code and working environments:

| Remaining focused work | Updated effort | Deliverable/stop condition |
| --- | --- | --- |
| Maintenance and selected coverage | 0.5–1 engineer day | Use the invariants recorded here; promote useful probes and simplify only where state/duplication is actually reduced. |
| Matched performance and memory work | 2–3 days | Measure observer/update p50/p95 and retained-memory behavior; set representative budgets and optimize measured dominant work. No speculative observer rewrite. |
| Retained camera timeout investigation | 1 day, capped | Seek a reproducible cause using existing diagnostics; estimate a fix after reproduction, or record the unresolved blocker and evidence. |

The focused local estimate is **3.5–5 engineer days, approximately 4–5 working days**, narrowed from 4–6 because the immediate fixes and exact-head CI audit are finished and this review records the invariant audit. This is an effort estimate, not a calendar promise or measured tool runtime. Newly reproduced performance/camera defects require re-estimation.

Native platform/AT/GPU qualification remains a separate **1–3 days with access**. Public adapter retirement remains a separate **2–6 engineer-week order-of-magnitude program**, dependent on supported API parity and uncertain upstream agreement/release waits. It is not a prerequisite for resolving the now-closed scheduler findings. Keep those upstream candidates deferred until the focused local work or release requirements make them worthwhile.

Proceed with a short maintenance pass, then measured performance/memory work and the capped camera investigation. Preserve the single-source, parallel-stack, scoped-local-check and one-batch-publication workflow. Further broad rewrite/review cycles should be driven by a reproduced defect, a measured bottleneck or a concrete release gate.


## Subsequent maintenance pass

The three probes are promoted to shipped regressions, and proven duplicate lifecycle state is removed in the [maintenance plan](viewer-maintenance-plan.md) and [results](viewer-maintenance-results.md). The earlier review and 4.7 assessment above remain dated evidence for 4e43096; maintenance qualification is recorded separately.
