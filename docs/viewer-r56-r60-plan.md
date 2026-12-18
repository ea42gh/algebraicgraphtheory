# R56–R60 implementation and verification plan

Baseline: 30f091e. Address the independent review findings in the order below.
Each step has failing-before-fix regressions, an extended cleared verification
notebook, native Chromium/WebKit checks on both pinned dependency stacks, recorded
results, and an individual commit/push. Root pyproject.toml and ci constraints
remain the dependency source of truth. Preserve caller graph data, widget/model
identity, existing update ownership and supported public APIs.

| Order | Finding | Design and acceptance |
| --- | --- | --- |
| R56 | Shortest-path arithmetic overflow | Share finite nonnegative native cost normalization with diameter. Wrap the one Dijkstra search with on-demand normalization, not an eager graph copy/scan. Preserve callable None edge hiding, named unit defaults, parallel minima and reverse views. Reject named invalid/nonfinite costs and nonfinite/unrepresentable distances explicitly. Verify exact NumPy integer sums, floats, callable/named weights, directed/reverse/multigraph behavior, input immutability and a one-search budget. |
| R57 | False-green backend cleanup | Capture stable callback owners/resources without cleared script globals. Add a reusable test-server log check that fails on unexpected backend lifecycle errors after teardown, plus actual session-expiration assertions. Cover GUI, standalone renderer, runtime-palette and cleanup-victim ownership while preserving caller resources. Do not waive known errors or merely grep all framework warnings. |
| R58 | Label-derived validation | Replace title parsing with explicit LiteralInput validation metadata and live caller labels. Preserve user text containing invalid/wrong type, clear obsolete owned ARIA attributes when labels/status clear, and retain actual validation/error recovery. Cover nonliteral, literal, empty-title and rename cases. |
| R59 | Nested retirement leaks | Discover relevant layout objects parameters through one capability/type boundary rather than a Row/Column/Tabs whitelist. Track nested addition/removal/replacement, release only owned subscriptions and demonstrate weakref collection without unrelated edits/manual refresh. Cover FlexBox, GridBox, Accordion and mapping-valued GridSpec on both stacks. |
| R60 | SAVED-state contrast | Give the owned saved-success state adequate normal-text contrast at initial state transition. Preserve primary styling and focus. Verify computed contrast for SAVE/RESTORE success, hover/focus and reset; retain the existing 4.5:1 threshold. |

Shortest paths will require finite nonnegative real named costs when examined;
missing named costs remain one. Named None is explicitly rejected, matching the
diameter policy; callable None continues to hide an edge. NumPy integers become
exact Python integers; NumPy floats must fit float64. Infinite accumulated
floating results raise ValueError. Unreachable graph regions are not pre-scanned.

Verification notebook: notebooks/viewer_r56_r60_remediation.ipynb. Generated
outputs, diagnostic scripts and logs stay ignored under build/. Execute the
notebook after every step on minimum/current, and drive affected controls in
both actual browser engines. R56 verification may observe the already documented
R57 fixture cleanup errors; record them until R57 fixes the harness and callbacks.
After R57, unexpected backend lifecycle failures are test failures.

Finish with complete Python/frontend/source checks and broad browser coverage
on both stacks. Keep actual hosted CI, 100 ms p95, spoken screen-reader,
Safari/macOS/deployed-platform and GPU-allocation release gates separate from
local correctness. Restore task-started compatibility containers to their initial
stopped state; leave the user course container/kernels untouched.

## Execution

### R56 — complete

The shared finite cost normalizer is applied on demand by one Dijkstra search.
No adjacency copy or unreachable-region scan is added. Exact NumPy integer
accumulation, callable hiding, defaults, parallel minima and reverse views are
preserved. Named invalid costs and unrepresentable distances reject explicitly;
caller attributes retain their original scalar objects. The source-search budget
regression still requires exactly one search and forbids target-by-target calls.

Fifty regressions were added; 49 failed before the fix. Each pinned stack passes
all 113 graph-property tests, two 2D/3D cases in Chromium and two in WebKit, and
execution of the cleared companion notebook. Host graph-property checks pass.
The already reviewed R57 test-app lifecycle errors remain at this step; these
browser passes are not claimed as clean session-teardown evidence. Raw results:
build/quality/r56-*.

### R57 — complete

Session callbacks capture their owners, dictionaries, registry and palette name;
no cleanup action depends on cleared script globals. The owned-server context
checks lifecycle failures and application startup failures after teardown, while
retaining unrelated deprecation/sizing warnings and preserving borrowed servers.
Nine initial regressions failed before the fix; all 18 harness tests now pass.

Each pinned stack passes eight selected Chromium cases and eight WebKit cases,
including true session expiration of GUI/standalone/child renderers, runtime
registry recovery, interrupted cleanup and the R56 route. Audits identify the
connected session rather than accepting an earlier HTTP-created session's report.
The dedicated server uses a 2-second unused-session lifetime to allow initial
document delivery; the test verifies the session is alive before disconnecting
and waits for that exact session's root/palette/caller-callback results. Backend
log guards remain enabled for all local browser workflows. Notebook execution
passes on both stacks. Raw evidence: build/quality/r57-*.

### R58 — complete

Accessibility now receives explicit LiteralInput validation metadata; no title
substring determines invalidity. The owned signal literal adapter delegates
parsing and conversion to Panel while preserving caller labels independently of
native decorations. An explicit state Param covers recovery without a label
change, including rename-while-invalid. The adapter uses the existing name/label
capability boundary and does not replace mounted widgets or parser behavior.

Input and spinner ARIA names/status are owned and restored on clearing,
retirement and disposal; subsequent caller edits survive. Six new Python
regressions failed before the fix. Four frontend regressions cover typed state,
blank/retired names, caller edits and original semantic restoration. All 64
shipped frontend tests pass. Each stack passes 63 focused Python cases, 12 cases
in each browser engine, and notebook execution. The initial cross-stack run
caught unchanged-title recovery; an explicit state event fixed it and the full
selection was rerun on both endpoints. Backend lifecycle guards pass throughout.
Raw results: build/quality/r58-*.

### R59 — complete

The subscription inventory discovers list-valued objects Params rather than
naming layout classes. FlexBox, GridBox and Accordion insertion, removal,
replacement and container retirement share the existing ownership path. Only
owned watchers are released; caller label callbacks survive retirement.

All 12 new regressions failed before the fix. Each stack passes 75 focused
Python cases, six cases in each browser engine, and notebook execution. Weakref
checks collect retired controls without another label edit or accessibility
refresh. Browser checks edit all three nested layouts in the existing bounded
Signal viewport, remove their fields, and check collection on the next request;
notebook checks flush ordinary comm transport before GC. The initial browser
fixture's extra unbounded tab/closed Accordion was corrected without changing
production layout policy or bypassing pointer/visibility assertions. Session
expiration and backend log guards remain clean. Raw evidence: build/quality/r59-*.

### R60 — complete; broad-audit limitations recorded below

Saved-success colors now ship in each owned action's initial Button model,
including hover/active states. Browser checks compute text contrast against the
unchanged 4.5:1 threshold through keyboard SAVE, RESTORE, hover/focus and camera
reset in both dimensions. The initial model regression failed before the fix.

The keyboard checks also exposed native Bokeh Button DOM replacement dropping
focus. A per-instance render adapter restores focus only to that same owned
action when focus fell to the document. Caller focus and render hooks survive;
retirement restores prototype lookup. Minimum Bokeh also removes injected focus
styles on rerender; the adapter reinstalls the same owned stylesheet before
restoring focus. No retry timer, synthetic Tab sequence or global patch is used.
All 68 frontend regressions pass, including disposal/caller-hook boundaries.

Final audit follow-ups extend the earlier fixes without weakening acceptance:

- R57's standalone callback captures an owner holder updated on recreation, so
  expiration closes the current renderer after script globals clear. The existing
  callback regression now exercises recreation before clearing its namespace.
- R59's capability boundary includes mapping-valued objects Params. Four new
  GridSpec regressions failed with the list-only inventory. Minimum Panel's
  in-place GridSpec deletion also leaves a detached widget model registration;
  the lifecycle adapter delegates cleanup to Panel only when that model's parent
  no longer references it. A regression preserves attached models and a caller's
  independent root. Browser checks edit/remove/collect all four layout types.

Raw intermediate failures and corrected runs remain under build/quality/r60-*,
r59-mapping-* and r56-r60-*. Final complete-stack results are recorded below.

## Reproduction and remaining gates

Use the root editable installation and the respective ci/constraints-minimum.txt
or ci/constraints-current.txt. The verified endpoints are Python 3.11.18,
Panel 1.7.5, Param 2.1.0, Plotly 5.24.0, Bokeh 3.5.2; and Python 3.15.3,
Panel 1.11.2, Param 2.5.0, Plotly 7.2.0, Bokeh 3.10.2.

```text
python -m pytest tests alg_graphs/tests -q
node --test alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/slider_commits.test.cjs
python scripts/check_notebooks.py
python scripts/check_notebooks.py --execute
python -m pip check
python -m pytest tests/browser --ui --browser webkit -v
python -m pytest tests/browser --ui --browser chromium -v
```

The companion notebook contains executable shortest-path checks, callback/owner
cleanup checks, validation metadata/recovery, nested retirement/GC and saved-state
transitions, with display cells and explicit close. Browser query modes r56–r59
are test fixtures; R60 drives the existing camera controls. Backend log checks
remain enabled, including dedicated session-expiration servers.

Local correctness does not certify the separate 100 ms browser p95 goal,
spoken screen-reader behavior, viewer-specific GPU allocation release, actual
Safari/macOS or deployed-platform behavior. Hosted CI must also run successfully;
quota status is rechecked against the final pushed SHA. No billing, runner,
required-check or skip configuration is changed by this remediation.

### Broad-audit diagnostic

The first complete minimum WebKit run reports 196 passes and one failure in the
existing dynamic-host camera-history case: its plot did not reappear within the
unchanged 10-second locator timeout after Away → Viewer. All new remediation
cases and backend teardown guards passed. A traced isolated rerun passes in
13.16 seconds overall without code or assertion changes. The complete minimum
WebKit suite is rechecked with separate test/artifact paths while retaining the
same installed /work production source and failure traces. The initial result
is retained as r56-r60-final-minimum.log; it is not overwritten or silently
counted as a pass. A successful recheck does not establish a root cause for the
initial intermittent remount timeout.

Follow-up quality work should prioritize hosted CI execution and diagnosis of
intermittent remount timing, then the existing measured latency, spoken-accessibility
and deployed/GPU gates. The LiteralInput state, GridSpec detached-model cleanup
and ButtonView render adapters are localized framework compatibility boundaries,
not replacements for public framework behavior. Prefer upstream status/focus/
cleanup fixes and retire these adapters when both supported endpoints provide
those guarantees; keep the caller-ownership regressions when doing so.

The full minimum WebKit recheck passes the original dynamic-host case but reports
one different existing failure: mixed-style editing's Nodes tab remains
aria-selected=false after its native click. The retained trace shows that the
click followed the asynchronous Apply mixed renderer styles command, with the
5-second tab-selection assertion unchanged. This case passed in the first full
minimum run and in both current-stack engines. The trace narrows the symptom to
native tab activation during updates; it does not prove a production root cause.
Do not treat the combined passes from separate attempts as a clean complete job,
or add retries/sleeps to hide it. Retain the trace and report minimum-WebKit broad
reliability as a limitation even though the R56–R60 cases pass.

The traced mixed-style rerun passes both dimensions (2 passed in 12.42 seconds)
without a source/assertion change. Both observed minimum-WebKit failures remain
unexplained intermittent native tab activation/remount symptoms, not fixed bugs
or clean broad-job results. Their failure logs and traces remain ignored under
build/quality/ and are preserved separately from passing focused checks.

## Consolidated results

| Check | Minimum | Current |
| --- | --- | --- |
| Complete Python suite | 1,730 passed | 1,730 passed |
| Complete Chromium job | 197 passed | 197 passed |
| Complete WebKit job | 196 passed / 1 failed in each attempt (different intermittent cases) | 197 passed |
| Executed notebooks | 41 passed | 41 passed |
| Notebook/template source checks | 42 passed | 42 passed |
| pip check | Passed | Passed |

All 68 shipped frontend tests pass on the host. This queue adds 85 Python cases,
eight frontend cases and ten browser cases per engine/stack, plus the cleared
companion notebook. The affected R56–R60 browser cases pass on both engines and
stacks. The full minimum-WebKit failures are retained and are not relabeled green
by combining results from separate attempts. Existing deprecation warnings remain
visible; no failing controls are skipped, budgets increased, or assertions relaxed.
Suite durations are correctness-run times, not viewer performance measurements.

Reproducible raw results: build/quality/r56-r60-final-{minimum,current}.log,
r56-r60-notebooks-{minimum,current}.log, r56-r60-frontend.log,
r60-webkit-recheck-minimum.log, and the per-step r56-* through r60-* artifacts.
The final minimum recheck uses separate test/artifact paths to avoid concurrent
writes while retaining the same installed production source and dependency stack.

Implementation history: R56 af8a3d9, R57 c3283f0, R58 4a067fc, R59 281e512.
R60 and the final audit follow-ups accompany this report in the final commit.

Hosted pipeline 3216032757 for pushed R59 reports ci_quota_exceeded for all seven
jobs, with no started_at value. Metadata is retained in
build/quality/r56-r60-hosted-before-final.json. Recheck the final pushed SHA as
well; local tests do not establish hosted CI success.

The completed minimum WebKit recheck is 196 passed / 1 mixed-style tab failure
in 1056.89 seconds, with all R56–R60 cases and backend guards passing again.
The initial minimum WebKit job was 196 passed / 1 remount failure in 886.60
seconds. Current WebKit is 197 passed in 800.15 seconds; Chromium is 197 passed
on minimum/current in 853.96 / 779.77 seconds. These timings do not measure
viewer update latency. The minimum broad-browser runner correctly exits nonzero.

Task-started minimum/current compatibility containers were returned to their
initial stopped state after evidence collection. The user's course container,
kernels and buildx helper were left running. No generated notebook outputs,
trace archives or raw logs are committed.

Follow-up: the retained minimum-WebKit tab activation/remount failures are
addressed in [the native tab reliability report](viewer-webkit-tab-reliability.md).
The historical failures above remain evidence; the follow-up records deterministic
regressions, the fix, and fresh validation.
