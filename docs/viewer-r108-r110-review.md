# Review of R108-R110 and private Panel overrides

Reviewed revision: 1352def (production implementation through 4ff5397), against
[the R108-R110 plan](viewer-r108-r110-plan.md) and baseline 38b86f3. This review
changes documentation only. The original R109/R110 fixes are confirmed; three
remaining native ordering histories and one pre-existing Python cleanup gap are
established below. No P0/P1 defect was established.

## Findings

### R111 - P2: retiring a publisher leaves its shared unpublished intent pending

Locations: [viewport.js](../alg_graphs/alg_graphs/viewport.js), lines 74-90,
165-178 and 267-281.

The accepted viewport state belongs to the shared model, but the pending native
publisher/timer belongs to one view. Terminal cleanup cancels that timer and
releases its axes contribution without retiring or transferring its unpublished
accepted intent. The shared state remains native=true, published=false forever
until another genuine input/request supersedes it.

Native reproduction uses three views of one model:

1. Publish [1,3] on all roots under throttle, then accept [7,9] on root A without
   letting its trailing publication run.
2. Remove only A's enclosing host. Its native view aborts; B and C remain alive.
3. Render B normally. Its new autorange is published as a projection because
   pendingViewport() still sees A's cancelled unpublished intent.
4. B and model show approximately [-0.151,2.151], while C remains [1,3]. There is
   no remaining timer or axes job to complete the accepted [7,9] intent; shared
   pendingAxes=0 and published=false.

The final R110 follow-up correctly protects unpublished input during another
root's render, but adds no matching owner-retirement transition. Its exact shared
projection marker suppresses propagation to C, turning an otherwise temporary
projection into lasting model/display divergence. Publishing A's input before
removing its host is a passing control: the surviving roots converge.

This is an ordinary lifecycle/timing history, with no throwing provider. The timer
window is extended to make the order reproducible, not to claim a default gesture
frequency. Define owner-aware cancellation or transfer of still-current native
intent. Never blindly reset shared state when any root closes: a different root
may own newer accepted input. Test owner/non-owner removal, before/after
publication, at least three roots, and subsequent rendering and input recovery.

### R112 - P2: already-published input can still lose to an older native render

Locations: viewport.js:88, :165-178, :341-376 and :505-514.

pendingViewport() protects in-flight owned axes jobs and unpublished native input.
It stops protecting a newer observation once publication has completed and the
owned count is zero, even if an older native Plotly render is still outstanding.
That render has no capture-time intent of its own. Its completion snapshot is
then accepted as new native input at line 178.

The qualified browser case uses one mounted GUI and its actual Refresh button:

1. Hold the real Plotly.react call before its effect, after Panel prepared the
   layout for the refresh. No exception is injected; only dispatch timing is
   controlled, and the original rendering implementation runs on release.
2. Perform a real native relayout to [7,9] while that render is outstanding.
   Before releasing it, both model and display are [7,9], pendingAxes=0, and
   publication is complete.
3. Release the older real render. It restores its prior autorange, approximately
   [-0.191,2.191], and the publisher accepts that completion as newer intent.
   Model and display agree, but the later user viewport is lost.

The previous tests queue an owned request during native rendering, which supplies
an extra protective barrier. An intermediate shared-view Refresh control also
passed when another root caused an owned axes job to remain pending. Neither
establishes the single-view, already-published history. The same loss was first
isolated through the native plot method; the final evidence uses the real GUI
control and native scheduling promise.

This is a controlled late-effect history, not a measured claim about how often
Plotly naturally exposes this window. Order native render work against accepted
input, including published input, and reconcile late effects through the existing
serial barrier. Preserve valid style/data changes and legitimate new layout
intent; blanket suppression of native input during rendering would revive the
original R108 defect. Cover before-effect and after-effect delays, one/shared
roots, all policies and no queued owned viewport request.

### R113 - P2: valid nested axis relayouts are classified as projections

Location: viewport.js:239-255, especially the flat-key-only test at :252.

The new public-event subscription recognizes xaxis.range and indexed flat paths,
but not the valid Plotly payload {xaxis: {range: [7,9]}}. While owned axes work is
pending, that event is treated as a render/size projection, so its real input never
advances capture order.

Hold completion of an actual owned relayout to [1,3], then call real Plotly.relayout
with the nested axis payload. The display and temporary model reach [7,9], but
accepted state remains [1,3]. Releasing the older operation restores model and all
three displays to [1,3]. Repeating the identical history with the flat
{'xaxis.range': [7,9]} payload preserves [7,9] on every root. No provider throws.

Canonicalize supported axis patch forms before classifying provenance, including
nested range/autorange and flat/indexed paths. Continue distinguishing size-only
and non-range styling notifications; treating every relayout as user axis intent
would reintroduce R108's render/resize regressions. Test equivalent forms during
owned work, native rendering, throttle publication and adapter replacement. This
finding concerns supported unmarked Plotly calls; it does not assert that ordinary
mouse gestures emit nested payloads.

### R114 - P2, conditional: one failed Python disconnector skips independent ledgers

Locations: [subscriptions.py](../alg_graphs/alg_graphs/subscriptions.py):116-121,
[graphvisualization_gui.py](../alg_graphs/alg_graphs/graphvisualization_gui.py):883-888
and :2913-2926. See also unwatch_all in lifecycle.py:56-59.

Subscriptions.clear() stops at the first failed disconnector. _disconnect_watchers
calls the GUI ledger before the pane ledger without independent attempts. The
outer close error collector continues other component cleanup, but cannot attempt
the skipped ledger entries. Once close sets closed=true, repeated public close
returns immediately.

On both stacks, narrowly faulting Param.unwatch for the exact last owned watcher
raises the exact original error. All 45 GUI ledger entries and the one pane entry
remain queued, an earlier independent watcher is still registered, and the pane
ledger was not attempted. Repairing the provider and calling close again changes
none of those counts. Explicit private ledger cleanup releases the diagnostic;
that is not evidence of public close recovery.

This requires an injected unwatch failure; normal Param.unwatch did not fail in
these runs. Closed-owner callback guards prevent new viewer updates, so this is a
physical subscription/retained-reference cleanup gap, not evidence of live edits
after close or retained graph-sized buffers. It predates R108-R110 and is a
remaining boundary of the documented R45 independent-cleanup contract. R110's
native cancellation fix does not repair the Python ledger.

Attempt independent ledger entries, both ledgers and dependency watcher releases;
preserve all original failures and unfinished exact handles. Define how failed
releases can resume without reopening a terminal viewer or repeating completed
work. Cover before/after-effect failures, multiple failures, construction rollback,
mounted/unmounted owners and caller-owned subscriptions.

## Comparison with the implementation plan

| Step | Confirmed | Remaining boundary |
| --- | --- | --- |
| R108 | Capture-time sequence shared across roots; exact echoes/projections; trailing callback invalidation; newer native input during owned work; published-native reconciliation across replacement; late unpublished-input projection correction. | Unpublished shared state outlives its publisher (R111); published input is not protected from an older native render with no owned barrier (R112); nested input provenance is missed (R113). |
| R109 | Prepare/commit/retire child journals, exact before/after-effect rollback, explicit incomplete-child retry, prior usable publisher, post-commit retirement errors, current trailing input carry, healthy resource budgets and retired-setter collection. | No new counterexample established for its original acceptance histories. Native readiness and publisher readiness intentionally describe different scopes. |
| R110 | Timers, input subscriptions, every active lease/current queue and rendered flag are attempted independently; exact failed timer handles remain retryable and callbacks inert. | Physical native cancellation leaves shared semantic intent unresolved (R111). Python ledger independence remains a separate pre-existing gap (R114). |

The work followed ordered commits and documented the late R108 extension instead
of concealing it. Original fixes and passing controls are credited. The remaining
problems cross state owners, producers and phases; more first-installation tests
alone cannot establish the whole protocol.

## Hack and private-boundary audit

There are substantial deliberate compatibility workarounds. The private native
pending-array truncation depends on Panel detaching that exact array and checking
its remaining length between awaits. Replacing the private viewport factory and
reimplementing leading/latest-trailing throttle is another maintained algorithm.
The guards also depend on private render/promise/flag state, wrapper caches and
parent traversal. Camera capture reads Plotly's private scene and wraps Panel's
layout preparation. Python subclasses route private model acquisition, serialization,
source equality, message hooks and cleanup. These are real maintenance liabilities.

The work is scoped to owned instances/resources, uses public abort state and
public Plotly event APIs where available, and journals attempted releases. No
production global prototype/dependency patch, blanket error filter, browser-version
sniff, forced click or permanent polling loop was found in R108-R110. The native
queue body is not copied. Bounded healthy timer/guard/subscription tests and forced
GC of replaced setters pass. Separate camera and viewport acquisition protocols
still coexist; this is not one unified frontend lifecycle implementation.

Private compatibility is defensible where the public integration lacks required
semantics, but it does not excuse viewer-owned protocol bugs. R111-R114 are not
HoloViews bugs. The native ordering findings arise in this viewer's compatibility
logic; they are not established new defects in Plotly's rendering implementation.
The Python cleanup gap is also viewer-owned. Raising the dependency floor did not
supply these higher-level ownership/order contracts.

Other broad catches were inspected rather than automatically labelled hacks.
Optional prewarm, cosmetic styling and debug fallbacks are distinct from core
projection/render failure handling; input validation and unchanged source-equality
fallbacks have their own tests. No new concrete regression in those paths was
established in this review. Performance architecture retains immutable bounded
palettes and numeric-buffer identity; new event capture clones axis snapshots and schedules microtasks, but
representative input-to-paint p95 and retained CPU/GPU memory have not
been requalified. Resource-count/GC checks are not those performance measurements.

## Rating: 3.9/5

Same seven equally weighted criteria: 27.3/7 = **3.9/5**. The previous 4.1 was an
implementation self-assessment before these fresh cross-phase histories.
The original corrections improve recovery, but three native ordering gaps without throwing providers
and a conditional independent-cleanup gap limit the full-lifetime guarantee.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.0 | Original cases pass; later native input can still be lost and surviving roots can diverge. |
| Ownership/recovery | 4.0 | Publisher child and native cancellation journals improve; shared intent retirement and Python ledger cleanup remain incomplete. |
| Performance architecture | 4.0 | Bounded healthy resources, palettes and buffers remain; no new full p95/heap/GPU qualification. |
| Maintainability | 3.5 | Common journals help, but the private boundary and overlapping state protocols remain large. |
| Test effectiveness | 4.6 | Strong strict dual-stack checks and baseline controls; remaining producer/owner combinations escape the shipped suite. |
| Dependency compatibility | 4.2 | Both pinned native contracts are exercised; the whole allowed version/platform space is not qualified. |
| Release confidence | 3.0 | Hosted quota, deployed OS/spoken AT, physical GPU and representative performance gates remain open. |

## How to improve the rating

Address R111 first by giving shared unpublished intent an owner-aware retirement
or transfer rule. Address R112 with native-render ordering/reconciliation that
protects newer published input without dropping new data/style or intentional
layout updates. Address R113 by normalizing equivalent input patch forms. Then
address R114 by applying independent-release/error preservation to the Python
subscription ledgers and documenting safe retry of unfinished releases.

Add a small explicit protocol model and deterministic generated event histories
across producers, owners, policy changes, publication, render effects and removal.
Assert model, every surviving display, current intent, outstanding resources and
observable errors after settlement. Keep native browser controls and source-failing
counterexamples; synthetic fixtures alone do not establish this boundary. Correct
and independently verified fixes could support about 4.2/5, not an automatic
increase based on test count.

For 4.5+, shrink private coupling through qualified public/upstream publication,
settled-camera and cancellation contracts, with adapter-removal regressions. Compare
an owned frontend prototype against the complete binary transport, notebook,
sharing, accessibility and performance requirements before another rewrite. Obtain
hosted execution without weakened gates, verify target Windows/macOS browsers and
spoken assistive technology, exercise physical-GPU disposal, and rerun matched
representative p95 and retained-memory budgets including prewarm and shared roots.
No upstream messages, deployment or billing/runner changes are part of this review.

## Verification record

Fresh verification against the reviewed source:

| Check | Current stack | Minimum stack |
| --- | --- | --- |
| Full Python suite | 2,030 passed | 2,030 passed |
| Companion, lifecycle and signal notebooks | Three executed | Three executed |
| Affected Chromium regression matrix | 157 passed | 157 passed |
| Affected WebKit regression matrix | 157 passed | 157 passed |
| Fresh editable/isolated-wheel smoke | Passed | Passed |
| All shipped Python/JS source/assets against installed source and fresh wheel | 34 files match byte for byte | 34 files match byte for byte |

All 402 shipped JavaScript tests pass on Node 25.2.1. All 55 notebook/template
sources validate. Ordinary regression browser contexts are closed and error-free;
explicit negative fault contexts retain their exact expected errors. Both engines'
owned regression servers on both stacks acknowledge zero-connection shutdown.
Existing dependency, kernel transport and pytest-playwright deprecations/warnings
remain visible. These passes do not cover the new counterexamples.

Qualified native diagnostics are distinct from passing regression tests: five
histories per engine/stack give 12 counterexample histories and eight passing
controls. They use actual Plotly operations, the actual single-view Refresh control
for R112, and a test-only extra host for the three-view histories. All diagnostic
contexts close without frontend errors and their four servers also acknowledge
zero-connection shutdown. Both conditional Python cleanup probes reproduce the
same 45/1 retained ledger counts and exact original failure.

Final diagnostic evidence is review-r108-r110-qualified-*.log; ordinary baseline
verification is review-r108-r110-*-verify.log. Logs, scripts, native records,
source-qualified proof, source/wheel fingerprints and per-stack archives stay under
ignored build/quality. Earlier investigative trials remain retained but are not
final evidence. In particular, an initial removal probe edited the shared wrapper
model and removed every view; the qualified probe removes one distinct host and
asserts both survivors are alive. An intermediate shared-view Refresh control
retained an owned barrier; the qualified R112 probe uses the ordinary single-view
GUI and records pendingAxes=0 before the late effect. No production code or
regression expectation is changed to make a diagnostic pass.

Reviewed-revision hosted [pipeline 3223229483](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223229483)
remains blocked: all seven jobs report ci_quota_exceeded with started_at=null.
No runner, billing or gate was changed. Local acceptance is not green hosted CI.
The two review-started compatibility containers were restored to stopped state
after evidence collection. Existing course/build services and unrelated
main-checkout edits are preserved. No generated notebook output is committed.
