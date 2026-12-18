# R82-R85 remediation plan

Baseline: 531c140. Follow the [independent review](viewer-r77-r81-review.md).
Implement in order; each step has regression evidence before/after, notebook
execution and native Chromium/WebKit checks on minimum/current, a results record,
and a separate commit/push. Keep Python >=3.12 / Panel >=1.11.0 and caller-owned
roots, callbacks, hooks and graphs intact.

| Order | Implementation | Acceptance |
| --- | --- | --- |
| R82 | Move accessible-row finalization into the exact model acquisition transaction, before mount commitment and the final terminal-state check. | Error/cancellation/normal-return close at the last labels refresh cannot strand a new root or publish after close; prior and successful nested roots survive rollback; original failures and retry remain correct. |
| R83 | Track exact pending camera-pane resources before bootstrap construction, roll back partial models/initializers and reject publication after disposal. | Standalone/GUI, first/additional roots, error/cancellation/reentrant close, independent cleanup errors and caller resources; repeated close drains both pending and committed ownership. |
| R84 | Record unexpected frontend page errors for all pages in each owned browser context, including existing/probe/survivor pages, and assert after page/context cleanup. | Injected asynchronous frontend errors fail validation even with clean backend logs; diagnostics survive and multiple pages/listener ownership are covered; normal disconnect workflows pass without weakened backend checks. |
| R85 | Retire the superseded legacy child-update queue after auditing both supported Panel endpoints; retain scoped header-identity/lifetime ownership only. | Native update method identity is untouched; notifications before/inside/after caller forwarding and composed hooks complete under the framework queue; removal, failure/recovery, shared hosts and exact owned-hook restoration remain correct. Explicitly document the supported native-queue contract. |

## Verification

Use minimum Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24 and current
Python 3.15.3 / Panel 1.11.2 / Param 2.5 / Plotly 7.2 containers. Add cleared
notebooks/viewer_r82_r85_remediation.ipynb sections as steps land; execute it and
viewer_step6_lifecycle.ipynb on both stacks for each step. After pane changes,
also execute viewer_step3_signals.ipynb and check first drag/style preservation
and explicit camera restore in native browsers. Use relevant Python/JavaScript
regressions, real affected controls and strict frontend/backend shutdown checks.
Fresh editable/isolated-wheel model/assets/cleanup smoke follows library changes.
Finish with complete Python suites, all notebook source checks, hosted CI recheck
and restoration of task-started containers. Keep generated outputs under ignored
build/. Do not hide failures with skips, filters, gesture delays or dependency
patches. Hosted/deployed, spoken AT, physical GPU and latency gates remain separate.

## Results

Per-step evidence follows as implementation proceeds.


### R82 - complete

Accessible finalization now runs inside exact model acquisition, before mount
commitment and the final liveness check. Public get_root also owns preprocessing
and final publication rollback. Rollback unregisters its mount/view without
interpreting failed acquisition as final-owner disposal; prior/nested roots and
caller callbacks survive. Eighteen new error/cancellation/close histories fail on
the baseline and pass after the change, including normal-return close during
preprocessing. Repeated close cannot leave a newly published closed view.

Both supported stacks pass 82 configuration and 71 focused lifecycle tests,
execute the companion and lifecycle notebooks, and pass 14 selected native cases
per Chromium/WebKit engine: final-refresh and nested rollback, live retained
controls, caller/survivor rendering and automatic page closure in 2D/3D. Backend
shutdown is clean and acknowledged. Fresh editable/isolated-wheel model/assets/
cleanup smoke passes on both stacks. All 48 notebook/template sources validate.
Evidence: build/quality/r82-*. The notebook's initial node-size assignment was
corrected to use the actual control and verify renderer state before recording
successful execution. The same earlier probe no-op will be corrected in R84.


### R83 - complete

Pane acquisition records its exact wrapper/root, inner model and initializer
before observable bootstrap work. Failure/cancellation rolls back partial resources;
normal-return close cannot publish a disposed view. Pending resources participate
in close and are cleaned again if an in-flight bootstrap returns late. Retained
bootstrap targets and numerical sources are emptied. Independent cleanup stages
finish before reporting original and cleanup failures together. Public root
publication uses the same shared acquisition mixin as GUI rows. Mount ownership
now precedes session-callback registration, with rollback and late-registration
cleanup, preserving caller callbacks and terminal-state checks.

The initial bootstrap/preprocessing baseline reproduced 26 failures (four existing
GUI paths already passed). Registration-cancellation probes additionally reproduced
two failures. All 36 pane histories now pass, covering standalone/GUI, first/
additional roots, before/after bootstrap, error/cancellation/close, preprocessing,
source-observer cleanup failure, mount registration, caller resources and retry.
Both stacks pass 82 configuration and 107 focused lifecycle tests, execute the
companion/lifecycle notebooks and the signal/camera notebook, and pass 18 native
cases per Chromium/WebKit engine. New cases publish/edit/close recovered panes
and preserve caller/survivor controls in 2D/3D; camera first-drag/style and explicit
commands remain correct. Final editable/isolated-wheel model/assets/cleanup smoke
passes on both stacks. Backend shutdown remains clean and acknowledged.

The first broad browser run had four pointer failures in the new GUI probe
fixture because its default height overlapped the following button. Giving this
probe the same explicit 300-pixel height as adjacent fixtures resolves all four;
no forced pointer action, product layout change or weakened assertion was used.
Evidence: r83-red*, r83-registration-red.log, r83-local*, r83-final-tests-*,
r83-verified-*, r83-final-package-* and r83-signals-* under build/quality/.


### R84 - complete

The public new_context fixture extension observes existing/new pages before
interaction and keeps listeners through context closure. It closes every owned
context through pytest-playwright's artifact wrapper before asserting errors,
preserves close/report failures, avoids double-close after manual closure and
releases only its own listeners. Per-context JSON reports retain test identity,
page identity, URL, message and closure status. Borrowed server ownership and
strict backend severity/async checks are unchanged.

Four recorder/context regressions and two real-publication regressions pass;
all 88 configuration and 107 focused lifecycle tests pass on both stacks. The
independent injected-error workflow passed before the fix with 11 page errors;
it now exits unsuccessfully with those errors in a retained JSON report, despite
its body assertions and backend shutdown succeeding. Two native negative cases
also verify real errors on existing/new pages without making the normal suite
fail intentionally. Both notebooks plus the corrected prior R77-R81 notebook
execute on both stacks. Eleven selected cases per Chromium/WebKit engine pass,
covering negative guards, plain Panel/2D/3D in-flight disconnects, pane close and
automatic closure, with clean unexpected-frontend/backend shutdown checks.

The earlier viewer disconnect probe assigned an undeclared GUI attribute and
therefore did not publish. It now edits the actual node-size control, checks the
constructed node trace and writes an atomic JSON publication audit, which the
browser test validates. The earlier R81 notebook cell now checks renderer state
through the real control as well. This qualifies the original R81 viewer-probe
evidence; its plain Panel reproducer and deterministic transport tests remain
valid. All 48 notebook/template sources validate. Evidence: r84-* under
build/quality/ and frontend-*.json under build/browser-proof/ in the containers.


### R85 - complete

Removed the superseded legacy child-update queue, forwarding inference, temporary
bridges and generation state. Supported Panel >=1.11 owns native serialization;
the adapter never replaces update_children. Header identity, per-root/shared-host
ownership, removal and exact caller-hook restoration remain scoped. Custom views
retain their own child-update contract; private post-destruction behavior is not
extended. API/compatibility guidance and the historical tab report clarify this
boundary.

Six replacement contract tests exercise method identity, retained before/after
notifications through one/two caller layers, visible rejection and recovery. Five
reject the old backport (including the two stalled pre-forward cases); one was
already correct. All 105 shipped frontend tests now pass with zero skips. Seventeen
obsolete backport-only cases were retired with the deleted implementation, rather
than retained as unsupported compatibility promises. Existing header, gesture,
ARIA, isolation/collection, disposal, camera and benchmark tests remain enabled.

Both stacks pass 88 configuration and 107 focused lifecycle tests and execute the
companion/lifecycle notebooks. Fifteen native cases per Chromium/WebKit engine
pass, including real before/during/after notifications across one/two caller
layers, gated native builds (maximum concurrency one), preserved camera/styles,
retained handles, remount, queued caller work, removal and automatic closure.
Native method identity remains untouched during ownership and after close, and
no legacy queue is allocated. Unexpected frontend/backend error checks remain
strict with acknowledged server shutdown. Fresh editable/isolated-wheel assets,
models and cleanup smoke passes on both stacks. Evidence: r85-* under
build/quality/. Complete Python and final cross-step browser checks follow below.


## Consolidated final verification and release limits

Implemented, verified, committed and pushed in order: 4f871cc (R82), 0a5528f
(R83), 9cafdc6 (R84), 3fdc035 (R85). Final implementation is 3fdc035. The approved
Python >=3.12 / Panel >=1.11 floor and minimum/current constraints are unchanged.

| Final check | Minimum | Current |
| --- | --- | --- |
| Python / Panel / Param / Plotly | 3.12.16 / 1.11.0 / 2.1.0 / 5.24.0 | 3.15.3 / 1.11.2 / 2.5.0 / 7.2.0 |
| Complete Python suite | 1,908 passed | 1,908 passed |
| Final focused configuration / lifecycle | 88 / 107 passed | 88 / 107 passed |
| Companion + lifecycle notebooks, every step | Executed | Executed |
| Final signal/camera notebook | Executed | Executed |
| Corrected prior R77-R81 notebook at R84 | Executed | Executed |
| All notebook/template sources | 48 validate | 48 validate |
| Final native Chromium | 15 R85 + 29 cross-step passed | 15 R85 + 29 cross-step passed |
| Final native WebKit | 15 R85 + 29 cross-step passed | 15 R85 + 29 cross-step passed |
| Final owned-server logs across those two browser runs | Eight clean, acknowledged | Eight clean, acknowledged |
| Final editable / isolated-wheel model, JS assets and cleanup smoke | Passed | Passed |
| Dependency consistency | pip check clean | pip check clean |

All 105 shipped JavaScript cases pass on host Node 25.2.1 with zero skips.
The normal final browser runs pass unexpected-frontend checks after owned context
closure and strict backend checks after server shutdown. The two selected browser
runs cover 44 distinct cases per engine/stack out of 293 collected cases, not the
entire browser suite. They recheck final GUI refresh and nested roots, standalone/
GUI pane failure/recovery/close, genuine 2D/3D publication during disconnect,
frontend negative probes and native queue/caller ownership. Final selected
notebook execution is not a claim of repeating all 48 notebook kernels or a live
Jupyter browser session. Warnings remain visible (4,820/4,833 in the full Python
runs): Panel deprecations, layout sizing and pytest-playwright fixture warnings.
No test skip or expected-error filter was introduced to manufacture a pass.

Raw logs and negative probe evidence are under build/quality/r82-*, r83-*, r84-*,
r85-* and r82-r85-*. Per-step executed notebooks are saved under
build/executed/r82-r85/. Final package, frontend JSON and backend log evidence is
under build/quality/r82-r85-evidence/. R84's deliberately injected-error run is an
expected failing diagnostic probe and remains identified by r84-negative-after.log;
it is not counted as a normal successful workflow. Generated outputs remain
untracked. The two task-started compatibility containers are stopped; the existing
course and build-helper containers remain running. Caller workspace edits and
historical notebooks were preserved.

[Hosted pipeline 3220298722](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3220298722)
for 3fdc035 failed before execution: all seven jobs report ci_quota_exceeded and
none has a start time. API evidence is retained in r82-r85-hosted-ci.json. Billing,
runners and required gates were not altered. Hosted green CI, deployed Safari/
macOS, actual spoken assistive technology, physical GPU lifecycle and representative
measurement of the separately tracked 100 ms p95 goal remain open release gates.
These local corrections do not constitute independent certification or a new
unqualified five-star release assessment.
