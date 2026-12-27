# Review of R143

Reviewed exact `e96459c22fa693db961b46334896346ca4c8d15f` on 2026-12-26 against
[the plan](viewer-r143-plan.md), baseline 86668f6/review d9fe58e and
[implementation results](viewer-r143-results.md). Production code, dependency
bounds, packaging and CI workflows have no implementation diff. This review
changes documentation only; the mutations below exist only in isolated test
processes/pages, never in the published source.

**Assessment: 4.6/5 (32.4 / 7 = 4.63).** The two drain loops are correctly
removed. No viewer correctness, dependency-isolation or cleanup regression was
reproduced. The low-priority regression-coverage finding R144 is retained below
as dated evidence; its [plan](viewer-r144-plan.md) and
[verified implementation results](viewer-r144-results.md) record its disposition.

## R144 (P3): aggregate receipt gating masks individual completion coverage

In [test_controls.py](../tests/browser/test_controls.py#L4420), line 4420 makes
every returned receipt await the same receiptsGate. Lines 4436–4439 release that
gate only after Promise.all(raw) completes. Therefore waiting on any one wrapped
receipt also waits on every original native result. The harness is appropriate
for publishing a later independent pointer before a candidate resumes, but it
cannot independently prove that the candidate awaits all submitted receipts.
The current histories also permit coalescing, where results can legitimately
share a promise. This is a coverage limitation, not a bug in the current helper.

A review-only mutation changes each witness from await Promise.all(work) to
await work[0], leaving every assertion and the production queue unchanged.
**All 12 new tests still pass per engine/stack: 48 accepted mutant cases.**
Native geometry, caller responsiveness and cleanup also pass. A wait-first
mutation can be equivalent within a coalesced history; the asymmetric control
below establishes the missing general condition. The positive
provider gates detect fully early capture and the independent-pointer test
detects the old extra drains, but those useful checks do not isolate waiting
for an individually delayed later receipt.

A second review control holds only sequence 2's returned receipt, while leaving
the other receipts independent and observing completion of the original native
operations. Across both helpers, all three boundaries and both engines/stacks:
24 unchanged Promise.all histories stay pending until that receipt is released;
24 wait-first histories capture before release. Both variants have valid native
geometry, responsive independent callers and clean close. This isolates the
missing completion property from rendering correctness and fixture timing.

Recommended follow-up: retain the existing provider/independent-pointer tests,
then add a separate asymmetric-owned-receipt case with one receipt completed
and a later one held. Healthy witnesses must remain pending, and the wait-first
mutation must fail. Preserve per-receipt completion in that test rather than
strengthening each receipt with an aggregate gate. Cover both helpers on both
engines/stacks and keep native state, caller, error and cleanup assertions.
An optional notebook model with two distinct owned operations would complement
its existing explicitly coalesced/duplicate-receipt model.

R144 needs test hardening; it does not call for a production queue rewrite or
reinstating private-pointer drains. The published helpers already use the
correct aggregate await. There is no newly reproduced user-visible failure.

## Comparison with the R143 plan

| Obligation | Review conclusion |
| --- | --- |
| Define owned completion; remove both extra drains | Complete. Both helpers await their submitted work and no longer reread the mutable current pointer after completion. |
| Preserve rejection propagation | Complete by implementation inspection: direct await Promise.all(work) rejects rather than producing a native snapshot on submission rejection. No catch/filter was added to the helpers. |
| Real provider gate before/after effect | Complete. Both helper types and all three receipt-inspection boundaries retain pending-provider assertions. |
| Independence from later current-pointer work | Complete. Independent work is published after original native results settle; the witness must finish while it remains held. The original two-helper baseline failures are retained evidence. |
| General all-submission sensitivity | Implementation is correct; independent validation is incomplete because the shared fixture gate strengthens every receipt. R144 adds the missing asymmetric case. |
| Geometry, caller, cleanup and ownership | Complete within the tested histories. Full snapshots/independent reference remain, caller/server checks are real interactions, and scoped hooks restore by exact identity. |
| Notebook and clean-core separation | Complete. The notebook clearly labels its asyncio model and Python publication checks separately from native rendering; actual core-only kernels pass. |
| Unchanged runtime/dependency/workflow scope | Complete. No production override, dependency widening, new polling, sleep-based readiness or timeout increase appears. |
| Ordered delivery | Complete. Review d9fe58e precedes R143 e96459c; predecessor full CI passed before canonical push, and mirror parity was checked. |
| Final-source hosted qualification | In progress at the timestamped check below; predecessor/local results do not replace its eventual conclusion. |

## Detailed code and hack assessment

The direct result-promise boundary matches the live initialized requests in
these probes: viewport.js awaits Plotly.relayout before resolving job.result.
Coalesced submissions can share that result; an unrelated later _plot_promise
is not part of this witness. The new comments describe the intended ownership.
This does not extend the claim to retired, invalid or skipped native requests.

The R143 fixture forwards provider arguments/receiver and preserves submission
values. Its provider gate spans both sides of the actual effect. Receipt wrapping
and pointer publication are explicit test synchronization, not new production
hooks. R144 records the consequence of coupling candidate inputs to the fixture's
aggregate observer; a passing candidate should not be credited with individual
completion guarantees supplied by its harness.

The temporary submit/provider/current-pointer slots restore only their exact
installed owners. Controlled promises release in finally. Probe errors retain
stack diagnostics and are checked in both the body and cleanup, so a failed
provider does not turn into a successful snapshot through an error-log filter.
Frontend recording, backend error rejection and zero-connection shutdown gates
remain. Existing warnings stay visible.

The notebook's new model is deterministic: provider events hold before/after
effect, duplicate receipts share one task, and the independent future remains
pending after owned completion. It is intentionally a coalesced model and does
not itself demonstrate two independent owned completions. No committed output,
sys.path modification, browser-package dependency or default-path download is
introduced. Notebook metadata/cell identity and installed imports are preserved.

Existing private Panel/Bokeh/Plotly integration remains maintenance debt listed
in [compatibility](viewer-compatibility.md). R143 changes only test helpers,
regressions, notebook exposition/model and documentation. No new private Panel
override or upstream Plotly/HoloViews bug follows from this work.

## Fresh review evidence

Both pinned Linux stacks retain actual core-only venvs and separate browser
interpreters. Source hashes for the reviewed test and notebook match local
e96459c bytes in both containers. Minimum remains Python 3.12.16 / Panel 1.11.0 /
Param 2.1.0 / Plotly 5.24.0; current remains Python 3.15.3 / Panel 1.11.2 /
Param 2.5.0 / Plotly 7.2.0; both use Bokeh 3.10.2. No packages were added to core.

| Fresh check | Result |
| --- | --- |
| Core comparator sensitivity/import guard | Eight passed per stack; zero errors/failures/skips; all three optional automation packages absent |
| Core contributor navigation | Two passed per stack |
| Cleared notebook/template sources | All 64 checked per stack |
| Companion/lifecycle/signal notebook execution | Three actual core-only-kernel executions per stack |
| Unchanged R143 regressions | 12 per engine/stack; 48 healthy passes |
| Wait-first mutation against unchanged regressions | 12 per engine/stack; 48 accepted mutations, so these cases do not distinguish first-only from all-receipt waiting |
| Asymmetric receipt healthy controls | Six per engine/stack; all 24 wait for the held final receipt |
| Asymmetric receipt wait-first controls | Six per engine/stack; all 24 demonstrate premature capture, while native geometry remains valid |
| Strict frontend/backend collection | 144 closed/error-free records and 12 acknowledged clean server shutdowns across the review experiments |
| Updated review/status navigation | Two native cases per engine/stack; eight further passes, with both core navigation cases passing per stack |

The mutation runs are sensitivity evidence, not additional successful
qualification of the published implementation. Full 2,530-case core suites,
340 targeted native executions and preceding full hosted acceptance remain
implementation evidence in the linked results; they are not claimed as fresh
full-suite reruns in this review. Generated scripts, logs, JUnit, source hashes,
frontend records and summaries remain ignored under build/quality/review-r143-*;
executed notebook copies remain under build/executed/review-r143-*.

## Follow-up Actions

[52015971860](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52015971860)
qualifies exact e96459c. At the 2026-12-26 17:23 Eastern (22:23 UTC) check,
JavaScript and both core compatibility jobs succeed; all four full browser jobs
remain in progress. No failure is reported at that check. JavaScript passes all
934 cases with zero failures/skips. Downloaded core artifacts independently
confirm 2,530 tests with zero errors/failures/skips and 63 executed notebooks per
stack, source/isolated-wheel smoke, absent automation extras, exact 34-file
runtime integrity and matching 4,611-byte README metadata. That audit stays
ignored under build/quality/review-r143-hosted/.

This review is committed locally while the workflow would cancel that active
run on another same-branch push. Its eventual browser conclusions remain
separate acceptance. The seven-job successful predecessor at 86668f6
is separately recorded in the results; it is not acceptance of this new head.

## Rating and improvement order

The seven equally weighted criteria now total **32.4 / 7 = 4.63**, remaining
**4.6/5 rounded**. Test effectiveness is adjusted from 4.9 to 4.8 for R144;
the other criteria stay unchanged. This is a small coverage-confidence change,
not a runtime downgrade or a claim that the original drain fix failed.

| Criterion | / 5 | Basis and remaining limit |
| --- | --- | --- |
| Runtime correctness | 4.9 | Runtime bytes unchanged; no rendering regression reproduced in the scoped controls |
| Ownership/recovery | 4.9 | Exact-owner restoration, independent caller and clean closure remain healthy |
| Performance architecture | 4.0 | Representative latency, retained-memory and physical GPU budgets remain unqualified |
| Maintainability | 4.3 | Arbitrary drains are removed; private integration and large test modules remain debt |
| Test effectiveness | 4.8 | Earlier/later boundaries are effective; individual receipt sensitivity needs R144 |
| Dependency compatibility | 4.8 | Both pinned endpoints qualify locally; broader version/platform combinations remain |
| Release confidence | 4.7 | Strong prior/local evidence; exact-head hosted and hardware/platform release gates remain |

First harden the asymmetric completion case and demonstrate rejection of the
wait-first mutation. Keep the existing old-drain negative control and healthy
native histories. Then pursue the substantive rating limits: representative
2D/3D latency/retained-memory/GPU targets, supported replacements for private
hooks, intended intermediate/platform qualification or narrower support, and
native focus/spoken screen-reader/physical GPU acceptance. The author retains
release/license decisions. Additional pass counts alone do not raise the score.


## R144 disposition

The [R144 results](viewer-r144-results.md) record independent owned-receipt gates,
positive mutation rejection on both engines/stacks and the notebook model.
The subsequent predecessor run completed with a current WebKit initial-CSS input
race and a minimum WebKit 60-minute cancellation; those are not green results.
The shared test helper now waits for styles/document readiness before one native
click, with core and delayed-CSS regressions. All scoped local checks pass; full
final-source hosted WebKit completion and the broader rating limits remain open.
