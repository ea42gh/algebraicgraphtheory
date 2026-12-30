# Review of R166–R167: size publication and native ownership

Reviewed exact source **379554d3a1b5b3513decca25b9f7df26513b54d4**, with runtime/tests at 53d0a0f. Compare the [ordered plan](viewer-r166-r167-plan.md), [implementation evidence](viewer-r166-r167-results.md), [API contract](viewer-api.md) and [retirement register](viewer-upstream-retirement.md). This review changes documentation only; production code, tests, notebooks and dependency floors remain unchanged.

## Findings

### R168 — P2: failed publication followed by the cached old size skips repair

Locations: graphvisualization_gui.py:1761–1776, 2613–2627, 2754–2788. The publisher clears _gui_publish_pending before calling _publish_figure and does not restore it when publication raises. The size handlers deduplicate solely against _last_size plus that now-false flag.

Start at height 500. A normal public Param object observer on the displayed Plotly pane raises once during publication of 501. The renderer has committed figure height 501, while the last successful publication/cache remains 500. Remove the throwing observer and release 500 through a fresh valid native receipt. The GUI parameter becomes 500 under discard_events, but the handler considers 500 already published and requests no size work. Figure height stays 501 and publication pending is false.

A subsequent ordinary Node size edit publishes that retained figure. R166's new actual-figure snapshot then projects pane/widget/cache 501 while GUI.height remains 500. Native browser observations confirm canvas height 501. Width similarly returns to GUI 620 but publishes 621. Core and native probes reproduce both fields/dimensions on both pinned stacks and both browser engines.

**Regression attribution:** the failed-publication/cached-old-target repair gap is inherited from R164's deduplication. Replacing only the publisher with its preceding implementation keeps native canvas/pane/cache 500 (or width 620) across the same style history, although its retained figure is still wrong. R166 turns the inherited retained-state gap into a reproduced visible-size regression on that later publication. This comparison isolates the publisher change; it is not presented as a full predecessor-package run.

The committed R166 repair test sends target+1, which differs from the last successful cache; the R164 repair case also retries the new target. Neither covers a return to the cached old target after a throwing publisher. The public-observer reentry tests correctly cover their successful-publication histories.

Keep failed publication retryable and require coherent committed/published size before deduplicating. Cover a failed pane publication followed by the old cached target, repeated native releases, property-first/receipt-first order, subsequent style publication and recovery for both fields/dimensions. Preserve the actual-figure snapshot and source-specific projection guard; reverting R166 would retain its original coherence defect.

### R169 — P2: an older installation can remove the newer generation's callbacks

Locations: slider_commits.js:2, 7, 13–23, 35–66. Every after_layout execution reuses the namespace derived only from view.model.id. Reentrant installation calls the old state.dispose while its provider registration is still acquiring. Physical release correctly waits until that provider returns, but a new generation installs immediately under the same namespace. The old acquisition's finally then calls api.off(namespace), removing the newer generation's successfully registered handlers too.

The new state retains an active binding record, so state.reconcile sees the same API and does not reinstall. Actual keyboard input generates no isolated-owner receipts, even after explicit reconciliation and another key. Independent callers and the separate real GUI remain usable in the isolated native witness.

All start/change/end boundaries, before/after effect, reproduce against actual noUiSlider APIs on both stacks, engines and dimensions. Current source yields sequences 0 then 0; the preceding script yields 1 then 2 under the same controlled reinstallation. The preceding script retains partial old callbacks, which R167 was right to fix; its working new callbacks are not an argument for restoring that incomplete ownership. The new cleanup must be fenced from the replacement generation.

**Test fidelity:** the shipped Node fixture stores one callback per event name in a Map. noUiSlider supports multiple callbacks for a name. That approximation cannot establish overlapping-generation ownership or a faithful predecessor comparison. Review probes using additive callback lists agree with the actual native API. Existing one-registration-per-name tests remain useful; they do not cover reentrant whole-installation replacement.

Fence installation generations and retain every unfinished older release without allowing it to remove replacement callbacks. Add realistic additive provider tests for reentrant whole-script installation, late effects, rollback failure, repeated installation, reconciliation, independent callers and close. Existing acquisition/removal/replacement tests operate within a single installation; they do not prove this transition. The triggering provider reentry is controlled: no spontaneous native on() reentry in an ordinary unmodified viewer session is claimed. The resulting loss of release receipts is nevertheless a reproduced regression under the service's reentrant ownership model.

### R170 — P3: explicit reconciliation forgets a scheduled animation-frame handle

Locations: slider_commits.js:68–70, 104–105, 118–120; slider_commits.py:21–22. Mutation observation can queue a frame. Calling state.reconcile directly then sets frame=null without cancelling or consuming that queued callback. close/dispose therefore cannot cancel it. A native requestAnimationFrame witness observes pending=1 before reconciliation, pending=1 after disposal, zero cancellations, and one callback invocation after disposal.

The disposed guard keeps that callback logically inert and sequence remains zero. This is physical scheduler ownership and possible retention until the next frame, not a demonstrated resurrection, unbounded memory leak or GPU leak. The same Node history reproduces in the preceding script; this is inherited. The targets script exposes the explicit reconciliation route, although ordinary interaction need not trigger the overlapping history.

Separate a queued-frame callback's consumption from explicit reconciliation. Retain/cancel the exact pending handle on manual reconciliation and disposal, coalesce additional notifications, and test notify → explicit reconcile → dispose, repeated manual reconciliation and a dequeued old callback. The committed cancellation tests cover notify → dispose and throwing cancellation, which pass but omit this overlap.

### R171 — P3: observer acquisition/reconciliation failures leave incomplete ownership state

Locations: slider_commits.js:69–102, especially 96–98. A root is added to roots before observer.observe succeeds, but roots is subsequently treated as confirmed observation. A before-effect observe failure leaves that root recorded. Repair and explicit reconciliation never call observe for it again (one attempt remains one), so mutations in that unobserved root can continue to miss reconciliation until a full installation.

Reconciliation also performs observer disconnect/observe outside the independent error collector. If a widget is removed and observer.disconnect throws, the removed binding is neither retired nor released: a controlled probe still invokes its three handlers and increments sequence to 1 after removal. If an earlier retired API release already failed, a later disconnect error escapes before report(errors), hiding that collected release failure. Pending API release ownership remains, but error reporting is incomplete.

These are controlled observer-provider fault probes, not observed spontaneous MutationObserver errors during ordinary browsing. Additive Node probes reproduce observation poisoning, active removed callbacks and secondary-error masking; the relevant auxiliary histories are inherited. R167's new independent disconnect/cancellation handling is confined to state.dispose, and its committed disconnect test does not cover acquisition or reconciliation.

Distinguish prepared roots from successfully observed roots, retry unfinished observations after repair, retire removed callbacks independently of observer failures, and preserve all primary/secondary errors. Cover before/after-effect observation/disconnection, multiple roots, removal/replacement, combined API/observer failures, repeated repair and independent caller survival. Do not silently catch and discard an observer error.

## Plan comparison and positive results

| Planned behavior | Assessment |
| --- | --- |
| Queue public size changes made during a successful publication | Implemented; coherent two-command convergence, both dimensions/fields |
| Snapshot actual figure size and suppress only owned projection feedback | Implemented; improves the original successful-publication coherence problem |
| Recover from throwing publication without false deduplication | Partially covered; returning to the cached old target exposes R168 |
| Own native namespaces before registration; activate only complete acquisitions | Implemented within one installation |
| Retire before release; independently retry native release failures | Implemented within one installation; generation replacement remains R169 |
| Release observer/frame stages independently | Disposal paths improved; explicit reconciliation/acquisition remain R170/R171 |
| Both-stack notebook/browser, package/import and source qualification | Extensive completed evidence; both exact-head hosted core artifacts and full browser coverage independently audited |
| Preserve public APIs, dependency floors, camera semantics and prior retirements | Preserved in the reviewed diff; no raw dispatcher restoration found |

Fresh positive controls pass 43 focused R164/R166 Python tests per stack and all 1,000 JavaScript tests. The prepared registration journal, source-specific size projection, independent namespace release attempts, exact primary error identity, integer-only size normalization and camera precision preservation are substantive improvements. The late R167 adjustment retiring before an acquisition busy guard also correctly covers its tested within-generation removal/replacement histories.

## Hacks and compatibility boundaries

The new size snapshot and prepared application ownership journal are ordinary application design, not upstream bug workarounds. The four findings above concern this project's state/ownership. No new Panel/Plotly/HoloViews defect is established, and HoloViews is not the active render path.

Retained private boundaries are:

- Native commit discovery through view.parent/children/shadow roots, plus direct noUi event APIs; replace only after a supported release/disposal interface passes equal-value, identity, generation and cleanup parity.
- Private model, Param watcher/binding and internal callback teardown inventories; lifecycle still calls pane._widgets.clear. This is distinct from the retired private displayed-widget lookup.
- Nullable FloatInput/LiteralInput projection/conversion and rename overrides.
- Camera/viewport integration with framework view methods, Plotly scene state and owned completion/order queues.
- Panel Plotly preparation/equality/layout/figure hooks preserving atomic buffers and detached layout ownership.
- Tab-header method/factory wrappers and trusted compilation, with CSP/deployment retirement gates.
- Accessibility DOM/ARIA reconciliation and framework-specific CSS, alongside application labels/theme policy.

Active implementation searches find no _OwnedBokeh/_LegacyOwnedBokeh dispatcher classes or fallback aliases, and displayed Param controls still use public select/tags rather than private _widgets retrieval or a widget factory. No new forced click, input retry, read-only frontend write, global throttling override, enlarged camera target/timeout or Plotly-promise drain is introduced by R166/R167. Test provider decorators and trusted evaluation are isolated diagnostics, not production patches. The Node provider's single-callback approximation is a testing limitation to correct, not evidence that native providers share those semantics.

The [deferred upstream register](viewer-upstream-retirement.md) remains the place for Panel PR possibilities. Fix these local ownership gaps first; preserve minimal reproductions and public parity tests for future private-hook retirement. No upstream submission is made.

## Source-qualified evidence and Actions

[Actions run 52632079042](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52632079042) completed successfully at exact head **379554d3a1b5b3513decca25b9f7df26513b54d4**. All twelve jobs pass, including the aggregate browser coverage gate. The retained Node 22 job log establishes 1,000 passed, zero failed/skipped. Both downloaded core artifacts independently establish:

- 2,749 Python tests per lane, zero failures/errors/skips.
- 67 executed notebooks per lane, exact Git cell contents, every nonempty code cell executed and no error outputs; optional browser packages absent from core.
- Source and isolated-wheel smoke pass both dimensions with one GUI publication; runtime versions equal the pinned stacks; all 35 Python/JS wheel assets and the 4,611-byte README equal exact Git source.

All eight browser shards are independently audited. Each passes 528 actual cases, for **4,224 audited executions**, zero failures/errors/skips and 4,224 closed/error-free frontend receipts. Retained backend logs are clean with acknowledged connections=0 shutdown. Embedded and independent coverage receipts agree with the exact source and actual JUnit node identities. Independent recomputation establishes disjoint/full coverage of all four lanes (1,056 cases each, 528/528 shards) and exactly matches the hosted aggregate summary. This qualifies the covered matrix at 379554d; the review counterexamples below it intentionally extend those histories.

Fresh local positive controls pass **43 focused Python tests per stack** and **1,000 JavaScript tests**. Review-only native counterexamples/comparisons pass **68 assertions per stack**: 16 size/publisher comparisons, 48 installation-generation comparisons and four real-frame observations, across both engines/dimensions. They assert the defects and predecessor comparisons intentionally; their green result is not application acceptance or committed regression coverage. Every final receipt is closed/error-free, with clean acknowledged backend shutdown. Core probes also reproduce R168 for both fields/dimensions/stacks; additive Node probes establish the six generation routes and inherited auxiliary gaps.

An initial review fixture expected all installations to make six registration calls. Interrupted current acquisitions correctly stop after the interrupted stage, giving four/five/six calls depending on stage. That expectation was corrected before the final clean 68-case runs; the initial 16 assertion failures per stack are fixture failures, not separate product findings. The earlier single-callback provider approximation was replaced with additive callback lists for predecessor ownership comparisons and checked against real noUi APIs. No product acceptance is inferred from those exploratory failures.

All temporary container app/test changes are restored/removed. The 146 selected committed runtime/test/course/CI source files match both containers again. Generated probes, JSON, XML, logs, traces and downloaded artifacts stay ignored under build/quality/r166-r167-review. No production fix is folded into this review.

## Rating and improvement priorities

**4.6/5**, revised from the implementation assessment's 4.7. Strong qualification and real adapter retirement remain valuable; the reproduced size-recovery and installation-generation regressions lower correctness/lifecycle confidence.

| Criterion | Rating / 5 | Principal limit |
| --- | ---: | --- |
| Correctness and interaction completeness | 4.5 | R168 visibly changes size after a failed-publication recovery; R169 loses replacement release receipts |
| Lifecycle and failure testing | 4.5 | Cross-generation ownership and auxiliary reconciliation are incomplete |
| Maintainability | 4.4 | Private boundaries remain; native provider fidelity and generation transitions need clearer contracts |
| Performance evidence | 4.6 | No new latency claim; observer scope, representative p95 and retained-memory budgets remain unqualified |
| Compatibility qualification | 4.8 | Both hosted core artifacts and full browser coverage pass; deployed-platform gates remain |

The mean rounds to 4.6. Address R168 first with durable failed-publication repair and cached-old-target regressions. Then address R169 with installation fencing and additive native-provider tests. Complete scheduler/observer ownership and combined failure reporting in R170/R171. Requalify the corrected source on both stacks and all affected native histories before restoring the 4.7 assessment.

Further improvement requires supported public release/disposal/readiness APIs and qualified private-hook retirement, measured quiet/active observer cost and representative end-to-end p95/retained memory budgets, and native Windows/macOS, spoken screen-reader and physical GPU checks. The older rare rapid-camera timeout remains unlocalized; green covered histories do not attribute or close it. Python disposal requests still do not provide cross-language physical-disposal acknowledgement. Repeating the current green matrix alone cannot establish those remaining gates.

## Subsequent remediation

R168–R171 are implemented in order in the [remediation plan](viewer-r168-r171-plan.md) and [qualification results](viewer-r168-r171-results.md). The findings and 4.6 assessment above describe the reviewed predecessor; the implementation results separately record corrected source, tests and the updated assessment. They do not replace this dated independent review.
