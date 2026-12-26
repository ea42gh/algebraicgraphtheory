# Follow-up review of R141–R142

Latest review: exact `86668f6`, 2026-12-26. **4.6/5**, with one low-priority
pre-existing test-maintainability finding, **R143 (P3)**. See the
[latest re-review](#re-review-at-86668f6). Earlier assessments below are retained
as dated evidence. R143 is addressed by the
[completion plan](viewer-r143-plan.md) and [verified results](viewer-r143-results.md).

Reviewed source `b12ebb0d71bd86230b192c795cb441448b4d42ea` on
2026-12-21 against the [ordered plan](viewer-r141-r142-plan.md), baseline
fb577f7 and [completed verification](viewer-r141-r142-results.md). The runtime,
tests, notebooks, dependency bounds and workflows at b12ebb0 are identical to
qualified source c255a64; intervening commits change documentation only.
This review changes documentation, not the implementation or its test gates.

**Assessment: 4.6/5 (32.5 / 7 = 4.64). No new actionable correctness,
ownership, dependency-isolation or cleanup regression was reproduced.**
The previous findings are addressed within their stated scope. No new numbered
remediation item is warranted by the evidence collected here.

## Remaining issues, ordered by release impact

1. **Performance qualification remains incomplete.** Correctness/structural
   benchmark coverage does not establish representative 2D/3D p50/p95 update,
   retained-heap or GPU budgets on intended hardware. Define graph sizes,
   update scenarios, warm-up, hardware and release thresholds before further
   optimization. No performance improvement is inferred from test-only changes.
2. **Private framework coupling remains maintenance debt.** Panel serialization,
   model construction/cleanup, Bokeh child views and Plotly promise/camera hooks
   still require local adapters. The compatibility inventory identifies these
   boundaries; R141–R142 add none. Test supported upstream hooks when available
   and retire each override only after behavior/ownership parity is demonstrated.
3. **Supported combinations exceed tested endpoints.** Two pinned Linux stacks
   and two engines are strong endpoint evidence, not qualification of every
   version admitted by pyproject.toml. Select representative intermediate
   combinations/platforms or narrow the advertised qualification policy.
4. **Platform and release gates remain.** Native Windows/macOS keyboard/focus,
   spoken screen-reader output and physical GPU lifecycle need separate checks.
   Linux software/virtual graphics and axe cannot establish those outcomes.
   License and release decisions remain the author's.

These are existing engineering/release limits, not newly reproduced R141–R142
bugs. The documentation-only Actions run was pending at the recorded check below.
It has since passed all seven jobs; the subsequent closeout records that outcome.

## Comparison with the plan

| Planned obligation | Review conclusion |
| --- | --- |
| R141 shared comparison without executing UI module | Complete. The pytest-only fixture in tests/conftest.py serves both consumers; seven core sensitivity cases no longer load test_controls.py. |
| R141 import guard and real clean-core qualification | Complete. Child-process plugin autoload is disabled, all three optional browser package roots are rejected, the seven-case count is enforced, and separate actual core-only environments pass. |
| Actual notebook kernels and installed imports | Complete. Interpreter/optional-package guards run in the two real core kernels; companion, lifecycle and signal books execute. No committed sys.path manipulation or download was introduced. |
| R142 non-default native geometry | Complete. Fixed eye/center, orthographic projection and tilted up are compared with a scalar geometric reference independent of observed camera state. |
| R142 field-loss sensitivity and later stability | Complete. Six deliberate losses span projection/up and three inspection boundaries; intended-field failure, unaffected fields and the caller round-trip snapshot are all asserted. |
| Publication-race correction | Complete for the existing one-final-packet publisher. R132/R134/R137 wait for case-specific JSON-shaped content before strict parsing; empty transitional markup no longer satisfies readiness. |
| Ordered delivery and unchanged contracts | Complete. R141 5f5637e precedes R142 c255a64. Production APIs, dependency floor, physical cleanup predicates, timeout budgets and required CI gates have no implementation diff. |
| Full final-source hosted qualification | Complete for c255a64: all seven jobs passed. The subsequent documentation-only b12ebb0 run is separately in progress. |

## Detailed code and hack review

### Assertion and dependency ownership

[tests/conftest.py](../tests/conftest.py) owns the camera comparator (line 15)
and independent reference (line 27). The comparator checks eye, center and up
with zero relative tolerance and 1e-6 absolute tolerance, plus exact projection
and revision. Expected values are not derived from receipt metadata or the
observed camera. Each reference fixture returns fresh dictionaries; there is
no shared mutable session state.

[tests/test_browser_configuration.py](../tests/test_browser_configuration.py)
(line 668) launches a fresh interpreter for the import guard. Its finder raises
rather than supplying fake packages. Disabling plugin autoload isolates that
boundary; the core asyncio plugin is loaded explicitly. The nested selector
excludes the guard itself and requires seven passes, preventing recursion or
an accidentally empty successful selection. Richer parent-process imports
cannot populate the child's module cache.

Fresh comparator probes on each stack reject all 47 tested corruptions:
NaN, positive/negative infinity, finite drift and missing coordinates across
all nine vector entries, plus changed projection and stale revision. A healthy
control passes; the expected snapshot remains unchanged and the next fixture
call returns an equivalent independent reference. These are review probes,
not additional committed pytest cases or claims of exhaustive numeric coverage.

### Camera history and negative controls

[tests/browser/test_controls.py](../tests/browser/test_controls.py) lines
4245–4331 keep receipt order observable across payload inspection and reads of
_plot_promise/_plot_scheduled. Native geometry is obtained after the accepted
work drains, then checked again after an independent caller/server event.
The expected up is the normalized projection of (0,1,1) onto the plane normal
to eye-minus-center. Both it and orthographic projection differ from defaults.
The notebook expresses the same geometry separately with NumPy and documents
its nonparallel/nonzero assumptions.

The deliberate provider filter removes only the requested field after queue
merging. The full comparator must first raise the intended component-labelled
assertion. Only then is that one component allowed in a separate expected-loss
copy, so unrelated corruption still fails. The observed snapshot is never
rewritten into a healthy result. Caller responsiveness and full snapshot
stability remain independent checks.

Provider mutation is confined to the test page and finally restores only its
exact installed function. A foreign replacement is preserved. Expanded fresh
ownership probes exercise all three inspection boundaries with healthy,
projection-loss and foreign-replacement/up-loss histories on both engines and
stacks. This is test fault injection, not a production global override.

### Publication readiness and cleanup

The shared reader at test_controls.py line 4362 waits for complete case-specific
JSON-shaped content, parses it strictly, then verifies the case. The producer
in [tests/browser/app.py](../tests/browser/app.py) publishes once and disables
the run button. Under that contract, a transient empty pane is excluded and
there is no subsequent publication between the successful wait and the read.
The synthetic ready/empty/complete controls and actual callback histories pass
on both engines/stacks. If the producer becomes a multi-result stream, wait and
capture should be made atomic with an action/revision identity; the current
helper is not a general streaming protocol.

Original assertions for physical attempts, error leaves, foreign callbacks,
models, pending cleanup and independent caller response remain. Frontend error
recording, backend error rejection and acknowledged zero-connection shutdown
remain enabled. No swallowed error, skip, timeout increase, log filter or
production sleep was added to obtain success.

### Private adapter and production scope

Inspection of camera_pane.py and the receipt/coalescing path in viewport.js
found no changed production behavior in this remediation. The existing
NaN-aware source comparison fallback publishes unmatched/unsupported data;
it does not turn a projection failure into success. Model acquisition retains
rollback/error propagation, figure hooks restore by exact ownership, and camera
coalescing records receipt before provider inspection and merges per field.
The stronger native histories cover the targeted ordering behavior without
claiming exhaustive proof of every reentrant framework callback.

The private-hook inventory in [compatibility](viewer-compatibility.md) remains
relevant debt. R141–R142 neither add private Panel overrides nor establish a new
upstream Plotly/HoloViews defect. Their fixes concern test dependency ownership,
observable assertions and test-result publication readiness.

## Fresh review verification

Both existing pinned Linux containers were restarted without installing browser
extras into their separate core venvs. Current is Python 3.15.3 / Panel 1.11.2 /
Param 2.5.0 / Plotly 7.2.0; minimum is Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 /
Plotly 5.24.0; both use Bokeh 3.10.2. Six reviewed test/notebook source files
match local source byte for byte in both containers.

| Fresh check | Result |
| --- | --- |
| Core sensitivity/import guard | Eight passed per stack; all three optional browser packages absent |
| Contributor-navigation contract | Two passed per stack |
| Cleared notebook/template sources | All 64 checked per stack |
| Companion/lifecycle/signal books | Three actual core-kernel executions per stack |
| Selected native histories | 23 per engine/stack; 92 passes, zero errors/failures/skips |
| Additional comparator mutations | 47 rejected per stack; healthy and expected-immutability controls pass |
| Expanded provider ownership | Nine per engine/stack; 36 passes, 36 closed/clean frontend records and four acknowledged clean server shutdowns |
| Updated review/status navigation | Two per engine/stack; eight further native passes, with both core navigation cases passing per stack |

The first expanded-ownership harness attempt omitted its copied app.py and
failed the plot-mount assertion on both stacks. Correcting that ignored harness
setup, without changing repository code or assertions, produced the final
36 successful histories above. Those setup failures are not library regressions.
Existing kernel and upstream pytest fixture deprecation warnings remain visible.
The full 2,530-case core suites and 900-case browser suites are prior exact-source
hosted evidence, not fresh full-suite reruns in this review. Generated review
scripts, logs, JUnit, hashes and executed notebook copies remain ignored under
build/quality/review2-r141-r142-* and build/executed/review2-r141-r142-*.

## Follow-up Actions status

Run [50920023049](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50920023049)
qualifies exact b12ebb0. At the 2026-12-21 18:07 Eastern (23:07 UTC) check,
JavaScript passes all 934 cases with zero failures/skips. Both compatibility
jobs and all four browser jobs remain in progress; no failure is reported at
that check. Their eventual conclusions are not inferred from the fresh targeted
checks. The current run has not been described as complete.
The preceding [50910130619](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50910130619)
completed all seven jobs successfully at c255a64; its artifacts were independently
audited in the linked results. Passing predecessor checks are not substituted
for a pending run's conclusion. This documentation review is committed locally
while the run remains active: the workflow cancels an in-progress run on another
push to the same branch, so it is not pushed during that qualification.

## Subsequent hosted closeout (2026-12-26)

Run [50920023049](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50920023049)
completed successfully on 2026-12-21 at 23:52 UTC for exact b12ebb0. All seven
jobs pass. The [updated results](viewer-r141-r142-results.md) own the final
per-job counts and the independent artifact audit completed on 2026-12-26:
both full core/notebook/package endpoints, four full browser jobs, clean
frontend/acknowledged backend teardown and exact wheel/source integrity.
No code correction was needed. This closes the pending run noted above.

The local review commit e3c14f5 and this documentation-only closeout can now be
pushed without cancelling that completed run. The same 32.5/7 assessment remains
4.6/5 rounded; repeated success strengthens confidence while the performance,
private-integration, broader compatibility and platform/release limits remain.
No further numbered remediation finding follows from this audit.

## Rating and improvement sequence

The same seven equally weighted criteria total **32.5 / 7 = 4.64**, or
**4.6/5** rounded. Fresh probes support the existing score; repeating successful
checks alone does not justify another increase.

| Criterion | / 5 | Remaining limit |
| --- | --- | --- |
| Runtime correctness | 4.9 | Finite native/model/kernel histories, rather than exhaustive framework behavior |
| Ownership/recovery | 4.9 | Strong exact-owner and cleanup evidence; external providers can still evolve |
| Performance architecture | 4.0 | Representative latency/retained-memory/GPU budgets unqualified |
| Maintainability | 4.3 | Centralized boundaries help, but private integration and large browser-test modules remain debt |
| Test effectiveness | 4.9 | Import isolation, native field-loss and publication controls are effective within their stated scope |
| Dependency compatibility | 4.8 | Both pinned endpoints qualify; wider combinations/platforms remain |
| Release confidence | 4.7 | Full implementation-source CI passes; hardware/platform and author release gates remain |

Improve the rating through outcomes in this order: define and meet representative
performance/memory budgets; reduce private hooks through supported replacements;
qualify intended intermediate/platform combinations or narrow support claims;
complete native focus, spoken accessibility and physical GPU acceptance; then
make the author's release/license decisions. Keep the current strict regressions
while making those changes. No speculative new queue/cleanup rewrite is indicated.


## Re-review at 86668f6

Reviewed exact `86668f6467b39f145957aa2cab4d2e68d1095f43` on 2026-12-26
against the ordered R141–R142 plan and original fb577f7 baseline. Changes since
implementation source c255a64 are documentation only. Production code, tests,
notebooks, dependencies and workflows have no intervening implementation diff.
This review uses fresh failure/recovery and completion-control probes rather
than claiming the previous full hosted suites were rerun locally.

### R143 (P3): replace unexplained camera-test settling counts

[test_controls.py](../tests/browser/test_controls.py#L4197), lines 4197 and 4276,
awaits all submitted camera work, then awaits the current _plot_promise eight
more times. There is no documented completion invariant explaining eight.
Repeatedly awaiting a mutable promise pointer does not itself specify that all
future native work has finished. The count makes the test's synchronization
contract harder to maintain across framework changes.

The pattern already exists in fb577f7; R141–R142 carry it forward. No incorrect
render or flake was reproduced because of it. Review-only controls remove just
the extra loop while retaining submitted-promise waits, complete native geometry
assertions, caller/server barriers, deliberate field-loss detection and cleanup.
All 132 controls pass across both engines/stacks: all 24 older receipt
combinations plus nine multifield healthy/loss/ownership histories per
engine/stack. Their 132 frontend records close without errors, and all eight
control servers acknowledge zero-connection shutdown. This shows the extra
loops are unnecessary for those finite histories; it does not prove a general
future-provider completion contract.
The issue is low-priority test maintainability, not an observed viewer failure.

Recommended follow-up: document what the submitted promises guarantee, remove
redundant waits or use a named completion condition with a bounded deadline,
and add a gated slow-provider regression proving that the witness cannot
capture native state before its owned request completes. Cover both helpers;
keep all full-state, caller, error and cleanup assertions. No timeout increase
or arbitrary replacement count is justified.

### Plan compliance and hack/regression assessment

R141 remains complete: the shared pytest fixture does not execute the optional
UI module, the child-process guard rejects browser-package imports with plugin
autoload disabled, and actual core-only environments confirm their absence.
The seven-case child selection excludes its own guard and checks its pass count.
Fresh core-kernel notebook executions validate installed publication/cleanup
separately from native rendering.

R142 remains complete: non-default orthographic projection and tilted up are
observable, all native coordinates are compared against an independent scalar
reference, and the six intended field losses must fail their named component.
The expected-loss copy is used only after that failure and cannot conceal
unrelated corruption. Full snapshot/caller and cleanup checks remain.

Provider filters are scoped test fault injection. Fresh exceptional histories
reject before a provider's effect, reject after its effect, or install a foreign
replacement before rejecting. The exact rejection is observed, ownership is
restored or the foreign replacement preserved, a new full camera request
succeeds, and an independent caller round trip and close remain healthy. No
frontend rejection or backend teardown error is suppressed to obtain success.

The packet reader still matches the actual publisher's one-final-packet contract:
ready/empty markup is excluded, the case-specific packet is parsed strictly,
and the run button is disabled. A future streaming/multiple-action publisher
would need action identity plus atomic wait/capture. No such change occurs here.

No new runtime hack, private Panel override, dependency widening, assertion
relaxation or production workaround was introduced. Existing private integration
remains the inventory documented in viewer-compatibility.md. These changes do
not establish a new upstream Plotly/HoloViews defect. R143 is outside the completed
functional remediation and does not invalidate its qualification.

### Fresh evidence and current Actions state

Both pinned Linux stacks retain separate core-only venvs and browser-equipped
interpreters. The six reviewed test/notebook files match the local source byte
for byte in both containers. Minimum remains Python 3.12.16 / Panel 1.11.0 /
Param 2.1.0 / Plotly 5.24.0; current remains Python 3.15.3 / Panel 1.11.2 /
Param 2.5.0 / Plotly 7.2.0; both use Bokeh 3.10.2.

| Fresh check | Result |
| --- | --- |
| Core sensitivity/import guard | Eight passed per stack, zero errors/failures/skips; all three optional browser packages absent |
| Contributor-navigation contract | Two passed per stack |
| Cleared notebook/template sources | All 64 checked per stack |
| Companion/lifecycle/signal notebooks | Three actual core-only-kernel executions per stack |
| Provider rejection/ownership/recovery | Nine histories per engine/stack; 36 successful histories, 36 closed/clean frontend records, four acknowledged clean server shutdowns |
| Extra-drain removal controls | 33 per engine/stack; 132 passes with unchanged native/caller/loss/cleanup assertions, 132 clean frontend records and eight acknowledged shutdowns |
| Updated review navigation | Two native cases per engine/stack; eight further passes; both core navigation cases pass per stack |

Generated scripts, JUnit, frontend records, server logs, source hashes and
executed notebook copies remain ignored under build/quality/review3-r141-r142-*
and build/executed/review3-r141-r142-*. Repository implementation files were not
edited by these review-only page/probe mutations. Existing warnings remain visible.

Run [52009231537](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52009231537)
qualifies exact 86668f6. At the 2026-12-26 16:22 Eastern (21:22 UTC) check,
JavaScript passes all 934 cases with zero failures/skips, and current-stack
compatibility also passes. Minimum-stack compatibility and all four browser
jobs remain in progress; no failure is reported at that check. The two prior
complete matrices remain separately qualified
sources, not a substitute for this run's eventual conclusions. This review is
kept local while the workflow's same-branch cancellation rule would interrupt
that run on another push.

### Reassessment and improvement order

**4.6/5 (32.5 / 7 = 4.64)** remains appropriate. The seven criteria retain their
previous scores: runtime 4.9, ownership/recovery 4.9, performance 4.0,
maintainability 4.3, tests 4.9, compatibility 4.8 and release confidence 4.7.
R143 is a small instance of the test-maintenance debt already reflected in 4.3;
no new correctness failure justifies changing the runtime assessment.

Address R143 as a small focused cleanup with a meaningful pending-provider
regression. The larger route to a higher rating is to define and satisfy
representative 2D/3D latency/retained-memory/GPU budgets, reduce private hooks
through supported replacements, qualify intended additional dependency/platform
combinations or narrow support claims, and finish native focus, spoken screen
reader and physical GPU acceptance. Keep author release/license decisions
separate. Repeating more passing probes alone does not raise the score.


## R143 delivery closeout

The pending run 52009231537 from the latest review completed all seven jobs
successfully at exact 86668f6 on 2026-12-26. Its independent artifact audit and
R143's baseline/final acceptance are recorded in the
[R143 results](viewer-r143-results.md). Both unexplained drains are removed;
gated regressions enforce owned completion and independence from later work.
The original P3 finding is retained above as dated evidence and is now addressed.
The same 4.6/5 assessment and broader release limits remain.
