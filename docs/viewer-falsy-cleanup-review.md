# Review of falsy-value cleanup preservation

Reviewed exact **8147ad852142a02ace2d05347e7dbdfa2bf656e8**, implementation 9a458e9, against b2b3ab5 and the [plan](viewer-falsy-cleanup-plan.md). The [results](viewer-falsy-cleanup-results.md) retain source-qualified implementation evidence. This review changes documentation only.

## Findings and verdict

**No new correctness defect, regression or blocking test gap was found.** The previously reproduced falsy-primary replacement is fixed. There are zero new confirmed runtime or test-helper fixes from this review. No speculative helper redesign or expanded browser permutations are recommended.

The explicit failure-presence flag is the appropriate minimal design. It distinguishes a thrown undefined from the absence of a primary value without a sentinel collision, preserves identity and avoids wrapping or stringifying arbitrary thrown values. The test-only scope and unchanged production/package assets limit regression risk. Full exact-head hosted qualification remains pending and must not be inferred from local results.

## Caller and cleanup control flow

The actual nested-observation witness initializes `hasPrimary=false` separately from primary storage. Its catch records both the value and presence before rethrowing. Finally always passes both to the helper. Thus null, undefined, zero, false and empty string cannot be mistaken for successful work. All helper call sites were inspected; the controlled fallback test likewise supplies the flag explicitly. No old truthiness-based call remains.

The helper still attempts cancellation, disposal, each observer disconnect and each host removal through independent guarded closures. It checks primary presence only after every release attempt. With a primary, it throws exactly that value; without one, it aggregates secondary errors in their original order or returns normally if none occurred. A primary rethrow from finally replaces the active throw with the same value and identity, preserving the intended diagnostic. Resource errors do not prevent later releases. No production error handling changes.

A fresh 40-case isolated review matrix combines ten primary values, both presence-flag states and successful/failing cleanup. Values include Error, positive and negative zero, false, empty string, null, undefined, NaN, Symbol and an object. It also supplies a valid zero caller handle and falsy secondary errors. All cases preserve the exact primary when present, ignore stored primary values when absent, attempt all four stages, aggregate exact secondary values when appropriate and return normally when there is no error. These are review probes, not additional claimed shipped regressions.

## Regression quality and sensitivity

The seven shipped fast regressions compile the actual helper literal from the browser test module. They do not duplicate its implementation or import browser extras. Their explicit `thrown` flag matters for thrown undefined: comparing an uninitialized caught variable alone could falsely pass. Object.is preserves NaN equality and object identity; the separate review probe also checks signed zero. Every scalar case deliberately fails disposal and requires observer/host release to continue.

The isolated sensitivity control restores `if(primary)` in a copy. Healthy source preserves all seven values; truthiness preserves only the Error case, rejecting the six scalar regressions. That establishes sensitivity to the exact previous defect rather than just testing a freshly written alternate implementation.

Extracting the literal with a regex couples the Node tests to its declared Python raw-string spelling. A future harmless literal-format refactor may require updating extraction. This is bounded test instrumentation, not a package import hack or reason to introduce a general test loader now. Test labels are distinct and the reused Error object is not mutated.

The native fallback cases retain no-primary and Error histories and add one representative zero-valued primary, avoiding a sevenfold browser matrix. Their own hasPrimary boolean is independent of the primary value, and Object.is checks the result before JSON serialization. No raw undefined/NaN/Symbol serialization is required. The no-primary history still verifies AggregateError contents, so preserving arbitrary primaries has not silently removed secondary-error reporting.

Existing native resource checks remain intact: independent caller cancellation, both observer attempts and host removals, zero connected hosts, then immediate takeRecords after mutating detached shadow roots. No intervening await can drain those new records and manufacture physical-disconnection acceptance. Cleanup snapshots precede fallback release. This change does not weaken the exact nested-provider boundary ledger or the live Height control check.

The companion uses packet.primary as a boolean presence field, not as the thrown numeric value. Consequently zero-primary packets must enter the preserved-primary branch rather than the no-primary branch. The external receipt audit establishes that none/error/zero packets are present before notebook execution. The notebook inspector is deliberately not a replacement for source/frontend/JUnit provenance checks. Existing Python metadata, stable cell IDs and cleared outputs are retained.

## Plan comparison

| Planned item | Review outcome |
| --- | --- |
| Explicit presence flag in helper and actual catch boundary | Met; every call site passes it and the value independently. |
| Seven fast primary-value regressions with secondary failure | Met; exact thrown/value assertions and sensitive truthiness control. |
| Representative zero native case alongside Error/no-primary | Met; all prior resource and aggregation assertions retained. |
| Both-stack affected notebook/browser validation and provenance | Met within recorded local scope; no full new-source hosted claim. |
| Preserve runtime, dependencies, APIs and adapter retirements | Met; relevant diff is empty. |
| Check preceding run and publish requested batch | Met; preceding run was superseded under branch concurrency and the final-source run is distinct. |

## Fresh verification and Actions

Fresh review checks pass all **1,075 shipped JavaScript tests** on local Node 25.2.1, including 121 slider-controller tests. Both pinned core environments pass **171 browser-configuration tests** without failures/skips (23 minimum and 10 current dependency warnings). The 40-case review matrix passes and the truthiness sensitivity control remains discriminating.

All 148 selected runtime/test/course/packaging/CI files match exact reviewed Git and both verified containers after normalized text comparison. Runtime, packaging and CI compare unchanged with b2b3ab5. No browser interaction, all-notebook execution or performance run is claimed as fresh review work; the previous per-stack 20 native cases, 260 integration tests, 70 metadata checks and executed 20-packet companion retain their implementation source labels. Production did not change, so repeating the identical full local runtime/package matrix would add no relevant evidence.

[Actions 52862746298](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52862746298) targets exact 8147ad8. At this checkpoint hosted Node 22 has succeeded; both core jobs and all eight browser shards are still in progress, with no failed completed job. Aggregate browser coverage awaits those jobs. Final hosted acceptance and its artifact audit remain open.

[Actions 52861497241](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52861497241), b2b3ab5, is completed with conclusion **cancelled**, superseded by publication of the requested follow-up under branch concurrency. It is neither a code failure nor passing qualification. The explicitly completed older f952ca0 run remains the independently audited predecessor; it does not qualify revised tests by itself.

Keep this documentation-only review local until the active workflow finishes or another requested implementation batch is ready. This avoids launching a redundant matrix and cancelling useful qualification. No approval is needed for that publication scheduling choice.

## Hacks, retirement and limits

No new private Panel override, global scheduler policy, magic timeout, retried gesture or production exception suppression was introduced. Trusted helper compilation and controlled providers remain scoped test instrumentation. The explicit flag is ordinary error-state representation, not an upstream bug workaround. The earlier removed decorated-test coupling and class-wide CSS interception remain absent from the affected probe.

Private owner/view/shadow/noUi traversal, camera/viewport, tab and Plotly integrations remain existing maintenance debt in the [retirement register](viewer-upstream-retirement.md). Earlier retired adapters remain retired. No new Panel, Plotly or HoloViews defect is established and no upstream submission is prepared. Supported public replacements still need equivalent ownership/camera/teardown behavior before retirement.

## Rating and updated work estimate

**4.7/5 overall**, unchanged. Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.7, performance evidence 4.6 and compatibility qualification 4.7 average to 4.72. This is an engineering assessment, not release certification. Fixing the small helper diagnostic gap restores its intended contract; it does not establish a performance improvement or native-platform acceptance.

The falsy-value follow-up is complete: remove the previous 15–30-minute helper task from the active queue. There are **zero confirmed remaining correctness fixes from this review**. Exact-head hosted completion/artifact audit is still required. Do not start another speculative lifecycle/test-helper remediation cycle merely to increase the rating.

The next substantive work remains representative update/observer p50/p95 and retained-memory budgets (45–90 focused Codex minutes), one bounded measured optimization if justified (1–3 hours), and the retained camera timeout investigation (60-minute cap). Allow roughly **3–6 focused local Codex hours**, plus CI or newly discovered defects. Avoid competing heavy work during matched benchmarks. This estimate excludes an unknown number of upstream/API and deployed-platform dependencies and is not a guaranteed release deadline or billing estimate.

Native Windows/macOS controls, spoken screen readers, physical GPU lifecycle and public adapter availability remain external gates without a reliable local Codex completion estimate. Exact-head CI qualification, representative performance/memory evidence and supported integration/platform verification are the useful path toward 4.8–5.0. More falsy-value permutations alone would not meaningfully improve that rating.


## Completed Actions follow-up

The [implementation results](viewer-falsy-cleanup-results.md#completed-hosted-qualification-and-review-publication) now record all 12 jobs successful at exact 8147ad8, with independent audits of both core stacks, 69 notebooks per stack, all 4,536 browser executions and aggregate coverage. No failure required a fix. The pending checkpoint and local-publication deferral above are historical; publish review commit 20d7400 with the qualification documentation. Overall rating remains 4.7/5, with compatibility confidence improved. Production and test inputs are unchanged by this follow-up.
