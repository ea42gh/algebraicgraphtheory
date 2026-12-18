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
