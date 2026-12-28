# Independent review of R152–R155

Reviewed head: **1f67dc0ece694c0cfcd6dde9ca7cccb84806ede1**. The four ordered
implementation commits are 80d991f (R152), 95a3d05 (R153), b97baf5 (R154) and
8abe0ff (R155). Compare the [plan](viewer-r152-r155-plan.md),
[implementation results](viewer-r152-r155-results.md) and
[retirement register](viewer-upstream-retirement.md).
This review changes documentation only; it does not implement the new findings.

## GitHub Actions and source qualification

The documentation-head [follow-up run 52388864521](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52388864521)
is still **in progress** at the final review check (2026-12-28, 21:40 UTC). Its JavaScript and current-stack compatibility jobs passed;
the minimum compatibility job and eight browser shards are running, with no
reported failed job. The downloaded current compatibility artifact independently
confirms 2,682 Python passes, 64 executed notebooks, exact source/wheel assets and
matching pinned versions, with zero failures/errors/skips. The dependent coverage gate has not completed. This is pending
qualification, not a completed green run.

The preceding [run 52336977021](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52336977021)
passed all twelve jobs for exact implementation head
**996e763739930fc5e561af31250317a0f8b1d1c0**. Its previously downloaded and audited
artifacts establish 2,682 Python passes and 64 executed notebooks per stack,
936 JavaScript passes, 3,896 browser passes across eight shards, complete disjoint
coverage receipts, matching installed/wheel assets and clean frontend/backend
shutdown. The 24 controlled camera bundles contain actual visible providers.
The Git diff from that source to reviewed head changes only the results document;
no executable code, tests, notebooks, pins or workflow changed. Preserve this
source distinction rather than substituting the preceding run for the pending run.

## Findings

There is no reproduced ordinary GUI control failure or demonstrated retained
production viewer in these probes. Two P2 findings concern verification
infrastructure; the two P3 findings concern a narrow callback restoration
boundary and diagnostic bounds. The passing suite does not cover these histories.

### R156 — P3: combined late acquisition and cross-pane cleanup misses exact restoration

[subscriptions.py](../alg_graphs/alg_graphs/subscriptions.py), lines 106–112 and
139–142, recognizes local dispatch functions only through the current pane's
WeakSet. This composes incompletely with the second pane's upstream root wrapper.

Reproduce using one Bokeh Slider and one Document, with two owned panes and
different Comms: mount A, register a direct callback through A.watch_change,
mount B, then clean A followed by B without disconnecting the callback first.
On Panel 1.12.0, the model retains A's local dispatch function instead of the
exact original callback. The same sequence restores the original callable on
Panel 1.11.0. A's cleanup cannot see its function underneath B's upstream wrapper;
B's later cleanup reveals that function but does not recognize it in B's local
identity set.

The returned explicit disconnector still removes the callback on both stacks.
This does not reproduce the already-fixed R153 physical-disconnect failure,
continued closed-GUI rendering, a retained document, or a strong pane leak.
The callback's pane reference is weak. It is an exact-restoration/composition gap
in the internal adapter's final-root behavior, not a newly advertised public
cross-document mounting guarantee. Existing R153 cases register before mounting
and disconnect before final cleanup; R152's late cases use one pane. Neither
combines the two features this way.

Add a combined late/direct/guarded, same/different-Comm, both-cleanup-orders
matrix. Assert the exact surviving caller and callback objects, notebook push
behavior while another root remains live, explicit physical disconnect, and
collection after final cleanup. Restore only proven owned inactive dispatch
layers; do not strip caller decorators or release another live pane's contexts.

### R157 — P2: camera diagnostic acquisition and release do not own partial failures

[camera_diagnostics.js](../tests/browser/camera_diagnostics.js), lines 25–27 and
57–64, connects before publishing the binding and sets disposed before releasing
any resource. One throwing signal.disconnect aborts the remaining signal and
slider releases. A later dispose returns immediately even after the provider is
repaired. A Node fault probe with two connected signals leaves **both handlers**
registered after the failed release and repaired retry.

Initialization has the related acquisition hole: if the second signal's connect
has an effect and then throws, attach never returns a witness and neither owned
handler is rolled back. The two-signal probe leaves both registered and no handle
available to the Python context manager. Its evaluate_handle call is outside the
try/finally in [test_controls.py](../tests/browser/test_controls.py), line 601.

The Python context manager does correctly preserve an existing primary failure,
attempt JSHandle disposal separately, and surface cleanup errors. Disposing that
handle is not disconnecting the JavaScript listeners, however. Current Python
fault tests mock that boundary; the JS test checks only successful double-dispose.
The gap is inside the shipped test observer itself. These are test-only retained
observers until context destruction, not a demonstrated production close leak.

Use prepared exact resource ownership during attachment, rollback on partial or
after-effect acquisition failure, independent cleanup attempts, and retryable
unfinished physical release. Keep logical retirement immediate. Preserve both
the original error and cleanup errors; never replace the camera failure with a
secondary diagnostic failure. Add JavaScript signal and slider before/after-effect
faults, mixed release failures and repaired retry, plus a browser failure/recovery
case that checks actual handler ownership rather than only handle disposal.

### R158 — P3: diagnostic error history is unbounded

[camera_diagnostics.js](../tests/browser/camera_diagnostics.js), lines 3 and 25,
caps events at 128 but appends errors without a limit. A model getter that throws
on repeated changes produces **200 stored errors** while only two initial events
remain. Repeated serialization/observation failures are precisely a situation in
which the diagnostic must remain bounded. Healthy event tests and the current
notebook's partial-evidence handling do not check this case.

Cap retained errors with an explicit dropped-error count, preserving total failure
visibility. Keep errors distinct from successful observations. Test repeated
failure, recovery, disposal and packet/notebook interpretation, including the
limit boundary. This is a count-bound issue; the current event-count limit is
not a byte-size or total browser-memory guarantee.

### R159 — P2: benchmark parity can pass when both paths discard all source columns

[serialization_benchmark.py](../alg_graphs/alg_graphs/serialization_benchmark.py),
lines 64–80, compares the two providers' returned keys and checks identities only
for keys that remain. Both paths use the same supported extraction provider.
There is no independent assertion that every expected source array/path was
actually emitted.

On both pinned stacks, wrap the native extraction provider, forward its recursive
arguments, then clear the returned column dictionary. Both 2D and 3D experiments
finish successfully and report wire_and_source_buffer_identity_equal=True despite
returning no extracted columns. Payload parity and unchanged original export
cannot expose this symmetric loss. The existing negative control detects copied
buffers, not missing buffers.

This does not establish that the real provider drops columns or invalidate the
recorded normal-provider timing samples. It weakens the benchmark's correctness
gate against future extraction regressions, allowing less work to be reported as
a valid performance improvement.

Build an independent per-trace/path expected-column inventory from the committed
figure and assert complete extraction, shape/dtype and exact buffer identity in
each path separately. Cover dropping one/all columns, nested and repeated-buffer
paths, and identity-preserving misrouting, as well as the existing copy fault.
Keep this validation outside timed regions, rerun matched samples after the guard
is added, and continue to limit claims to preparation rather than full rendering.

## Comparison with the implementation plan

| Step | Assessment | Remaining boundary |
| --- | --- | --- |
| R152 incremental acquisition | Implemented: current stack uses public hold around the new route; existing caller dispatch is not rebuilt; exception/cancellation rollback and real notebook pushes are tested | R156 combines late registration with another pane's wrapper; it does not reopen the original failed-acquisition bug |
| R153 cross-pane disconnect | Implemented: weak observed upstream identities resolve replacement wrappers; direct/guarded physical removal and collection tests pass | Final cleanup without a prior explicit disconnect needs the combined R156 history; arbitrary foreign wrappers and cross-document GUI mounts remain outside the stated contract |
| R154 camera evidence/order | Implemented: real unchanged 4.2 target, held-provider before/after histories, native/model/backend observations, primary failure preservation and notebook inspection | R157 partial diagnostic ownership and R158 error bounds; the original rare timeout is still unlocalized and is not claimed fixed |
| R155 matched benchmark | Implemented: installed CLI, isolated historical function, seeded paired timing, raw samples, tracing/viewer cleanup and scoped reporting | R159 independent extraction completeness; representative end-to-end latency and retained-memory budgets remain release work |

The step order, separate commits, cleared notebook, pinned endpoints and hosted
checks follow the plan. No skipped regression, new gesture retry, broadened
camera tolerance, promise-draining shortcut or restored production container copy
was found in this block. Green runs establish the observed histories, not proof
that an intermittent race has been eliminated.

## Hacks and compatibility debt

The remaining hacks are identifiable compatibility boundaries, not all defects:

- The size controls still subclass private Bokeh-pane lifecycle hooks and inspect
  Bokeh callback tables. The current path also reads Panel's root-owned wrapper
  ledger and dispatcher.callback. Feature detection of a private protocol is
  safer than an arbitrary version test but still requires endpoint qualification.
- The minimum-only legacy adapter snapshots/unwraps callback registries; the
  current path delegates upstream root lifetimes and keeps weak identities.
  R152's public hold avoids rewrapping callers. R153 does not import a private
  upstream dispatcher type or trust caller-copied wrapper metadata.
- Camera/viewport completion and native lifecycle code, tab-header wrappers and
  trusted factory compilation, accessibility reconciliation, NaN-aware source
  comparison and private widget/event-origin lookup remain active integration
  debt. These predate this block and have explicit retirement gates; this review
  does not establish a new regression in each one.
- Camera diagnostics inspect private browser view state only in tests. Provider
  gates are deliberate fault controls, not production behavior. The benchmark's
  historical recursion is an ordinary reference function, not a registered Pane
  subclass or runtime fallback; importing it preserves default Pane selection.

Prefer separately qualifying migration of the two raw size sliders to public
Panel widgets. For camera/viewport debt, pursue supported readiness, state,
completion and disposal APIs while retaining real gesture and caller-lifetime
checks. Keep the saved Panel candidates deferred. These new local findings are
not evidence of a Panel, Plotly, Param or HoloViews defect: no external PR is
justified without an independent current framework-only reproducer. HoloViews is
not the active rendering path. Do not file an upstream submission from this review.

## Review verification and limits

All 42 reviewed runtime/test/notebook files match the source used by both local
containers after portable newline normalization. Fresh checks on
Python 3.12.16/Panel 1.11.0/Param 2.1.0/Plotly 5.24.0 and
Python 3.15.3/Panel 1.12.0/Param 2.6.0/Plotly 7.3.0:

- **55 focused callback/benchmark Python tests per stack**, plus **seven camera
  evidence Python tests per stack**; no failures or skips. Three contributor
  navigation/status checks per stack also pass after updating the review link.
- **936 JavaScript tests**, no failures or skips. The smaller camera/viewport-only
  invocation also passed 859; that is an overlapping subset, not extra tests.
- The complete companion notebook executes on both actual core-only interpreters.
  The minimum check initially lacked its named kernelspec; installing that spec
  to point to the existing minimum core interpreter resolved the environment
  issue. No source, dependency or notebook workaround was added.
- **20 native cases per stack**, covering both dimensions and Chromium/WebKit:
  size geometry/close, original rapid camera/style interaction, held provider
  before/after effect and intentional failure evidence with healthy controls.
  All 40 frontend records close without errors, and each server acknowledges
  clean shutdown with connections=0. Existing third-party pyparsing/pytest fixture
  deprecation warnings remain visible; no skip or timeout change hides them.
- Ignored counterexample probes reproduce R156 only on current and R159 on both
  stacks. Node probes reproduce R157 and R158 against the actual diagnostic file.
  These are review probes, not newly committed regression tests or fixes.

Raw probes, acceptance JSON, browser receipts/logs and JS logs remain ignored
under build/quality/review-r152-r155/. The preceding hosted full-suite evidence
is reused for unchanged executable source, not represented as a fresh full-suite
run during this review. Fresh native checks are Linux aarch64/headless/software
rendering; hosted qualification is Ubuntu. Native Windows/macOS focus, spoken
screen readers and physical GPU behavior remain unverified release gates.

## Rating and improvement priorities

**4.6/5**, an assessment using seven equally weighted engineering criteria,
not an external certification. Runtime correctness 4.8, ownership/recovery 4.5,
performance evidence 4.0, maintainability 4.4, test quality 4.7,
qualified compatibility 4.9 and release confidence 4.7 total **32.0 / 7 = 4.57**.
The lower assessment than the implementation handoff's 4.7 reflects newly proven
edge cases and weaker-than-intended verification gates, not a failing full suite
or a newly observed ordinary camera regression.

First close R156–R159 with failing regressions, preserve real notebook/browser
checks on both endpoints, and qualify the resulting exact head in hosted CI.
Then retire the raw size-control adapter after public-widget parity, establish
representative 2D/3D input-to-paint p50/p95 and retained-memory budgets, and complete
target-platform/AT/GPU release checks. Keep failure evidence sufficient to locate
the original camera timeout before claiming a root cause or fix. Those concrete
results would justify movement toward 4.8–5; passing more copies of the same
healthy history alone would not.
