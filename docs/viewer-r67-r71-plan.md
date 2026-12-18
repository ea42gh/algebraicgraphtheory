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
