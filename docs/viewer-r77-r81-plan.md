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
