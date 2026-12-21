# Independent R132–R135 review

Reviewed runtime and shipped tests: `3c711ca4de3af2ebae929676d13ac6c0d37f5f30`,
branch `codex/viewer-r132-r135`, against baseline `effc844` and the
[ordered plan](viewer-r132-r135-plan.md). Scope includes the changed production
modules, their GUI/renderer cleanup callers, queue protocols, new reference tests,
browser fixtures, notebook, package/CI evidence and documented provider contracts.
This review changes documentation only; all diagnostics are ignored artifacts.

## Findings

### R136 — P2: overlapping camera fields can still resume out of order

`alg_graphs/alg_graphs/viewport.js:535–555` and `643–653`.
The new `current()` predicate checks sequence ownership for axis requests only.
Camera request tokens are checked once in `submit()`, before provider inspection.
The pending camera segment can be mutated in place by a nested newer request;
`queued === segment` remains true, so the stale outer call merges its older fields
on top of the newer fields.

Hold a native promise and enqueue camera `eye.x=5`, sequence 1. While submitting
`eye.x=7`, sequence 2, make `_plot_promise` or `_plot_scheduled` inspection
synchronously submit `eye.x=11`, sequence 3, from the same source. After release,
the actual native 3D camera ends at 7, including after an independent caller/server
round trip. The sequence-3 value was overwritten. Without successor reentry, 7
is correct. When the nested request changes only `center.z`, that disjoint field
survives alongside `eye.x=7`.

Eight expected-state Node probes produce two failures and six controls on both
the reviewed source and `effc844`. Actual Chromium/WebKit Plotly views reproduce
the same overlapping-field loss on both pinned stacks. These are controlled
synchronous provider accessors, not an ordinary slider-only reproduction. The
probe calls the real internal command path used by the viewport initializer;
it does not assert that the Python GUI parameter stored 11.

This is a remaining camera ordering contract gap, not a new regression in the
axis fix. R133 protects owned 2D axes and preserves ordinary camera bursts, but
its inspection/commit reasoning does not yet extend to camera field freshness.
Track camera receipt order before inspection and merge by the newest overlapping
field while retaining disjoint fields and generic command barriers. Simply
dropping every older camera payload would lose valid disjoint intent. Keep bounded
coalescing and rejection visibility; verify native camera geometry after settling.

### R137 — P3: one public close repeats a failed callback release three times

`alg_graphs/alg_graphs/lifecycle.py:281–284` and `334–339`; compare the per-journal
attempt guard at `132–164` and the once-per-pass intention in
`docs/viewer-lifecycle.md:344–348`.

For an exact Document callback-removal provider that persistently raises before
the physical removal, one public pane, renderer or GUI `close()` invokes that
same setter three times. The propagated group contains three leaves referring to
the same exception object. This occurs for ordinary errors and cancellation.
Root cleanup, the separate mount-release stage, and the callback-journal drain
can all enter the same callback obligation. Each journal's guard is local; it
does not provide one physical callback attempt across the enclosing pass.

After provider repair, public close removes the callback and correctly reports
completion. Foreign callbacks remain registered. After-effect controls invoke
the failing setter only once because retry observes absence. Thus this finding
concerns redundant attempts, cancellation handling and duplicate diagnostics;
it is not another orphan callback or a demonstrated normal-workflow resource leak.

Both stacks reproduce all three owner modes in the kernel. Native 2D/3D controls
reproduce three before-effect attempts versus one after-effect attempt in both
engines/stacks. An isolated replay of the old discard method attempts only once,
but also retains the original callback leak. Do not revert R132 to recover the
old attempt count. Retain exact callback ownership while sharing one physical
release attempt across an outer disposal pass, or explicitly define a different
retry policy. Preserve independent cleanup and retry unfinished work on the next
public call.

### R138 — P3: reference coverage stops before camera clocks and attempt counts

`alg_graphs/tests/viewport.test.cjs:1595–1640` and
`alg_graphs/tests/test_cleanup_retries.py:1009–1090,1241–1292`.
The new references are independent and useful within their declared finite
grammars. The queue reference models owned axis values, not overlapping camera
fields and their per-source command sequence. Release references observe terminal,
physical and acknowledged states at public-call boundaries, not how often the
same provider was invoked inside one call. Their passing states therefore cannot
detect R136 or R137.

Extend those two concrete boundaries with overlapping/disjoint camera controls,
provider-inspection reentry, command barriers, exact first-pass attempts and
repaired retry counts. Keep intermediate observations and prove desired-state
assertions fail on the reviewed source. This is a coverage/contract improvement,
not a third production defect or a claim that the existing bounded oracles are
incorrect. Define supported provider boundaries precisely instead of treating
arbitrary reentry at every private field as an unlimited support promise.

## Plan comparison

| Step | Implemented and verified | Remaining scope |
| --- | --- | --- |
| R132 | Exact callback retirement survives before/after errors, cancellation, registration rollback and late registration; public repair drains ownership | R137: redundant physical attempts inside one close |
| R133 | Intent checks after scheduler reads protect newer owned axes; exact segment capture and native-barrier ordering work | R136: overlapping camera values still lack the same freshness protection |
| R134 | Both GUI after-model stages resolve current methods on retry; replacement and same-callable repair work | No new defect established in the two changed method-resolution stages |
| R135 | Callback inventory, independent bounded references, native representatives and the recovery-fixture correction are present | R138: camera clocks and within-call attempt counts remain outside the reference grammar |

All four implementation commits appear in order: `e6314dd`, `179b3ca`, `ae23ab5`,
`3c711ca`, with canonical push and mirror evidence recorded by the implementation.
The recovery fixture's `close_child` rename removes Python local-name shadowing;
it preserves the real Close button and completed-child observer behavior. It is
a direct fixture correction, not an upstream compatibility workaround.

## Hacks and regression assessment

No new global production monkeypatch, dependency-floor change, forced browser
control, CI skip/xfail, timeout increase or relaxed error/shutdown predicate was
found in this change set. Notebook expected-fault checks retain error identities.
Temporary fault overrides are test-only. Root packaging remains authoritative and
installed source/wheel checks cover the shipped Python/JavaScript assets.

The callback journal is an owned resource ledger, not a successful-close flag.
Exact method resolution reuses the existing journal protocol. Axis snapshot
checks and native-barrier capture are local scheduling guards. Their remaining
boundary issues are described above; none establishes an upstream Plotly or
HoloViews defect.

Private Panel/Bokeh integration still depends on native view promise/scheduling
fields, model caches, Figure hooks and Python/JavaScript completion protocols.
Those dependencies are explicit and qualified at two pinned endpoints, but remain
maintenance debt. R137 also illustrates the cost of nested ownership stages with
separate pass scopes. Graph-array/color-map hot paths were not changed; no fresh
representative performance claim follows from this review.

The new probes establish conditional provider-contract gaps. Normal end-to-end
controls and current owned-axis regressions pass. No new ordinary keyboard,
pointer, signal-refresh or settings regression was established by the diagnostic
histories. Broader hosted qualification is tracked separately below.

## Fresh review evidence

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both local Linux containers use Bokeh 3.10.2.

| Fresh check | Result |
| --- | --- |
| Shipped JavaScript, Node 25.2.1 | 877 passed |
| Cleanup Python suite | 452 passed per endpoint |
| Notebook/template source checks | 61 per endpoint |
| Executed companion/lifecycle/signal notebooks | Three per endpoint |
| Native diagnostic histories | 16 per engine/endpoint; 64 executions |
| Native classification | 24 counterexample observations, 40 controls |
| Native lifecycle gates | 64 contexts closed; no unexpected frontend errors; four servers acknowledged zero connections |
| Callback attempt kernel histories | 12 per endpoint: six before-effect three-attempt cases, six after-effect one-attempt controls |
| Desired-state camera Node probes | Two failures, six controls on both reviewed and baseline source |

Diagnostic processes that assert the observed faulty outcome are counterexample
evidence, not passing correct-behavior regressions. Raw Node camera probes assert
the desired newest value and intentionally fail. Native camera geometry is checked
within 1e-6 to allow Plotly's normalization roundoff; the observed 7-versus-11
ordering error is far outside that tolerance. Kernel and browser checks remain
distinct, and no shipped assertion was changed for this review.

Ignored evidence lives under `build/quality/review-r132-r135-*`, scripts beginning
`review_r132_r135_`, and `build/executed/review-r132-r135`. Generated outputs are not
committed. The unrelated main checkout is untouched.

## Hosted follow-up

[Run 50702878098](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50702878098)
checks exactly `3c711ca`. Both compatibility jobs and camera-javascript succeeded;
logs confirm 2,484 Python cases, all notebook executions and fresh package checks
per endpoint, plus all 877 JavaScript cases on Node 22. Minimum Chromium and current
WebKit also succeeded with all 851 browser cases each. Current Chromium and
minimum WebKit remain active at the review checkpoint (2026-12-20, 20:25 Eastern /
2026-12-21, 01:25 UTC). This is five successful jobs and two pending conclusions,
not an all-green final-source hosted claim. Record their eventual exact outcomes
without replacing failed full jobs with targeted local reruns.

## Rating and improvement priorities

Same seven equally weighted engineering criteria: **31.3 / 7 = 4.47**, rounded to
**4.5/5**. This matches the implementation's rounded assessment and is above the
preceding independent 4.4 review. It is an engineering judgment, not certification.
The broader verification improves confidence while the conditional camera gap and
physical retry granularity remain real limits.

| Criterion | Stars / 5 | Basis |
| --- | --- | --- |
| Correctness | 4.7 | Owned axes and native barriers corrected; overlapping camera reentry remains |
| Ownership/recovery | 4.8 | Exact callback removal and current GUI provider recovery work; redundant attempts remain |
| Performance architecture | 4.0 | Existing hot paths preserved; representative latency/retained-heap/GPU budgets outstanding |
| Maintainability | 4.1 | Consistent method resolution helps; private integration and nested pass scopes remain complex |
| Test effectiveness | 4.6 | Strong dual-stack evidence and independent references; two meaningful grammar boundaries missing |
| Dependency compatibility | 4.7 | Final-source hosted endpoint compatibility and fresh packages pass; broader versions/platforms unqualified |
| Release confidence | 4.4 | Hosted compatibility, full minimum-Chromium/current-WebKit and matched local evidence; two browser jobs and external gates outstanding |

First address R136 without sacrificing disjoint camera merging or bounded queue
costs. Then give R137 one explicit physical retry scope and extend R138's
conformance inventory to both boundaries. Keep focused native witnesses rather
than expanding parameter products without new observations.

For the next rating improvement, complete exact-source hosted qualification,
replace private integration with supported upstream lifecycle/publication hooks
when available, and qualify advertised dependency combinations or narrow support.
Set representative 2D/3D p95 latency and retained-heap thresholds, then complete
native Windows/macOS focus, spoken screen-reader and physical GPU lifecycle
checks. The license remains the author's decision. These release gates should
accompany further provider tests; more test cases alone do not establish them.


The review document is committed locally while the two hosted jobs remain active.
Its publication is deferred so a same-branch documentation push cannot cancel
their final-source evidence. No production or shipped test changes were made.
