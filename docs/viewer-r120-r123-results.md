# R120–R123 results

See the [ordered plan](viewer-r120-r123-plan.md). The follow-up hosted run is
[50641085323](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50641085323)
at d62294e completed successfully: all seven jobs passed. Both compatibility
jobs pass 2,088 Python tests, 57 source checks, all 56 notebook executions and
fresh package smoke; all four browser jobs pass 597 cases, and Node 22 passes
495 JavaScript cases. This completed result was preserved before pushing the
new implementation checkpoints.

## R120 — prepared registration ownership

The ledger now prepares a unique weak guarded callback and its exact release
before calling native Param, Button or Bokeh registration. A throwing provider
may leave a callback without returning a handle: rollback finds only that prepared
identity, including traceable notebook dispatch wrappers. Reentrant caller
registrations are preserved. A failed release remains owned; acquisition and
cleanup error objects remain visible. Reentrant terminal acquisition is reclaimed
before rollback. No broad before/after watcher difference or error suppression is
used. Callback keepers belong to the ledger, not the native weak guards.

Fifteen new Python cases cover native before/after effects, ordinary exceptions
and cancellation, public slider orphan cleanup, caller preservation, foreign
reentry and failed exact rollback. Before the fix, eight failed and seven controls
passed. The companion notebook checks failed open-owner installation is inert,
then a repaired registration updates the renderer and closes twice in 2D/3D.
Browser recovery checks exercise native node controls, 3D camera radius, remount,
terminal reconnect and independent caller survival under strict error/shutdown
guards. Both stacks pass all 2,001 library tests (including the 15 new cases),
all three notebook executions, 58 Chromium cases and 58 WebKit cases. The latter
include 24 new native registration histories and the existing staged-mount and
terminal-reconnect controls. No unexpected frontend/backend shutdown errors were
reported. The initial checkpoint was committed locally while the follow-up CI
ran, then pushed after that run completed, preserving its acceptance evidence.

Generated notebook outputs, logs, JUnit, screenshots and traces stay ignored in
build/executed and build/quality. Notebook sources are cleared. Dependency floors,
CI gates and frontend/backend failure filters are unchanged.

## R121 — complete cleanup inventory

CleanupRetries.add enrolls an exact deduplicated action without executing it.
The slider service enrolls subscription release, initializer disposal, initializer
model cleanup and wrapper model cleanup before running any stage. Its explicit
BaseException policy finishes independent stages and reports the original ordinary
or cancellation failures. Per-root maps remain owned until every stage completes.
GUI close also finishes independent teardown on cancellation, then reports it;
its retained service release is retried by repeated public close.

The baseline probes failed six cases and passed four ordinary-exception controls.
Eleven regressions cover one/two roots, before/after exact unwatch effects,
ordinary/cancellation failures, public close and enrollment without effects.
Both stacks pass 82 cleanup tests and all 853 GUI tests. All three notebooks
execute on both stacks. Each browser/stack passes 28 cases, including 16 new
mount/close fault histories, staged mount and recursive retry controls. Strict
frontend/backend shutdown guards pass. Dependency pins are unchanged.

## R122 — effective viewport publication

The native publisher now owns a detached frame until its model write takes
effect. Effect inspection checks the sequence both before and after the getter;
newer synchronous input wins. Setter and inspection failures are reported with
original identities. A before-effect failure stays unpublished and owned; an
after-effect failure commits the effective value. Reentrant close inspects the
same frame and retains exact restoration for a late post-close effect. A temporary
shared-model publication frame prevents other roots from reclassifying that stale
echo as new input; distinct newer input is still accepted. Frames and setting
leases are restored on exit. Projection writes do not acquire native commit status.

Thirty-four new JavaScript histories use an independent physical-effect oracle:
expected state comes from provider effect, later input and retirement ordering,
not the implementation's flags. Ten baseline cases failed, with 24 controls
passing. All 529 shipped JavaScript tests pass after the change, including the
344 viewport tests. Native browser checks additionally use real Plotly and Bokeh
setters: each stack passes 44 Chromium and 44 WebKit cases (32 new native write
histories plus existing publisher/restoration controls). All three notebooks
execute on each stack. Strict frontend/backend shutdown guards pass.
The companion explicitly states
that a kernel-only notebook cannot validate JavaScript; it checks backend
viewport/style projection and displays the interactive surface instead.

## R123 — bounded registration during release

New watch/click/change acquisition during clear is rejected before any native
registration. A release generation invalidates acquisitions already in flight,
even if their owner stays open; the prepared exact rollback then drains their
late returned or throwing effects. Recursive clears still join the active
snapshot. The existing cleanup journal retains a failed outer release across
reentrant terminal close, without duplicate native unwatch after an effective
release. Caller registrations remain independent.

Thirty-two new Python cases cover both ledgers, all three acquisition forms,
before/after effects, returning/throwing providers, cancellation and joined outer
release failures. Fourteen baseline cases failed and eighteen controls passed.
Both stacks now pass all 114 cleanup tests, all three companion/lifecycle/signal
notebook executions, 62 Chromium cases and 62 WebKit cases. The browser selection
contains 36 new release/in-flight histories and 26 terminal-reconnect controls.
No unexpected frontend/backend errors or shutdown failures were reported. The companion notebook checks both ledgers' rejection,
caller survival and repeated public close, then retains a separate interactive
viewer for node and camera exploration.

## Reproduction and scope

Install from the root with the applicable ci/constraints-current.txt or
ci/constraints-minimum.txt and the pinned ci/constraints-browser.txt. The workflow
[viewer-ci.yml](../.github/workflows/viewer-ci.yml) contains the full reproducible
commands, browser installation, package smoke and strict artifact/error guards.
From the repository root:

```text
python -m pytest tests alg_graphs/tests
python scripts/check_notebooks.py --execute
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/slider_commits.test.cjs alg_graphs/tests/viewport.test.cjs
python -m pytest tests/browser --ui --browser chromium
python -m pytest tests/browser --ui --browser webkit
```

The companion,
viewer_step6_lifecycle and viewer_step3_signals notebooks were each executed at
every step on both stacks. Notebook source files remain cleared.

These changes address application ownership and publication contracts under
injected provider failures. Passing/failing probes are not evidence of a newly
identified Plotly, HoloViews or Panel upstream bug. The existing private Panel
adapters remain isolated compatibility/lifecycle integrations. R122's transient
publication frame is this viewer's own protocol state, not an upstream override.

## Rating and next improvements

Using the same seven equally weighted review criteria, the implementation earns
**4.3/5** (30.3 / 7 = 4.33), up from the independent review's 4.2/5. This is an
engineering assessment, not a certification or a claim that injected failure
coverage proves every provider/platform combination correct.

| Criterion | Stars / 5 | Evidence and limit |
| --- | --- | --- |
| Correctness | 4.8 | Effective writes and newer intent determine commit; before/after failures and retirement are covered. |
| Ownership/recovery | 4.7 | Prepared exact release, complete inventories and bounded acquisition close the four reviewed gaps. |
| Performance architecture | 4.0 | Healthy update architecture is preserved; no new representative p95/heap/GPU budgets are qualified. |
| Maintainability | 3.8 | Explicit stages and effect/sequence contracts help; private adapters and shared-root protocol complexity remain. |
| Test effectiveness | 4.8 | Boundary fault histories, physical-effect oracle, dual-stack native controls and strict shutdown checks supplement full suites. |
| Dependency compatibility | 4.4 | Both pinned endpoints and fresh packages are tested; broader allowed versions/platforms remain unqualified. |
| Release confidence | 3.8 | Hosted baseline is green; physical GPU, spoken AT, target desktop platforms and author licensing/release gates remain. |

To reach 4.5+, first define supported public upstream publication/cancellation and
lifecycle hooks, and prove private adapters removable with the same failure
histories. Qualify broader dependency versions or narrow published support to the
actually tested combinations. Complete Windows/macOS native keyboard/focus,
spoken screen-reader and physical GPU disposal checks. Establish matched
representative 2D/3D p95 update and retained-heap budgets, including shared roots
and prewarm, with an explicit release decision for regressions. Keep independent
protocol-model tests strong so browser coverage can target real integration
boundaries without multiplying redundant expensive histories. More tests alone
do not justify five stars.

## Completed local acceptance

These checks cover the final R120–R123 production source. Both pinned environments
remain unchanged: current Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0;
minimum Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0. Both use
Bokeh 3.10.2. Version records, byte hashes, JUnit, executed copies and server
proofs remain ignored under build/quality and build/executed.

| Final check | Current | Minimum |
| --- | --- | --- |
| Full Python suite | 2,146 passed | 2,146 passed |
| Notebook/template source validation | 58 passed | 58 passed |
| Complete notebook execution | 57 executed | 57 executed |
| Targeted Chromium executions across four steps | 192 passed | 192 passed |
| Targeted WebKit executions across four steps | 192 passed | 192 passed |
| Owned server shutdown proofs | 8, zero connections | 8, zero connections |
| Fresh editable / isolated-wheel smoke | Passed | Passed |
| Installed/fresh-wheel Python/JS assets | 34 files match | 34 files match |

All 529 shipped JavaScript cases pass locally. The four step matrices total
768 successful native browser case executions; repeated control cases are counted
as executions, not distinct tests. The final browser inventory contains 705
cases. No skips, forced clicks, error-filter widening or CI-gate changes were
introduced. The complete notebook sweep also passes the regression subsets
embedded in earlier companions. Generated outputs are not committed.

The new automatically triggered full hosted workflow is separate from the
completed d62294e follow-up at the top of this report. Its final post-push outcome
must be checked against its exact source revision; this committed report does not
claim an uncompleted hosted run passed. The latest run is available in the
[workflow history](https://github.com/ea42gh/algebraicgraphtheory/actions/workflows/viewer-ci.yml).
