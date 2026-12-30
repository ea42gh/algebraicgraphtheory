# Independent review of R168–R171

Reviewed source: **86ecdd8f0f438aa72e912c2684afa4e61c41c9f0**, whose runtime/test/course source is 56b866e. This review changes documentation only. Compare the [ordered plan](viewer-r168-r171-plan.md), [implementation evidence](viewer-r168-r171-results.md), and [retirement register](viewer-upstream-retirement.md). Findings below distinguish controlled provider-contract edge cases from ordinary native browser regressions.

## Findings

No high- or medium-severity user-facing regression was confirmed in the reviewed changes. Failed-publication recovery and the principal callback/observer fixes survive the review checks. Two low-priority scheduler boundary issues remain.

### R172 — low: cancellation has no in-flight reentry guard

`slider_commits.js:81` prepares retirement but calls cancelAnimationFrame while the same ticket remains reachable and has no cancelling/releasing guard. A wrapped cancellation provider that synchronously reenters state.reconcile therefore cancels the same ticket recursively. Callback release and observer disconnection have their own in-flight guards; cancellation is the inconsistent resource stage.

A bounded review provider reenters on every cancellation and throws on its fourth entry. Both before- and after-effect histories reach four attempts on the same ticket. The error is reported; restoring the provider and disposing succeeds. This also reproduces with actual browser frame handles on Chromium/WebKit, 2D/3D, and both dependency stacks. Independent caller frames and normal GUI size input still work after repair.

Native cancelAnimationFrame does not ordinarily synchronously call application reconciliation. This is a confirmed gap under the bridge's wrapped/reentrant provider testing model, not an observed spontaneous browser failure or upstream defect. Prioritize below normal interaction failures. Add a ticket-specific cancellation-in-flight guard, retain unfinished ownership on failure, and cover reentrant reconcile, dispose and notification before/after effect. Preserve the existing dequeued-old/new-ticket test; a global busy return could lose the newer ticket.

### R173 — low: the scheduler acquisition failure contract is implicit

`slider_commits.js:192` clears the ticket if requestAnimationFrame throws. If a custom wrapper queues the callback and then throws without returning its handle, the queued callback survives while lifecycle.complete at line 214 can report true after disposal. The callback remains logically inert: it cannot reconcile or emit a commit because its ticket no longer matches. The review probe observes one queued callback, complete=true and zero commits; delivering that callback remains harmless.

This wrapper behavior exceeds the usual native scheduler contract. The implementation and evidence should specify that request acquisition either returns its cancellation handle or fails without queuing work. Under that contract the native implementation is sound. If effect-then-throw acquisition is intended to be supported, retain an uncertain retired ticket until its callback settles and distinguish logical retirement from physical completion. A missing opaque handle cannot be physically cancelled by guessing. Resolve the contract before adding more bookkeeping; add a focused sensitivity test for the chosen guarantee. The current native close/frame tests do not establish this broader guarantee.

## Plan comparison and ownership audit

| Step | Review conclusion | Detail |
| --- | --- | --- |
| R168 | Meets planned functional scope | Publication failure restores the obligation; axis deduplication checks successful cache, actual retained layout and public pane dimensions. Snapshots and source-specific widget projection guards survive. Repeated cached-target receipts repair instead of silently acknowledging stale geometry. |
| R169 | Meets scope with a justified simpler design | One live installation is reused; terminal replacement waits for setup/reconciliation/release completion. Generation namespaces separate late old release from the next installation. Additive callback lists make the provider fixture materially more faithful. |
| R170 | Main native defect fixed; boundary clarification remains | Explicit reconciliation cancels its own queued ticket; scheduled callbacks consume only their ticket; late/dequeued old callbacks cannot consume a new handle. R172/R173 extend the reentry/failure contract beyond covered native cases. |
| R171 | Meets covered observer/callback scope | Attempted roots are distinct from confirmed roots. Logical callback removal precedes observer effects. Independent cleanup stages report all errors and retain retry ownership. Serial inventories prevent old reentrant passes confirming stale roots; late observations after close are disconnected. |

Callback acquisition claims its namespace before registration, remains inactive until all stages commit, and releases only its own namespace. Retirement precedes release; acquiring/releasing guards preserve late effects without enabling stale callbacks. Independent callers survive. A proposed stale replacement acquisition after API-release reentry was explicitly probed and disproved: the serial guard skips the stale acquisition and schedules one latest reconciliation.

Observer reconciliation inventories before provider effects. Incomplete discovery preserves unvisited bindings; confirmed/pending roots remain owned until disconnection succeeds. observe/disconnect before/after-effect faults, close during observation, nested inventory changes and independent API/observer/scheduler errors are covered. Failed providers require explicit repair; no automatic recovery guarantee is inferred. Python close requests still do not implement a cross-language physical-disposal acknowledgement protocol. The tests' explicit retained-native-owner repair is accurately limited in the implementation report.

The publication owner remains singular. R168 does not add a competing numeric/native update owner, reconstruct the figure for size changes or mutate caller subscription policy. The R166 browser readiness change waits for the requested native layout before sampling; it does not retry the gesture, force state or increase a timeout. No new dependency floor, public API break, skipped regression, transport patch or swallowed projection error was found in R168–R171.

## Hacks and maintenance boundaries

The new ownership code is application lifecycle machinery, rather than a workaround for an established Panel/Plotly defect. Its principal maintenance cost is state complexity: busy/ready/closing/retired phases, binding sets, root sets, reconciliation serials and frame tickets must remain mutually consistent. Keep a compact invariant/transition table next to the bridge and small deterministic tests; avoid expanding it into a generic resource framework without a measured need.

Active framework-specific boundaries remain:

- Private view traversal and shadow/noUi inspection, plus Python widget model identities, in the release bridge.
- Private viewport methods and promise ordering, with camera capture/inertia ownership.
- Tab-header wrappers and trusted factory compilation, including CSP qualification.
- NaN/dtype-aware Plotly source equality and figure layout/copy/hook handling.
- Private model, watcher and Param binding teardown.
- LiteralInput/null conversion compatibility overrides.
- Application ARIA/keyboard/theme repair code where upstream widgets do not yet provide parity.

These are isolated and tested, but remain adapter debt. Retired raw Bokeh size-dispatch subclasses, weak dispatch indexes, displayed-widget private lookup, redundant extraction copy, and transport/GridBox patches remain deleted. No new global framework monkeypatch or per-browser timeout is introduced by this work. Deferred Panel candidates remain saved; this review authorizes no upstream submission. No new actionable Plotly or HoloViews defect is established, and HoloViews is not the active renderer.

## Review evidence and hosted status

Fresh review checks pass all **1,045 shipped JavaScript tests** and **40 R166/R168 Python tests per stack**, with no failures/errors/skips. Four review-only Node characterizations cover the positive stale-inventory control, two cancellation reentry histories, and the request-contract counterexample. Eight native characterization cases per stack reproduce only the controlled cancellation-provider behavior and verify healthy caller/GUI recovery, with closed/error-free frontends and clean acknowledged connections=0 backend shutdown. These green characterizations intentionally assert the edge cases; they are not new product acceptance regressions or evidence that the gaps are fixed.

Temporary native review tests are removed from both containers. All 147 selected committed runtime/test/course/CI files match both containers again. Generated probes, JSON, XML and logs remain ignored under build/quality/r168-r171-review. The previous exact-source 2,773 Python tests, 68 executed notebooks, 152 affected native cases per stack and source/isolated-wheel checks remain relevant baseline evidence; they were not relabelled as fresh full review executions.

[Follow-up Actions 52774653679](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52774653679) targets exact 86ecdd8. The completed Node 22 job log independently confirms 1,045 passed, zero failed/skipped. At the latest recorded check, both core jobs and all eight browser shards are still running, with no failed job reported; the aggregate browser-coverage job awaits its dependencies. No final hosted acceptance or artifact audit is claimed while those jobs are incomplete. The predecessor green run is separate evidence.

## Rating

**4.7/5**, unchanged from the implementation assessment. The reproduced application defects from the preceding review are fixed; the remaining new issues are low-priority scheduler-contract robustness rather than ordinary native regressions.

| Criterion | Stars / 5 | Principal remaining limit |
| --- | ---: | --- |
| Correctness and interaction completeness | 4.8 | No ordinary new regression confirmed; older rare rapid-camera timeout remains unlocalized |
| Lifecycle and failure handling | 4.7 | R172/R173 contract boundaries and absence of native physical acknowledgement |
| Maintainability | 4.5 | Stateful private adapters remain; simplify and document invariants before adding more fault permutations |
| Performance evidence | 4.6 | Structural subscription reuse is proven; representative p95/retained memory and observer cost need budgets |
| Compatibility qualification | 4.7 | Both local endpoints pass; exact-head hosted matrix and deployed-platform checks remain separate gates |

The mean rounds to 4.7. A 5/5 claim would require clear supported contracts, maintainable public integration paths and representative performance/platform evidence; repeating the same synthetic green matrix cannot supply those requirements.

## Remaining work estimate

This is an engineering estimate, not a quoted schedule. It assumes one engineer familiar with the code, working pinned environments, and access to required platforms. Human work and machine CI time are distinct; external upstream release wait is excluded.

| Work package | Remaining code/engineering scope | Estimated effort |
| --- | --- | --- |
| Immediate boundary closure | R172 ticket cancellation guard and sensitive tests; choose/document R173 acquisition contract and its test; both-stack notebook/browser verification | **1–2 engineer days** |
| Maintainability | Lifecycle transition/invariant table; reduce duplicated phase state where proven safe; review test-provider fidelity and keep application/native contracts explicit | **1–2 days** |
| Performance/memory | Matched before/after observer/update profiling; representative p50/p95 and retained-memory budgets; optimize only measured dominant work | **2–4 days** |
| Camera reliability | Reproduce and localize the older intermittent rapid-camera timeout, retaining diagnostics and native witnesses | **1–3 days of investigation**, with any resulting fix estimated after reproduction |
| Qualification | Complete/audit exact-head CI; native Windows/macOS controls, spoken AT and physical GPU lifecycle with available equipment | **1–3 days**, plus access/CI waits; findings may add code work |
| Public adapter retirement | Framework-only reproducers, public replacements, removal and parity qualification across the active adapter families | **2–6 engineer weeks** as a separate program, plus unpredictable upstream agreement/release waits |

For the immediate local code closure and targeted verification, budget **1–2 days**. A focused stabilization pass through the first four packages is approximately **5–11 engineer days** (roughly 1–2 working weeks), with the camera investigation capped and re-estimated if a new cause is found. There is one confirmed small reentry fix and one contract decision, followed by three broader improvement workstreams; there is no evidence for another large queue of user-visible bugs. Private-adapter retirement and deployed-platform release qualification are separate, larger commitments. Counts may grow if measured investigation reveals real defects; no finite review can promise zero remaining bugs.

Recommended order: close the two bounded scheduler findings; freeze the provider contract; finish the exact-head CI audit; measure representative performance/memory and investigate the retained camera timeout; then qualify deployed platforms and retire private adapters only when public parity exists. Keep the saved upstream PR possibilities for later consideration as requested.


## Subsequent R172–R173 remediation

The two low-priority findings are addressed in order by [the R172–R173 plan](viewer-r172-r173-plan.md) and [qualification results](viewer-r172-r173-results.md). R172 fences cancellation on its exact ticket. R173 chooses and documents the native scheduler contract, retaining bounded logical safety rather than claiming physical completion for unsupported effect-then-throw wrappers. The review findings and rating above remain dated evidence for 86ecdd8.
