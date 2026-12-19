# Independent review of R89-R92

Reviewed HEAD: e15f5af. Compare the [remediation plan](viewer-r89-r92-plan.md)
and changes from dc91f00. This review changes documentation only. Reproduction
source, diagnostics and logs are retained under ignored build/quality/.

**Overall: 3.8/5 stars.** The original Column acquisition, ordinary overlapping
viewport, dimensional/shared-camera and caller-method restoration examples are
corrected. The implementation's 4.1 self-assessment is optimistic after probing
queued-work generations, additional parent types, bursts and viewport-side
cleanup failure. Four remaining findings are recorded below. They have distinct
scopes: explicit adapter lifetime replacement, standard-container reentrancy,
structural backlog, and an injected property-restoration failure.

## Findings

### R93 - P2: a retired queued job can deadlock its successor lifetime

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L31),
[viewport.test.cjs](../alg_graphs/tests/viewport.test.cjs#L110), and
[camera_pane.test.cjs](../alg_graphs/tests/camera_pane.test.cjs#L313).

The operation callback reads the view's current _plot_promise and awaits an
unrecognized promise before checking retired. Each installation has its own
ownedPromises WeakSet. If an old queued request has not started when the adapter
is retired and reinstalled, a new request can depend on the old continuation.
When the original native render finishes, the retired callback sees the new
continuation as foreign and awaits it. The new continuation already awaits the
old callback, creating a dependency cycle.

The shipped-source probe holds a native-work promise, queues A, retires and
reinstalls, queues B, then releases the native promise. Neither request settles
and no axis relayout executes. A browser probe repeats this with a real Plotly
refresh whose completion is held after rendering. The actual ReactiveHTML
disposed true/false events replace the adapter. After releasing the render,
old/new continuations remain pending with zero axis calls in Chromium and
WebKit on both stacks. Renderer work has finished; the timeout detects the
promise cycle, not a measured rendering-latency budget failure.

Existing disposal tests wait until the first operation has entered Plotly. The
new-lifetime tests retire idle adapters. Their combination is missing. This is
an explicit adapter replacement/retirement defect; the probe does not reopen a
terminally closed GraphVisualizationGUI or claim ordinary close always deadlocks.

Correction: retired/canceled work must settle without consulting successor
continuations. Make generation/dependency ownership explicit across replacement.
Test queued-before-start and active work, retirement/reinstallation, stale handles,
rejection and subsequent updates. Require both old and new chains to settle.

### R94 - P2: primary-parent reconciliation remains container-specific

References: [lifecycle.py](../alg_graphs/alg_graphs/lifecycle.py#L159) and
[lifecycle.py](../alg_graphs/alg_graphs/lifecycle.py#L169).

A primary caller edit during construction succeeds in Column, GridBox and
GridSpec, but the same public append history fails in FlexBox and Tabs. Their
reentrant builders call _acquire_model again for the pending viewer; the broad
pending-root guard rejects it before the outer acquisition can reach its
post-commit reconciliation. Both standalone and GUI probes show Python objects=2,
zero native children and RuntimeError("Graph viewer is already being constructed
for this root"). Native FlexBox/Tabs probes show no new caller control.

This reproduces on both dependency stacks and both browser engines. No second
parent, previously rejected item or failure injection is involved: the camera
bootstrap callback appends a caller widget to the same primary parent.

The implementation also snapshots children with tuple(...), which for ReactiveHTML
children dictionaries captures keys rather than their nested child values. This
is a separate static limitation of that proposed generic protocol; the confirmed
FlexBox probe fails earlier at the pending-acquisition guard. FlexBox's
ReactiveHTML child builder does not implement ListPanel's RerenderError handshake,
so merely relaxing the guard or copying more dictionary contents is insufficient.

The original Column omission is fixed. This is an unhandled integration extension
of R89, not a claim that its working Column path regressed. The failure is explicit
rather than silent, but the caller is left with partially applied Python contents.

Correction: define safe primary-parent pending reuse separately from independent
second-parent acquisition, and use each supported container's actual publication
protocol. Test Column/Row, Tabs, FlexBox, GridBox, GridSpec and Accordion as
appropriate, including failure/cancellation and retry. If some construction-time
reentrancy is deliberately unsupported, state that limit precisely and preserve
recoverable state; the completion claim must match the supported contract.
Avoid global interception of caller container classes.

### R95 - P2: camera delivery admits an unbounded stale-work backlog

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L23),
[viewport.js](../alg_graphs/alg_graphs/viewport.js#L78), and
[camera_pane.py](../alg_graphs/alg_graphs/camera_pane.py#L174).

Only axis jobs coalesce/supersede pending intent. Camera envelopes always enter
axis=false, creating one continuation and payload per request even while a render
is blocked. Sequence deduplication suppresses repeat delivery of the same token;
it does not discard obsolete camera states carrying newer tokens.

A shipped-source structural probe queues 100 absolute assignments to the same
camera field behind a held render and later performs all 100 relayouts. A native
probe holds a real 3D refresh, then changes the actual GUI camera widget ten times
through an asynchronous callback. Before release no camera operations execute;
after release all ten camera snapshots, gui-camera-1 through gui-camera-10, are
replayed in both engines on both stacks. The Python model retaining one latest
envelope does not bound the frontend promise/payload chain.

These are work-count and retention observations, not a fresh p95 measurement or
proof of a measured memory leak. They establish O(number of submitted commands)
pending work during a stalled render and explain a latency/memory risk in the
remaining 3D update path. Final state converges, so ordinary correctness tests pass.

Correction: give idempotent viewer camera snapshots a bounded latest-intent or
safe merge policy, while preserving ordering for genuinely noncommutative generic
relayout operations. Alternatively provide explicit bounded backpressure. Add a
structural burst budget plus mixed camera/viewport/render/disposal histories, then
run matched latency/memory benchmarks. Do not blindly drop arbitrary Plotly
relayout operations such as ordered annotation edits.

### R96 - P2: viewport retirement is not failure-complete

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L84),
[viewport.js](../alg_graphs/alg_graphs/viewport.js#L96), and
[camera_pane.js](../alg_graphs/alg_graphs/camera_pane.js#L127).

The camera disposer collects independent failures and still attempts its saved
remove delegate. The viewport disposer performs several restorations/deletions
sequentially; its remove wrapper calls the saved native delegate only if dispose
returns normally. The outer camera wrapper cannot reach through a failing
viewport delegate to perform the skipped native removal.

The fault probe installs a property setter that performs the viewport-method
restoration and then raises an observer error. This is analogous to the existing
post-side-effect listener-cleanup faults. Composed native remove reports the error
but records zero Plotly.purge calls; the viewport and message helper handles remain
installed. retired was already set, so another dispose call cannot finish those
remaining stages. Both the shipped-source composition and native probes reproduce
this in Chromium/WebKit on both stacks.

This is a controlled restoration-failure path involving an instrumented private
method property, not evidence that ordinary DOM listener removal throws or every
normal close fails. It does contradict the broad independent-cleanup-stage/native
removal guarantee and can strand a dead adapter marker.

Correction: collect failures from all viewport restoration/deletion stages and
attempt the native removal independently. Define failed-retirement retry/terminal
semantics so retired does not falsely mean all owned stages completed. Test faults
in camera and viewport stages together, native removal errors, later caller
owners, remaining helper handles and subsequent lifecycle behavior.

## Plan comparison and hack/regression assessment

| Step | Assessment |
| --- | --- |
| R89 | Original stable-wrapper and Column reconciliation histories work. Broader primary-parent behavior remains incomplete in FlexBox/Tabs (R94). |
| R90 | Ordinary overlapping latest-viewport delivery and observable rejection/recovery work. Cancellation across replacement has a generation/dependency gap (R93). |
| R91 | Repeated dimensional cycles and independent shared-camera delivery work in selected checks. Added camera transport creates unbounded pending work (R95). |
| R92 | Later caller method identity, captured listener targets, camera-stage aggregation and ordinary composed cleanup are improved. Viewport failure completeness and queued successor lifetimes remain incomplete (R96/R93). |

No new global-prototype or dependency-source patch, production error filter,
forced-click workaround or gesture sleep was found in the production diff.
R89's use of a native rerender contract is preferable to intercepting every caller
container, but it needs an explicit container capability/scope contract.

The frontend boundary is still compatibility monkeypatching of live private Panel
methods and the render-promise field. It now combines axis policy, work ordering,
camera token delivery and composed disposal in one asset. The WeakSet ownership
heuristic recognizes one installation's promises, but not successor-lifetime
dependencies. Keeping the code local is useful; locality alone does not establish
safe composition. Add generation-aware invariants and a bounded camera policy,
and keep an upstream/removal strategy. Do not restore the retired legacy
child-update queue or scatter more independent wrappers across failure paths.

The Python >=3.12 / Panel >=1.11 floor remains justified by the transport boundary
and the working matched endpoints. No evidence in this review calls for changing
the dependency floor. Linked FigureWidget traffic continues to delegate to Panel;
new camera-envelope findings concern the viewer-owned unlinked path.

## Fresh verification and limits

| Check | Fresh result |
| --- | --- |
| Configuration plus focused lifecycle/acquisition/camera Python tests | 93 + 176 = 269 passes per stack |
| All shipped frontend suites | 141 passed, zero skipped |
| Selected normal/negative browser checks | 23 passed per stack/engine job: 21 selected-engine cases plus two explicitly isolated Chromium CDP crash probes |
| Notebook/template source checks | All 50 validate |
| Parent-container model probes | Both viewer classes: Column/GridBox/GridSpec succeed; FlexBox/Tabs reject primary reentry on both stacks |
| Shipped-source async probes | Reproduce replacement deadlock, 100-command backlog and incomplete viewport cleanup |
| Native diagnostic histories | Five per engine/stack reproduce the four findings; owned servers acknowledge clean shutdown |
| Hosted CI | Seven jobs fail before execution with ci_quota_exceeded |

The five native diagnostics are FlexBox, Tabs, replacement while queued, a real
camera-widget burst, and a controlled viewport restoration failure. They report
violated behavior and are not counted as passing acceptance tests. Held promises
control operation completion; the burst uses paced asynchronous production of
actual widget edits. No gesture timing is delayed to obtain a normal-test pass.
The cyclic-wait deadline is a diagnostic, not a performance benchmark threshold.

The 23 selected checks cover original primary-parent success, shared dimensional
cycles/camera controls, composed retirement with caller hooks and controlled
failures, viewport overlap/recovery, and typed JavaScript/crash guards. They are
not the full 346-case browser suite. The earlier 1,981 complete Python passes per
stack, per-step notebook executions, fresh isolated-wheel smoke and final 48-case
browser jobs remain implementation evidence. Full Python suites, notebook kernels,
new package builds and matched performance/memory benchmarks were not repeated
in this review. Local software-backed rendering does not qualify deployed
Safari/macOS, spoken assistive technology or physical GPU lifecycle behavior.

Exact supported endpoints remain minimum Python 3.12.16 / Panel 1.11.0 /
Param 2.1 / Bokeh 3.10.0 / Plotly 5.24 and current Python 3.15.3 /
Panel 1.11.2 / Param 2.5 / Bokeh 3.10.2 / Plotly 7.2, with Playwright 1.66.
Raw source/logs: build/quality/review-r89-r92-current.log, -minimum.log,
-frontend.log, -async.log, -parents-*, -native-*, -notebook-sources.log and
-hosted-ci.json. The isolated native probe directory and collected backend/frontend
records are retained under build/quality/review-r89-r92-evidence/.

[Hosted pipeline 3221230637](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3221230637)
for reviewed HEAD was rechecked via GitLab's API: all seven required jobs failed
with ci_quota_exceeded and started_at=null. No billing, runner or gate was changed.
Review-started compatibility containers are restored to stopped state;
pre-existing course/build services and unrelated checkout edits are preserved.

## Rating and improvement priorities

Independent engineering judgment, not formal certification. The same equally
weighted seven criteria average 26.5/7 = 3.79, rounded to **3.8/5**. This credits
the corrected original findings while incorporating fresh counterexamples; the
previous 4.1 was an implementation reassessment.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.0 | Ordinary and original-regression cases work; primary-parent support and replacement ordering still have gaps. |
| Ownership and recovery | 4.0 | Stronger exact ownership and camera cleanup; old queued generations and viewport failure stages remain incomplete. |
| Performance architecture | 3.5 | Axis coalescing is useful; camera backlog has no bound, and no new matched performance/memory result establishes its cost. |
| Maintainability | 3.5 | Localized private hooks now carry a complex promise/lifecycle protocol requiring explicit generations and container contracts. |
| Test effectiveness | 4.5 | Broad real fault/shared-view coverage and clear evidence; new cross-generation, container and burst histories should become regressions. |
| Dependency compatibility | 4.0 | Both supported endpoints pass the selected ordinary workflows; the floor remains sound. |
| Release confidence | 3.0 | Hosted, deployed platform, spoken-AT, GPU and latency gates remain open. |

First resolve R93's dependency cycle and R94's container policy, then R95's bounded
camera work and R96's failure-complete viewport teardown. Add desired-behavior
regressions that fail on this HEAD, covering whole lifetimes across queue states
and all supported host containers. Keep the existing original-counterexample,
normal-control and typed failure checks. Use operation-count/memory bounds for
bursts and matched measured benchmarks for actual latency claims.

A cleaner explicit state/generation contract, bounded camera work and complete
cleanup could support approximately 4.2/5 after independent verification. Reaching
4.5+ additionally requires green hosted CI without weakened gates, full deployed
OS/browser qualification, spoken accessibility and physical GPU checks, and
matched performance/memory evidence against the recorded p95 target. Add tests
around invariants and integrations rather than accumulating isolated examples
that assume idle queues or a single kind of parent.
