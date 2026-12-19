# R108-R110 results

Baseline: 38b86f3. See [the ordered plan](viewer-r108-r110-plan.md) and
[the companion notebook](../notebooks/viewer_r108_r110_remediation.ipynb).
Raw logs, failing-source controls, executed notebooks, strict browser records and
source/wheel comparisons stay under ignored build/quality and build/executed.

## R108: order native and owned viewport intent

Native observations receive a monotonic sequence when captured, before throttle
delay. Distinct accepted model requests advance the same shared-model sequence; exact
publication echoes do not. Delayed native callbacks and owned jobs check their
sequence before publishing/dispatching/committing. Shared model state retains that order and the pending-axis count across roots;
each native controller retains its own in-flight barrier across adapter replacement.

A newer native observation can publish while the controller owns an older axis
flag lease. If older in-flight work can change the display, the current adapter
reconciles the observation behind the existing promise barrier. It also reconciles
an observation that no longer matches the display when its delayed publication
runs. Normal already-displayed native input creates no extra Plotly operation.

Twenty-nine new shipped-source cases cover both orders, all policies, late native
operation effects and adapter replacement. Eleven browser cases use actual Plotly
relayout, controlled timers/completions, two shared roots, replacement, refresh and
public close with an independent caller. The existing observer, camera, lifecycle
and ordering controls remain part of validation. No graph-sized snapshot, numeric
buffer or color-map change is introduced.

The first notebook run exposed a verification-cell error: GUI close clears its
pane reference. The corrected cell retains the pane before close and checks its
models afterward. Initial logs are retained; this was not a production failure.


Existing browser checks exposed a regression in the first sequence-only attempt:
render-completion axis snapshots were incorrectly accepted as new input. The final
protocol preserves those temporary model projections and commit-time observer
semantics, but marks their exact synchronous echo across shared roots so they do
not advance accepted intent. Two scoped public Plotly event subscriptions capture
actual input during native rendering before Panel's callbacks; their setup/rollback
and native-lifetime cleanup use the same acquisition journal. No callback body,
container event method or global prototype is patched. Initial failed ordering logs
are retained and excluded from final acceptance evidence.


The final R108 cases are compared with the preceding committed source; all pass with the correction. Strict quick browser checks
also caught purge-before-abort teardown of Plotly's event API. Cleanup now recognizes
the already-purged terminal state while preserving errors for a broken live provider;
both branches have regressions. Final acceptance uses separate r108-accepted paths.


WebKit exposed a cross-root gap in the first per-view epoch design: one root's
old commit/render could revoke another root's accepted intent. The final state is
shared by the model, while pending operations remain owned by their native view.
Terminal/abort release of that view's contribution prevents a held removed view
from keeping other roots in a pending state. Native input is captured before
Panel's callbacks but published after native relayout-data processing, preserving
callback ordering. A shared-root fixture explicitly follows Bokeh's equal-value
notification semantics. All superseded results remain retained.


The native event trace identified late size-only Plotly relayout notifications as
another projection source, even after _reacting clears. Axis range/autorange events
capture input; size-only events preserve outstanding intent. Nested event frames
are consumed at native viewport processing and abandoned frames are released at
turn end. Equal-model input still advances capture order, while stale work reconciles
only published native intent: explicitly cancelled owned requests are not revived,
and an unpublished throttled observation is not prematurely published. Regression
cases cover these distinctions and preserve native relayout-data observer ordering.


Final R108 acceptance: 365 JavaScript tests pass. The new histories give 23
failures and six passing controls against 38b86f3, then all 29 pass with the fix.
Both stacks pass 93 configuration and 224 model checks, all three executed
notebooks, isolated-wheel smoke, and 33 browser tests per engine (132 total).
All 34 shipped Python/JavaScript source and asset bytes match the tested source
and isolated wheels on both stacks. Strict frontend recording remained enabled.
The external pytest-playwright fixture deprecation warning remains visible.
R109 and R110 are still pending; no new overall rating is claimed at this stage.


## R109: transactional publisher replacement

The native owner now prepares a publisher child journal, commits its exact binding,
then retires the previous child. Failed preparation leaves the prior publisher and
its timer usable. Failed rollback retains the original binding for explicit
retryPublisherConfiguration(); publisherReady distinguishes binding readiness from
native guard readiness. Later binding owners are preserved. A committed replacement
remains usable if retirement fails. Still-current trailing native input is carried
across a successful policy/render reconfiguration instead of being discarded.

Timer leases become inert before physical clear, retain exact failed handles for
retry, and use identity checks to protect successors. Successful children release
rollback references; a forced-GC regression verifies that 50 replaced setters are
collectible. The existing 50-cycle timer/guard/subscription budget still passes.
All 380 JavaScript tests pass, including 15 new R109 cases. The ten initial active
configuration cases were run against R108 before applying the correction; failures
are retained in r109-red.log. The final full baseline comparison gives 14
failing behavior/recovery cases and one passing GC control (r109-red-all.log).
Publication behavior is asserted before the new readiness diagnostic, and the
GC subprocess receives the actual tested source rather than rereading the checkout.
Eight new native browser cases cover before/after
assignment under every policy plus setup/rollback recovery through actual policy
and render entry points. No global provider override ships in the library.


R109 final acceptance passes on both dependency stacks: all three notebooks,
editable/isolated-wheel smoke, and 41 Chromium plus 41 WebKit cases per stack
(164 browser checks). All 34 shipped source/asset bytes match installed source
and isolated wheels. Notebook source checks pass with cleared outputs. The
external pytest-playwright deprecation remains visible. Initial WebKit diagnostic
results are separate from the r109-accepted logs used for acceptance.


## R110: independent native cancellation

Terminal intent now attempts publisher timers, input subscriptions, every tracked
active native array, and the current queue independently. Termination also attempts
unfinished installation rollback and the rendered flag even if another stage
fails. Exact single errors and aggregate leaves remain observable. Failed timer
leases stay owned for retry and their callbacks are immediately inert. No native
queue implementation is copied: the version-qualified exact-array cancellation
contract remains documented compatibility debt.

Twenty new shipped-source cases fail against R109 and pass with the correction;
all 400 JavaScript tests pass. They cover two active drains plus the current queue,
relayout/restyle/mixed batches, 2D/3D, terminal/abort/remove routes, and simultaneous
timer/input/queue/flag faults followed by retry. The native browser cases hold real
Panel drains and real Plotly operations. In 3D they deliberately construct a native
Cartesian timer through the setter; this does not claim normal camera gestures
create that timer. Faults are scoped to the exact owned timer ID and providers are
restored before leaving each diagnostic.


The initial native-browser harness armed the timer fault before the first annotation
operation. Native viewport processing therefore failed before the intended drain
pause. The corrected harness first pauses the actual native operation, then creates
a native trailing timer from the current viewport and scopes the fault to its exact
ID. Both 2D and 3D use this explicit native timer construction. Initial failures
remain in r110-probe-webkit.log and are excluded from final acceptance. A text
encoding error in the new notebook/plan/results titles was also corrected; no
existing notebook or documentation prose was changed.


## Rating and remaining improvement work

Final implementation assessment after local acceptance: **4.1/5**,
up from the preceding independent review's 3.9/5. The same seven equally weighted
criteria total 28.7/7. This is engineering judgment, not certification or an
independent post-implementation review.

| Criterion | Stars / 5 | Evidence and limit |
| --- | --- | --- |
| Correctness | 4.5 | Native/owned intent has a common capture order; render/resize projections and exact echoes are distinct. |
| Ownership/recovery | 4.6 | Active replacement is transactional; incomplete child cleanup remains retryable; independent cancellation preserves all failures. |
| Performance architecture | 4.0 | Healthy timer/guard/subscription budgets and retired-closure collection pass; no full input-to-paint or CPU/GPU retained-memory qualification was rerun. |
| Maintainability | 3.7 | Publisher children reuse the acquisition journal, but the private frontend boundary remains substantial. |
| Test effectiveness | 4.7 | Counterexamples fail on preceding source; native shared-root, policy/render, removal and multi-fault histories are covered. This is finite scenario coverage, not a proof of arbitrary provider behavior. |
| Dependency compatibility | 4.2 | Both pinned dependency stacks and isolated wheels are checked; the complete allowed version/platform space is not qualified. |
| Release confidence | 3.0 | Hosted quota, deployed OS, spoken assistive technology, physical GPU and full performance gates remain open. |

For a higher rating, first obtain hosted execution of the existing gates without
changing their assertions, then qualify target Windows/macOS browsers, spoken
screen readers and physical-GPU disposal. Rerun matched representative p95
input-to-paint and retained CPU/GPU memory budgets, including prewarm and shared
roots. Reduce private coupling through qualified public/upstream publication,
settled-camera and cancellation APIs, with explicit adapter-removal regressions.
An owned frontend prototype should be compared against the full notebook,
transport, sharing, accessibility and performance requirements before choosing
another rewrite. More passing scenario counts alone do not establish these gates.

R108-R110 correct viewer-owned coordination and recovery logic. They are not
HoloViews bug workarounds. Private Panel overrides still compensate for its
container-targeting, publication/throttle and cancellation boundary; the dependency
floor does not remove those separate requirements. The new input subscriptions use
public Plotly event APIs; no Plotly source, global prototype, error filter or
native queue implementation is patched or copied. Dependency constraints and
public Python APIs are preserved.


### Final-audit R108 follow-up

Two additional shipped-source regressions exposed a shared-root projection gap
before R110 was committed: when native input was accepted but not yet published,
an idle second root could treat its older render/resize snapshot as newer intent.
Both unit cases failed; actual WebKit reproduced the render history (one failing
case and a passing resize control). The pending-intent predicate now includes
unpublished accepted native input as well as in-flight axes work. Actual axis input
still captures a new sequence. All 402 JavaScript tests pass.

The superseded r110-final runs were interrupted gracefully with fixture cleanup;
their logs remain retained. Final acceptance is r110-accepted on the corrected
source and includes both new native shared-root cases. This is a late R108
hardening within the R110 completion, not a claim that the earlier committed R108
acceptance covered this additional history. No Python implementation changed after
the 2,030-test runs; focused Python, all three notebooks, fresh wheels and the full
affected browser matrix are rerun against the final source.


## Final acceptance

| Check | Current stack | Minimum stack |
| --- | --- | --- |
| Full Python suite (unchanged Python implementation, before last JS-only projection extension) | 2,030 passed | 2,030 passed |
| Final-source focused Python | 93 configuration + 224 model checks passed | 93 configuration + 224 model checks passed |
| Companion, lifecycle and signal notebooks | All three executed | All three executed |
| Chromium affected matrix | 157 passed | 157 passed |
| WebKit affected matrix | 157 passed | 157 passed |
| Editable and isolated-wheel smoke | Passed | Passed |
| Shipped installed/wheel Python and JS source/assets | All 34 files match byte for byte | All 34 files match byte for byte |

All 402 JavaScript tests pass on Node 25.2.1. All 55 notebook/template sources
validate; the companion has cleared outputs and stable cell IDs. The final browser
matrix totals 628 tests. Ordinary context records are closed and error-free;
eight explicit negative cancellation records per stack contain exactly the two
expected errors. Both engines' owned servers acknowledge zero-connection shutdown
on both stacks. Expected fault errors remain observable; no skip or error filter
was introduced. Existing dependency and pytest-playwright deprecations remain
visible. The plan, notebook and boundary documentation are updated.

Acceptance evidence uses r108-accepted, r109-accepted and r110-accepted logs and
source-qualified proof manifests under ignored build/quality. Historical failed
and interrupted trials remain retained and are excluded from final acceptance.
Per-stack archives and a hash-manifested host archive preserve executed notebooks,
native records, shutdown logs, wheels, source fingerprints and baseline controls.
No generated notebook output is committed. Task-started compatibility containers
are restored to stopped state after collection; existing course/build services
and unrelated main-checkout changes are preserved.


The pushed R110 implementation is 4ff5397 (R108: c96432e; R109: 676d875).
Hosted [pipeline 3223228632](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223228632)
for that source remains blocked: all seven jobs report ci_quota_exceeded with
started_at=null. Local acceptance is not green hosted CI. No runner, billing or
gate was changed. The restored container/service state and local/remote source
revision were verified after push.
