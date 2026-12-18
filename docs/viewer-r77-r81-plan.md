# R77-R81 remediation plan

Baseline: f51c57a. Implement in order, preserving public viewer APIs, caller-owned
servers/roots/hooks and truthful failure reporting. Each step receives regressions
that fail before its fix, notebook execution and Chromium/WebKit checks on both
dependency stacks, recorded results, and its own commit/push.

| Order | Change | Acceptance |
| --- | --- | --- |
| R77 | Reap an owned server after interrupted or failed parent waits. | KeyboardInterrupt/OSError trigger bounded kill/reap fallback; original, caller-body and log failures remain visible; evidence is saved after cleanup attempts. |
| R78 | Use job-scoped, consumed native-entry delegation state. | Notifications before/inside/after a single synchronous forwarding hook remain serialized; composed hooks, rejection, removal and exact restoration retain their contracts. |
| R79 | Attribute each row construction to its exact allocated root. | A successful nested root survives an outer failure; reentrant close drains both roots; pre-existing/caller roots and retry remain correct; no broad new-cache-key ownership inference. |
| R80 | Reject unhandled async diagnostics without traceback headers. | Actual asyncio Future/Task errors and pending-task destruction fail validation; grouped/prefixed traces still fail; ordinary warnings remain accepted. |
| R81 | Resolve the minimum-stack in-flight disconnect incompatibility at the supported dependency/transport boundary. | A plain Panel reproducer and viewer 2D/3D close-during-update checks pass on both stacks without suppressing errors. Identify the first compatible upstream correction; if the advertised floor is unsound, adjust and document the supported floor with matched verification rather than patching installed dependencies or hiding diagnostics. |

## Verification

Companion: notebooks/viewer_r77_r81_remediation.ipynb. Add executable sections as
steps land, with displayed controls and cleared committed outputs. Execute it and
viewer_step6_lifecycle.ipynb on both stacks for every step. Run relevant Python
and frontend regressions, native Chromium/WebKit interactions on both stacks,
and fresh editable/wheel smoke after library/dependency changes. Finish with
complete Python checks, all notebook source checks, affected browser coverage,
a hosted CI recheck and restoration of task-started containers. Keep generated
outputs under ignored build/. Condition-based waits may establish real lifecycle
boundaries; unconditional delays, ignored errors and test skips are not fixes.
Independent hosted/deployed, spoken AT, physical GPU and latency gates remain open.

## Results

Per-step implementation and verification records follow below.

### R77 - complete

Any failed parent wait now attempts bounded kill/reap before collecting log
results. Eight interruption/error regressions fail before the change and pass
afterward; original wait errors, caller-body failures and log errors are retained.
All 65 configuration and 40 relevant lifetime tests pass on both stacks. Both
companion/lifecycle notebooks execute, and six native cases per engine/stack pass
with clean acknowledged shutdown logs: automatic page closure, actual session
expiration/caller cleanup in 2D/3D, shared-host ownership and native removal.
Evidence: build/quality/r77-* and executed r77 notebooks. Dependency stacks are
unchanged at this step.

### R78 - complete

Each legacy job now owns a native-entry flag that is consumed for its entire
synchronous forwarding chain. Returning a native promise cannot reopen forwarding
for later notifications. Both new one/two-layer regressions fail before the fix;
all 116 frontend tests pass afterward, including failure/removal/restoration and
isolated-scope checks. Both original stacks pass 65 configuration and 40 lifetime
tests and execute both notebooks. Eleven native cases per engine/stack pass;
the new cases gate real child builds after forwarding, preserve camera/control
state, and restore the caller hook exactly. Fresh editable/wheel model, assets
and cleanup smoke passes on both stacks. Evidence: build/quality/r78-*.

R81 policy clarification: the user selected raising the supported floor to
Python 3.12 and Panel 1.11 after metadata/source investigation showed that the
first upstream partial-frame correction requires Python >=3.12. R77-R80 remain
verified on the original minimum/current stacks; R81 will verify the replacement
minimum stack and current stack, preserving evidence of the original failure.

### R79 - complete; original minimum transport gate carried to R81

Each attempt captures its exact model/root from Panel's child-acquisition hook;
regular updates of prior models cannot claim ownership. Cache-key scanning is
removed. Successful nested roots survive outer rollback, and close drains each
pending/committed root independently. Distinct public nested roots are supported;
a colliding reentrant private acquisition of the same root is rejected before
allocation. Original failures, prior mounts, caller models and retry are retained.

Twelve nested close/error/cancellation cases and two same-root collision cases
fail before their corresponding fixes. All 54 relevant lifetime tests and all
1,831 Python tests pass on each original stack. Both notebooks execute, and fresh
editable/wheel model/assets/cleanup smoke passes on both stacks. All 20 native
interaction assertions pass per engine/stack, including live publication/editing
of a preserved nested view, caller controls and survivor rendering. Current-stack
and original minimum Chromium teardown are clean. Original minimum WebKit reports
one unhandled WebSocket write failure at teardown (20 UI passes, one teardown
error), independently reproduced by the plain Panel R81 probe. This gate remains
failed, unfiltered, and will be rechecked on the approved replacement minimum
stack in R81; it is not counted as a clean browser pass here.
Evidence: r79-*, r79-full-* and the captured failed server log under build/quality/.


### R80 - complete

The owned child launcher records ERROR/CRITICAL log records independently of
traceback formatting and retains original exception objects. Its explicit log
format makes severity visible to the parent guard, which also rejects bare
Future/Task unhandled exceptions and pending-task destruction. Warning records
remain accepted; application logging configuration is unchanged.

Six missing-diagnostic regressions fail before the fix; two traceback-bearing
async cases already failed correctly. Four recorder regressions check severity
and original exception identity. All 77 configuration and 54 relevant lifetime
tests pass on both original stacks. Both notebooks execute; ten native cases per
engine/stack pass with clean acknowledged shutdown, covering nested rollback,
automatic page close and real session expiration/caller cleanup in 2D/3D.
This clean selected run does not erase R79's independently reproduced original
minimum transport failure; R81 still replaces that unsupported endpoint.
Evidence: build/quality/r80-* and executed r80 notebooks.


### R81 - implementation and transport evidence

The approved supported floor is Python >=3.12 and Panel >=1.11.0. The replacement
minimum snapshot uses Python 3.12.16, Panel 1.11.0, Bokeh 3.10.0 and
panel-material-ui 0.16.6; minimum Param 2.1.0, Plotly 5.24.0, NumPy 1.26.0 and
SciPy 1.12.0 remain. Both CI matrices use the pinned official Python 3.12.16 image
manifest. Root package metadata, setup checks and active compatibility guidance
agree. Existing historical stack/results tables remain historical.

The original dispatcher could start some frame writes, then lose their futures
when a later write raised synchronously. Inspection of released source through
1.10.2 found the same partial-write issue. The first corrected release checked,
[Panel 1.11.0](https://github.com/holoviz/panel/blob/v1.11.0/panel/io/document.py),
returns the earlier futures after a later frame closes; compare
[1.10.2](https://github.com/holoviz/panel/blob/v1.10.2/panel/io/document.py).
[Release metadata](https://pypi.org/pypi/panel/1.11.0/json) requires Python >=3.12.
This is a Panel transport correction, not a local Bokeh patch. No dependency
source is modified and no failure is filtered.

Five deterministic regressions exercise header, metadata, content and both buffer
frame boundaries through the installed dispatcher. All five fail on the original
minimum, and pass on the replacement minimum. The test retrieves its own injected
failed futures in a finally block so a failing baseline does not itself leak them.
The earlier plain Panel native probe produced five unhandled write failures on
the original minimum and none on the replacement minimum. The tracked native
probe now uses callback-entry/release audit barriers, three close-during-work
cycles for plain Panel and each viewer dimension, and a working surviving 3D
session. Its original-minimum run passed this time; that intermittent result is
retained alongside the deterministic failures rather than presented as a red
native test. Strict launcher severity/async checks remain enabled throughout.
Evidence: r81-red-unit.log, r81-red-native.log, review-disconnect evidence,
r81-probe-disconnect.log and r81-upstream-version-survey.json under build/quality/.


### R81 - complete; final supported-stack validation

| Check | Replacement minimum | Current |
| --- | --- | --- |
| Python / Panel / Bokeh | 3.12.16 / 1.11.0 / 3.10.0 | 3.15.3 / 1.11.2 / 3.10.2 |
| Complete Python suite | 1,848 passed | 1,848 passed |
| Configuration / relevant lifetime regressions | 82 / 54 passed | 82 / 54 passed |
| Companion and lifecycle notebooks | Executed | Executed |
| Signal/camera notebook after floor change | Executed | Executed |
| Notebook/template source checks | 47 passed | 47 passed |
| Selected native Chromium cases | 29 passed | 29 passed |
| Selected native WebKit cases | 29 passed | 29 passed |
| Owned server shutdown logs in final browser run | Four clean, acknowledged | Four clean, acknowledged |
| Editable/isolated-wheel model, assets and cleanup smoke | Passed | Passed |
| Dependency consistency | pip check clean; installed snapshot matches all pins | pip check clean |

All 116 shipped frontend tests pass. Minimum transitive additions nh3 0.3.8 and
narwhals 2.31.0 are pinned; pip 25.0.1 matches the new official image. The isolated
wheel check was repeated under the final minimum constraints. Native coverage is
29 selected cases per engine/stack out of 269 collected cases, not a full browser
suite claim. It includes actual callback-in-flight plain/2D/3D disconnects,
nested/pending rollback, reentrant close, automatic closure, session expiration,
first camera drag/style preservation and explicit camera commands. Unit tests
still cover legacy hook ownership and all interruption/error permutations.

Warnings remain visible: Panel button_type deprecations, layout sizing warnings
and a pytest-playwright fixture deprecation. These are not treated as transport
failures or silently filtered. No whole-course execution, deployed Safari/macOS,
spoken assistive-technology or physical GPU qualification is claimed by this
selected notebook/browser recheck. The independent hosted/deployed and 100 ms p95
release gates remain open.

Raw final logs: build/quality/r81-{current,minimum}.log, r81-full-*.log,
r81-package-*.log, r81-final-package-minimum.log, r81-signals-*.log and
r81-frontend.log. Executed per-step notebooks are saved under
build/executed/r77-r81/; final server/package evidence is under
build/quality/r77-r81-evidence/. Generated outputs stay untracked.


## Completion and remaining release work

Implemented, verified, committed and pushed in order: 952465c (R77), 604e453
(R78), 3e2618f (R79), 1b74dcf (R80), 9a9d60f (R81). R79's original-minimum
failure remains documented above; the replacement minimum passes its affected
native checks in the final R81 run. Both pre-existing compatibility containers
were restored to stopped state, and the task-created Python 3.12 container was
stopped. The pre-existing course and build-helper containers remain running.

[Hosted pipeline 3219940535](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3219940535)
for final implementation 9a9d60f failed before execution: all seven required jobs
report ci_quota_exceeded and have no start time. Its minimum jobs use the new
Python 3.12.16 image. Billing, runners and required gates were not changed. Raw
API evidence is retained in build/quality/r81-hosted-ci.json. This is a hosting
blocker, not a local test failure or a hosted pass.

The strongest remaining improvements to release confidence are to run the full
required hosted matrix after quota is restored, then retain deployed-platform
Safari/macOS, real spoken screen-reader and physical GPU lifecycle evidence.
The separately tracked performance p95 target still needs representative-machine
measurement. Address visible deprecation/sizing warnings in a focused follow-up
with control/layout regressions before Panel 2.0 migration. These are separate
from the completed R77-R81 fixes and prevent an unconditional five-star release
claim from local targeted checks alone.
