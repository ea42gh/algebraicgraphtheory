# R89-R92 implementation plan

Baseline: dc91f00. Follow the [R86-R88 review](viewer-r86-r88-review.md).
Implement and push each step in order, retaining failing regressions, both-stack
notebook/native evidence and independent error reporting. Keep Python >=3.12 /
Panel >=1.11, installed imports, caller ownership and the retired legacy queue.

| Step | Design and acceptance |
| --- | --- |
| R89 | Publish the stable pane wrapper at the superclass model-link boundary, before observable linking/bootstrap. Detect parent child-list publication during a new acquisition and use Panel's native RerenderError handshake after successful commitment to reconcile fresh parent contents. No caller-container/global prototype interception. Cover standalone/GUI, prior roots, linking/bootstrap, success/error/cancellation, live caller controls, retry and final cleanup. |
| R90 | Define a per-view latest-viewport contract across relayout/render overlap. First assess Panel's native update path; retain at most the latest pending viewport if an adapter is necessary. Serialize operations, reconcile after render/relayout completion, retain observable failures, and cancel owned work on disposal. Test overlapping requests, rejection/recovery, render overlap and disposal. |
| R91 | Make dimensional behavior depend on the current layout rather than the first render. Keep scene handling simple, retain native view identities, and cover repeated 3D/2D cycles, two shared parents, axes updates, camera controls and cleanup. |
| R92 | Restore camera methods only while still owned; test camera and viewport lifetimes together, later caller replacements/delegates, repeated retirement, independent cleanup failures and listener/frame removal. |

For each step add a cleared section to notebooks/viewer_r89_r92_remediation.ipynb
and execute it on minimum Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24
and current Python 3.15.3 / Panel 1.11.2 / Param 2.5 / Plotly 7.2 containers.
Repeat lifecycle and signal/camera notebooks, relevant Python/shipped-JavaScript
regressions, Chromium/WebKit affected controls, and fresh package smoke after
library changes. Use strict owned frontend/backend guards and acknowledged
shutdown. Preserve raw/executed artifacts under ignored build/; commit sources
with cleared outputs. Finish with complete Python/frontend suites, notebook
source checks, combined native coverage, hosted CI recheck and restoration of
review-started containers. No forced clicks, gesture sleeps, skips or error filters.

An upstream reproducer for the generic parent-reentrancy behavior will be retained
locally; opening an upstream issue is outside the authorized messaging scope.
Keep private framework access localized and describe a future upstream/removal
strategy. Reassess the seven equally weighted review criteria after validation;
release gains require hosted/deployed, spoken-AT, physical-GPU and measured latency
evidence beyond these fixes. Do not promise a rating solely from test counts.

## Results

Results and limitations will be recorded per step before its commit/push.


### R89 - complete

The pane stages its stable wrapper and exact inner-model routing at the base
model-link boundary, before linking callbacks or camera bootstrap can reenter.
A new acquisition compares actual caller child-list contents before/after the
build (property callbacks can be deferred by Document.hold). If contents changed,
the committed model is handed back through Panel's native RerenderError retry
contract. Panel rereads current objects and reuses the exact wrapper/parent lease.
No caller class, global cache, prototype or dependency source is replaced.

All 24 new histories fail on baseline and pass after correction. They cover
standalone/GUI, prior mounts, linking/bootstrap, success/error/cancellation,
transient wrapper identity, live caller/model bindings, retry, parent leases and
final cleanup. Both stacks pass 93 configuration and 172 focused model tests,
execute the new companion plus lifecycle/signal-camera notebooks, and pass fresh
editable/isolated-wheel smoke. Fourteen native checks per Chromium/WebKit job
pass on both stacks (12 new caller-publication histories and two camera checks).
All 115 shipped frontend tests and 50 notebook/template source checks pass.

A minimal Panel-only reentrant Markdown reproducer is retained as
build/quality/r89_upstream_reproducer.py; it independently reports two Python
items but one native child under Panel 1.11.2. No upstream message was sent.
Evidence: r89-red/local/current/minimum/ frontend and notebook-source logs under
build/quality/, with executed notebooks in the containers' build/executed/r89/.


### R90 - complete

Panel's direct relayout property path does not serialize in-flight viewport work.
The adapter therefore appends viewport operations to the existing native render
promise chain, coalesces adjacent pending requests, and supersedes older unstarted
intent. It waits for native plots that publish their actual promise at start;
owned continuation identities prevent waiting on a future dependent operation.
Render self-observations cannot replace queued external intent, and the final
accepted viewport reconciles both native axes and model state, even for a no-op
relayout. Removal cancels pending intent; an already active operation can settle.
No polling, global state or additional plot-method wrapper was added.

Failure continuity and failure visibility are distinct promises: the native chain
remains usable, while the returned promise rejects. A real native negative probe
verifies exactly one typed frontend error and subsequent successful recovery.

Eight of 18 viewport cases fail against the R89 asset; all 18 now pass. All 123
shipped frontend tests pass. Both stacks retain 93 configuration / 172 model
passes, execute companion/lifecycle/signal-camera notebooks, pass fresh package
smoke and seven native checks per Chromium/WebKit job. Native checks cover one/
two views, overlapping latest requests, a real graph refresh, queued work at
close, visible errors/recovery and explicit camera controls. All 50 notebook/
template sources validate.

The first native fixture expected the render promise pointer to change when a
plot was queued. Panel instead sets _plot_scheduled then publishes the promise
when starting. The corrected fixture observes scheduling and checks completed
behavior; a new shipped-source test locks in that delayed-promise history.
Final evidence: r90-red/js/all-js, r90-current/minimum, r90-final-* and notebook
source logs in build/quality/. Earlier fixture failures remain recorded.


### R91 - complete

Every owned native plot view installs one update adapter. Axis requests inspect
the current layout both at acceptance and execution; scene views do no Cartesian
work, and queued stale axis intent is discarded across a scene transition.
Repeated 2D/3D cycles keep the same native view and method identities. No layout
observer or additional plot-method wrapper is needed.

The new shared camera assertion exposed Panel's transient-relayout first-consumer
behavior: the first view clears the property before its sibling reads it. Owned
unlinked GraphVisualizationGUI requests now use immutable initializer envelopes
with a monotonic sequence, delivered independently to each view through the same
native work chain. Initial construction retains pending requests, repeated values
can be delivered, after-layout delivery is deduplicated per view, and cleanup
clears payloads. A newer nested broadcast cannot be overwritten on remaining
roots by its older caller. Linked FigureWidget handling still delegates to Panel;
this change targets the viewer-owned unlinked incremental-camera path.

Seven of 24 viewport/update asset tests fail against R90. All 24 and all 129
shipped frontend tests now pass. Both stacks pass 93 configuration / 175 focused
model cases, plus the additional nested-broadcast regression; the four focused
camera-delivery tests pass on both stacks. Both execute companion/lifecycle/
signal-camera notebooks and fresh editable/isolated-wheel smoke. Eleven native
checks per Chromium/WebKit job pass on both stacks: two repeated shared-view
cycle histories, five R90 cases, and four first-drag/explicit-camera cases.
Cycles use the real camera slider, check both cameras, Cartesian ranges, ignored
scene-axis requests, a following style refresh, method identity and final cleanup.
All 50 notebook/template source checks pass.

The first fixture counted the hidden WebGL prewarm pane; graph-layer metadata now
selects the two actual graph renderers. The next run faithfully exposed the shared
camera defect (first camera r=2.1, second r=2.0), which is corrected by envelope
delivery. No error filter or delay was introduced. Evidence: r91-red/js/all-js,
r91-camera-debug, r91-broadcast-red, r91-extra-python, r91-verified-* and r91-final-*
logs. The native work and message boundaries remain localized compatibility code;
retire them only after upstream behavior passes the same histories on both
supported endpoints. No dependency-floor or performance-budget claim changed.


### R92 - complete

Camera retirement now compares exact installed function handles before restoring
remove/layout bindings, is idempotent, and cannot clobber a later adapter lifetime.
Listener cleanup uses the original container. Frame state is invalidated before
cancellation; independent listener/cancellation/restoration stages are attempted
before reporting failures. Native removal still runs after a camera-cleanup
failure, preserving both failures through AggregateError when necessary.

The shared view-owned script coordinates camera and viewport retirement and reports
errors after both attempts. CameraInitializer's disposed entry now uses that
coordinator directly, removing the earlier opaque sequential concatenation. Later
caller wrappers/replacements and retained delegates survive, while owned camera,
viewport and message handles retire. No global prototype or error filter changed.

All 12 new camera tests fail on R91 and pass after correction. All 141 shipped
frontend tests pass without skips. Eight new native Chromium cases pass initially:
2D/3D, replacements/wrappers and controlled cleanup failure. They execute actual
composed retirement, verify cancellation of both views' pending frames, check
retained method identities/delegation and final native removal, and edit an
independent caller after viewer close. Controlled fault cases observe the exact
injected exception from the shipped callback; unexpected errors remain failures.

The final combined matrix and rating reassessment are recorded below.

## Consolidated evidence and remaining limits

Both supported stacks pass all 1,981 Python cases (4,990 current / 5,003 minimum
visible warnings, primarily existing dependency/legacy parameter deprecations),
all three affected notebook executions and fresh editable/isolated-wheel smoke.
The notebooks are viewer_r89_r92_remediation.ipynb, viewer_step6_lifecycle.ipynb and
viewer_step3_signals.ipynb. All 50 notebook/template sources validate, and all 141
shipped frontend cases pass. Committed notebook sources have cleared outputs.

The original review diagnostic histories were upgraded with desired-state
assertions and rerun in Chromium/WebKit on both stacks. All 16 histories pass:
caller objects=2/native children=2/visible caller=1; requested and displayed axes
both [4,6]; adapter available before/after dimensional transitions with no Plotly
error; later caller remove/layout methods preserved. Owned probe servers
acknowledge clean shutdown. Raw evidence is r89-r92-counterexamples-* under
build/quality/, with the reproducer source and isolated probe server beside it.

The implementation preserves the approved Python >=3.12 / Panel >=1.11 floor.
The queue/message compatibility boundary still depends on localized private Panel
view contracts. Keep endpoint tests and the upstream/removal strategy: replace
these workarounds only when native parent reconciliation, viewport ordering,
per-view message delivery and composed ownership pass the same histories.
Linked FigureWidget handling remains delegated to Panel; the new immutable
camera stream serves the GUI's viewer-owned unlinked path. No new latency or
memory improvement is claimed. The 100 ms p95 target, deployed browser/OS,
spoken assistive technology and physical GPU lifecycle gates remain separate.


Final r92-final-current.log and r92-final-minimum.log both end FINAL PASS.
Each of the four browser jobs passes 48 selected cases: 46 in the selected engine
and two explicitly isolated Chromium CDP crash probes. This is focused coverage,
not the full 346-case browser suite. It includes every new R89-R92 native case,
first-drag and explicit camera controls, original indirect-publication histories,
native notification forwarding, in-flight disconnects and typed error/crash
guards. Owned normal and probe servers acknowledge connections=0 at shutdown;
strict frontend/backend assertions remain enabled. No skips, forced clicks,
gesture sleeps or production error filters were introduced.

Executed per-step notebooks are retained under build/executed/r89-r92/ for both
stacks. Logs, root versions, package reports, native backend/frontend diagnostics
and the corrected counterexamples are under build/quality/r89-r92-evidence/ and
build/quality/r89-*, r90-*, r91-*, r92-*. Generated evidence is not committed.

## Rating reassessment

Implementation reassessment, not independent certification. The same seven
criteria from the review average 28.5/7 = 4.07, rounded to **4.1/5**, up from 3.6/5.
The gain follows corrected counterexamples and composed/eventual-state evidence.

| Criterion | Before | After | Evidence or remaining limit |
| --- | --- | --- | --- |
| API/functionality correctness | 3.5 | 4.5 | Caller content, final viewport and shared dimension/camera histories now agree with the display. |
| Ownership and recovery | 3.5 | 4.5 | Stable acquisition, immutable per-root delivery, later caller ownership, cancellation and independent cleanup failures have regression coverage. |
| Performance architecture | 4.0 | 4.0 | Camera commands remain incremental and viewport work coalesces; no new matched performance/memory or p95-goal result. |
| Maintainability | 3.5 | 4.0 | Native rerender/promise contracts and one composed retirement path replace assumptions; localized private Panel contracts still need monitoring and an upstream retirement path. |
| Test effectiveness | 4.0 | 4.5 | Original counterexamples plus real shared camera, eventual state, failure/recovery and composed lifetimes are exercised on both endpoints/engines. |
| Dependency compatibility | 4.0 | 4.0 | Both pinned supported endpoints pass locally; approved floor is unchanged. |
| Release confidence | 3.0 | 3.0 | Hosted/deployed, speech, hardware and latency acceptance remain open. |

Further gains toward 4.5+ require green hosted CI without weakening gates,
deployed target OS/browser qualification, spoken accessibility and physical GPU
lifecycle checks, and matched performance/memory runs against the recorded p95
target. Continue independent review and invariant-based histories; retain the
localized compatibility boundary until native framework behavior passes them.
A larger ordinary test count alone does not establish release readiness.


## Commit and hosted execution record

| Step | Pushed implementation commit |
| --- | --- |
| R89 | [2a1599b](https://gitlab.com/ea42gh/algebraicgraphtheory/-/commit/2a1599b) |
| R90 | [c8dd73d](https://gitlab.com/ea42gh/algebraicgraphtheory/-/commit/c8dd73d) |
| R91 | [fcfabdf](https://gitlab.com/ea42gh/algebraicgraphtheory/-/commit/fcfabdf) |
| R92 | [748a9af](https://gitlab.com/ea42gh/algebraicgraphtheory/-/commit/748a9af) |

[Hosted pipeline 3221228866](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3221228866)
for the R92 implementation SHA was rechecked through GitLab's API. All seven jobs
failed before execution with ci_quota_exceeded and started_at=null. Raw response:
build/quality/r89-r92-hosted-ci.json. No billing, runner or required-gate
configuration changed, and local passes are not presented as hosted green CI.

The task-started current/minimum312 compatibility containers were restored to
stopped state after evidence collection. Only pre-existing optimistic_thompson
and buildx_buildkit_gifted_chandrasekhar0 remain running. Source notebooks are
cleared; unrelated checkout edits and legacy teaching material remain untouched.
