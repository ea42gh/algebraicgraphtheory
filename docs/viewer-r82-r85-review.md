# Independent review of R82-R85

Date: 2026-12-18 (America/New_York). Reviewed HEAD:
be6416813d2900d50ba52091b2630def41c91e37; implementation 3fdc035.
Compared 531c140..be64168 with the [R82-R85 plan](viewer-r82-r85-plan.md),
public lifecycle/composition contracts, added regressions, browser fixtures,
notebook sources and compatibility boundaries. Product code, tracked tests,
dependency files and source notebooks were not changed during this review.
Independent fault probes and logs remain under ignored build/quality/.

## Findings in priority order

### R86 — P2: indirect nested mounts overwrite the public acquisition record

Locations: alg_graphs/alg_graphs/lifecycle.py:145-161, 197-198 and
alg_graphs/alg_graphs/camera_pane.py:143-144.

Every successful _get_model writes the last _root_acquisitions entry, even when
that model was acquired indirectly for another parent's get_root. The public
record is not bound to its primary model attempt. The new public rollback can
therefore destroy a successful caller-owned nested mount instead of the failed
outer acquisition. Existing nested tests call the viewer's own get_root, which
pushes another record and misses this case.

Reproduced for both GraphVisualizationGUI.view() and a standalone renderer pane
on both supported stacks. During the outer preprocessing callback, mount the
same surface through pn.Column(surface).get_root(other_document), then raise a
ValueError from outer preprocessing. The nested parent succeeds. Outer rollback
then removes that nested root's viewer models and session callbacks, leaves its
parent view registered with stale children, and retains the failed outer root.
Observed root IDs were expected p1028 but retained p1013 for the pane, and expected
p1240 but retained p1051 for the GUI. The failed outer document still had one/two
owned session callbacks; the successful inner document had none.

A second probe builds the nested parent in the outer session-registration wrapper
and then raises. There the primary acquisition's own rollback runs first and
public rollback subsequently removes the unrelated successful inner acquisition:
both sets of viewer models disappear. All four histories reproduce per stack.
These are ordinary public Panel parent mounts inside injected lifecycle callbacks;
the nested acquisition itself does not call private viewer construction methods.

Bind each public invocation to its exact primary model-attempt identity before
observable construction work. Later indirect acquisitions must not adopt that
record. A first-write-only dictionary guard is insufficient: the nested acquisition
can finish before the primary one records success. Regress preprocessing and
registration phases, prior roots, error/cancellation/close, successful indirect
parent mounts and retry. Preserve caller parent views without leaving them inert.
Evidence: review_r82_r85_nested_parent.py, review_r82_r85_nested_registration.py,
and corresponding review-r82-r85-nested-*.log files.

### R87 — P2: same-root reuse can expose the unfinished inner Plotly model

Locations: alg_graphs/alg_graphs/camera_pane.py:118-144, especially the superclass
model acquisition at line 128. Supported Panel's _acquire_model reuses _models
before calling _get_model, bypassing the new pending-root guard.

While CameraInitializer is building, the superclass has already cached the inner
Plotly model with the temporary wrapper as its parent. If another parent in the
same root acquires this pane, it receives that inner model instead of the pane's
returned wrapper. Panel also records the temporary wrapper as an extra model
parent. Committing the pane later replaces the cache entry but does not repair
the second parent's model or the extra parent registration.

Reproduced in models and real Chromium on both stacks. Start with two empty
Columns in a live Row. Append the pane to the left Column; a controlled bootstrap
hook appends the same pane to the right Column before returning. Left receives
the wrapper, right receives the raw inner model, and the parent ledger has three
entries for two actual parents. Clear both Columns through their public APIs:
the renderer remains open with one cached model, one mount, one phantom parent
and one session-destroy callback. Thus final-parent removal no longer releases
its graph/figure/model ownership. Both native probe servers closed cleanly; the
retained state was measured before session teardown, which eventually cleans it.

Apply pending-acquisition readiness checks at the framework acquisition/reuse
boundary, not only _get_model. Either reject reuse before complete commitment
or provide fully transactional sharing; do not return the temporary inner cache.
Regress dynamic same-root two-parent acquisition during bootstrap, ordinary
post-commit sharing, error/cancellation, final removal and repeated close. This
is a remaining R83 ownership gap, not an ordinary double-mount or R85 queue
regression. Evidence: review_r83_same_root.py, review-r83-same-root-*.log,
review_r87_native.py and review-r87-native-*.log.

### R88 — P2: renderer crashes still produce a clean frontend report

Location: tests/browser/conftest.py:26-33. _FrontendErrors subscribes only to
pageerror. A renderer crash is a separate event, not an uncaught JavaScript
exception. See the [Playwright crash event](https://playwright.dev/python/docs/api/class-page#page-event-crash)
and [pageerror event](https://playwright.dev/python/docs/api/class-page#page-event-page-error).

An actual Chromium Page.crash command was used in an isolated owned context on
each dependency stack. An independent listener observed the crash; after context
closure the unmodified recorder.finish returned successfully and wrote
closed=true, errors=[]. The controlled CDP request's expected target-closed error
was recorded separately, not presented as a product failure. A spontaneous crash
after the last assertion could similarly escape validation when no further page
operation is attempted. Existing R84 negative tests inject JavaScript exceptions,
so they do not cover this event class.

Treat unexpected page crash events as failures for existing and future pages,
retain typed diagnostic records through cleanup, and detach exact owned listeners.
Add a negative regression that cannot pass with a crashed renderer. Preserve
intentional page closure in the disconnect probes. The successful R84 JavaScript
exception fix remains valid; its broader healthy-frontend interpretation needs
this qualification. Crash injection here is Chromium-only on both stacks, not a
WebKit crash or physical-GPU qualification. Evidence: review_r84_crash.py,
review-r84-crash-{current,minimum312}.log and its JSON record.

## Comparison with the implementation plan

| Step | Result of review |
| --- | --- |
| R82 | Final labels refresh is now inside model acquisition and the reported late-refresh leak is fixed. Public preprocessing rollback adds useful protection but its record attribution is incomplete for indirect nested parent mounts (R86). |
| R83 | Partial wrapper/initializer ownership, terminal checks, registration rollback and independent cleanup failures are substantially improved. The reported bootstrap failures are covered; same-root cache reuse can still bypass the guard and strand ownership (R87). |
| R84 | Existing/new page exceptions are observed through context close, JSON survives, and the earlier no-op publication is repaired with actual trace assertions. Crash events remain unobserved (R88). |
| R85 | The obsolete queue, delegation inference and temporary bridges are removed. Native update identity and caller promises stay framework-owned; no recurrence of the retired pre-forward deadlock was found on supported Panel. |

Implementation order and individual commit/push records match the plan. The
original 300-pixel browser fixture adjustment is a fixture layout correction,
not a product gesture delay or forced click. The discovered earlier no-op probe
is explicitly corrected and its old evidence qualified. These are good evidence
practices. The remaining findings qualify the breadth of the ownership and
frontend guarantees, rather than invalidate the corrected positive paths.

## Hacks, regressions and maintainability

R85 is a meaningful simplification. Retiring 17 backport-specific tests alongside
the deleted feature is justified by the explicitly raised supported floor; the
six replacement contracts and real native forwarding cases remain enabled.
All 105 frontend tests run without skips. Native update methods are not wrapped
or replaced by the library. No new timer-based gesture fix, dependency patch,
error-text filter or hidden performance decimation was found.

The acquisition mixin shares useful rollback mechanics, but its generic mutable
root/children dictionary obscures the distinction between a public invocation
and a model attempt. R86 is a concrete consequence. R87 similarly shows that a
correct _get_model boundary is insufficient when Panel can reuse its cache first.
These should be repaired at ownership boundaries, not by adding broad cache scans
or retrying failed builds silently.

Remaining private integrations are localized: Panel model caches/acquisition,
Bokeh callbacks, per-view header identity and Plotly camera hooks. The trusted
new Function factory is still used for lexical isolation; it is not new user-code
evaluation. Broad catches in acquisition/cleanup preserve and report failures;
the intentionally injected probe exceptions do not suppress production errors.
Palette compilation/caching and normal signal/style update paths are unchanged
by the reviewed diff; no new global graph/view registry or numerical buffer copy
was introduced. No fresh speed or memory benchmark was performed.

The owned context extension uses the pinned pytest-playwright artifact close
wrapper. Its 0.10.0 artifact recorder defers final retention decisions until the
teardown report, so source inspection does not support a claim that teardown-only
frontend failures automatically lose traces/screenshots. The crash finding is
about event coverage, not artifact timing.

## Fresh verification and limits

| Fresh check | Result |
| --- | --- |
| Focused configuration/acquisition/lifecycle Python selection | 173 passed per stack; 430/443 visible warnings |
| All shipped frontend suites | 105 passed; zero skipped |
| Native forwarding/disconnect/frontend-guard workflows | 11 passed per engine/stack; Chromium and WebKit |
| Notebook/template source checks | 48 validate |
| R86 model probes | Four ownership violations per stack |
| R87 model and native Chromium probes | Exposed raw model and retained final mount on both stacks |
| R88 actual Chromium crash probes | Crash observed but recorder passed on both stacks |

The healthy native selection covers before/during/after notifications through
one/two hook layers, real plain Panel/2D/3D in-flight publications, surviving 3D
controls, and intentional JavaScript-error negative guards. Strict unexpected
frontend/backend checks remain enabled with acknowledged owned shutdown. The
11 selected cases per engine/stack are not the full 293-case browser suite.
Fault probes record the violated state separately; their diagnostic process exit
is not counted as proof that the desired behavior passed.

No production tests were weakened or skipped. The earlier 1,908 complete Python
passes per stack, full per-step notebook executions, 44 final selected native
cases per engine/stack and isolated-wheel smoke remain historical evidence on
unchanged implementation code. Full Python suites, notebook kernels, fresh
package builds and performance/memory benchmarks were not repeated in this
review. Browser rendering is local automated software-backed rendering, not
physical GPU allocation or deployed Safari/macOS proof.

Raw review source/logs are under build/quality/review-r82-r85-*, review-r83-same-root-*,
review-r87-native-* and review-r84-crash-*; copied native probe server/frontend
records and final normal server logs are retained there. Probe class hooks are
restored in finally blocks, owned contexts/servers are closed, and the two
review-started compatibility containers are restored to stopped state. Existing
course/build-helper containers and unrelated workspace edits are preserved.

[Hosted pipeline 3220544169](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3220544169)
for reviewed HEAD was rechecked: all seven jobs failed before starting with
ci_quota_exceeded. No runner, billing or required gate configuration was changed.
Hosted green CI, deployed browser/OS checks, spoken assistive technology,
physical GPU lifecycle and the separately tracked 100 ms p95 goal remain open.

## Ratings and priority

Engineering judgment on familiar correctness, reliability, maintenance, testing,
compatibility, performance and release-readiness criteria; not certification.
The equally weighted scores round to **3.8/5 stars overall**.

| Criterion | Stars / 5 | Evidence |
| --- | --- | --- |
| API/functionality correctness | 4.0 | Normal selected controls work; reentrant composition still has gaps. |
| Resource ownership and failure recovery | 3.5 | Stronger staged cleanup; R86/R87 reproduce broken ownership. |
| Performance architecture | 4.0 | Scoped update/cache design remains; no fresh benchmark or latency-goal proof. |
| Maintainability | 4.0 | Retired queue and shared mechanics reduce duplication; acquisition identities need clarity. |
| Test effectiveness | 4.0 | Broad regressions and truthful error checks; indirect parent reuse and crash histories missing. |
| Dependency compatibility | 4.0 | Supported native queue boundary is explicit and matched endpoints pass selected checks. |
| Release confidence | 3.0 | Hosted and real-platform/hardware gates remain open. |

Prioritize R86's public-invocation attribution and R87's pending same-root reuse,
then extend R88's crash reporting. Add the exact missing histories and verify
retained caller models are still live, not merely present in a ledger. Keep the
supported dependency floor and the simpler R85 architecture. Further rating gains
should follow those regressions and independent hosted/platform evidence, rather
than another increase in ordinary cleanup case counts alone.
