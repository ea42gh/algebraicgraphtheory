# R86-R88 remediation plan

Baseline: ceab445. Follow the [R82-R85 review](viewer-r82-r85-review.md).
Implement in order. Each step receives failing regression evidence, minimum/current
notebook execution and native browser checks, documented results, and its own
commit/push. Preserve the Python >=3.12 / Panel >=1.11 floor, public signatures,
caller graphs/models/hooks and native child-update ownership.

| Order | Implementation | Acceptance |
| --- | --- | --- |
| R86 | Bind each public root invocation to its primary model-attempt token before observable construction; commit only that attempt's exact root. | Indirect successful parent mounts survive outer preprocessing/registration failure; failed outer roots drain. Cover standalone/GUI, prior roots, cancellation/close, error identity, live retained bindings, retry and independent rollback errors. |
| R87 | Reject same-root reuse while its model attempt is pending, at Panel's acquisition/reuse boundary. | No parent receives the temporary inner model or a phantom parent reference. Ordinary committed sharing still works; dynamic bootstrap reentry, error/cancellation/retry and final-parent removal clean up correctly in models and native views. |
| R88 | Record renderer crash events separately from JavaScript page errors for every existing/new context page. | Crashes fail validation after cleanup with typed diagnostics; exact owned listeners detach, caller listeners survive, ordinary close remains valid, real Chromium negative probes and browser-independent crash-event regressions pass. |

## Verification

Use minimum Python 3.12.16 / Panel 1.11.0 / Param 2.1 / Plotly 5.24 and current
Python 3.15.3 / Panel 1.11.2 / Param 2.5 / Plotly 7.2 containers. Add cleared
notebooks/viewer_r86_r88_remediation.ipynb sections per step and execute it plus
viewer_step6_lifecycle.ipynb on both stacks. After pane changes, also execute the
signal/camera notebook and native first-drag/style/explicit camera checks.
Run focused Python/frontend regressions, actual affected controls in Chromium and
WebKit, and fresh editable/isolated-wheel smoke after library changes. R88's real
crash injection uses Chromium CDP; test crash-event semantics in both engines
without pretending CDP is WebKit or physical-GPU qualification.
Finish with complete Python suites, all notebook source checks, final cross-step
browser coverage, hosted CI recheck and restoration of task-started containers.
Keep raw logs/executed outputs under ignored build/. Preserve strict frontend/
backend checks; no skips, dependency patches, ignored errors or gesture delays.
Hosted/deployed, spoken AT, hardware and latency release gates remain separate.

## Results

Per-step results follow as implementation proceeds.


### R86 - complete

A typed public acquisition record claims its primary model-attempt token at
entry, before observable construction. Only that exact attempt can commit its
root/children; indirect parent acquisitions cannot adopt or overwrite the record,
even if they finish before primary registration. Public rollback preserves
successful caller parents and their live model bindings while draining only the
failed outer root and callbacks. No cache-key guessing or first-success heuristic
was added.

Twenty-five histories cover standalone/GUI, preprocessing/registration, prior
roots, error/cancellation/close, caller controls, retry and independent cleanup
failures. Seventeen fail on the baseline; eight close controls already pass.
Both stacks pass 88 configuration and 132 focused lifecycle tests, execute the
companion/lifecycle and signal/camera notebooks, and pass 16 selected native cases
per Chromium/WebKit engine with strict frontend/backend checks and acknowledged
shutdown. Cases edit retained indirect graphs and caller controls, close them,
and preserve the main viewer and camera behavior in 2D/3D. Fresh editable/
isolated-wheel assets/models/cleanup smoke passes on both stacks; all 49
notebook/template sources validate.

The first broad browser run found four new-fixture pointer failures after the
recovery assertions and graph edit had passed: a stretching nested container
covered the following Close control. The fixture now places actions before the
graph and bounds its caller container; no product layout change, forced click
or weakened assertion was used. Evidence: r86-red.log, r86-local.log,
r86-verified-*, r86-package-*, r86-signals-* under build/quality/.
