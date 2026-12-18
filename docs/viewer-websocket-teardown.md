# WebSocket teardown follow-up

Baseline: e71b1f0. Reproduce the current-stack WebKit failure, identify the
ownership/order error, add regressions, verify both pinned stacks in notebooks
and native browsers, and commit/push the fix and validation record.

The subsequent [R72-R76 remediation](viewer-r72-r76-plan.md) generalizes the
initial fix below: one stack owns all lazy test servers, and the owned launcher
waits for server-observed disconnects and completed stop before successful exit.
Its failure/log guards and final cross-stack evidence supersede this first fix's
limited main-server lifetime coverage. Historical results below remain intact.

The later [R77-R81 remediation](viewer-r77-r81-plan.md) adds interrupted-wait
reaping, complete async diagnostics and the approved Python 3.12 / Panel 1.11
transport floor. Its supported-stack results supersede the historical minimum
below; earlier clean selected runs do not establish that Panel 1.7.5 is safe
for in-flight disconnects.

## Diagnosis and change

Unbuffered diagnostic instrumentation records ServerConnection.detach_session
called from BokehTornado._finish_stop after the fixture sends SIGTERM. WebKit's
close callback then runs against the detached connection, asserting in
WSHandler.on_close -> ServerConnection.session. The former buffered CLI output
made the signal message appear after the traceback. Running the same two tests
against a server retained until after Playwright exits produces no assertion.
This isolates the observed failure to test-server teardown ordering rather than
a viewer close removing the Bokeh session.

The local browser fixture now depends explicitly on viewer_url before acquiring
the upstream Playwright browser fixture. Reverse fixture teardown therefore
finishes Playwright browser close before terminating the owned Panel server.
A borrowed endpoint remains caller-owned. This uses pytest's fixture dependency
graph; no sleeps, retries, private framework patches, ignored exceptions or
changes to viewer APIs/dependency versions are involved.

The server log guard now rejects uncaught exceptions and Python tracebacks in
addition to the existing session cleanup/application handler errors. Ordinary
informational/deprecation warnings remain accepted. Both WebSocket failure
samples fail against the old guard. A subprocess pytest regression, using the
real override with fake resource fixtures, fails on the previous lifetime order
and requires server start, browser start, browser close, server stop. With the
stricter log guard but old ordering, the original two native WebKit cases produce
two UI passes and a failing teardown with the exact original assertion.

## Verification

Verified on 2026-12-18 using the unchanged pinned Linux container environments:

| Check | Minimum | Current |
| --- | --- | --- |
| Python | 3.11.18 | 3.15.3 |
| Panel / Param | 1.7.5 / 2.1.0 | 1.11.2 / 2.5.0 |
| Plotly / Bokeh | 5.24.0 / 3.5.2 | 7.2.0 / 3.10.2 |
| Root integration/configuration suite | 28 passed | 28 passed |
| Relevant Python lifetime/rollback tests | 24 passed | 24 passed |
| Companion and lifecycle notebooks | Both executed | Both executed |
| Selected native Chromium cases | 19 passed | 19 passed |
| Selected native WebKit cases | 19 passed | 19 passed |
| Original WebKit pair, three separate runs | 2 passed per run | 2 passed per run |

The 28 integration tests include all 21 browser-configuration tests: the new
fixture-order regression, both new transport-log regressions, existing borrowed
server ownership and cleanup-error checks. They also pass on the Windows host.
The 24 library tests cover tab lifetimes, cancellation/reentrant rollback and
cleanup error handling. The full library/browser suites were not rerun for this
test-fixture-only change.

The [ownership notebook](../notebooks/viewer_r67_r71_remediation.ipynb) adds an
executed 2D/3D exercise verifying closed lifetime signals, cleared model/root
ownership, idempotent close and caller-owned widget updates after both viewers
close. The lifecycle notebook additionally checks collection and surviving
viewers. Both were restarted/executed on each stack; committed outputs remain
cleared. Source validation passes for all 44 notebooks and the lesson template.

Native selection: idle_native_destruction, shared_host_factory, session_expiration,
hidden_viewer_close, retained_native_hooks, queued_caller_tab,
reentrant_registration_close, cancelled_registration_controls and
standalone_composed_close. Tests exercise ordinary controls and survivor edits,
2D/3D session expiration with actual backend cleanup/caller callback audit files,
public host removal and remount/retained hooks. The two original shared-host and
idle-destruction cases run again in three independent pytest invocations per
stack, each with a fresh server/browser and the strict teardown log guard.
All final server logs are free of uncaught exceptions/Python tracebacks; no
cleanup failures are skipped or ignored. Existing framework deprecation/sizing
warnings remain visible.

Reproduce the focused native check with:

```text
python -m pytest tests/browser --ui --browser webkit -k "idle_native_destruction or shared_host_factory"
```

Run the root regression suite with python -m pytest tests, and the lifetime
selection with python -m pytest alg_graphs/tests/test_graphvisualization_gui.py
-k "tab_header or cleanup_errors_cancellation". Execute the companion and
viewer_step6_lifecycle.ipynb from fresh Python kernels; generated copies belong
under build/executed/.

Raw task outputs: build/quality/transport-verify-{current,minimum}.log;
transport-browser-red.log retains the expected failing baseline with the guard
added before the order fix; transport-owned-trace.log records causal stacks.
Final server logs are copied under build/quality/transport-{current,minimum}/,
and executed notebooks under build/executed/transport/{current,minimum}/.
Diagnostic instrumentation and outputs stay ignored and are not shipped.
Task-started compatibility containers are returned to stopped; pre-existing
course/build-helper containers are preserved.

This corrects the observed test-harness shutdown race. It does not claim a fix
for arbitrary callers terminating a live Bokeh server before their clients have
closed. Hosted quota and deployed-platform, spoken AT, physical GPU and latency
release gates remain independent.
