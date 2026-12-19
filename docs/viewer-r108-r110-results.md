# R108ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Å“R110 results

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
are retained in r109-red.log. Eight new native browser cases cover before/after
assignment under every policy plus setup/rollback recovery through actual policy
and render entry points. No global provider override ships in the library.


R109 final acceptance passes on both dependency stacks: all three notebooks,
editable/isolated-wheel smoke, and 41 Chromium plus 41 WebKit cases per stack
(164 browser checks). All 34 shipped source/asset bytes match installed source
and isolated wheels. Notebook source checks pass with cleared outputs. The
external pytest-playwright deprecation remains visible. Initial WebKit diagnostic
results are separate from the r109-accepted logs used for acceptance.
