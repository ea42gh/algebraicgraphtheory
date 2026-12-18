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
crash injection uses Chromium CDP. Test recording/cleanup semantics with
browser-independent crash-event regressions, and healthy/runtime-error workflows
in both engines; do not present CDP as WebKit or physical-GPU qualification.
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


### R87 - implementation and compatibility boundary

Pending acquisitions now reject same-root reuse at Panel's `_acquire_model`
boundary, before its cache fast path can return a temporary inner Plotly model.
A release from the rejected parent is a no-op; release from the primary parent
cancels and rolls back that attempt. Liveness checks prevent late bootstrap
publication. Removing a rejected eager Panel container item after rollback does
not dispose an unmounted viewer service. Ordinary committed acquisitions retain
Panel's native parent-reference ownership and final-parent cleanup.

Sixteen regression histories cover standalone/GUI, prior roots, recovery,
exception/cancellation and primary-parent removal; all fail on the baseline.
They check retained live widgets, exact shared wrapper identity, two-to-one-to-zero
parent ownership, retry and final cleanup rather than only registry counts.

The first native run exposed an independent Panel 1.11 Cartesian sharing defect:
`_updateViewportFromProperty` calls Plotly.relayout with the host element `el`,
although Plotly renders into `container`. Initial viewport publication from one
view can also reach its sibling before that sibling is initialized. Fixed display
sizes did not resolve it. The viewer's small `viewport.js` compatibility adapter
installs at render time, uses the actual Plotly container, guards uninitialized/
reacting views, clones viewport requests, propagates relayout failures and resets
its reentrancy flag in finally. It restores exact owned methods on removal or
explicit disposal, preserving later caller replacements. Scene views keep Panel's viewport methods. It is per native Cartesian view;
no dependency source, global prototype, polling or error filter is modified.
Ten shipped-source JavaScript regressions cover that boundary; CI and isolated
package smoke now include the new asset. This additional scope is necessary to
verify genuine 2D shared views rather than accepting model-only sharing proof.


R87 validation: both stacks pass 88 configuration tests, 148 focused lifecycle
cases, the companion/lifecycle and signal/camera notebooks, fresh editable/
isolated-wheel smoke, and 12 R87 native histories per Chromium/WebKit engine.
Those final histories also publish a Cartesian range from one native plot to its
shared sibling, edit the remaining plot after removing a parent, and verify final
cleanup and caller/main controls. All 115 frontend tests pass; 49 notebook/template
sources validate. Camera selections pass on current and minimum Chromium; current
WebKit passes all 16 selected cases. Minimum WebKit initially passed 15/16 with
one explicit-camera timeout after rapid arrow presses; its isolated unchanged
camera selection then passed both dimensions. This intermittent result is
retained, not counted as an uninterrupted green run or hidden by retries.
Evidence: r87-red/local/verified-*, r87-viewport-final-*, r87-camera-isolated-*,
r87-all-js.log, r87-viewport-package-*, r87-viewport-signals-* under build/quality/.


### R88 - complete

Every existing/new owned context page now has distinct, exact `pageerror` and
`crash` listener handles. A renderer crash records `event=crash`, page identity,
URL and an explicit message even when the renderer never emits a JavaScript
exception. JavaScript failures retain `event=pageerror` plus their stack when
available. Reporting still runs after context closure; cleanup attempts removal
of both owned handles, preserves caller listeners and aggregates independent
reporting/cleanup failures.

Five new regressions fail on R87: existing/new pages crashing before/during
closure, and typed JavaScript stack diagnostics. They now pass, as do all 93
configuration tests. Independent pre-fix Chromium probes on both stacks observed
a crash while the old recorder reported `PASSED` with an empty error list. The
new isolated `tests/browser/crash_probe.py` verifies an independent crash event,
closes the context, and requires the recorder to reject it with typed evidence.
It is exercised for existing and newly created pages. The helper always launches
Chromium explicitly, including when called from a WebKit CI job; CDP crash
injection is Chromium qualification only. WebKit ordinary/error workflows and
browser-independent crash-event semantics are checked separately, without a skip
or a claim of deployed WebKit renderer termination or physical GPU coverage.


## Consolidated validation and remaining limits

Final library/harness code passes 1,954 Python tests per supported stack (4,920
current / 4,933 minimum visible warnings, primarily existing dependency/legacy
parameter deprecations). All 115 shipped frontend tests pass without skips.
The three affected notebooks execute on both stacks: this remediation companion,
viewer_step6_lifecycle.ipynb, and viewer_step3_signals.ipynb. All 49 committed
notebook/template sources validate. Both stacks pass pip check and fresh
editable/isolated-wheel import, all-module/public-export, five shipped-JavaScript
asset, 2D/3D publication and cleanup smoke checks.

Executed notebooks are retained under build/executed/r86-r88/{current,minimum}/;
committed sources have cleared outputs. Logs, baseline crash proofs, final package
reports and native frontend/backend records are retained under build/quality/ and
build/quality/r86-r88-evidence/. The real crash probe's UUID JSON records are also
covered by the existing always-uploaded build/browser-proof CI artifact.

These checks do not establish deployed Safari/macOS behavior, spoken assistive
technology acceptance, physical GPU allocation/teardown, or the separately tracked
100 ms p95 latency target. This remediation does not change the approved Python
3.12 / Panel 1.11 dependency floor, restore the retired legacy queue, or claim a
new performance benchmark result. The original R87 minimum-WebKit camera timeout
and its isolated passing rerun remain recorded above.


Final r88-final-current.log and r88-final-minimum.log both end `FINAL PASS`.
The final four browser jobs each pass 43 selected cases: 41 in the selected
Chromium/WebKit engine and two explicitly isolated Chromium CDP crash probes.
This is focused coverage, not the full 319-case browser suite. Each stack records
four real Chromium renderer terminations rejected after context closure; native
JavaScript negative probes in both engines retain typed nonempty stacks. The
combined selection covers all R86/R87 browser histories, first drag and explicit
camera commands, native notification forwarding, in-flight disconnects and normal
cleanup. Final camera cases pass in both engines/stacks. Owned viewer/lifecycle
server logs acknowledge shutdown with connections=0 and pass strict frontend/
backend checks. No skips, forced clicks, error filtering or gesture delays were
introduced to obtain this result.


Implementation commits were pushed in order:

| Step | Commit |
| --- | --- |
| R86 | [fb3a788](https://gitlab.com/ea42gh/algebraicgraphtheory/-/commit/fb3a788) |
| R87 | [772bba9](https://gitlab.com/ea42gh/algebraicgraphtheory/-/commit/772bba9) |
| R88 | [4719c3f](https://gitlab.com/ea42gh/algebraicgraphtheory/-/commit/4719c3f) |

[Hosted pipeline 3220860439](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3220860439)
for R88 implementation HEAD was rechecked through GitLab's API. All seven required
jobs failed before execution with ci_quota_exceeded and started_at=null. The raw
response is build/quality/r88-hosted-ci.json. This is a hosted execution blocker,
not a green CI result; no billing, runner or required-gate configuration changed.
The two task-started compatibility containers were restored to stopped state.
Only the pre-existing course container optimistic_thompson and build helper
buildx_buildkit_gifted_chandrasekhar0 remain running. Unrelated checkout edits and
legacy notebooks remain untouched.
