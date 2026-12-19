# Independent review of R86-R88

Reviewed HEAD: 31c1a1e. Compare the [remediation plan](viewer-r86-r88-plan.md)
and the production/test diff from ceab445. This review changes documentation
only. Reproductions and raw evidence are retained under ignored build/quality/.

Overall rating: **3.6/5 stars**. R86's primary-attempt attribution and R88's typed
crash observation are improvements. R87 closes the originally tested second-parent
acquisition path, but further pending-parent and viewport histories violate its
acceptance criteria. Three display defects and one composed-cleanup ownership
defect reproduce on both supported dependency stacks. Ordinary selected controls
and the existing focused regressions still pass.

## Findings, in priority order

### R89 - P1: parent cache reuse bypasses the pending acquisition guard

References: [lifecycle.py](../alg_graphs/alg_graphs/lifecycle.py#L169),
[camera_pane.py](../alg_graphs/alg_graphs/camera_pane.py#L130), and
[test_graphvisualization.py](../alg_graphs/tests/test_graphvisualization.py#L2976).

The new guard runs in `_acquire_model`. Panel Column's `_get_objects` has a
separate unchanged-child fast path: if the child was in old_objects and has a
cached model for the root, it reads `_models[ref]` directly. During standalone
camera bootstrap that cache still contains the inner PlotlyPlot, before the
wrapper replaces it at line 142. The new guard never sees this reuse.

Reproduction uses a valid first append into a mounted caller Column. During
CameraInitializer bootstrap, append a caller TextInput to that *same* Column.
There is no previously rejected append or failed item requiring caller cleanup.
The reentrant parent update temporarily publishes the raw PlotlyPlot. The outer
update subsequently replaces the parent's children with its earlier result and
silently loses the new caller input. The Python objects list contains two items;
the final native children list contains one. A GUI surface also loses the caller
input, although its temporary cached outer model is a Row rather than PlotlyPlot.

Model probes reproduce both variants on both stacks. Real Chromium and WebKit
probes on both stacks show objects=2, children=1, and no visible caller input.
No exception warns the application about the omitted control. Panel's reentrant
layout/cache behavior contributes to the failure; this is an unhandled integration
path in R87, not evidence that R86's public-attempt token attribution regressed.

The new tests exercise a second parent append, immediately clear its rejected
item, and continue. They do not mutate the primary caller's objects during
construction, so all those tests pass while this history fails.

Required correction: account for Panel's unchanged-child cache path and reentrant
parent publication as one construction transaction. A temporary inner model must
never become a reusable committed surface, and a completed append must preserve
caller items added during construction. Prefer a native Panel reconciliation or
rerender contract, with an upstream reproducer, over globally intercepting caller
containers. Test standalone/GUI, prior roots, success/failure/cancellation, live
caller bindings and cleanup. Check actual final children and visible controls.

### R90 - P2: the latest viewport request is silently discarded while busy

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L10) and
[viewport.test.cjs](../alg_graphs/tests/viewport.test.cjs#L27).

The viewport override returns when `_settingViewport` or `_reacting` is true.
Its finally block clears `_settingViewport` without checking whether a newer
request arrived. It has no pending request or completion reconciliation.

The shipped-source JavaScript probe starts relayout A for range [1, 3], holds its
completion promise, submits viewport B for [4, 6], then completes A. Only one
relayout runs. The accepted model range remains [4, 6] while the visible range is
[1, 3]. Native probes reproduce this exact divergence in Chromium and WebKit on
both stacks, using the real Plotly relayout for A and controlling only promise
completion. They start after initialization/reacting has settled and report no
frontend exception. This is a correctness probe, not a latency measurement.

The current unit test explicitly checks that busy views produce zero calls, but
never releases the busy operation and asks whether the latest request eventually
reaches the display. Panel's original viewport path has related busy guards;
copying them into the new adapter does not provide a complete update contract.

Required correction: retain and reconcile the latest valid viewport after the
active relayout/render settles. Assess reuse of the supported native update path
before introducing another queue. Define cancellation on removal, failure
recovery and generation ownership. Test overlapping requests, render overlap,
rejection and disposal; require no concurrent Plotly calls and eventual agreement
between the last accepted request and native axes.

### R91 - P2: 3D-to-2D transitions leave the viewport adapter uninstalled

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L7) and
[camera_pane.py](../alg_graphs/alg_graphs/camera_pane.py#L37).

Installation is conditional on the initial target layout having no scene. It is
invoked by the initializer's render script; subsequent Plotly layout changes do
not rerun that initializer render. A view first mounted in 3D therefore keeps
Panel's original viewport method after becoming Cartesian.

Mount the GUI renderer pane under two parents, initially in 3D. Change the public
GUI force_3d parameter to false through a native button. Both existing Plotly views
become 2D, but neither gains the viewport adapter. Publishing a Cartesian range
from one view invokes the original sibling method and raises `_guiEditing` errors
because that method calls Plotly with the host element rather than its container.
This reproduces in Chromium and WebKit on both stacks.

The current scene test only checks the initial decision to leave a scene view
alone. The native R87 tests start separately in 2D and 3D; they do not cross the
dimensional boundary while keeping shared view identities.

Required correction: reconcile adapter ownership as layouts change, rather than
making a one-time installation decision. Cover 3D-to-2D, 2D-to-3D and repeated
cycles in the same native views, shared parents, range edits, camera controls and
final cleanup. Preserve a deliberately simple 3D path.

### R92 - P2: camera cleanup defeats the viewport adapter's caller ownership checks

References: [camera_pane.js](../alg_graphs/alg_graphs/camera_pane.js#L98),
[viewport.js](../alg_graphs/alg_graphs/viewport.js#L25), and
[viewport.test.cjs](../alg_graphs/tests/viewport.test.cjs#L53).

The viewport disposer compares method identities before restoring its bindings.
The camera disposer unconditionally assigns its saved `_layout_data` and `remove`
methods. In actual components, viewport installation happens first and camera
installation wraps it afterward. Replacing remove or _layout_data with a later
caller method, then retiring the adapters in the real disposed-script order,
overwrites those later methods.

The combined shipped-source probe and native probes on both stacks/engines report
caller_remove_preserved=false and caller_layout_preserved=false. The standalone
viewport test passes because it omits the camera wrapper around it. The unsafe
camera restoration predates R87, but the newly claimed composed ownership
contract remains incomplete. The native diagnostic explicitly retires adapters
on a live view; it does not establish that every ordinary terminal close loses a
caller callback.

Required correction: use exact installed-handle ownership for camera restoration
as well, and test camera/viewport disposal together. Include later caller wrappers,
retained delegates, repeated retirement and independent cleanup errors. Preserve
caller bindings while still removing every owned listener and scheduled frame.

## Plan comparison and workaround assessment

| Plan item | Assessment |
| --- | --- |
| R86: primary public invocation identity | Meets the reviewed acceptance histories. The token is claimed before observable work; indirect acquisitions cannot overwrite the public record. Existing failure/cancellation/retained-root regressions pass. |
| R87: pending same-root reuse and ordinary sharing | Partial. Second-parent acquisition/release and ordinary fixed-dimensional sharing work in selected tests. R89 bypasses the guard; R90-R92 expose gaps in the added viewport boundary. |
| R88: crash observation and typed diagnostics | Meets reviewed acceptance. Existing/new pages are covered through closure with separate exact crash/pageerror listeners. Real Chromium crash probes fail validation as intended; ordinary close and JavaScript errors remain distinct. |
| Verification and release claims | Local per-step notebook, package and historical full-suite evidence is recorded with explicit limits. Hosted, deployed, speech, hardware and latency gates remain open. |

No new dependency-source or global-prototype patches, production error filters,
forced clicks or gesture sleeps were found in the reviewed diff. Fault-injection
class hooks belong to test fixtures and are restored in finally blocks.
Nevertheless, the viewport adapter **does replace private Panel methods on live
view instances**. It is scoped compatibility monkeypatching. Its small size does
not make it safe across asynchronous work, dimensional transitions or composition
with the existing camera wrapper. R90-R92 identify the missing contracts.

Keep compatibility access localized, define an upstream/removal strategy and test
whole composed lifetimes. Avoid solving these findings by adding independent
private-method wrappers to each failure path. R85's retired legacy child-update
queue should remain retired; viewport request ordering is a separate contract.
The Python >=3.12 / Panel >=1.11 floor remains consistent with the transport fix
and the reviewed compatibility jobs.

## Fresh evidence and limits

Supported endpoints: minimum Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 /
Bokeh 3.10.0 / Plotly 5.24.0; current Python 3.15.3 / Panel 1.11.2 /
Param 2.5.0 / Bokeh 3.10.2 / Plotly 7.2.0. Browser tooling is Playwright 1.66.0.
The native/evidence subdirectories retain exact installed-version fingerprints.

| Check in this review | Result |
| --- | --- |
| Configuration plus focused lifecycle/acquisition tests | 93 + 148 = 241 passed per stack |
| All shipped frontend suites | 115 passed, zero skipped |
| Selected normal/negative browser checks | 14 passed per stack/engine job: 12 in the selected engine plus two explicitly isolated Chromium CDP crash probes |
| Notebook/template source checks | All 49 validate |
| Primary-parent model probes | Standalone and GUI omissions reproduced on both stacks |
| Native diagnostic histories | All four findings reproduced in Chromium and WebKit on both stacks; owned probe servers acknowledge clean shutdown |
| Hosted CI | All seven jobs failed before execution with ci_quota_exceeded |

The 14 selected checks cover original indirect-acquisition and pending-reuse
histories, explicit camera commands, typed native JavaScript errors and controlled
Chromium renderer crashes. They are not the full 319-case browser suite. The
four diagnostic histories per engine/stack report violated behavior and are not
counted as passing acceptance tests. Three expose display defects; the fourth
exercises explicit adapter retirement and binding ownership.

The earlier 1,954 full Python passes per stack, affected notebook executions,
fresh editable/isolated-wheel smoke and 43-case final browser jobs remain prior
implementation evidence. Full Python suites, notebook kernels, fresh package
builds and performance/memory benchmarks were not repeated in this review.
Native rendering here is local automated rendering, not deployed Safari/macOS,
spoken assistive technology or physical GPU qualification.

Probe setup corrections (shadow-root-aware lookup, complete view traversal and
explicit renderer dimensions) are retained in ignored review artifacts; initial
probe setup timeouts are not product findings. Final native probes use real Plotly
operations, preserve the observed errors, close contexts and use the existing
acknowledged server shutdown protocol copied into an isolated probe directory.

Raw evidence: build/quality/review-r86-r88-{current,minimum}.log,
review-r86-r88-frontend.log, review-r86-r88-parent-*,
review-r86-r88-native-{current,minimum}-final.log,
review-r86-r88-native-webkit-*, review-r86-r88-probes-js.log and
review-r86-r88-hosted-ci.json. Probe source and backend records remain alongside
these files. Review-started compatibility containers are restored to stopped
state; pre-existing course/build services and unrelated checkout edits remain.

[Hosted pipeline 3220865065](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3220865065)
for reviewed HEAD was rechecked through GitLab's API. All seven jobs have
started_at=null and ci_quota_exceeded. No runner, billing or required gate was
changed. R88's real crash qualification is explicitly Chromium-only, including
when the helper is invoked in a WebKit matrix job.

## Ratings and how to improve them

Engineering judgment using equally weighted correctness, ownership, performance,
maintenance, testing, compatibility and release-readiness criteria; not a formal
certification. The average is 3.64, rounded to **3.6/5**.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| API/functionality correctness | 3.5 | Ordinary controls pass, but caller content and accepted viewport state can disagree with the display. |
| Resource ownership and recovery | 3.5 | R86/R88 strengthen ownership; pending cache reuse and composed restoration remain incomplete. |
| Performance architecture | 4.0 | Existing scoped caches/update ownership remain; no fresh performance or p95-goal proof. |
| Maintainability | 3.5 | Lifecycle identity is clearer; the new private-method adapter needs cross-layer contracts and a retirement strategy. |
| Test effectiveness | 4.0 | Strong real fault/crash tests; busy-state tests and isolated disposer tests miss eventual/composed behavior. |
| Dependency compatibility | 4.0 | Both supported endpoints pass selected normal workflows; transport floor remains justified. |
| Release confidence | 3.0 | Hosted, deployed OS/browser, spoken-AT, hardware and latency gates remain open. |

First address R89, then R90, R91 and R92, each with a desired-behavior regression
that fails on this reviewed HEAD, matched-stack notebook/native verification and
its own commit. Require invariants across whole lifetimes: no temporary cached
surface escapes; final caller objects match native children; the last accepted
viewport eventually wins; dimensional cycles retain working behavior; cleanup
preserves later owners. Exercise event sequences and composed adapters rather
than only individual guard branches. Expand generated/state-machine histories
where they add independent coverage of those invariants.

Resolving these counterexamples with a smaller, explicitly bounded compatibility
boundary could support approximately 4.1-4.3/5 after independent review. Larger
gains require external evidence: obtain green hosted jobs without weakening gates,
run the full browser matrix on deployed target OS/browser combinations, qualify
spoken accessibility and physical GPU teardown, and rerun matched performance/
memory benchmarks against the recorded p95 target. Approximately 4.5+ needs those
release gates and a documented upstream/removal path for private framework hooks.
More passing ordinary cleanup variants alone would not establish that readiness.
