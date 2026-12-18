# R61–R66 remediation plan

Baseline: 1f37b76. Implement in the order below, with an individual commit/push,
failing-before-fix regressions, executed notebook cells and native Chromium/WebKit
checks on the pinned minimum/current endpoints for each step. Preserve public
APIs, caller roots/hooks, graph/figure state, dependency bounds and cleared sources.

| Order | Finding | Implementation and acceptance |
| --- | --- | --- |
| R61 | Per-view scope retained by shared-host adapters | Compile the trusted packaged binding factory in an independent execution environment, once per root lifetime. Retained native functions must have no per-view lexical parent. Test the actual concatenated script with two owners and forced GC, inspect native Chromium scopes, and exercise shared-host close/remount on both browsers/stacks. No claim that all unrelated framework/browser retainers or GPU bytes are resolved. |
| R62 | In-flight legacy queue retirement | Retire ownership immediately but keep a native-view serialization gate until already-started work settles. Cancel unstarted owned requests; serialize new caller work behind active builds. Restore by identity only at quiescence. Test success, rejection/recovery, retained/composed hooks and a caller edit immediately after close during a gated build. |
| R63 | Registration failure before ownership tracking | Separate allocation from observable registration, or roll back inside acquisition. Root callback insertion followed by an observer error must leave no owned callback or open signal. Preserve caller callbacks and report original/cleanup errors. Test registration, model-build and close observer faults. |
| R64 | Later caller ARIA writes lost on refresh | Before an owned write, detect divergence from the last applied value and retain the new caller value for restoration. Define refresh/clear/retire/close behavior consistently for names and validation attributes. Keep typed validation independent of title text. |
| R65 | Disabled tab activation through keyboard | Derive enabled navigation targets from live TabPanel disabled state. Arrows/Home/End and automatic activation must not select disabled targets; handle all-disabled safely and publish disabled semantics. Test runtime disabling and native pointer/keyboard agreement. |
| R66 | Vertical tab semantics | Derive orientation from tabs_location, publish aria-orientation and use Up/Down for vertical groups while preserving horizontal scrolling keys. Verify runtime location changes, disabled targets, native order/focus and both dimensions. |

## Verification

Companion: notebooks/viewer_r61_r66_remediation.ipynb. Each step adds executable
checks and displayed controls; generated executions, traces and raw logs stay in
ignored build/. Browser cases use real native pointer/keyboard actions and inspect
selection, controls, camera and ownership. GC is a separate correctness probe,
not a timing/performance measurement. Run all shipped frontend tests after JS
changes and appropriate Python tests. Finish with complete Python/source checks,
broad WebKit and affected Chromium coverage on both stacks, notebook executions,
fresh source/wheel smoke and a hosted-CI recheck. Keep quota, actual Safari/macOS,
spoken accessibility, GPU allocation and 100 ms p95 gates separate.

The factory isolation uses the same Function-constructor capability already needed
by ReactiveHTML, with static trusted package code only, never caller data. The
factory is compiled once per lifetime and cached only there; no global graph/viewer
registry or repeated per-edit compilation is introduced.

Restore task-started compatibility containers to their initial stopped state;
leave the course container/kernels and buildx helper running.

## Results

### R61 - complete

The synchronous packaged factory is compiled once per root lifetime in an
independent lexical environment. The exact production concatenation fails its GC
regression at baseline and passes after isolation (80/80 frontend tests). Native
Chromium scope inspection finds no view/owner/state/data capture. Both pinned
stacks pass the executed companion notebook, four tab-lifetime Python tests,
shared-host close/edit/remount in Chromium and WebKit (one case per engine), and
fresh editable/isolated-wheel import, packaged-assets, 2D/3D model/cleanup smoke.
This removes the proven binding-scope retention; other native framework retainers
observed during review remain outside this collection claim.

### R62 - complete

Legacy retirement leaves the gate installed until active and subsequently queued
caller work settles. A generation prevents remounts from reviving cancelled owner
requests. Identity restoration preserves composed caller hooks. The two new tests
fail before the fix (concurrent entry and revived backlog), then all 82 frontend
tests pass, including success/failure and retained-hook recovery. Both endpoints
pass the expanded executed notebook, four tab-lifetime Python checks and three
native cases per engine: real build/close/caller update, shared ownership and
hidden close. The real-build test gates `build_child_views`, observes maximum
concurrency one, and edits the survivor. Current Panel retains its native queue.
Fresh editable/isolated-wheel model, asset and cleanup smoke passes on both stacks.

### R63 - complete

Acquisition owns its closed-state flag before observable callback registration and
rolls back partial attachment on error. Model-build rollback clears all ledgers
before cleanup and reports both construction and cleanup errors. Three new tests
fail at baseline and pass after the change; all seven tab-lifetime tests pass on
both stacks. Each stack passes the expanded executed notebook and four native
cases per engine (2D/3D registration recovery, shared close/remount and hidden
close). All 82 frontend tests and fresh editable/isolated-wheel model, assets and
cleanup smoke pass. Raising Bokeh observers leave only caller callbacks behind.

### R64 - complete

Before each owned semantic write, divergence from its previous applied value now
updates the restoration baseline, including caller removal. The viewer supplies
live names/validation while owned; clear, retirement and close restore the latest
caller value. Immediate pre-release external edits remain untouched. Two new
regressions fail before the fix and all 84 frontend tests pass afterwards. Both
endpoints execute the notebook and pass seven tab-lifetime tests plus four native
cases per engine (clear/close in 2D/3D), using real DOM edits and two actual layout
script refreshes. Fresh editable/wheel model, asset and cleanup smoke passes.

### R65 - complete

Keyboard targets now come from live enabled TabPanels. Arrows/Home/End skip
disabled targets; disabling the active panel selects the next enabled panel.
All-disabled retains the native active value without tab stops or key activation.
Owned disabled subscriptions retire with replaced panels. Metadata refresh uses
the existing signature adapter so native pointer CSS and keyboard semantics agree;
rebuilding a focused header preserves focus on the enabled selection. The scope
is TabPanel.disabled, with no unsupported pn.Tabs container parameter.

Three regressions fail before their corresponding fixes; all 87 frontend tests
pass. Both stacks pass the executed notebook and seven lifetime tests. The first
native matrix passes nine cases per engine/stack; the final focus change passes
five affected cases per engine/stack, including 2D/3D disabled controls and native
pointer press/release. Fresh editable/wheel model, asset and cleanup smoke passes.

### R66 - complete

Tab lists publish live orientation and consume only the matching arrow axis:
Up/Down for left/right, Left/Right for above/below. Home/End and enabled-only
activation work on either axis. Location subscriptions retire by ownership.
Native geometry is invalidated once per location change, including first mount;
repeated semantic reconciliation does not request another layout. The minimum
endpoint also exposed a 300px panel plus 63px header overflowing the fixed 320px
control region into the graph. Native minimum-width sizing now reserves that
intrinsic space without forced clicks or a stacking override.

Three new regressions fail before the corresponding fixes, then all 90 frontend
tests pass. The exact-script GC child now receives stdin instead of exceeding
Windows command-line limits. Both endpoints execute the expanded companion and
pass seven lifetime tests. Final native validation passes nine cases per engine
and stack, covering actual native location, header containment, both vertical
sides, live horizontal changes, disabled targets, native focus, pointer access,
2D/3D edits, camera preservation and dynamic remount. Fresh editable/wheel model,
packaged-assets and cleanup smoke passes on both stacks.

All R61-R66 implementation steps are complete.

## Final validation and release limits

| Check | Minimum endpoint | Current endpoint |
| --- | --- | --- |
| Complete Python library/integration suite after final sizing change | 1,737 passed | 1,737 passed |
| Restarted course/QA notebooks, including lifecycle checks | 43 passed | 43 passed |
| Combined Chromium inventory and R61-R66 regressions | 32 passed | 32 passed |
| Broad WebKit regression run | 217 passed | 217 passed (see snapshot note) |
| Final R66 native geometry/keyboard/remount matrix | 9 passed per engine | 9 passed per engine |
| Fresh editable and isolated-wheel imports/assets/2D/3D/cleanup | passed | passed |

All 90 shipped frontend tests pass on the Windows host, including the actual
concatenation forced-GC test. Committed notebook sources are cleared and validate;
executed copies and raw logs/traces stay in ignored build/. No generated output
is committed. Minimum: Python 3.11.18, Panel 1.7.5, Param 2.1.0, Plotly 5.24.0,
Bokeh 3.5.2. Current: Python 3.15.3, Panel 1.11.2, Param 2.5.0, Plotly 7.2.0,
Bokeh 3.10.2. Dependency bounds were not changed.

Snapshot note: the current full WebKit invocation started before the final native
minimum-width correction. After that correction, its complete 12-case WCAG and
native keyboard inventory, 9-case layout/navigation matrix and combined 32-case
Chromium matrix passed. The minimum full WebKit run uses the final correction.
This distinguishes the full-run baseline from the affected final-code rechecks.

Code commits, in order: R61 4083418; R62 011b397 (validation/encoding follow-up
8d9b3a9); R63 25c90a1; R64 3fec820; R65 ba1ccf3; R66 f54fcd3.

Hosted [pipeline 3218521958](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3218521958)
for f54fcd3 fails all seven required jobs with ci_quota_exceeded before runner
startup (started_at is null). Local results do not replace hosted evidence.
The next release priorities remain restoring eligible CI execution, collecting
actual deployed Safari/macOS and spoken assistive-technology evidence, isolating
any additional native-view retainers, measuring physical GPU lifecycle behavior,
and meeting the separately tracked 100ms p95 performance gate. These fixes improve
correctness and accessibility; they do not establish those remaining release gates
or justify an automatic five-star rating. See the existing release audit.

Both task-started compatibility containers were restored to their initial stopped
state. The running course container, kernels and buildx helper were left running.
