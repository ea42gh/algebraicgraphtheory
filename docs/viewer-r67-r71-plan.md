# R67-R71 remediation plan

Baseline: b86ddd7. Address the independent review in order; each step has its own
regressions, notebook execution, native Chromium/WebKit checks on both pinned
stacks, recorded results and commit/push. Preserve public APIs, caller roots/hooks,
R61 isolated scope, native current-stack queue and dependency bounds.

| Order | Change | Acceptance |
| --- | --- | --- |
| R67 | Treat native child updates as native-view work, not GUI-lifetime work. Preserve queued caller requests through last-owner close; cancel unstarted work only when the native view is removed. | Public caller append/select before close renders without a later repair request; success/failure remains observable; native removal cancels backlog; original methods restore at quiescence. |
| R68 | Use one pure native-view queue across owner generations and retained hooks. Keep identity restoration; temporarily bridge unowned busy calls and avoid double queuing synchronous composed delegates. | Retained old handles, remount after quiescence, remount during work, unowned callers, synchronous composition, rejection/recovery and native removal remain serialized. No per-viewer closure capture or global registry. |
| R69 | Make acquisition cancellation-safe. Separate allocation/registration and clean up before re-raising BaseException, preserving all rollback failures. | KeyboardInterrupt/SystemExit and cleanup faults leave no open signal or owned root callback; caller callbacks remain. |
| R70 | Publish lifetime ownership before observable registration; reject construction that closes or disposes during caller callbacks. | Normal-return observers that close during registration cannot publish a live lifetime/model afterward; repeated close, shared roots and construction cleanup remain correct. |
| R71 | Share attribute ownership for names, validation and supplemental color routes, including reflected tabindex. | Later caller edits/removals survive refresh, pair retirement and close; live paired picker remains supplemental; unrelated names/status and focus behavior remain correct. |

## Verification

Companion: notebooks/viewer_r67_r71_remediation.ipynb. Add sections as each step
lands, with executable checks and displayed controls; keep committed outputs
cleared. Execute the companion and lifecycle notebook per step on both stacks.
Run all shipped frontend tests after JS changes and relevant Python tests. Native
cases gate the real build boundary; use public host actions, normal clicks and
keyboard actions, and verify rendered content/ownership rather than only errors.
Run fresh editable/wheel model/assets/cleanup smoke for adapter changes. Finish
with complete Python/integration checks, all notebook-source checks and affected
combined native coverage, recheck hosted CI and restore task-started containers.

The native queue retains native work rather than guessing its issuer. Arbitrary
recursive async private-method decorators are not added as a supported API;
composition coverage concerns synchronous delegates and async native completion.
Hosted quota, deployed Safari/macOS, spoken AT, physical GPU and the separately
tracked 100 ms p95 gate remain independent release requirements.

## Results

### R67 - complete

Native child updates now remain view-owned through GUI retirement; only actual
native removal cancels unstarted work. Revised regressions fail on b86ddd7 and
all 92 frontend tests pass after the change, including caller failure/recovery,
pre/post-close requests and removal. Both pinned endpoints pass the companion
and lifecycle notebook executions, seven tab-lifetime tests, three native cases
per engine (caller append/select/close with no repair, in-flight close and hidden
close), plus fresh editable/isolated-wheel model, assets and cleanup smoke.
The selected caller pane renders after close and the surviving GUI remains editable.

### R68 - complete

A pure queue now lives on each legacy native view across owner generations.
Owner adapters still restore exact methods at idle. Retained unowned calls install
reversible update/remove guards until quiescence; a remount absorbs that guard.
Synchronous composed delegates run once inside the current job. Native removal
wins even during delegation. Current Panel's native queue remains untouched.

New regressions fail before the corresponding fixes; all 99 frontend tests pass,
including the exact-concatenation scope/GC check. Both endpoints execute the
companion and lifecycle notebooks and pass seven lifetime tests. Five native
cases per engine pass (R67 publication, scope isolation and retained/remount,
unowned, composed hooks); the final three generation cases per engine additionally
verify 3D camera preservation and the last removal change. Maximum native build
concurrency stays one, caller hooks restore exactly, and survivor controls edit.
Fresh editable/isolated-wheel model/assets/cleanup smoke passes on both stacks.

### R69 - complete

Lifetime allocation is separate from observable registration. The acquiring row
retains the allocated object before attachment, so cancellation before publication
or during registration can roll it back. Registration and source/root cleanup
explicitly catch BaseException, finish independent cleanup and re-raise the
original interruption with any rollback failures. CleanupErrors defaults remain
Exception-only; acquisition opts in, and ordinary groups remain ExceptionGroup.

All seven new cancellation regressions fail before the fix. Fourteen relevant
Python tests pass locally and on each endpoint; all 99 frontend tests pass.
Both endpoints execute the companion/lifecycle notebooks and pass seven native
cases per engine, including 2D/3D KeyboardInterrupt/SystemExit recovery, prior
registration recovery and scope isolation. Caller callbacks remain, all acquired
signals close, and normal controls edit afterward. Fresh editable/wheel model,
assets and cleanup smoke passes on both stacks.

### R70 - complete

Close now drains lifetime ownership for roots whose model construction has not
finished, and includes those roots when cleaning only owned component models.
Registration and model publication check for disposal after observable calls;
new service caches roll back on failure. Reentrant callback detachment waits
until Bokeh's outer attachment setter unwinds, avoiding mutation of its in-flight
reference set. Normal mounted-root teardown ordering is preserved.

Six source/root/model boundary regressions and two pending-widget regressions
fail before their corresponding fixes. Twenty-four relevant Python tests pass
locally and on both endpoints; all 99 frontend tests pass. Both stacks execute
the companion/lifecycle notebooks and pass nine native cases per engine, including
source/root close in 2D/3D with a mounted victim, cancellation recovery and hidden
close. The victim disappears, pending signals/models clear, caller roots/widgets
survive and a separate GUI remains editable. Fresh editable/wheel model, assets
and cleanup smoke passes. Supported registration verification modes now return
normally; a fixture fallthrough that logged Unknown remediation mode was removed
and the validation runner checks for that error.

### R71 - complete

Supplemental color routes now use the same compare-before-write/restore attribute
ledger as names and validation. Only pairing membership is tracked separately.
Native attribute writes reflect tabIndex; later caller writes and removals become
the restoration baseline. Pair retirement restores only its two attributes while
ordinary field naming/validation remains owned. Immediate pre-release caller edits
are preserved without requiring another refresh.

All twelve new write/removal x refresh x pair/root/dispose regressions fail before
the fix; all 111 frontend tests pass. Both endpoints execute the companion and
lifecycle notebooks, pass 24 relevant Python tests and 20 native cases per engine
(16 supplemental-attribute cases in 2D/3D plus four existing name/status cases).
The real DOM tests establish a nonempty original baseline and check reflected
properties as well as attributes. Fresh editable/wheel model/assets/cleanup smoke
passes on both endpoints. No dependency bounds or public viewer APIs changed.

All R67-R71 steps are implemented. Final combined validation follows below.

### R68 final lifecycle boundary qualification

Final validation extended removal coverage to an idle view destroyed after the
GUI adapters have restored. Retained legacy handles now also check Bokeh's public
is_destroyed state, preventing resurrection without a persistent removal listener
or new bookkeeping registry. The new regression fails before the guard; all 112
frontend tests pass afterward. Public Panel removal of the shared host, retained
legacy calls, caller controls and current native method identity pass in both
engines/stacks, alongside remount/composition and R67 publication (five cases per
engine). Both QA/lifecycle notebooks and 24 Python lifetime cases pass again;
fresh final editable/wheel model/assets/cleanup smoke passes on both endpoints.
Current native methods remain unwrapped; their private post-destruction calls are
not extended by the legacy adapter.

## Final validation and release limits

Final implementation: 5d699ac (2026-12-18). Ordered implementation commits:
39d4ccd (R67), b46d355 (R68), 46ab73f (R69), e22d061 (R70),
160fb64 (R71), and 5d699ac (additional R68 idle-destruction boundary).
Each step was committed and pushed after its recorded checks above.

| Final check | Minimum stack | Current stack |
| --- | --- | --- |
| Python | 3.11.18 | 3.15.3 |
| Panel / Param | 1.7.5 / 2.1.0 | 1.11.2 / 2.5.0 |
| Plotly / Bokeh | 5.24.0 / 3.5.2 | 7.2.0 / 3.10.2 |
| Complete Python/integration suite | 1,754 passed; 13 warnings | 1,754 passed; 4,500 warnings |
| Restarted notebook execution | 44 notebooks and lesson template passed | 44 notebooks and lesson template passed |
| Combined affected Chromium selection | 22 passed | 22 passed |
| Combined affected WebKit selection | 49 passed | 49 passed |
| Fresh editable and isolated-wheel smoke | Passed | Passed |

All 112 shipped JavaScript tests pass, with no failures, cancellations or skips.
Source validation passes for the 44 cleared notebooks and lesson template.
The companion notebook retains executable checks and displayed 2D/3D controls;
committed outputs remain cleared. Package checks exercise imports, shipped assets,
2D/3D models and cleanup. Dependency warnings remain visible in raw logs.
The final browser counts are selected affected-route coverage, not a rerun of
all 246 collected browser cases. Per-step native tests additionally cover the
supplemental color ownership combinations and the other interactions listed above.

Raw logs, source/wheel reports and transport investigation scripts are retained
locally under ignored build/quality/r67-r71-*; final executed companions are
build/executed/r67-r71/current.ipynb and minimum.ipynb. Generated outputs are
not committed. Task-started compatibility containers were returned to stopped;
the pre-existing course and build-helper containers were left running.

### Backend transport error found during final log inspection

Follow-up: this observed harness error was subsequently isolated to server/browser
fixture teardown ordering and corrected. See the [WebSocket teardown report](viewer-websocket-teardown.md)
for the regression and cross-stack verification record. The subsequent
[R72-R76 work](viewer-r72-r76-plan.md) covers every lazy owned test server,
server-observed disconnect completion and unsuccessful shutdown reporting.
The observations below
preserve the original validation checkpoint.

The current-stack WebKit UI assertions pass, but its final server log contains
an uncaught AssertionError while closing /app/ws?shared_tabs=1 (close code 1001).
The traceback runs through Tornado WebSocket close, Bokeh ws.py on_close,
self.connection.session.notify_connection_lost(), and connection.py's assertion
that self._session is not None. No alg_graphs frame appears, which does not
establish that the viewer is uninvolved. A focused current-stack WebKit rerun
of idle native destruction and shared-host factory coverage passes both UI cases
but repeats the assertion. Minimum-stack final logs and the current Chromium
final log did not exhibit this error.

A minimal app without alg_graphs, using dynamic Panel Tabs, plain Markdown or a
Plotly 3D pane, public host removal and WebKit page close, did not reproduce it
(two scenarios; zero tracebacks). The cause therefore remains unresolved; it is
not classified as an upstream defect or a proven pre-existing failure. This
prevents claiming fully clean current-stack backend shutdown or release approval.
No exceptions were suppressed, dependency versions changed, or timing workarounds
added. Evidence: r67-r71-final-current-server.log,
r67-r71-transport-recheck-server.log, r67-r71-minimal-transport.log and
r67-r71-minimal-transport-server.log under build/quality/.

Follow-up sequence: first retain this shared-host teardown reproducer and isolate
session disconnection versus native host removal; then fix the responsible layer
and add a failing regression; finally rerun both stacks and engines with a server
log assertion covering this transport failure. The existing lifecycle log guard
matches named session-cleanup failures/application-handler errors and did not
catch this generic WebSocket traceback. Its passing result is not proof of clean
transport teardown. Do not blanket-ignore the error or broaden the guard by
silently dropping unrelated server failures.

### Independent release gates

[Hosted pipeline 3219204540](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3219204540)
for final implementation 5d699ac failed before execution: all seven jobs report
ci_quota_exceeded with no start time. Local checks do not replace hosted gates;
no billing, runner or required-gate settings were changed. Previously documented
deployed Safari/macOS, spoken assistive technology, physical GPU and 100 ms p95
acceptance requirements remain open. R67-R71 correctness work is complete within
its tested scope; these release gates and the newly observed transport error
remain explicit limitations at this checkpoint. The subsequent transport follow-up
above supersedes its unresolved status for owned browser-test server shutdown.
