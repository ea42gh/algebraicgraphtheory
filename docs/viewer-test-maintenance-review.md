# Review of CSS test decoupling and nested-observation cleanup

Reviewed exact **b2b3ab5cb24679d1721962ebbf775100c213758c**, implementation 9b9e797, against f952ca0 and the [maintenance plan](viewer-test-maintenance-plan.md). The [results](viewer-test-maintenance-results.md) own implementation evidence. This review changes documentation only; production, tests and notebooks are unchanged.

## Findings

No blocking regression, production defect or new framework workaround was found. The two original maintenance findings are addressed for the existing Error-based witnesses. One low-priority test-helper contract gap remains:

**Falsy primary failures can be replaced during cleanup.** `tests/browser/test_controls.py:5744` uses `if(primary)` to distinguish a primary failure. Its caller initializes primary to null and later assigns any caught JavaScript value at line 5784. JavaScript permits throwing 0, false, an empty string, null or undefined. If such a value is already being thrown and fallback cleanup also fails, the helper throws AggregateError and replaces the original. This was reproduced against the exact helper with all five falsy values. An Error object is preserved correctly, and all resources are still attempted in every probe.

This affects test failure diagnostics, not viewer runtime. Existing controlled providers throw Error objects, so it does not invalidate their current passing results. The implementation report explicitly describes an existing primary Error, but the plan's phrase “preserve the original failure” is broader. Treat arbitrary thrown-value preservation as a small robustness follow-up, or explicitly narrow the helper contract. Prefer a separate failure-presence boolean if fixing it: a null/undefined sentinel alone cannot distinguish every legal thrown value. Add fast scalar regressions and one representative native falsy-value case; avoid multiplying every existing browser mode by all values.

No additional runtime remediation queue is justified by this finding. The prior broad cancellation, observer and camera concerns remain subject to their own evidence and release gates.

## CSS helper and page ownership

The wrapper at line 988 delegates to the undecorated `_assert_linked_projection` at line 994. The held-CSS probe calls the same helper directly. There is no invocation of a decorated pytest test. The assertion body is preserved: stylesheet readiness precedes baseline and one physical input; renderer, GUI and other-widget branches require their actual state, layer properties and expected publication counts, followed by no viewer errors.

The held-CSS probe saves the bound `viewer.wait_for_function` method and sets an override on that viewer instance at line 5829. Calls delegate with the correct bound signature. No Page class mutation remains in this probe; other tests' older unrelated class interceptions are outside this change. Monkeypatch restores the saved method on teardown and the page fixture bounds the instance lifetime.

Controlled routing waits for the explicit route-ready signal before accessing the held route. The release hook checks no earlier input and a false readiness predicate, fulfills the route once, then delegates to Playwright's actual wait. Baseline sampling and the trusted click happen afterward. There are no input retries, forced GUI values or increased timeouts. The hook tests readiness ordering rather than emulating every possible future stylesheet insertion; existing predicate tests separately check busy Bokeh and held document/shadow styles. Together the coverage supports the stated contract.

The core ordering test extracts the real wrapper, helper and predicate without importing browser extras. The new structural coupling check rejects direct test invocation and class-wide interception in the current probe. It is intentionally sensitive to helper names and source shape; harmless refactors may require updating it. That is limited test maintenance cost, not a package import hack. No additional abstraction is recommended now.

## Cleanup ownership, error precedence and observations

The helper attempts caller cancellation, disposal, each observer disconnect and each host removal through independently guarded closures. An earlier failure cannot prevent later entries from being attempted. In the actual observation witness a caught Error is rethrown, and the finally helper throws that same object after releases; without a primary error it aggregates secondary failures in order. The falsy-value distinction above is the only reproduced exception to that precedence claim.

Snapshots are assembled before fallback cleanup. Therefore fallback release cannot turn residual observer/caller counts into accepted zero counts. Native nested-observation boundaries and production `observingRoots` logic are unchanged. The Error-based witness still verifies inner depth 2/count 0, outer depth 1/count 0, then physical disconnect depth 0/count 1. No ownership state or scheduler contract was broadened.

The fault-injection test at line 5836 uses real MutationObserver, shadow roots and native caller scheduling. Disposal throws; the first wrapped observer disconnect performs its native effect and then throws. Assertions require both disconnect attempts and both host removals, zero caller delivery, zero connected hosts, correct aggregate errors and exact primary object identity. After the frame barrier, it mutates detached shadow roots and immediately reads native records. That operation has no intervening await, so callback delivery cannot drain the records and create a false zero. Thus physical disconnection is checked independently of the wrapper's event ledger.

These are after-effect disconnect failures, which is an appropriate controlled test of continuing fallback release; they do not prove physical release when an arbitrary provider refuses its effect. Real native disconnect is used for fallback. The test claims attempts and observed release for this controlled history, not universal recovery from every provider failure. No runtime retry policy is hidden in the test helper.

The notebook's new packet branch distinguishes expected cleanup fault inputs and checks original Error preservation, aggregate contents, exact release events and zero native residue. Its stable Markdown cell ID and cleared outputs preserve portable course metadata. Fresh packets are accepted only after the external source/frontend/JUnit audit described in the implementation results; the notebook inspector alone is not a provenance verifier.

## Plan comparison

| Planned item | Review outcome |
| --- | --- |
| Shared undecorated projection helper | Met; wrapper and CSS probe share the same assertions. |
| Page-scoped interception and readiness before input | Met; bound delegation preserves real polling and one trusted click. |
| Attempt every test-owned resource | Met for controlled caller/disposer/observer/host histories. |
| Preserve original failure | Met for current Error-based witnesses; falsy thrown values expose the low-priority gap above. |
| Regression sensitivity and both-stack notebook/browser checks | Met within the recorded scope; fresh review probes confirm the boundary. |
| Publication and source/cleanup provenance | Local qualification and predecessor hosted audit met; exact new-source hosted run remains in progress. |
| Preserve production, package floors and adapter retirements | Met; relevant diff is empty. |

## Verification and hosted checkpoint

Fresh review checks pass **114 shipped slider-controller JavaScript tests** on local Node 25.2.1 and **171 browser-configuration tests per pinned core stack**, zero failures/skips. Minimum reports 23 existing dependency warnings and current reports 10; these are not hidden. The isolated cleanup sensitivity control still accepts healthy behavior and rejects both preceding sequential-cleanup histories. The new primary-value probe preserves an Error but exposes replacement for 0, false, empty string, null and undefined when secondary disposal fails; every resource stage is attempted.

All 148 selected runtime/test/course/packaging/CI files match exact reviewed Git and both verified containers after normalized text comparison. Runtime, package metadata and CI compare unchanged with f952ca0. No new browser run, full library matrix or performance benchmark is claimed for this documentation-only review. The previous 36 distinct affected native cases, 44 executions and executed 16-packet notebook per stack retain their source-qualified implementation labels.

[Actions 52861497241](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52861497241) targets exact b2b3ab5. At this checkpoint Node 22 has succeeded; both core jobs and all eight browser shards remain in progress, with no failed completed job. Aggregate browser coverage awaits those jobs. Final hosted acceptance and its artifact audit remain pending. The completed predecessor at f952ca0 passed all 12 jobs and its independently audited 4,512 browser cases, as recorded in the results; that does not substitute for this run.

Keep this documentation review local until the active workflow finishes, because a branch push would cancel it under concurrency policy. This is a publication scheduling choice, not an approval requirement. Do not equate an unfinished run with failure or acceptance.

## Hacks and remaining debt

No new private Panel override, global scheduler policy, magic timeout, retried gesture or production error suppression was introduced. Trusted compilation of the shipped script/helper, controlled providers, route interception and AST extraction are scoped test instrumentation. The newly removed decorated-test coupling and class-wide interception remain absent from the affected probe. Private owner/view/shadow/noUi traversal, camera/viewport, tab and Plotly integrations remain existing debt in the [retirement register](viewer-upstream-retirement.md); earlier retired adapters remain retired.

No new Panel, Plotly or HoloViews defect is established, and no upstream submission is prepared. Supported public replacements still need equivalent ownership, camera and teardown behavior before retirement. The large browser test module and compressed embedded JavaScript remain maintainability costs; extract small cohesive helpers only when useful, rather than introducing a generic lifecycle framework.

## Rating and work estimate

**4.7/5 overall**, unchanged. Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.7, performance evidence 4.6 and compatibility qualification 4.7 average to 4.72. This is a qualitative assessment, not release certification. The implementation earns its maintainability improvement; one test-helper edge case and pending hosted qualification do not establish a production regression or justify a major downgrade.

There are **zero confirmed runtime fixes** and **one small test-helper robustness follow-up**. Budget **15–30 focused Codex minutes** for explicit primary-presence handling and a representative regression, plus targeted both-stack validation and hosted CI. Bundle it with the next substantive batch if practical; it should not restart a broad lifecycle rewrite or another speculative permutations cycle.

The main remaining local work is representative update/observer p50/p95 and retained-memory budgets (45–90 minutes), one bounded measured optimization if justified (1–3 hours), and the retained camera timeout investigation (60-minute cap). Allow roughly **3–6 focused local Codex hours**, plus CI and newly discovered failures; the small helper follow-up fits within planning uncertainty. Avoid competing heavy work during matched benchmarks. This is not a guaranteed release deadline or billing estimate.

Native Windows/macOS controls, spoken screen readers, physical GPU lifecycle and upstream API availability remain external gates without a reliable local Codex completion estimate. Completing exact-head CI artifact qualification, measuring performance/memory budgets and obtaining supported integration/platform evidence offer a stronger path toward 4.8–5.0 than further test-only permutations.


## Falsy-value follow-up

The [plan](viewer-falsy-cleanup-plan.md) and [results](viewer-falsy-cleanup-results.md) address the primary-value finding using an explicit presence flag, seven scalar regressions and a representative native zero-valued failure on both stacks. Follow those results for the current source and Actions checkpoint; the review above remains dated evidence.
