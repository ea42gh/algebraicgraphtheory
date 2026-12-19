# Independent review of R101-R104 and private Panel overrides

Reviewed source: 67bbd94, implementation through ca843ad, against the
[R101-R104 plan](viewer-r101-r104-plan.md) and baseline 11be749. Production code
is unchanged by this review. Original counterexamples are corrected, but three
additional P2 gaps remain in the viewport/native side of the lifecycle boundary.
No P0/P1 defect was established. Conditional interposition faults below are not
claims that ordinary gestures always fail.

## Findings

### R105 - P2: native viewport publication is outside ownership and cancellation

Location: alg_graphs/alg_graphs/viewport.js:143-154, especially :152, plus the
entry-only _updateViewportProperty guard at :20-37. Panel's native
_updateSetViewportFunction/_setViewport implementation supplies the other writer
of _settingViewport.

R102 recognizes the exact detached value published by the owned adapter. Native
Plotly-origin publication leaves publishing=null, so the same update method still
rejects every request while the native _settingViewport flag is true. A normal
synchronous viewport observer that clamps or redirects a range can therefore
submit distinct accepted intent which this view never queues.

Actual Plotly.relayout to [1,3], followed by a synchronous model observer requesting
[7,9], leaves model [7,9] and display [1,3] after the accepted chain settles on both
engines/stacks. There is no provider fault, replacement or recovery shim in that
counterexample. The new R102 tests publish through the owned adapter instead of
this native publisher, so they pass while this case fails.

A second native-publication probe exposes missing exception safety in that same
phase. Panel sets the flag true, assigns model.viewport, then sets it false without
a finally block. An observer error escapes exactly as thrown, but leaves the flag
true. Disconnecting the failed observer and submitting a later range still does
not recover the view: the owned update method suppresses it because publishing
is null. Both engines/stacks retain flag=true, model [7,9], display [1,3]. Errors
are caught by the diagnostic caller to inspect recovery, not globally suppressed.

A third probe covers the delayed policy. Two real Plotly relayouts create a
native throttled viewport callback. Releasing that callback after public close,
while observing timer cancellation, changes the old model from [1,3] to [7,9]
with destroyed=true and abort_signal.aborted=true. It publishes once after close
in all four endpoint/engine jobs. The pending timer also retains its old view
until completion. This is a later native publication, not a new pending-array
drain or an already-issued Plotly operation finishing.

The native exception-safety and uncancelled publisher behavior originate in
Panel; the integration currently inherits them without a complete native-
publication ownership/cancellation protocol. Handle
native and owned publication explicitly, preserve exact error observability,
restore only the flag state owned by the finishing writer, and accept distinct
newer intent. Cover mouseup/continuous/throttled policies, observer failure,
nested intent and replacement; a blanket reset or broader echo suppression would
risk another ownership regression.

### R106 - P2: viewport cleanup remains reentrant and can exhaust the stack

Location: alg_graphs/alg_graphs/viewport.js:173-202, particularly :189-190.

The viewport disposer still checks only cleanupComplete. While restoring an owned
method, a caller setter can reenter that disposer before the assignment/stage
returns. It recursively tries the same assignment. R104's camera cleanup-attempt
scope is absent from this second replaceable adapter.

An uncapped native setter-interposition probe produces hundreds of recursive
restorations in Chromium and thousands in WebKit, ending in RangeError or an
AggregateError containing RangeErrors. It reproduces in both 2D and 3D on both
stacks. Restoring the provider descriptor and retrying cleans up and permits a
fresh adapter. The shipped-source probe uses a small recursion cap to keep the
diagnostic bounded; the native probes inject no cap.

This requires synchronous cleanup interposition; an ordinary plain native method
assignment does not itself reenter. It is a remaining parallel-protocol gap, not
a regression in the corrected camera disposer. Give viewport cleanup explicit
in-progress attempt ownership with later retry, independent stages, exact error
reporting and later-owner preservation. Prefer shared adapter lifetime machinery
to a second, partially different copy of the camera protocol.

### R107 - P2: viewport/native override installation is not transactional

Location: alg_graphs/alg_graphs/viewport.js:213-216; related native guard setup at
:18-43 before its helper is published at :50.

The viewport installer changes _updateViewportFromProperty and remove before
publishing its disposer. If remove assignment fails before its effect, the first
method remains active without a cleanup handle. Framework disposed=true cannot
retire it. A later successful installation captures that orphan as original_update,
and its subsequent cleanup restores the orphan rather than the native method.

A one-shot native remove-setter failure reproduces an unowned relayout after
framework adapter retirement, and another after successful retry plus retirement,
on both engines/stacks. The typed original failure is observable, helper is absent
and the orphan method identity is restored. This is live-adapter retirement,
not a claim that an already-destroyed native view always dispatches work. Actual
terminal close still retires the native view and the independent caller survives.

A separate shipped-source probe finds the same acquisition issue in the persistent
native guard installer: two failed resize-method assignments leave two abort
registrations, no native helper, and different stacked plot guards. The stacked
method behavior predates R101; R101 adds abort-listener acquisition to that failed
transaction. This additional native-guard scenario is a Node/real-AbortSignal
probe, not an extra native-browser experiment.

R103's camera transaction cannot clean up these other installers. Publish exact
installation ownership before effects, roll back attempted bindings/listeners on
failure, retain incomplete rollback handles, and distinguish installation from
retirement requested during acquisition. Keep persistent native-view lifetime
separate from replaceable adapter lifetime. A failed attempt must not become an
untracked original for the next one. Preserve both installation and rollback
errors and the caller's later binding ownership.

## Comparison with the plan and regressions

| Step | What is confirmed | Remaining boundary |
| --- | --- | --- |
| R101 | Active tracked drains stop later dispatch; native order/batching and ignored rejection observability pass. The finally-continuation identity change is explicit in the plan. | The new abort resource joins native guard setup without transactional rollback (R107). Array truncation remains a private implementation contract. |
| R102 | Owned-publication echoes are detached; distinct nested/in-place intent converges. Main and hidden prewarm producers obey tested terminal behavior. | Native-origin publication is a separate unowned phase (R105). |
| R103 | Camera acquisition rollback, deferred retirement, aggregate failures and retry pass. | Viewport/native installers retain the old untransactional pattern (R107). |
| R104 | Camera cleanup joins reentrant attempts and preserves later retry/owners. | Viewport cleanup retains the old recursive pattern (R106). |

The fixes were implemented in order and each was verified/pushed as recorded.
This review does not relabel the successful original cases as failures. The
remaining issues arise from different publishers and installers sharing a native
view with partially different lifecycle protocols. Extending camera-only tests
cannot prove the corresponding viewport/native transitions.

## Hack and architecture audit

R101's lease-based truncation is a deliberate implementation-dependent workaround:
it mutates the exact array detached by Panel's async drain, relying on its later
length checks. It avoids copying the queue or globally intercepting Plotly and is
well documented/tested at the two endpoints. It is nevertheless not a public
cancellation API and must remain removable/version-qualified.

The other private boundaries include whole viewport-method replacement/native
promise-chain coordination, scene-camera reads/layout interception, model
acquisition/cache/parent-lease hooks, figure message suppression during validated
commits, serialization/source-equality overrides and native tab-header adapters.
The numeric-buffer and NaN handling preserves the intended performance design;
this review found no new color-map materialization path in R101-R104.

Static inspection and fresh runtime checks found no new global prototype patch,
dependency source fork, forced click, production error filter or gesture sleep in
these changes. The camera frame loop is interaction-bounded. The trusted tab
factory's new Function isolates ReactiveHTML scope and retains normal CustomJS/CSP
constraints; it is not arbitrary user-input evaluation. R98's asynchronous native
error channel remains observable and its negative tests still guard parent progress.

Camera ownership now has an explicit state table, which is useful. The key
maintainability problem is that it is not the common protocol for all adapters.
Multiple sets/booleans and distinct installation sequences make it easy to solve
one producer/phase while leaving its sibling unchanged. Consolidate shared
installation/disposal/error machinery while preserving distinct native versus
replaceable lifetimes. Avoid replacing these gaps with global error filters,
blind flag resets or more independent success-only guards.

Given the accumulated override surface, evaluate a small owned Plotly frontend
alongside a shared-adapter controller and upstream fixes. Compare cancellation,
publication and disposal guarantees, binary transport, shared roots, notebook
communications, packaging, accessibility and measured p95/memory costs before
choosing. An owned renderer could remove reliance on Panel's private render chain;
it would also take on those integration responsibilities. Another rewrite is not
automatically safer, and would not by itself remove Plotly scene API dependence.

Nonblocking compatibility debt remains: essential guard methods are skipped if
missing; pinned endpoint tests do not qualify every permitted later Panel/Bokeh
release. Add explicit capability/behavior contracts and removal tests for each
private hook. The compatibility guide's old three-assets/33-cases wording and the
smoke report's omitted explicit slider asset entry remain stale inventory details;
module imports currently load that asset, so this is not evidence of a missing
wheel file. The new prewarm wrapper cost is documented but not freshly qualified
against full latency/heap/GPU budgets.

## Verification and limits

Fresh review validation:

- All 267 shipped frontend tests pass.
- Both endpoints pass 93 browser-configuration and 224 focused model/ownership
  Python checks (317 per stack).
- Each Chromium/WebKit job passes 89 existing affected cases per stack (356
  passes total; 341 other browser cases deselected per job).
- Companion, lifecycle and signal/camera notebooks execute on both endpoints;
  all 53 source notebooks/templates validate. Existing warnings remain visible.
- All 34 installed Python/JS source hashes match the reviewed checkout on both
  endpoints and match the preceding isolated-wheel fingerprints. Native Panel
  source/array-contract fingerprints are retained. No dependency bound changed.

Six native diagnostic scenarios per engine/stack reproduce the three findings
(24 reproduced histories total), using actual Plotly operations, Model observers,
initializer scripts and native views. R105 uses synchronous observers and a
controlled release of the actual throttled timer callback after close. The timer
probe observes cancellation rather than deliberately suppressing it. R106 uses
uncapped method-setter reentry in 2D/3D. R107 uses a one-shot before-effect binding
failure. These conditions are explicit, not claims about ordinary failure rates.
Original observer/provider failures are retained and checked by the diagnostic
caller. There is no production error filter or remove recovery shim.

The ordinary strict recorder is reused in the native diagnostics. Every context
closes with no unexpected page errors/crashes, and every owned server acknowledges
zero connections and exits zero. Expected failures are demonstrated in state,
identity, flag and exception records. They are not passing desired-behavior tests;
their assertions establish the remaining counterexamples. Additional Node probes
cover the native publication branch, orphan restoration, bounded cleanup recursion
and partial persistent guard/abort-listener acquisition.

The full 2,030-case Python suite, unchanged wheel builds and full latency/heap
benchmarks were not rerun in this review; preceding implementation evidence covers
its full Python/package checks. This review's fresh checks qualify the stated
scope, not the entire 430-case browser suite, deployed OS/browser, spoken AT or
physical-GPU behavior. Headless notebook success alone does not prove native UI
correctness.

Raw probe sources, native app/driver/server, typed JSON reports, strict frontend
and backend records, executed notebooks, source/version/wheel comparisons and
hosted status are retained under ignored build/quality/review-r101-r104-evidence/.
Archives also retain historical ordinary frontend records, not all of which are
current passing acceptance evidence. Review-started compatibility containers are
stopped; pre-existing course/build services and unrelated main-checkout edits are
preserved. No production code or dependency pin changed.

Hosted pipeline for reviewed 67bbd94:
[3222768783](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3222768783).
All seven jobs have failure_reason=ci_quota_exceeded and started_at=null. No billing,
runner or gate changed. This remains an external execution blocker, not green CI.
Deployed OS/AT/physical-GPU and full p95/retained-memory gates remain open.

## Rating: 3.8/5

Independent engineering judgment using the same seven equally weighted criteria.
Mean 26.6/7 = **3.8/5**. The preceding 4.0 was an implementation self-assessment
before these probes. The original corrections are credited; the native publisher
and parallel adapter gaps limit confidence in the overall lifecycle boundary.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.0 | Original cases pass, but native publication still loses accepted intent and can strand recovery. |
| Ownership/recovery | 3.8 | Camera transactions/reentrancy improve; viewport/native installation and viewport cleanup remain incomplete. |
| Performance architecture | 4.0 | Native batching/bounded camera work remain intact; no fresh full p95/heap qualification. |
| Maintainability | 3.3 | Explicit camera states help, but private coupling and parallel protocols remain substantial. |
| Test effectiveness | 4.4 | Strong multi-stack/native negative controls; missing producer/phase combinations still admit counterexamples. |
| Dependency compatibility | 4.1 | Endpoint sources/hooks match; not the whole permitted version Cartesian product. |
| Release confidence | 3.0 | Hosted execution and deployed OS/AT/physical-GPU gates remain open. |

To improve the rating, first address R105-R107 with one coherent ownership protocol
and desired-behavior regressions. Exercise native/owned publication, initialization,
multiple simultaneous faults, cleanup, retry and replacement as whole-lifetime
sequences for every producer. Keep exact failure observability and independent
caller survival as simultaneous invariants. This could support roughly 4.2 after
independent verification, rather than increasing the rating from counts alone.

For a durable 4.5+ release assessment, shrink private boundaries through verified
upstream/public lifecycle, cancellation and settled-camera contracts; test each
hook removed against the same histories; obtain green hosted jobs without weakened
gates; and complete deployed OS/browser, spoken accessibility, physical-GPU
lifecycle and representative input-to-paint p95/retained-memory qualification.
