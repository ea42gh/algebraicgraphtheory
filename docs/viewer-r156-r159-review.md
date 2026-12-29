# Independent review of R156–R159 and adapter retirement

Reviewed source: ba92340291e9aaa76f05c875597cf02b258fd1f9. Compare the
[implementation plan](viewer-r156-r159-plan.md) and [results](viewer-r156-r159-results.md).
The [follow-up run](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52398713256)
completed with one current-stack WebKit failure; ten jobs passed and dependent
browser coverage was skipped. R163 below records the failure analysis.
Post-review corrections and completed checks are recorded in the
[retirement results](viewer-adapter-retirement-results.md).

## Findings

### R160 — P2: partial shared-pane cleanup can lose caller publication

In subscriptions.py the modern cleanup restores an inactive local function, but
a borrowed upstream dispatcher can already have replaced a caller's older live
route. R156's combined test mutates the model inside its owned handler, so its
assertion that some push occurred does not establish caller-only publication.

A same-document/different-Comm probe mounts A, registers a late nonmutating owned
callback, mounts B, then cleans B while A remains live. On Panel 1.12 the caller
and owned bodies both run, but notebook pushes fall from one to zero. The minimum
adapter also loses publication after partial shared-pane cleanup (and leaves its
Document held in this probe). This is a raw-model composition boundary, not a
reproduced ordinary single-pane GUI rendering failure or a new cross-document
promise. Exact final restoration and explicit disconnect counterexamples fixed
by R156 still pass. The better response is to retire the raw size-control path,
not add another dispatcher registry. Preserve caller callbacks, native release
semantics and owned close through public Panel widgets/Param subscriptions.

### R161 — P2: Python diagnostic owner discards retry access after failed cleanup

The JavaScript observer correctly retains pending releases, but the Python
_camera_failure_evidence finally block unconditionally disposes its JSHandle
even when state.dispose failed. Pending native listeners then retain state until
context destruction while the helper has discarded the handle needed for repair
and retry. The Python mock test asserts handle disposal without establishing
native release; R157's direct JS/native tests repair before destroying the handle.
This is a test-infrastructure lifecycle gap, not a production viewer leak.

Use a test-owned deferred finalizer registered before attachment. Advance the
listener and handle release stages separately; retain the handle until listener
release succeeds. Preserve an existing primary failure, independently report
cleanup errors and verify repair through the same retained owner on a live page.
Context destruction remains the fallback for an unrepaired failed test.

### R162 — P3: formatting a diagnostic error can itself escape the observer

recordError calls String(error) outside a guard. A model getter throwing an
object whose toString throws produces an escaped error-conversion exception and
no recorded diagnostic error. The Node probe exercises the actual observer file.
Thus this fault observer can perturb the emitting application rather than record
a partial observation. Compute a safe message before ring eviction, retain an
explicit unprintable-error message and preserve bounded total failure counts.
Test ordinary/unprintable thrown values, recovery and inert retirement.

## Plan comparison and hacks

R156 implements final exact restoration, but its live-publication test is weaker
than its name suggests (R160). R157 implements prepared JS ownership, independent
release/reentry and unique concurrent namespaces; the outer Python lifetime is
incomplete (R161). R158 bounds both rings and retains dropped-error totals, with
the error-conversion hole in R162. R159 separately validates committed paths,
shapes/dtypes and buffer identities and includes genuine symmetric-loss controls;
no normal-provider source loss or new rendering regression is reproduced.

At the reviewed baseline, compatibility debt includes the minimum/current raw Bokeh pane subclasses,
private callback/root ledgers, Param watcher inventories, pn.Param._widgets,
nullable/LiteralInput projection overrides, camera/viewport private methods and
completion queues, tab-header factories/wrappers, accessibility reconciliation
and Plotly preparation/equality overrides. These are not all upstream defects.
Public pn.Param.widget(name) is a factory on both stacks, not retrieval of the
existing displayed object; using it as a getter would add duplicate linked
widgets. A public replacement must retain exact displayed identities.

No new gesture retries, widened camera target, promise draining, production
container-copy fallback or dependency-floor change was found in R156–R159.
The original rare camera timeout remains unexplained. Saved upstream candidates
remain deferred; no Panel/Plotly/Param/HoloViews PR is authorized or established
by these new local defects. HoloViews is not the active rendering path.

## Assessment

Reviewed baseline: **4.6/5**. The corrections have meaningful sensitive tests and
strong local qualification, but the three remaining boundaries reduce confidence
from the handoff's 4.7. Prioritize R160 through removal of both raw callback
adapters, fix the diagnostic owner/formatting boundaries, then qualify the new
source. Further improvement needs supported widget identity/event/disposal APIs,
representative end-to-end latency/retained-memory budgets and native desktop,
spoken-AT and physical-GPU qualification. These are not closed by more green
repetitions. Post-change evidence/rating belongs in the linked retirement results.


## Follow-up CI finding R163 — P2: SAVE-feedback test starts before RESTORE acknowledgement

Run 52398713256 completed with ten successful jobs, one current/WebKit-0 failure
and skipped dependent coverage. The failed R60 contrast/focus case has backend
epoch 1/radius 2.0 and a native radius-2.1 commit stamped revision 0. Its screenshot
still shows SAVED. The trace establishes that the test began its next gesture
before the frontend saw RESTORE's new epoch; SAVED was already visible before
RESTORE and could not acknowledge it. This is separate evidence from the older
unlocalized rapid-camera timeout.

The accessibility case needs a fresh test-owned RESTORE completion receipt and
frontend revision acknowledgement before beginning its next gesture. Keep
contrast, keyboard focus, the native input and all thresholds unchanged. Qualify
the wait with a held-revision negative control; do not retry input, drain mutable
Plotly promises or claim new pre-acknowledgement gesture semantics. The existing
policy rejects gestures from an older camera epoch. A public camera transaction/
readiness API and explicit busy/input policy remain longer-term retirement work.
