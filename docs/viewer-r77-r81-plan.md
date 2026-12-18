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
