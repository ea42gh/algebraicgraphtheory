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
