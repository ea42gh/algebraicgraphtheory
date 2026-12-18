# R72-R76 remediation plan

Baseline: 6ba03ab. Implement in order. Each step receives failing regression
evidence, minimum/current notebook execution and Chromium/WebKit checks,
documented results, and a separate commit/push. Preserve caller-owned servers,
roots, hooks and controls, current Panel native queues and dependency bounds.

| Order | Change | Acceptance |
| --- | --- | --- |
| R72 | Give all lazily acquired owned browser servers a shared context stack that outlives Playwright. | Main/dedicated endpoints, either fixture request order, early return and test failure finish browser close before server stop. Borrowed endpoints remain caller-owned; unused servers are not started. |
| R73 | Distinguish native entry from synchronous decorator delegation in retained legacy update handles. | Synchronous notifications through old/current handles stay queued across generations; synchronous composed hooks still delegate once; errors, removal and restoration remain correct. |
| R74 | Track pending row construction before child acquisition and observable accessibility refresh. | Reentrant close or cancellation before lifetime allocation releases owned row/widget models, preserves caller models and original failures, and repeated close remains safe. |
| R75 | Detect real ordinary/grouped Python traceback formats in owned server logs. | ExceptionGroup/BaseExceptionGroup and prefixed/indented traceback headers fail the guard; ordinary informational/deprecation warnings pass. |
| R76 | Reap hung/abnormal owned servers and report unsuccessful shutdown. | Timeout/forced kill and unexpected exit status fail after preserving logs; independent cleanup/log checks finish; normal shutdown and borrowed endpoints remain correct. |

## Verification

Companion: notebooks/viewer_r72_r76_remediation.ipynb. Add executable sections as
steps land; display affected 2D/3D viewers and keep committed outputs cleared.
Execute this companion and viewer_step6_lifecycle.ipynb on both pinned stacks per
step. Run relevant Python and shipped frontend tests, actual native browser
interactions in Chromium/WebKit on both stacks, and package smoke for library
adapter changes. Finish with complete Python tests, notebook source validation,
combined affected browser coverage, a hosted CI recheck and container restoration.
Generated logs/executions stay under ignored build/. No unconditional delays, swallowed
errors, dependency patches or weakened release gates will replace ownership fixes.
Prior hosted/deployed, spoken AT, physical GPU and latency gates remain separate.

## Results

Implementation and per-step results follow as each step completes.

### R72 - complete

A shared ExitStack owns lazily acquired main/dedicated servers. Playwright's
browser depends on that stack; endpoint fixtures do not stop their own servers.
Unused endpoints remain unstarted and borrowed endpoints remain caller-owned.
Four dedicated-server fixture-order regressions fail before the change, while
four main-server cases pass; all eight pass afterward, including both request
orders and deliberate body failures. All 28 configuration tests and 24 lifetime
tests pass on both stacks. Both companion/lifecycle notebooks execute, and six
native cases per engine/stack pass: automatic dedicated-page teardown in 2D/3D,
actual session expiration/caller cleanup in 2D/3D and the original shared-host
and native-removal cases. Strict server-log validation reports no teardown error.

### R73 - complete

Legacy queues distinguish forwarding decorators from the captured native entry.
The forwarding window closes during that entry's synchronous notifications;
old/current handles then submit separate jobs. Two new synchronous-notification
regressions fail before the fix, including a composed hook. All 114 frontend
tests pass afterward, including isolated scope, caller failures/removal and exact
restoration. Both stacks pass 28 configuration and 24 lifetime tests and execute
both companion/lifecycle notebooks. Nine native cases per engine/stack pass;
the new cases gate real build_child_views, establish maximum concurrency one,
preserve the 3D camera and edit surviving controls after remount. Current Panel's
native queue remains unwrapped. Fresh editable/isolated-wheel model, assets and
cleanup smoke passes on both stacks. Raw evidence: build/quality/r73-*.

### R74 - complete

Row construction owns a pending attempt before any child build. It records a
new root as soon as Panel exposes it and retains the original component list
until rollback finishes, including children that finish after reentrant close
empties the live layout. Close includes pending roots; failed acquisition drains
owned models and accessibility ownership without disposing an otherwise open
service, preserving retry and unrelated mounted roots. Rollback finishes sibling
cleanup and preserves original interruptions alongside cleanup failures.

Twelve refresh-boundary cases fail before the fix. Two additional early-child
cases exposed late models after close and fail before the retained-root/component
snapshot correction. All 40 relevant lifetime cases now pass, including two
independent cleanup-failure cases. Final complete Python suites pass 1,780 tests
per stack. Both stacks execute the companion/lifecycle notebooks and pass fresh
editable/wheel model/assets/cleanup smoke. Final matched native coverage passes
14 cases per engine/stack, including eight new 2D/3D close/error/cancellation/early
child cases, prior reentrant registration and automatic dedicated-page teardown.
Rendered survivor values and a caller widget mounted outside the victim verify
actual recovery and preservation; final server/browser error guards are clean.

Earlier fixture attempts are retained as failed evidence: synthetic documents
collided with minimum-stack shared stylesheets, transient added/removed roots
produced unknown-model client references, and an early current-stack run logged
shutdown/queued-patch assertions. The final fixture uses the existing live caller
root and waits for the survivor's rendered update; it does not filter these errors.
Final evidence: r74-local-final.log, r74-full-final-*, r74-clean-* and the executed
r74-final notebooks under ignored build/. The initial broad 1,778-test pass is a
pre-boundary checkpoint, superseded by the final 1,780-test runs above.

### R75 - complete

The server-log guard detects traceback headers anywhere on the line, covering
ordinary and grouped Python formatting with indentation/logger prefixes. It also
rejects callback-error headers when traceback output is truncated. Nine of ten
new format cases fail against the previous guard; the already-covered ordinary
header passes. All 38 configuration tests pass afterward, including accepted
informational/deprecation warnings. Both stacks pass 40 relevant lifetime tests,
execute both companion/lifecycle notebooks and pass eight native cases per
engine: automatic page teardown, actual session expiration and handled
cancellation/recovery in 2D/3D. Final native logs are clean under the stronger
guard. Evidence: build/quality/r75-* and executed r75 notebooks.

R76 qualification: the early R74 queued-patch/shutdown assertion also motivates
an explicit server-side disconnect completion barrier before stopping Bokeh.
Use public server/session APIs in an owned test launcher; successful process exit
must follow that barrier and completed shutdown. Timeout/abnormal exit remains a
failure after reaping and log preservation. Condition-based bounded waiting is
permitted; unconditional timing delays are not a substitute for ownership.

### R76 - complete

The owned test launcher uses public Panel/Bokeh APIs. It waits on public session
connection counts reaching zero, then unlistens and completes stop_async where
available or the minimum stack's synchronous stop API. An owned stdin pipe
requests shutdown; a successful process exits only after completion. The wait is
bounded and yields to peer-close callbacks; it neither forces client disconnects
nor substitutes a fixed delay. EOF retires a server whose parent disappears.

The parent closes the pipe, waits and reaps, reports timeout/forced kill or any
unexpected/premature exit, then preserves and checks logs. Independent shutdown,
log and caller-body failures remain visible together, including cancellation.
Each acquired server receives a unique archive even when directory basenames
repeat. CI retains that directory as well as the historical latest-log path.

All ten shutdown-failure cases fail against the previous helper. All 57
configuration tests pass, covering the server-side completion barrier, both stop
APIs, deadline failure, broken pipes, cancellation, forced kill, premature zero
exit, abnormal exits and archive uniqueness. Both stacks also pass 40 relevant
lifetime tests and execute both companion/lifecycle notebooks. Real WebKit
smoke checks pass in both dimensions on each stack. Final matched native checks
pass 19 cases per engine/stack; all eight main/dedicated server logs contain the
zero-connection shutdown acknowledgement and pass the strict error guard.
Final complete Python suites pass 1,809 tests per stack; all 114 frontend tests
pass. Evidence: r76-local.log, r76-red.log, r76-clean-*, r72-r76-full-*,
r72-r76-frontend.log and r72-r76-final-{current,minimum}/ under ignored build/quality/.

The first minimum-stack R76 run exposed an unawaited WebSocket write failure
when the automatic-close test ended before its node-size edit rendered. That
test now checks the actual rendered marker value before normal pytest teardown.
The failed log is retained, no exception is filtered, and both complete matched
engine/stack runs were repeated afterward. The acknowledgement also covers the
separate current-stack queued-patch/shutdown boundary found during R74.

These changes govern owned browser-test servers. External servers, deployed
hosts and notebook servers retain their own lifecycle responsibility; existing
hosted/deployed, spoken AT, physical GPU and latency release gates remain separate.

## Final validation and release limits

Final implementation: e69f405, following 5cb8bae (R72), 8140d3b (R73),
fb59238 (R74) and 0d12b9e (R75). Each step was verified, committed and pushed
in order. All five acceptance areas are implemented within the verified scope.

| Final check | Minimum stack | Current stack |
| --- | --- | --- |
| Python | 3.11.18 | 3.15.3 |
| Panel / Param | 1.7.5 / 2.1.0 | 1.11.2 / 2.5.0 |
| Plotly / Bokeh | 5.24.0 / 3.5.2 | 7.2.0 / 3.10.2 |
| Complete Python/integration suite | 1,809 passed; 13 visible warnings | 1,809 passed; 4,580 visible warnings |
| Configuration / targeted lifetime tests | 57 / 40 passed | 57 / 40 passed |
| Per-step companion/lifecycle notebook execution | Both passed each step | Both passed each step |
| Final selected Chromium cases | 19 passed | 19 passed |
| Final selected WebKit cases | 19 passed | 19 passed |
| Final owned-server shutdown logs | Four acknowledged, no traceback | Four acknowledged, no traceback |
| Fresh editable/isolated-wheel model/assets/cleanup smoke | Passed at R73 and final R74 library code | Passed at R73 and final R74 library code |

All 114 shipped JavaScript tests pass with no skips/cancellations. Source checks
validate all 45 cleared course/QA notebooks and the lesson template. Final native
coverage is the 19 affected cases per engine, with 239 others deselected; the full
258-case native suite was not rerun locally. The complete Python suites include
all root integration and library tests. The last library changes are in R74;
R75/R76 change validation and owned test-server infrastructure. No dependency
bounds, public viewer APIs, course assets or license choices were changed.

The companion is [viewer_r72_r76_remediation.ipynb](../notebooks/viewer_r72_r76_remediation.ipynb).
Copied raw executions are under build/executed/r72-r76/{step}/{stack}/; final
step is r76. Consolidated backend logs are under
build/quality/r72-r76-final-{current,minimum}/ and package reports under
build/quality/r72-r76-package-{current,minimum}/. Source/full/frontend/hosted
records use build/quality/r72-r76-*; failed intermediate evidence remains there.
All generated outputs remain ignored. Task-started compatibility containers were
returned to stopped, preserving the pre-existing course/build-helper containers.

[Hosted pipeline 3219552696](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3219552696)
for e69f405 failed before execution: all seven jobs report ci_quota_exceeded,
with no start time. Local checks do not replace hosted gates. Billing, runners
and required checks were not changed. Deployed Safari/macOS, spoken assistive
technology, physical GPU and the separately tracked 100 ms p95 acceptance gate
remain unverified release requirements. The new acknowledged shutdown applies
to the owned test launcher; it does not patch dependency or deployed-server code.


Supported-stack update: [R77-R81](viewer-r77-r81-plan.md) fixes the subsequent
shutdown/ownership findings and replaces the historical Python 3.11 / Panel
1.7.5 minimum with Python 3.12 / Panel 1.11.0. The independent partial-frame
failure and its replacement-stack verification are recorded there; historical
selected clean runs above are not an unconditional transport guarantee.
