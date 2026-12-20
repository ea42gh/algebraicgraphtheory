# R124–R127 results

See the [ordered plan](viewer-r124-r127-plan.md). Follow-up
[50658901068](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50658901068)
at bf69aed completed all seven jobs successfully before implementation pushes:
2,146 Python tests, 58 source checks, 57 notebook executions and fresh package
smoke per stack; 705 cases in each browser job; 529 Node 22 cases.

## R124 — callback phases

Every prepared registration owns a preparing/active/retired phase. Acquisition-time
delivery is ignored. Delivery starts only when that registration's provider returns
and its owner/generation checks pass. Clear retires the entire snapshot before
calling the first release provider; exact physical release may remain pending
without logical delivery. Failed rollback retains its exact handle and callback
keeper, preserving callers and weak-owner behavior.

Seventeen new cases cover Param/click/Bokeh delivery during acquisition, pending
rollback before/after release effects, ordinary/cancellation errors, repaired
providers before retry, clear-time sibling delivery and successful fresh install.
The baseline had 15 failing checks and two passing controls. Both stacks pass all
131 cleanup tests, all three companion/lifecycle/signal notebooks, and 32 targeted
Chromium plus 32 WebKit cases. Browser checks exercise repaired node color/size,
3D camera radius and independent caller controls under strict shutdown guards.

## R125 — complete resumable GUI close

Before terminal commitment or provider effects, close retains a complete plan for
subscriptions/dependencies, control discovery/bindings, layout detachment, pane
closure, model cleanup, mount/accessibility release and renderer closure. Failed
control discovery or disabling cannot prevent independent graph/model retirement.
Discovery snapshots and exact component identities remain owned until completion;
successful releases are not repeated. Retried owner closure resolves the owner's
current method, so a repaired provider replaces the failed implementation.

Fourteen new cases cover mounted/unmounted discovery before/after effects,
ordinary/cancellation errors, constant/readonly disabled metadata and a failed
later pane close. The baseline failed 13 and passed one control. Both stacks pass
998 cleanup/GUI tests. Final control-plan identity bookkeeping was rechecked with
all 145 cleanup tests, three notebooks and 12 native browser cases per engine on
each stack; the broader 40-case matrix per engine also passes. All contexts and
owned servers pass strict frontend/backend shutdown checks. Repeated public close
drains the retained plan after provider/metadata repair; caller widgets survive.

## R126 — confirmed-write history independent of accepted intent

The model now records confirmed-write sequence separately from latest accepted
input. A stale outer frame can confirm an effective write beneath newer pending
input; it cannot replace a later confirmation or reactivate an explicitly retired
frame. Getter reentry is checked against confirmed order after inspection. Nested
retirement examines the active frame chain before choosing a retained snapshot.
Transient chains are removed by the existing exact frame/lease cleanup.

An independent request/effect/cancellation oracle adds 48 histories across
continuous/throttled policy, one/shared roots, before/after/healthy newer writes,
caught/propagated errors and retirement inside/outside the nested setter. Eight
checks fail on the baseline and forty controls pass. All 577 shipped JavaScript
cases pass after the change. Both stacks execute all three notebooks and pass 26
Chromium and 26 WebKit cases, including 12 new real native publication histories
plus retained restoration/late-effect controls. Native probes use real Plotly and
Bokeh with controlled synchronous publisher/retirement boundaries; they do not
claim ordinary pointer gestures alone reproduce injected provider errors.

## R127 — explicit conservative confirmation policy

Retirement cancels unconfirmed native input to the latest independently confirmed
snapshot. Provider repair alone does not retroactively confirm a discarded frame.
Another root's successful observation is independent confirmation; newer input
supersedes uncertainty. Failed confirmation is reported with exact setter/getter
errors and marks that active frame ineligible for an implicit reentrant retry.
Transient frames and setting leases are still released, not retained indefinitely.
Repeated restoration failures remain owned until repaired native retirement retry.

Acceptance inspection now clears old publication status before reading and returns
the captured input token. A throwing getter cannot leave published=true from an
older input. Getter reentry cannot assign a successor's token/status to stale input.
These additional boundary gaps emerged while defining the policy and are covered
by regressions rather than left as implicit behavior.

Twenty-three new JavaScript cases include sixteen policy characterizations and
seven baseline failures: acceptance-read error/reentry and reentrant retirement
following failed confirmation. All 600 shipped JavaScript cases pass. Both stacks
execute the three notebooks and pass 46 Chromium and 46 WebKit cases each. The
selection includes 22 new policy/inspection histories and 24 existing effective-write
controls, all under strict frontend/backend error and shutdown gates.

## Final local acceptance

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both use Bokeh 3.10.2; pinned constraints and dependency bounds are unchanged.

| Check | Current | Minimum |
| --- | --- | --- |
| Full Python suite | 2,177 passed | 2,177 passed |
| Notebook/template source checks | 59 passed | 59 passed |
| Complete notebook execution | 58 executed | 58 executed |
| R124 Chromium / WebKit | 32 / 32 passed | 32 / 32 passed |
| R125 Chromium / WebKit | 40 / 40 passed | 40 / 40 passed |
| R125 final identity bookkeeping recheck | 12 / 12 passed | 12 / 12 passed |
| R126 Chromium / WebKit | 26 / 26 passed | 26 / 26 passed |
| R127 Chromium / WebKit | 46 / 46 passed | 46 / 46 passed |
| Owned native server shutdowns | 10, zero connections | 10, zero connections |
| Fresh editable / isolated wheel smoke | Passed | Passed |
| Tested Python/JS assets vs fresh wheel | 34 files match | 34 files match |

All 600 shipped JavaScript cases pass locally. There are 31 new Python regressions,
71 new JavaScript histories and 50 new native browser histories. The targeted
matrices total 624 successful case executions across stacks/engines, including
repeated controls/rechecks; this is not 624 distinct tests. The final full browser
inventory contains 755 cases. Each step executed the companion, lifecycle and
signal notebooks on both stacks; the final complete sweep uses the final source.

No forced clicks, skip/xfail escape, error-filter widening, source-path workaround,
CI-gate change or dependency upgrade was introduced. Caller resources/public APIs
and cleared notebook sources are preserved. The runtime changes affect ownership
and viewport state, not graph-array/color-map hot loops. No fresh hardware latency,
retained-heap or physical GPU claim is made.

Reproduce from the root using the applicable ci/constraints-*.txt and the existing
[workflow commands](../.github/workflows/viewer-ci.yml):

```text
python -m pytest tests alg_graphs/tests
python scripts/check_notebooks.py --execute
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/slider_commits.test.cjs alg_graphs/tests/viewport.test.cjs
python -m pytest tests/browser --ui --browser chromium
python -m pytest tests/browser --ui --browser webkit
```

Recorded completed hosted acceptance at bf69aed is separate from the new full
post-push workflow, which is automatically triggered and must be checked against
its exact revision. This report does not claim an uncompleted hosted run passed;
see [workflow history](https://github.com/ea42gh/algebraicgraphtheory/actions/workflows/viewer-ci.yml).
Ignored evidence under build/quality and build/executed includes JUnit, source/wheel
hashes, versions, executed copies, failed-baseline probes and strict server proofs.
Generated outputs are not committed.

## Rating: 4.4/5

The same seven equally weighted criteria total 30.7 / 7 = 4.39, rounded to
**4.4/5**, up from the independent review's 4.2. This assessment uses the completed
local checks above and does not substitute for post-push hosted/platform release
qualification. It is an engineering assessment, not certification.

| Criterion | Stars / 5 | Evidence and remaining limit |
| --- | --- | --- |
| Correctness | 4.8 | Acceptance tokens and effective history stay distinct; failed-read and nested-error cases are covered |
| Ownership/recovery | 4.7 | Explicit callback retirement and complete retained GUI inventory address the reviewed liveness/disposal gaps |
| Performance architecture | 4.0 | Update hot paths preserved; representative p95/heap/GPU budgets remain unqualified |
| Maintainability | 4.0 | Phase/cleanup/confirmation contracts are explicit; nested journals/private integrations still add complexity |
| Test effectiveness | 4.8 | Independent effect oracle, intermediate-state checks, dual-stack native controls and strict cleanup gates |
| Dependency compatibility | 4.4 | Both pinned endpoints and fresh packages pass; broader allowed versions/platforms remain unqualified |
| Release confidence | 4.0 | Baseline hosted acceptance complete and final local checks pass; post-push/platform/AT/GPU/license gates remain |

For 4.5+, complete the new hosted matrix, define public upstream lifecycle and
publication hooks and prove private adapters removable under the same histories.
Broaden qualification or narrow published support to tested combinations. Finish
native Windows/macOS keyboard/focus, spoken screen-reader and physical GPU checks.
Set matched representative 2D/3D p95 and retained-heap budgets, including shared
roots/prewarm, with explicit release decisions on regressions. Extend the small
reference oracle at meaningful protocol boundaries rather than adding unrelated
fallback guards or multiplying equivalent expensive browser histories.
