# R97-R100 implementation and verification plan

Baseline: 5b6f09e. Follow the [independent review](viewer-r93-r96-review.md).
Implement each step in order, retain failing regressions, verify both supported
notebook/browser endpoints, then commit and push before proceeding.

| Step | Design and acceptance |
| --- | --- |
| R97 | Separate the native view lifetime from replaceable camera/viewport adapters. Use Bokeh's native abort/destroyed state and an explicit terminal-removal marker to stop queued native render/resize/completion work. Keep guards installed once per native view, without replacing caller remove methods or native scheduling logic. Cover live replacement, retirement then removal, queued/initial render completion, public close, and retained caller delegates in 2D/3D. |
| R98 | Report native-removal failures after returning from the parent's synchronous removal stage, preserving typed observable errors and aggregating nested camera/viewport stages once. Explicit adapter disposal remains synchronously observable and retriable. Replace recovery-harness-only evidence with production-parent negative tests that verify sibling removal, replacement caller construction, registry state, later edits and genuine native-provider failure limits. |
| R99 | Make camera retirement inert immediately and cleanup completion retriable. Keep exact pending stage ownership, retain helper handles while incomplete, guard old callbacks/frames, and preserve later owners. Cover before/after-effect listener, frame, method and helper failures, live replacements and post-retirement publication. |
| R100 | Separate ownership of the viewport setting flag from self-observation suppression during final publication. A reentrant successor must accept external intent; old completion must not clear a newer owner's state. Require native/model convergence during final-commit replacement, not just promise settlement. |

Each step adds cells to notebooks/viewer_r97_r100_remediation.ipynb. Keep sources
cleared with installed imports, seeded graph data and Python kernel metadata.
Execute the companion plus existing lifecycle and signal/camera notebooks on
minimum Python 3.12 / Panel 1.11.0 / Param 2.1 / Plotly 5.24 / Bokeh 3.10.2 and
current Python 3.15 / Panel 1.11.2 / Param 2.5 / Plotly 7.2 / Bokeh 3.10.2.
Run shipped JS and focused Python regressions, Chromium/WebKit affected controls,
and fresh editable/isolated-wheel smoke. Finish with full Python suites, source
notebook checks, combined native coverage and hosted CI recheck. Keep raw/executed
artifacts under ignored build/; restore task-started containers. No forced clicks,
production error suppression, gesture sleeps or weakened release gates.

## Why private Panel hooks remain

The public Plotly pane exposes figures, signals and viewport values, but no hook
for its native view's render queue, completion callbacks, resize work or parent
removal critical section. Some existing overrides implement viewer semantics
(shared cameras, update ordering); others bridge confirmed framework behavior.
Our promise, ownership and cleanup defects remain our responsibility.

Prefer a verified upstream correction and remove the corresponding boundary
when it passes these histories. Public Bokeh abort/destroyed lifecycle state is
preferable to inferring removal from one mutable Panel flag. Keep the remaining
private method guards in one explicit native-view boundary, distinct from live
adapter replacement. Do not patch global prototypes or fork dependency source.
A fully owned custom frontend component is an alternative, but would require a
separate rendering, transport, packaging, notebook and accessibility contract.
That larger rewrite is not required for these four fixes. Document each private
hook and its removal criterion; do not claim they are fundamental graph-viewer
requirements. No upstream messages/issues are authorized by this task.

## Results

Record each step's changes, red/green evidence and limitations before its push.
The seven-criterion rating will be reassessed after all four steps, independently
of hosted/platform/assistive-technology/GPU and full performance release gates.

### R97 - complete

One persistent native-view guard layer uses Bokeh abort_signal/is_destroyed plus
explicit terminal intent before an owned native removal attempt. Adapter disposal
never resets that native lifetime. It guards render dispatch, resize and native
completion/publication/callback installation, including initial render completion.
Original live results/promises and later caller remove methods are preserved.
The native scheduler itself is not replaced. This removes dependence on one
restorable remove wrapper or a mutable rendered flag as a lifetime detector.
See [private boundary inventory and alternatives](viewer-panel-boundary.md).

Seven new shipped-source histories fail before correction. All 176 frontend
cases now pass. Both stacks pass 93 configuration / 210 focused Python checks,
execute companion/lifecycle/signal-camera notebooks and fresh editable/isolated-
wheel smoke. All 52 notebook/template sources validate. Each Chromium/WebKit job
passes 22 cases, including eight new 2D/3D native-parent and public-close histories,
initial and refreshed plots, live retirement and shared controls. Native work does
not dispatch after purge; old completion paths remain inert and caller controls
survive close. No gesture sleep, forced click or error filter was introduced.
Evidence: build/quality/r97-*; executed copies: container build/executed/r97/.
Private guards remain compatibility debt with explicit upstream removal criteria.

### R98 - complete

The native-view boundary aggregates nested removal stages once and reports errors
in a microtask after the synchronous framework callback returns. Initializer
framework disposal events use the same channel; explicit disposer functions still
throw synchronously and retry. No production recovery wrapper or global error
filter is installed, and failed native-provider removal is not acknowledged as
success. Its retry remains an explicit caller action after the failure is recorded.

Three new counterexamples fail against R97; one explicit-disposer control retains
its existing synchronous behavior. All 180 frontend tests pass. Both stacks pass
93 configuration / 210 focused Python checks, execute companion/lifecycle/signal-
camera notebooks, fresh editable/isolated-wheel smoke and all 52 source notebook
checks. Final Chromium/WebKit jobs pass 21 cases per stack/engine, including eight
unmodified parent negative cases: the parent removes old children, builds and edits
shared replacement callers, reports the exact typed stage errors once, and allows
later cleanup/edits. Negative recorders remain active through context closure;
asserting their expected failure does not disable unrelated error checking.

The initial new fixture checked caller count before the server's close callback
had acknowledged completion. Waiting for its explicit closed state fixes that
fixture sequencing; no time-based delay or production change was added. Initial
logs remain. Existing caller-ownership controls now call explicit synchronous
disposers, clearly distinct from the new production-parent tests. Evidence:
build/quality/r98-red/all-js/current/minimum/final-*; executed copies under container
build/executed/r98/. No additional native method override was needed for reporting.

### R99 - complete

Camera callbacks become inert immediately on retirement. Successful cleanup stages
are recorded independently; failed listener/frame/method/metadata stages can retry,
and pending cleanup blocks a new adapter. Cancellation failures retain their frame
handle, while generation checks prevent stale frame publication. Identity checks
preserve later owners. No additional Panel method override was introduced.

Fifteen new shipped-source histories fail before the correction. All 195 frontend
tests pass. Both stacks pass 93 configuration / 210 focused Python checks, execute
the three notebooks and pass fresh editable/isolated-wheel checks. Chromium and
WebKit each pass 28 affected cases per stack, including eight new before/after-
effect DOM/Plotly listener failures in 2D/3D, retry, blocked replacement, inert old
callbacks, fresh camera capture, refresh, close and surviving caller controls.
Negative frontend recording stays active through context closure and verifies the
exact expected error. Evidence: build/quality/r99-* and build/executed/r99/ in each
container. The old marker-representation assertion was replaced with a functional
camera-layout assertion; it no longer requires a private boolean representation.

### R100 - complete

Viewport flag ownership now extends through final model publication independently
of self-observation suppression. Retirement releases that ownership before a
reentrant successor accepts intent; an old completion no longer clears a later
owner's flag. No extra private method override or dependency floor change was
needed. Three new shipped-source histories fail against R99, including unchanged
native ranges and a later flag owner; all 198 frontend tests pass.

Both full Python suites pass 2,016 tests. Final combined Chromium/WebKit jobs pass
43 cases per stack/engine (341 other browser cases deselected), including two new
final-publication replacement cases, camera retry, native parent failures,
terminal initial/refresh completion, overlapping viewport intents, dimension
cycles, bounded camera bursts, recovery and surviving caller controls. All three
notebooks execute on each stack; all 52 source notebooks/templates validate.
Fresh editable/isolated-wheel checks pass and installed asset/source hashes match.

The initial final-notebook run caught a new verification-cell error: clearing the
global Panel view registry disconnected the independent caller. The cell now
releases only its own root. A duplicated minimum-stack orchestration was stopped;
its final browser acceptance was rerun alone with a distinct artifact directory.
Initial/interrupted logs remain, separate from passing acceptance logs. Evidence:
build/quality/r100-{all-js,red-complete,current,minimum,final-current,final-minimum,
clean-minimum,notebook-sources} and container build/executed/r100/. See the final
[results and rating](viewer-r97-r100-results.md) for limitations and hosted status.
