# Independent review of R93-R96 and the Panel compatibility boundary

Reviewed HEAD: aac074c. Compare the [ordered plan](viewer-r93-r96-plan.md),
[implementation results](viewer-r93-r96-results.md), and production diff from
1c2721f. This review changes documentation only. Diagnostic source/logs and
version/source fingerprints remain under ignored build/quality/.

**Overall: 3.7/5 stars.** The original queued-generation deadlock, direct-container
counterexamples within the revised contract, camera backlog and viewport-stage
faults are improved. Four remaining P2 findings concern native terminal work,
parent publication after failure, camera retirement and late viewport commitment.
All four reproduce with shipped JavaScript and in native Chromium/WebKit on both
supported dependency stacks. The previous 4.0 was an implementation assessment;
it overstates the composed lifecycle/recovery guarantee after these probes.

## Findings

### R97 - P2: terminal native work can outlive the new render-state guard

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L120),
[viewport.js](../alg_graphs/alg_graphs/viewport.js#L132), and
[camera_pane.py](../alg_graphs/alg_graphs/camera_pane.py#L208).

The new _rendered=false assignment belongs to one installed remove wrapper.
Explicit adapter retirement restores the prior remove function without changing
the live render flag, as intended for replacement. A later native removal can
therefore bypass the terminal guard. Native queued renders also have a different
lifetime from the owned viewport/camera queue: clearing the model's data/layout
can schedule another Panel plot, and Panel's native scheduling path does not
check terminal removal before dispatching it.

Two native histories establish distinct parts of the gap:

- Retire the real initializer adapters, queue the real throttled resize twice,
  then remove the plot through native parent publication. The view is removed
  from its parent's registry, but _rendered remains true. The trailing callback
  calls Plotly.relayout on the purged container and produces native errors such
  as _guiEditing being unavailable. No property/listener failure is injected.
- Hold completion of a real refresh after Plotly.react has rendered, call the
  public owner.close(), wait until the plot has left the DOM, then release the
  native completion. One new Plotly.react dispatch occurs after purge on a
  disconnected container, and _fullLayout exists again. Both engines/stacks
  report purge=1, post-purge renders=1 and connected=false. This is new work after
  removal, not simply permission for the already-started render to finish.

A later-native-remove caller replacement is a separate control: public close
preserves its ownership and the helper handles retire, but the render flag and
full layout remain live. That observation is not counted as an additional helper
leak or a separate finding. Custom caller ownership is not a license to overwrite
its methods.

The shipped-source probe also confirms retire-then-remove leaves the flag true.
These observations establish post-terminal work and queued-callback errors, not
measured GPU leakage or universal failure of every normal close. The public-close
history does not reopen the terminal GUI. Explicit adapter retirement remains a
separate supported internal lifetime from closing the Python owner.

Correction: give the native view a durable terminal-work contract, separate from
replaceable adapter ownership. Native render scheduling/completion and queued
resizes must respect it, even when the adapter has retired. Prefer an upstream
native lifecycle correction with these reproducers; one boolean assignment in a
restorable wrapper is insufficient. Keep caller handles intact and test the actual
public close path with queued native work as well as idle removal/replacement.

### R98 - P2: synchronous cleanup reporting aborts native parent publication

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L132),
[camera_pane.js](../alg_graphs/alg_graphs/camera_pane.js#L127), and
[test_controls.py](../tests/browser/test_controls.py#L2587).

The composed remove delegates now attempt native removal after an owned cleanup
failure, which fixes the original viewport counterexample. They then throw the
recorded errors synchronously. Bokeh's native child builder deletes each current
entry before calling its remove method, but it does not finish the remaining
removals/new builds after that call throws.

The real parent probe replaces the wrapper's children with an existing caller
widget model and injects an after-effect viewport-method restoration error. Native
Plotly removal executes and its render flag becomes false. The parent logically
contains the caller, but the native caller view is never built; the old initializer
view remains in the child registry. This happens on both stacks and both engines.
The first removed plot is correctly deleted from the registry; the defect is the
remaining publication work being aborted, not that first entry surviving.

The committed fault test avoids this exact production path. Its added remove
wrapper catches the injected Error instances, directly calls the saved viewport
disposer twice, optionally repeats native removal, and returns normally. That lets
the parent builder continue. It is a documented, narrowly typed recovery caller,
not a production error filter or an attempt to conceal unrelated errors. However,
its passing result demonstrates recovery with that caller installed, rather than
recovery of the unmodified parent boundary. The review probe removes that extra
caller and observes the aborted publication plus the original frontend error.

Scope: controlled restoration failure during parent publication. It does not
claim normal successful parent updates fail. Error visibility is preserved; the
missing guarantee is completion of independent parent work and a usable recovery
path. Merely catching all production failures would erase required evidence.

Correction: define how cleanup errors are reported without interrupting the
parent's critical child-publication stage, or obtain an upstream parent operation
that completes independent stages before reporting them. Add a production-equivalent
negative probe without an application-installed recovery wrapper. Verify sibling
retirement, new caller construction, registry contents, retry and later updates;
keep exact typed errors observable.

### R99 - P2: camera retirement loses its retry handle before cleanup completes

References: [camera_pane.js](../alg_graphs/alg_graphs/camera_pane.js#L107),
[camera_pane.js](../alg_graphs/alg_graphs/camera_pane.js#L119), and
[camera_pane.js](../alg_graphs/alg_graphs/camera_pane.js#L66).

The viewport disposer now separates retired from cleanupComplete. The camera
disposer still sets retired immediately, returns on every subsequent call, and
deletes its helper even if a listener removal failed before taking effect.
Gesture callbacks themselves do not check retirement before beginning new frame
capture and publishing relayout_data.

The shipped-source probe throws once before the wheel listener is removed. Other
stages run and the error is reported, but one wheel listener remains, the camera
helper is absent, and calling the saved disposer does nothing. Invoking the still-
registered callback starts frames and publishes model data after retirement.

The native 3D probe captures the exact callback from the failed removeEventListener
call, restores the native remover, retries the saved disposer and invokes that
retained callback. A real native camera snapshot is subsequently published despite
the missing camera helper. Both engines/stacks reproduce it. This isolates the
retired callback from Plotly's other wheel handling. The Node probe separately
verifies it remains registered.

Scope: an injected before-effect listener failure; normal DOM removals are not
claimed to throw routinely. This is a remaining gap in unchanged camera cleanup,
not a regression in the new viewport retry implementation. The current native
camera-fault tests throw after the listener has already been removed, so they
cannot detect it. A failed retired callback can still do new work, beyond simply
being an unavoidable reference retained by a caller.

Correction: retain incomplete camera stage ownership for retry, as the viewport
now does, and make every retired gesture/capture entry point inert. Cover before-
and after-effect failures, repeated retirement, a live replacement, a retained old
callback, listener counts, pending frames and publications after retirement.

### R100 - P2: replacement during final viewport commitment drops new intent

References: [viewport.js](../alg_graphs/alg_graphs/viewport.js#L61),
[viewport.js](../alg_graphs/alg_graphs/viewport.js#L80), and
[viewport.js](../alg_graphs/alg_graphs/viewport.js#L110).

Before assigning the reconciled model viewport, the old operation sets applying
false while _settingViewport remains true until finally. A synchronous observer
of that model commitment can retire/reinstall the adapter and submit new intent.
Disposal sees applying=false and does not clear the old setting flag. The new
adapter sees _settingViewport=true, treats the external request as a native self-
observation, and immediately resolves without queuing it.

The shipped-source probe reproduces this in the final property setter. A native
probe holds a real refresh, registers a real Bokeh viewport-change observer, and
replaces the adapters only when the original request is reconciled after native
render self-observation. That observer submits [7,9]. Both chains settle with one
axis relayout, the model requesting [7,9], and the displayed axes still [1,3].
Both engines/stacks agree. No rendering failure or property exception is injected.

Scope: synchronous reentrant replacement on the same live native view, not a
claim that ordinary tab changes or every viewport edit lose their request. The
R93 dependency cycle is fixed. This is a later phase of its replacement protocol;
the R96 active-operation flag test covers replacement while applying=true and
misses the final commitment interval where applying has already become false.

Correction: distinguish ownership of the native setting flag from suppression of
self-observation during publication. A successor's external intent must survive
that interval and execute after the prior continuation. Add final-commit observers,
replacement, coalesced intent and following recovery to whole-lifetime tests;
require native/model convergence as well as promise settlement.

## Plan comparison and hack assessment

| Step | Assessment |
| --- | --- |
| R93 | Original queued-generation cycle corrected; final-commit replacement still loses intent (R100). |
| R94 | The revised capability contract is implemented and tested. Explicit FlexBox rejection/retry and unsupported Accordion construction-time mutation are disclosed limits, not silently restored full support. |
| R95 | Opt-in bounded camera intent, ordered generic operations and barriers are sound in the reviewed cases. No additional confirmed camera-coalescing regression found. Timing claims remain correctly limited. |
| R96 | Independent viewport cleanup/native attempts and retry improve the original faults. Terminal native work, real parent propagation and camera-side completeness remain open (R97-R99). |

The Bokeh 3.10.2 floor is a justified upstream patch adoption. Both endpoints use
it successfully; no new evidence calls for changing Python/Panel/Param/Plotly
bounds. HoloViews is absent from this viewer path. The issues above combine our
ownership/reporting decisions with Panel/Bokeh native lifecycle behavior; they
are not evidence of new Plotly algorithm defects.

No new global/prototype patch, production error filter, forced click or gesture
sleep was found in the R93-R96 production diff. The runtime still monkeypatches
private live Panel methods and promise state. Exact function-identity guards help
preserve later owners but do not define a durable native terminal state. The
_rendered shim is localized and has a removal criterion; it remains narrower
than the native-work lifecycle it tries to protect.

The fault-test recovery wrapper is the most significant testing accommodation.
Keep it as a recovery-capable-caller test, but do not treat it as an unmodified
production-parent cleanup test. The different camera/viewport retry protocols
and the overloaded applying flag show why another layer of isolated wrappers is
unlikely to improve maintainability. Define explicit terminal, generation, native
work and reporting boundaries, then reduce compatibility code when upstream
behavior satisfies the same histories.

The new camera timing helper/raw fixture are local ignored artifacts, while the
portable structural regressions are committed. That limitation is disclosed.
Promote the exact matched timing driver into maintained tooling if those numbers
are to become a reproducible release gate from a fresh checkout.

## Fresh evidence and limits

| Check | Fresh result |
| --- | --- |
| Configuration and focused Python lifecycle/acquisition/camera tests | 93 + 211 = 304 passed per stack |
| All shipped JavaScript suites | 169 passed, zero skipped |
| Selected browser acceptance matrix | 35 passed per stack/engine job, 140 cases across all four jobs |
| Notebook/template source validation | All 51 validate |
| Additional shipped-source probes | Confirm terminal guard bypass, aborted sibling removal, camera callback publication and final-commit loss |
| Additional native histories | Six per stack/engine job; all four findings reproduce; contexts close and owned servers acknowledge exit=0 |
| Hosted CI | Seven jobs fail before execution with ci_quota_exceeded |

The six native histories are adapter retirement plus queued resize/removal,
a later-native-remove caller control, actual public close during a held native
refresh, unhandled parent publication failure, before-effect wheel removal and
viewport-commit replacement. They record violated expectations and are not
counted as passing acceptance tests. Errors from the negative diagnostics are
retained through context closure rather than filtered. Held promises control
completion of actual Plotly work; no gesture timing is delayed to obtain a pass.

The complete 2,016 Python passes per stack, per-step notebook execution, wheel
smoke and five-pair camera timings remain prior implementation evidence. Full
Python suites, notebook kernels, fresh package builds and performance/memory
benchmarks were not repeated during this documentation-only review. The 35 cases
are selected affected UI coverage, not all 366 browser cases. Software-rendered
Linux Chromium/WebKit do not qualify deployed Safari/macOS, spoken accessibility
or physical GPU allocation/lifecycle.

Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24.
Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5 / Plotly 7.2.
Both use Bokeh 3.10.2 and Playwright 1.66. These Plotly numbers are Python-package
versions; native diagnostic URLs identify Panel's bundled Plotly JS 3.1.0.
Installed runtime asset/source hashes match the reviewed checkout on both stacks.

Raw source/logs: build/quality/review_r93_r96_{async.cjs,native.py,checks.py},
review-r93-r96-{async,current,minimum,frontend,notebook-sources}.log, native-
{current,minimum}-{chromium,webkit}.log and hosted-ci.json. Development probes
corrected an assumption that native purge would leave fullLayout absent after
close; the later render is itself part of R97. Collected fixtures, frontend/backend
records and version/source hashes are under build/quality/review-r93-r96-evidence/.
Review-started compatibility containers are stopped; pre-existing course/build
services and unrelated main-checkout changes are preserved.

Hosted pipeline for reviewed aac074c:
[3222503629](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3222503629). All seven jobs have
failure_reason=ci_quota_exceeded and started_at=null. No billing, runner or gate
was changed. This remains an external execution blocker, not a green CI result.

## Rating and improvement priorities

Independent engineering judgment using the same seven equally weighted criteria.
The mean is 25.7/7 = 3.67, rounded to **3.7/5**. It credits the corrected original
counterexamples and camera bounds while incorporating the new composed histories;
the previous 4.0 was a self-assessment after implementation.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 3.8 | Broad ordinary behavior passes; final intent and terminal native-work convergence remain incomplete. |
| Ownership/recovery | 3.5 | Viewport stages improve, but camera retry and unmodified parent reporting still have gaps. |
| Performance architecture | 4.0 | Bounded camera segments are useful; no new full p95/heap evidence and native work can dispatch after close. |
| Maintainability | 3.2 | Scoped private hooks now implement multiple partially different lifetime/reporting protocols. |
| Test effectiveness | 4.2 | Strong real tests and negative guards; the recovery shim and missing lifetime-phase combinations limit their conclusions. |
| Dependency compatibility | 4.0 | Both tested endpoints match; the patch floor remains justified, but not the full declared version Cartesian product. |
| Release confidence | 3.0 | Hosted and deployed accessibility/GPU/platform gates remain open. |

First define and verify durable terminal native work (R97), then production-safe
parent failure reporting (R98), complete camera retirement (R99), and viewport
commit-phase flag ownership (R100). Preserve native/model convergence, exact caller
ownership and typed error observability as simultaneous invariants. Promote the
fresh probes into desired-behavior regressions; retain ordinary controls and the
existing recovery-capable caller test as a separate contract.

A cohesive lifecycle contract, rather than more local success-case patches, could
support a rating around 4.2 after independent verification. A 4.5+ assessment also
needs green hosted execution, full deployed browser/OS and spoken-AT/physical-GPU
checks, maintained reproducible benchmarks and measured full latency/memory
budgets. Test counts alone cannot supply those guarantees.
