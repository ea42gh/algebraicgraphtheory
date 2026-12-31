# Review of falsy-value cleanup preservation

## Review of results-only CI skip at 9a2f0e2

Reviewed exact **9a2f0e22dde1ed3ee8ae236b9a75ed16cadeaf83**, the falsy-value fix and qualification results, against the [plan](viewer-falsy-cleanup-plan.md). The latest three full runs are complete and successful: 52874993636 at 6339bbc, 52869366845 at c9ce6ba, and 52862746298 at 8147ad8. The skipped documentation head has **zero check runs**, not a new successful check set. No Actions run is currently pending on the reviewed branch.

**No new cleanup defect, regression or runtime hack was found.** The explicit presence flag, catch boundary and exact-value rethrow meet the plan. All seven scalar regressions remain sensitive to the preceding truthiness bug; the native zero case retains Error/no-primary behavior, complete resource attempts and actual observer-disconnection assertions. The controlled helper compilation and source-literal extraction remain test instrumentation. No private framework override, API change, global policy patch, retried input or production exception suppression was introduced.

### Assessment of the skip decision

The single skip was reasonable as a **bounded publication exception**, with these independently checked conditions:

| Condition | Observed evidence |
| --- | --- |
| Fully successful implementation qualification first | Run 52874993636 completed all 12 jobs at 6339bbc, run_attempt=1. |
| Inert publication delta | `git diff 6339bbc 9a2f0e2` changes only docs/viewer-falsy-cleanup-results.md: 13 added lines. |
| Tested inputs unchanged | All 148 selected implementation/test/course/package/CI inputs match qualified Git, the worktree and both verified containers. Full tracked-tree comparison additionally shows no other file changed. |
| Results tied to the actual tested commit | Results explicitly name 6339bbc and do not claim a separate run for 9a2f0e2. |
| No merge operation bypassed | No open PR exists on this branch. API reports main and the feature branch unprotected and returns no repository rulesets; no settings or permissions were modified. |

GitHub explicitly supports [commit-message skip directives](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs). It also warns that skipped workflows can leave required PR checks pending and block merging. Consequently this choice does **not** make the documentation head green, transfer the parent's statuses, or establish that a future protected merge can proceed. Before a merge that requires head checks, produce the required unskipped run on the intended head. Repository governance remains an owner decision; the current unprotected mirror settings are observations, not a recommendation to remove protection.

The completed qualification was not skipped: every planned implementation check ran and passed before the results-only skip. The skip changed commit-trigger behavior for this publication, while the workflow definition and tested code/configuration remained unchanged. This distinction matters more than calling the choice either an optimization or a hack.

Do not extend this exception to changed runtime, tests, notebooks, dependencies, packaging, README/package description, CI configuration, unresolved failures or unverified inputs. Documentation changes containing executable/build inputs also require their relevant checks. Manually skipping reports can be justified here, but it should not become an unchecked default merely because a path starts with docs/.

For frequent report-only publications, an always-reporting lightweight CI path would be preferable: classify the change, check relevant documentation, run the full matrix for tested-input changes, and provide an explicit aggregate status for the head. This avoids dependence on manual skip discipline and preserves useful merge signals. It is optional CI-process work, not a fix required to validate the current implementation. No workflow/protection setting is changed by this review.

### Qualification and regression audit

The completed artifacts still support **2,775 Python tests and 69 exact-source executed notebooks per stack**, correct pins/core isolation and source/wheel smoke checks. Browser evidence comprises **4,536 cases** across eight 567-case shards, with full JUnit IDs equal to frontend and exact-source selected/passed coverage IDs; clean frontends, lifecycle logs and aggregate coverage remain verified. The published counts belong to 6339bbc, not to the skipped head.

Fresh review checks pass all **1,075 JavaScript tests**, the **40-case isolated cleanup matrix**, the truthiness sensitivity control, and **171 browser-configuration tests on each pinned core stack** (10 current and 23 minimum existing dependency warnings). Healthy cleanup preserves all seven shipped primary values; isolated truthiness preserves only the Error case. The matrix also verifies signed zero, Symbol/object identity, both flag states, successful cleanup, zero caller handles and falsy secondary errors. No new browser interaction or full-runtime execution is relabelled as fresh review work.

Plan comparison: explicit primary presence, all seven fast regressions, representative native zero, both-stack notebook/browser verification, source/cleanup provenance and publication are complete. No required planned test was omitted by the later publication skip. Existing private viewer integrations remain retirement debt; no new Panel, Plotly or HoloViews defect is established and no upstream submission is prepared.

### Rating and work estimate

**4.7/5 overall**, unchanged (correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.7, performance evidence 4.6, compatibility qualification 4.8; mean 4.74). The skip was transparent and scope-checked, but it supplies no new head CI status or performance/platform evidence. It does not justify a higher score. No code correctness or cleanup fix is outstanding from this review.

Remaining substantive local work is unchanged: representative update/observer p50/p95 and retained-memory budgets (45–90 focused Codex minutes), one bounded measured optimization if justified (1–3 hours), and the retained camera timeout investigation (60-minute cap): **3–6 focused local hours**, plus CI/discovered failures. Optional automation replacing manual report skips adds **45–90 minutes plus CI qualification**; if chosen, allow roughly **4–8 hours combined**. This optional process work is not a new mandatory runtime remediation queue.

Native Windows/macOS controls, spoken screen readers, physical GPU lifecycle and public adapter availability remain external gates without a reliable local Codex completion estimate. These budgets are neither billing estimates nor a guaranteed release deadline. More cleanup permutations or repeated unchanged full matrices would not address the remaining rating limits.

## Earlier qualification review

## Current qualification review

Reviewed exact **c9ce6ba977f8f47102885031617f54cb3e9301fb**, against the fully qualified 8147ad8 source and the [falsy-cleanup plan](viewer-falsy-cleanup-plan.md). The detailed implementation analysis below remains applicable: this intervening range changes documentation only. This update changes no production, tests, notebooks, dependencies or CI.

**No new defect, regression, blocking coverage gap or runtime hack was found.** The explicit hasPrimary flag remains independent of the thrown value at every call site. The catch boundary correctly records thrown undefined, and the helper still attempts every release before choosing exact primary rethrow or secondary aggregation. The seven scalar regressions use an explicit thrown flag and Object.is, avoiding false acceptance for undefined or NaN. Native Error/no-primary/zero histories and notebook boolean-presence checks retain the same contract.

The completed qualification claims withstand a further evidence audit:

| Claim | Rechecked evidence |
| --- | --- |
| Both dependency stacks | 2,775 Python tests per stack, zero failures/errors/skips; correct Python and dependency pins. |
| Notebook execution | 69 notebooks per stack; exact source cells, every nonempty code cell executed, no error output. All executed language-version metadata agrees with 3.12.16 or 3.15.3 as appropriate. |
| Package/import scope | Source/wheel 2D and 3D smoke agreement, publications [1, 1], 35 runtime assets and 4,611-byte README equal exact qualified Git; core environment lacks browser extras. |
| Browser execution | All 4,536 full JUnit node IDs equal the corresponding frontend IDs and exact-source selected/passed coverage IDs, not merely matching case counts or name suffixes. |
| Browser cleanup/coverage | Eight shards of 567 cases, 4,536 closed/error-free frontends, 16 clean lifecycle logs; complete disjoint source-qualified coverage and matching hosted aggregate summary. |
| Source continuity | All 148 selected implementation/test/course/package/CI inputs match qualified Git, current Git, worktree and both containers; 8147ad8 to c9ce6ba differs only in documentation. |

This review reran all **1,075 JavaScript tests**, the **40-case isolated cleanup matrix**, the truthiness sensitivity control and **171 browser-configuration tests on each pinned core stack**. Everything passes. Minimum reports 23 existing dependency warnings and current 10. Healthy helper preserves all seven shipped primary values while the isolated truthiness version preserves only the Error case. The matrix additionally covers signed zero, Symbol/object identity, both presence-flag states, successful cleanup, zero caller handles and falsy secondary errors. These isolated controls remain ignored review evidence, not newly claimed shipped acceptance cases.

No new browser interaction or full runtime execution is relabelled as fresh: the completed hosted artifact audit qualifies 8147ad8, whose relevant inputs are identical to the documentation follow-up.

[Actions 52869366845](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52869366845) targets c9ce6ba and has now **completed successfully: all 12 jobs passed**. Both core artifacts, all 4,536 browser executions, complete exact-source coverage, clean lifecycle logs and the hosted 1,075-test JavaScript log pass independent audit. See the [follow-up qualification](viewer-falsy-cleanup-results.md#documentation-follow-up-qualification). No code fix was needed. Publish local review b319b72 with the qualification documentation. The earlier completed 8147ad8 run remains separately labelled evidence; the b2b3ab5 cancellation remains supersession.

Plan comparison: explicit failure presence, seven fast regressions, representative native zero, both-stack notebook/browser verification, provenance audit and publication are all complete for the implementation. The fresh documentation-head run and artifact audit are complete; no correctness remediation queue is reopened. The earlier detailed pending checkpoints below are historical and are superseded by this section and the [completed qualification results](viewer-falsy-cleanup-results.md#completed-hosted-qualification-and-review-publication).

No new private Panel override, global policy change, forced input, retry, timeout increase or production exception suppression was introduced. Trusted test-helper compilation, source-literal extraction and controlled providers remain bounded test instrumentation. The previously removed CSS decorated-test coupling/class-wide interception remain retired. Existing owner/view/shadow/noUi, camera, tab and Plotly integrations remain tracked private-API debt. No new Panel, Plotly or HoloViews defect is established, and no upstream submission is prepared.

**Rating: 4.7/5 overall.** Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.7, performance evidence 4.6 and compatibility qualification 4.8 average to 4.74. Completed hosted evidence supports the stronger compatibility confidence already recorded; repeating an audit does not justify another score increase. Representative latency/memory budgets, private integrations and native-platform/AT/GPU verification remain the meaningful limits.

**Work estimate:** zero confirmed correctness fixes remain from this review; the falsy-helper task is complete. Next useful work is matched update/observer p50/p95 and retained-memory budgets (45–90 focused Codex minutes), one bounded measured optimization if justified (1–3 hours), and the retained camera timeout investigation (60-minute cap): approximately **3–6 focused local hours**, plus CI and discovered failures. This excludes unbounded upstream/API and deployed-platform dependencies and is not a release date or billing estimate. Further speculative cleanup permutations are not recommended. Native Windows/macOS controls, spoken screen readers and physical GPU behavior still require external access and verification.

## Earlier implementation review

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
