# Review of caller-frame, nested-observation and CSS-readiness changes

Reviewed source: **f952ca0ac4ca71dbb6288d48461b23aae6ef879d**, implementation 058f92d, against 33edec5 and the [timing plan](viewer-witness-timing-plan.md). The [implementation results](viewer-witness-timing-results.md) retain source-labelled local and predecessor evidence. This review changes documentation only; five unrelated legacy notebook modifications are excluded.

## Findings

**No blocking correctness defect, production regression or new private adapter was found.** All two timing findings from the maintenance review are addressed. The CSS addition is justified by the retained predecessor trace and preserves one physical action. Remaining observations are low-priority maintainability concerns, rather than a new runtime remediation queue:

1. `tests/browser/test_controls.py:5787` directly invokes the decorated linked-projection test and temporarily intercepts `Page.wait_for_function` to release held CSS. Pytest decorators currently only attach metadata, the call supplies the correct arguments, and the interception delegates all other calls and is restored by monkeypatch. This is safe in the present per-process synchronous test model. Nevertheless, fixture/signature or future decorator changes would couple these tests unexpectedly. If this area is next edited, extract a small undecorated projection assertion helper and intercept only the tested page if practical. Do not introduce a general testing framework or extra retries.
2. The new native nested-observation witness's `finally` calls `state.dispose()` before directly disconnecting test observers and removing hosts (`test_controls.py:5773`). On an unexpected disposal failure, remaining test-owned cleanup can be skipped and that error can obscure an earlier assertion. Browser context teardown still bounds resources, and normal accepted snapshots precede cleanup, so this cannot manufacture a passing witness. A small nested try/finally would improve failure diagnostics when next touching this test. This is test robustness debt, not a production leak demonstrated by this review.

Neither observation justifies another broad production lifecycle rewrite. The existing very large browser test module and compressed embedded JavaScript remain maintainability costs. Extract only cohesive helpers when an actual edit warrants it.

## Caller ownership and scheduler contract

The four changed histories queue a native global caller frame before the operation under test. R170 waits for its mutation notification first; R173 finishes its awaited recovery first. Thus no intervening await can deliver the caller before the intended cleanup boundary. Recording zero deliveries at that boundary is valid under the native asynchronous frame contract. The caller bypasses the owned provider wrapper and its pending-ticket registry.

A separately queued native barrier follows disposal. Native registration order permits the earlier independent caller to run before that barrier; acceptance requires exactly one delivery. The barrier does not depend on resolving the deliberately cancelled caller. The scoped bad provider cancels the caller and must produce the exact rejection; those packets are explicitly classified as `caller-sensitivity`, not healthy acceptance. The isolated late-scheduling control rejects all four targeted cases per stack. This proves the witness detects the formerly missed ordering rather than just checking that requestAnimationFrame still works after close.

Owned cancellation retains exact-ticket guards, retirement before provider entry, retry ownership and zero-handle support. No runtime change was made. Fallback cancellation follows snapshots and only touches outstanding test-owned caller/controlled handles. Exceptions and failure modes are asserted rather than swallowed as success.

## Nested observation

The deterministic outer-boundary assertion is the missing check: the inner provider has returned but the outer provider is still in flight. Its paired before/after-effect cases reject early release in both histories; the preceding witness rejected only one. Production `observingRoots` identity tracking and the zero-in-flight release guard remain unchanged.

The native witness uses real MutationObserver and native shadow roots while controlling provider entry and reentry. Its independently maintained stack requires inner-close depth 2/disconnect count 0, outer-before-return depth 1/count 0, then physical disconnect depth 0/count 1. Throwing on early disconnect makes an attempted premature release fail even if the native provider never performs its effect. Both before/after-effect cases assert zero residual observed roots and coherent completion. It is a controlled provider contract witness in a real browser, not a claim that unmodified native observe synchronously invokes arbitrary application callbacks.

## CSS readiness and regression risk

The original trace supports the diagnosis: a wide button was targeted at its center while asynchronous CSS narrowed it during the gesture; no backend publication occurred. The correction waits for the existing readiness predicate before baseline sampling and the single trusted click. That predicate checks Bokeh idle and enabled, matching-media stylesheet links across the document and open shadow roots. It does not poll cssRules, so cross-origin rules access is unnecessary.

The correction adds no timeout increase, forced state, input retry or production policy. Held document/shadow styles and the AST-isolated core regression verify readiness before baseline and input. Existing readiness coverage separately checks the actual predicate while a sheet is unavailable and while Bokeh is busy. The new held-CSS test releases the controlled sheet when readiness is requested and then delegates to Playwright's actual wait; it should be interpreted alongside those predicate tests, not as a full simulation of every future stylesheet insertion or layout animation. Snapshot readiness cannot promise that no new resources will ever be inserted afterward. No such stronger guarantee is claimed.

The AST regression avoids importing browser extras into the core environment. It is deliberately coupled to the real action function, allowing it to detect loss of ordering. Refactors may require updating its fake page contract; this is acceptable focused test instrumentation, not a package import hack.

## Plan comparison and evidence

| Planned item | Review result |
| --- | --- |
| Pre-existing caller ownership plus sensitive negative control | Met for R170/R172/R173/maintenance; caller and barrier are distinct. |
| Exact outer-observation boundary | Met in shipped paired JS tests and native boundary ledgers. |
| Existing cleared companion, both-stack affected verification | Met; notebook differentiates healthy and negative evidence. |
| Provenance, cleanup, source qualification and publication | Local scope met; exact-head hosted qualification remains pending. |
| Preserve runtime, APIs, floors and adapter retirements | Met; no production/packaging change found. |
| Trace-driven CSS correction discovered during qualification | Met; focused root and document/shadow native coverage added. |

Fresh review checks: **114 slider-controller JavaScript tests pass** on local Node 25.2.1; **170 browser-configuration tests pass on each pinned core stack**, without failures/skips (10 current and 23 minimum dependency warnings). An initial attempt to run Node inside the current Python container found no Node executable; rerunning with the installed host Node succeeded. This is a tooling limitation, not an ignored test failure.

The prior implementation's source-qualified 116 browser executions, 259 root integration tests, 70 metadata checks and executed 72-packet companion per stack are retained as implementation evidence, not relabelled as fresh full review runs. Likewise the earlier 1,068 full shipped JavaScript tests and 69 notebook executions retain their stated source and scope. No new browser interaction or full performance run was needed for this documentation-only review.

[Follow-up Actions 52838769821](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52838769821) targets exact f952ca0. At this review checkpoint its Node 22 job has succeeded; both core jobs and all eight browser shards are still in progress, with no failed completed job. Aggregate browser coverage awaits them. No final hosted/browser artifact acceptance is claimed. The predecessor's one failed WebKit case remains a recorded failure, not silently replaced by the locally passing correction. Leave this run intact rather than pushing a documentation change that would cancel it under branch concurrency.

## Hacks and retirement

No new runtime hack was introduced. Test-only mechanisms are scoped native-provider wrappers, zero-handle translation, trusted compilation of the shipped script into controlled parameters, controlled routing/CSS release and AST extraction of the real action. They are explicit fault injection, not application compatibility policy. The temporary Page interception and direct test invocation are the coupling debt identified above.

Existing private owner/view/shadow/noUi traversal, camera/viewport, tab wrapper, Plotly source/layout/hook and widget binding integrations remain tracked in the [retirement register](viewer-upstream-retirement.md). Earlier retired size dispatch, weak indexes, transport/GridBox and displayed-widget adapters remain retired. This review establishes no new Panel, Plotly or HoloViews defect; no upstream issue/PR is prepared or submitted. Replace private integrations only when supported public APIs satisfy equivalent ownership and lifecycle tests.

## Rating and work estimate

**4.7/5 overall.** Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.6, performance evidence 4.6 and compatibility qualification 4.7 average to 4.70. This is a qualitative engineering assessment, not a certification. The two former witness gaps are closed; the rating remains limited by representative performance budgets, private integration maintenance and deployed-platform evidence, not by a confirmed new production defect.

There are **zero confirmed runtime fixes from this review**. Optional test helper/cleanup polish is one small batch, roughly **15–30 focused Codex minutes**, and can accompany the next substantive change rather than trigger another full hosted matrix by itself. The previous timing-witness work item is complete and should not be carried forward as unfinished work.

Next useful work remains matched update/observer p50/p95 and retained-memory budgets (45–90 minutes), one bounded measured optimization only if justified (1–3 hours), and the retained camera timeout investigation (60-minute cap). Allow roughly **3–6 focused local Codex hours**, plus hosted CI or discovered failures. These are planning budgets, not billing or a guaranteed release deadline. Avoid concurrent heavy processes during matched benchmarks. Native Windows/macOS controls, spoken screen readers, physical GPU lifecycle and upstream API availability are external gates with no reliable local Codex completion estimate.

To improve the rating, complete exact-head CI artifact qualification, establish reproducible performance and retained-memory budgets, resolve or tightly characterize the retained camera timeout, then pursue supported public adapter replacements and platform evidence. More speculative lifecycle permutations would add maintenance cost without addressing the remaining release gates.


## Subsequent maintenance

The [test maintenance plan](viewer-test-maintenance-plan.md) and [results](viewer-test-maintenance-results.md) address the two low-priority coupling and fallback-cleanup findings. The earlier Actions checkpoint above remains dated evidence; follow the current results for later conclusions.
