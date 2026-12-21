# R132–R135 results

Ordered scope: [plan](viewer-r132-r135-plan.md); independent 4.4/5 baseline:
[review](viewer-r128-r131-review.md). Runtime baseline `effc844`.

## Hosted follow-up diagnosis

Follow-up [50694289331](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50694289331)
checks `effc844`. Both compatibility jobs (2,348 Python tests per endpoint, all
notebooks and fresh editable/isolated wheel smoke) and all 835 JavaScript checks
passed. All four browser jobs were cancelled at their 60-minute execution limit;
they collected 811 tests but did not produce a complete pytest summary. This is
not a green hosted acceptance result.

Retained artifacts contain 192 traces across the four jobs. In 191, the recovery
fixture raises `UnboundLocalError` for local `close`; the remaining minimum
Chromium trace waits for the still-disabled Close button. The new R131 nested
completed-child observer named `close` shadows the actual Close button throughout
the enclosing recovery callback, breaking unrelated recovery branches. The
current Chromium artifact alone establishes 52 cases with this error. The other
artifacts contain 44 current-WebKit, 44 minimum-Chromium and 52 minimum-WebKit
traces. These are retained trace counts, not complete per-job failure totals.

R135 renames that nested observer to `close_child`. The existing six recovery
families are verified with the hosted tracing/screenshot flags, including their
eight terminal-close controls. No runtime error filter, forced control, CI timeout
increase or dependency change is used to hide the fault. Browser code, kernel
notebook execution and hosted qualification remain separate evidence.

The long-running old branch was preserved by pushing checkpoints in order to
`codex/viewer-r132-r135`. The original run ended on its own budget; it was not
cancelled by those pushes. Superseded runs on the remediation branch can cancel
normally; only its final source revision can establish hosted qualification.

## R132 — exact callback retirement

Each mount keeps the exact Document/callback release until successful removal or
observed absence. Failed registration rollback and late registration after
reentrant disposal retain the same obligation, even without a live root entry.
Callback completion contributes to pane/parent acknowledgement. Foreign callbacks
are preserved. Original errors/cancellation remain visible; after-effect retry
observes absence rather than invoking a failed setter again.

The initial expected-state regression matrix on `effc844` produced six failures
and six after-effect controls. The final 24 new Python cases cover public pane,
renderer and GUI close, registration rollback and late registration, before/after
effects, ordinary errors and cancellation. Both pinned stacks pass all 340 cleanup
cases and all 61 notebook/template source checks. The new companion, lifecycle
and signal notebooks execute on each endpoint. Eight native 2D/3D cases pass in
each Chromium/WebKit/stack combination (32 executions) with strict frontend,
backend and acknowledged zero-connection shutdown checks. The unchanged camera
and viewport JavaScript suites pass all 758 cases.

The source notebooks are cleared. Raw logs/JUnit/executed copies remain ignored
under `build/quality/r132*` and `build/executed/r132-final`. Browser fault
instrumentation is test-only; no global production monkeypatch or dependency
bounds change was introduced.


## R133 — owned queue commit

Owned axis requests now recheck current intent after detached payload capture and
each scheduler read. Coalescing/replacement use one exact segment snapshot; a
same-intent segment change is recaptured. Scheduling inspection precedes capture
of its native promise so a newly published native barrier is respected. No extra
acceptance token is introduced. Existing camera merge and native promise chains
remain intact.

On the preceding runtime, eight expected-state Node cases produced four failures
and four controls; the same new Chromium matrix also produced four failures and
four controls. Nine new JavaScript regressions cover successor/control reads,
single/shared roots and publication of a native barrier during scheduler
inspection. All 844 shipped JavaScript cases pass. Both stacks pass the 340
cleanup cases and 61 notebook/template source checks and execute all three
affected notebooks. The broader native matrix (new queue, owned capture and late
repair) passes 28 cases per engine/stack, 112 executions. The final scheduler
snapshot order is additionally verified with all eight new native cases per
engine/stack and fresh notebook execution. Strict error and acknowledged
zero-connection shutdown gates remain unchanged.

Evidence: `build/quality/r133*`, `build/executed/r133*`. These controlled scheduler
accessors exercise the supported finite provider contract; they are not a claim
of an ordinary pointer-only bug or an upstream Plotly/HoloViews defect.


## R134 — current GUI providers on retry

The two GUI after-model stages now use `CleanupRetries.add_method`, matching the
pane/renderer method-resolution policy. Public retry resolves a repaired mount or
accessibility provider and never requires private journal edits. Completed work
and terminal state are preserved.

The complete expected-state baseline matrix, using the exact pre-R134 constructor
in an isolated diagnostic process, produced 16 replacement failures and 16
same-callable repair controls. The regression harness catches unexpected recovery
cancellation before asserting, so a broken case cannot abort pytest prematurely.
Both endpoints pass all 372 cleanup cases, including all 32 new provider cases,
and all 61 source checks. Companion/lifecycle/signal notebooks execute on both.
Forty native cases per engine/stack pass (160 executions): 16 provider cases,
eight callback cases and 16 existing nested-close cases. All keep strict frontend,
backend and acknowledged zero-connection shutdown checks, with caller UI intact.
The provider matrix covers 2D/3D, both methods, before/after effects and ordinary
errors/cancellation; the kernel matrix also covers unmounted layouts and
same-callable repair.

Evidence: `build/quality/r134*`, `build/executed/r134`. Temporary provider overrides
are test-only. The shipped runtime change is method resolution for two journal
stages, without a new public API, global override or dependency change.


## R135 — independent ownership and queue histories

The physical-release reference now inventories exact Document callbacks alongside
Figure hooks, buffers and models, with foreign ownership preserved. Four legal
close/repair programs separately track terminal state, physical effects and
acknowledgement. Another independent reference covers accessibility retirement
through method replacement or same-callable state repair. The queue reference
generates eight legal held-request programs across prior/no-prior segment,
successor/no-successor input and a later healthy request. Both scheduler reads
and single/shared roots are covered, with intermediate physical model,
accepted/confirmed state, rendered ranges and final axis accounting checked.
Native representatives now cover both coalescing and new-segment boundaries.
These finite grammars are not exhaustive verification of arbitrary providers.

Against the reviewed JavaScript, 33 new reference checks yield eight failures and
25 controls. An isolated replay of the reviewed callback-discard method and GUI
constructor yields 40 Python failures and 40 controls; on-disk runtime files are
not changed by these diagnostic processes. All 80 new Python histories and all
877 JavaScript cases pass on the corrected implementation. Notebook fault checks
also assert exact error identities rather than swallowing unexpected errors.
The hosted recovery-fixture correction above is included in this coverage step.

## Checkpoints

| Step | Commit | Scope |
| --- | --- | --- |
| R132 | `e6314dd` | Callback ownership, rollback, notebook and native regressions |
| R133 | `179b3ca` | Queue commitment, native-barrier ordering and regressions |
| R134 | `ae23ab5` | Current GUI providers and public retry regressions |
| R135 | Final checkpoint accompanying this report | Extended independent histories and hosted recovery-fixture correction |

Each implementation checkpoint is committed and canonically pushed in order.
GitHub receives the same commit objects through the native GitLab mirror.
Final acceptance and rating are recorded below, with hosted qualification kept
separate from local verification.


## Final source qualification

Current endpoint: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum endpoint: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both use Bokeh 3.10.2 in local Linux containers. Dependency bounds, pinned images,
workflow commands, timeout budgets and strict error/shutdown gates are unchanged.

| Final check | Result |
| --- | --- |
| Full Python suites | 2,484 passed per endpoint, including all 452 cleanup cases |
| All shipped JavaScript, Node 25.2.1 | 877 passed |
| Notebook/template source checks | 61 passed per endpoint |
| Executed notebooks | All 60 per endpoint, including companion/lifecycle/signal |
| R132–R135 native matrix | 40 passed per engine/endpoint, 160 executions |
| Hosted recovery families with tracing/screenshot flags | 60 passed per engine/endpoint, 240 executions |
| Fresh editable and isolated-wheel smoke | Passed on both endpoints; 2D/3D models and cleanup |
| Python/JavaScript asset integrity | All 34 files match source and wheel bytes per endpoint |

The ordered checkpoints total 736 successful native executions, including repeated
controls. Final-source native acceptance contributes 400 of those executions.
The shipped browser inventory is 851 cases. The full final-source hosted browser
matrix remains separate from targeted local acceptance. Repeated controls across
steps/engines/endpoints are executions, not distinct bugs or distinct source
cases. Expected-state baseline failures remain failures in the evidence, not
passing regressions or xfail escapes.

Ignored evidence includes `build/quality/r132*` through `r135*`, final endpoint
JUnit/package/hash reports, original hosted logs/artifacts and executed notebooks.
The companion source is cleared with Python kernel metadata. No generated output
is committed and unrelated main-checkout work is untouched.

Useful reproduction commands (run in each pinned endpoint):

```text
python -m pytest tests alg_graphs/tests
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/slider_commits.test.cjs alg_graphs/tests/viewport.test.cjs
python scripts/check_notebooks.py --execute
python -m pytest tests/browser --ui --browser chromium -k "r132_public_close or r133_queue or r134_gui"
python -m pytest tests/browser --ui --browser webkit -k "r132_public_close or r133_queue or r134_gui"
python -m pytest tests/browser --ui --browser webkit --tracing retain-on-failure --screenshot only-on-failure -k "staged_slider_failure or native_registration_failure or complete_cleanup_inventory or inflight_registration_crossing or recursive_cleanup_retry or retired_failed_registration"
```

Repeat the last command for Chromium. Use fresh source/wheel builds and
`scripts/check_package.py` with the endpoint constraints as documented in
[compatibility coverage](viewer-compatibility.md).

## Engineering assessment: 4.5/5

Same seven equally weighted criteria: **31.2 / 7 = 4.46**, rounded to **4.5/5**,
up from the independent 4.4 baseline. This evaluates the corrected local code and
verified contracts; it is not an all-green hosted release claim or certification.

| Criterion | Stars / 5 | Basis and remaining limit |
| --- | --- | --- |
| Correctness | 4.8 | Newest owned queue intent survives scheduler reentry and native barriers |
| Ownership/recovery | 4.8 | Exact callback retirement and repaired GUI methods resume through public close |
| Performance architecture | 4.0 | Hot graph-array/color-map paths preserved; representative p95/heap/GPU budgets outstanding |
| Maintainability | 4.2 | Consistent method-resolution and ownership contracts; private Panel integration remains complex |
| Test effectiveness | 4.7 | Independent physical/acknowledgement histories, baseline failures and matched native controls; finite grammar limits remain |
| Dependency compatibility | 4.6 | Both pinned endpoints, all notebooks and fresh packages qualified locally; broader combinations/platforms unqualified |
| Release confidence | 4.1 | Full local acceptance; original hosted timeout/fixture failure documented and new final-source matrix still required |

For the next improvement, obtain complete final-source hosted results, qualify
advertised dependency combinations or narrow support, and reduce private adapters
through supported upstream lifecycle/publication hooks when available. Set matched
representative 2D/3D latency and retained-heap release thresholds, then finish
native Windows/macOS keyboard/focus, spoken screen-reader and physical GPU checks.
No new representative performance benchmark or hardware/AT qualification is
claimed here. The license remains the author's decision.

These corrections repair local ownership, queue and test-fixture contracts.
They do not establish an upstream Plotly/HoloViews bug or add a global production
monkeypatch. Private Panel integration is still compatibility debt.


## Hosted handoff

R132, R133 and R134 are canonically pushed and were each verified at matching
GitHub mirror objects. R135 and this completed report form the final checkpoint
on `codex/viewer-r132-r135`. Its unchanged seven-job Actions matrix is triggered
by the final push. Check the exact head revision and all seven job conclusions;
the original run's three successes/four budget cancellations and the superseded
remediation runs do not qualify the final source. No final-source all-green
hosted result is claimed by this report.
