# Falsy primary cleanup results

Implementation and local qualification are complete. Follow the [plan](viewer-falsy-cleanup-plan.md) and [review](viewer-test-maintenance-review.md). Changes are confined to tests, the existing notebook and documentation. Production, packaging, dependency floors, public APIs and private adapters are unchanged.

## Implementation and regression sensitivity

The observation test helper takes an explicit `hasPrimary` flag. Its caller records the flag in catch independently of the caught value and passes both into finally. Cleanup attempts every resource before rethrowing the original value whenever that flag is true. When no primary exists, secondary errors retain the existing AggregateError behavior. Neither null nor undefined serves as the failure-presence sentinel.

Seven fast regressions in the existing slider JavaScript suite preserve Error, zero, false, empty string, null, undefined and NaN while secondary disposal fails. They verify an exception was actually thrown, use Object.is for exact value/identity comparison and require subsequent observer/host release. An isolated control restores the preceding truthiness condition: healthy source preserves all seven values, the old condition preserves only the Error case. This is negative sensitivity evidence, not an accepted alternate implementation.

The existing native fallback regression now has no-primary, Error and zero-primary histories. A separate boolean controls the presence of the primary in the test as well as in the helper. Error aggregation, exact release attempts, caller cancellation, detached hosts and actual observer disconnection remain asserted. The zero case requires Object.is equality, preventing a truthiness-based acceptance bug. Native observation-boundary cases also verify the updated actual catch/finally call site and normal live Height input. No input retry, timeout change or production policy is introduced.

The existing cleared companion retains its boolean presence/identity packet checks and includes Markdown explaining falsy values. Fresh packets include all three primary kinds. There is no new notebook, import-path workaround or framework.

## Fresh verification

| Check | Minimum | Current |
| --- | --- | --- |
| Root integration | 260 passed | 260 passed |
| Notebook/template metadata | 70 valid | 70 valid |
| Chromium/WebKit, 2D/3D observation and cleanup cases | 20 passed | 20 passed |
| Actual core-kernel companion execution | 20 fresh packets | 20 fresh packets |

Pinned stacks remain Python 3.12.16/Panel 1.11.0/Param 2.1.0/Plotly 5.24.0 and Python 3.15.3/Panel 1.12.0/Param 2.6.0/Plotly 7.3.0, Bokeh 3.10.2 on both. Core kernels have no browser extras. Root tests report 33 minimum/20 current existing dependency warnings. Native tests report the existing class-fixture deprecation warning. No failures, errors or skips occur.

All **1,075 shipped JavaScript tests** pass locally on Node 25.2.1, including 121 slider-controller tests and the seven new primary-value cases. Both browser selections have 20 closed/error-free frontend receipts and one clean server lifecycle log with acknowledged zero connections. Audit matches actual JUnit IDs, frontend identities and native packet filename hashes. Notebook inspection uses eight observation-boundary and twelve cleanup packets per stack, with the three primary kinds present. Committed outputs are cleared and Python kernel metadata/cell IDs are retained.

All 148 selected runtime/test/course/packaging/CI files match the worktree and both containers after normalized text comparison. Exact committed-source qualification is recorded below. Generated controls, traces, JUnit, receipts and executed notebooks remain ignored under `build/quality/falsy-cleanup` and corresponding container paths. Full new-source library/package and all-notebook hosted execution is a separate gate; no unchanged-runtime predecessor evidence is relabelled as a fresh full run.

## Hosted checkpoint and publication policy

[Actions 52861497241](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52861497241), exact b2b3ab5, is still in progress at the publication checkpoint. Node 22 passed; both core jobs and all eight browser shards remain active, with no failed completed job. No final conclusion or artifact acceptance is claimed. The completed f952ca0 predecessor remains independently qualified in the earlier results.

The user requested commit and push of this verified follow-up. If b2b3ab5 remains active, publication will supersede that old-source run under the existing branch concurrency rule. This deliberately replaces the earlier documentation-only deferral: do not wait indefinitely for redundant old-source qualification. Record cancellation as supersession, never success or a code failure. The new exact-head hosted matrix must qualify the final source and remains pending after push. Production and packaging are identical across these revisions.

## Assessment

**4.7/5 overall**, unchanged after rounding. Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.7, performance evidence 4.6 and compatibility qualification 4.7 average to 4.72. The reproduced test-helper diagnostic gap is closed. No new runtime hack or upstream defect is established, and no upstream submission is made. Existing private integration debt stays in the retirement register.

There are zero remaining confirmed runtime fixes or test-helper fixes from this review. The next useful work is representative update/observer p50/p95 and retained-memory budgets, one measured optimization if justified, and the capped camera-timeout investigation: roughly 3–6 focused local Codex hours, plus hosted CI or discovered failures. Native Windows/macOS controls, spoken screen readers, physical GPU lifecycle and public adapter replacements remain external gates. Linux software-rendered browser evidence does not establish those outcomes. These are planning budgets, not a release date or billing estimate.


## Exact committed source

Implementation/test/notebook source is **9a458e9d92a7f8aefdcb28093c6fb430a45ee299**. All 148 selected files match exact committed Git and both verified containers after normalized text comparison; the notebook is output-cleared and runtime/package/CI are unchanged from b2b3ab5. The following qualification commit changes this documentation only. Publish the pending review, implementation and qualification as one batch to canonical GitLab and synchronize the native GitHub mirror. Final-source hosted qualification remains pending.


## Completed hosted qualification and review publication

[Actions 52862746298](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52862746298), exact **8147ad852142a02ace2d05347e7dbdfa2bf656e8**, is complete with **all 12 jobs successful**. No failures required a code fix, rerun, skip, timeout adjustment or test relaxation.

Downloaded artifacts were audited independently:

| Qualification | Minimum | Current |
| --- | --- | --- |
| Python suite | 2,775 passed | 2,775 passed |
| Exact-source notebook executions | 69 | 69 |
| Chromium browser cases | 1,134 passed | 1,134 passed |
| WebKit browser cases | 1,134 passed | 1,134 passed |
| Source/wheel 2D and 3D smoke/import checks | Passed | Passed |

Both Python reports have zero failures/errors/skips. Notebook audits require exact original cells, every nonempty code cell executed and no error output. Both core environments use their expected Python/dependency pins and have no browser extras. Source/wheel smoke checks agree on versions and publication counts [1, 1]; all 35 packaged runtime assets and the 4,611-byte README match exact reviewed Git on both stacks.

All eight browser shards pass 567 cases each: **4,536 total**, zero failures/errors/skips. All 4,536 frontend receipts match actual JUnit identities and are closed/error-free; all 16 retained lifecycle logs are clean. The repository's exact-source coverage validator accepts all eight receipts, and its output matches the hosted aggregate summary. The hosted Node 22 log independently confirms **1,075 passed**, zero failures/skips. This completes qualification of the falsy-value cleanup source, including its preceding CSS/observation changes.

The local review commit **20d7400** and this qualification commit change documentation only. All 148 selected runtime/test/course/packaging/CI inputs match the reviewed Git, current worktree and previously verified containers. Publish both commits together to canonical GitLab, then synchronize the native GitHub mirror. Any new Actions run triggered by the documentation push is separate from the completed exact-source evidence above; do not relabel it as already completed.

Reassessment: **4.7/5 overall**. Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.7, performance evidence 4.6 and compatibility qualification 4.8 average to 4.74. Completed hosted qualification raises compatibility confidence from 4.7 to 4.8; the rounded overall score remains 4.7. Representative latency/memory budgets, existing private integrations and native-platform/AT/GPU verification still limit release confidence. There are zero confirmed correctness fixes remaining from this review; the next useful substantive work is the previously bounded profiling and camera investigation. Generated qualification evidence remains ignored under `build/quality/falsy-cleanup-hosted`.


## Documentation follow-up qualification

[Actions 52869366845](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52869366845), exact **c9ce6ba977f8f47102885031617f54cb3e9301fb**, is complete: **all 12 jobs succeeded**. No failure required a fix, retry, skip, timeout adjustment or test relaxation.

Fresh hosted artifacts independently confirm **2,775 Python tests and 69 exact-source notebook executions per dependency stack**, with zero failures/errors/skips, correct pins and no browser extras in the core environments. Source/wheel 2D and 3D smoke/import checks pass with publications [1, 1]; all 35 runtime assets and the 4,611-byte README equal exact c9ce6ba Git on both stacks.

Both Chromium and WebKit pass 1,134 cases per stack: **2,268 per stack, 4,536 total**. All eight shards pass 567 cases each. Full JUnit IDs agree with frontend and source-qualified selected/passed coverage IDs; all 4,536 frontends are closed/error-free and all 16 lifecycle logs are clean. The exact-source coverage validator agrees with the hosted aggregate summary. The hosted Node 22 log confirms **1,075 passed**, zero failed/skipped. These are fresh results for c9ce6ba, separate from the preceding qualified 8147ad8 run.

The local review commit **b319b72** and this qualification update change documentation only; all 148 selected implementation/test/course/package/CI inputs remain identical to the qualified source. Publish both to canonical GitLab and synchronize the native GitHub mirror. Any workflow triggered by this documentation publication remains a separate run, not already completed qualification. Generated evidence stays ignored under `build/quality/falsy-review-followup`.

**Rating remains 4.7/5** (category mean 4.74). This run confirms the preceding assessment without a new implementation improvement. There are zero confirmed correctness fixes from the review. The remaining substantive local work is measured performance/memory evidence, a justified optimization and the bounded camera investigation (3–6 focused Codex hours, plus CI/discovered failures). Private integration and native-platform/AT/GPU gates remain; another successful Linux headless run does not resolve them.


## Completed verification at 6339bbc

[Actions 52874993636](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52874993636), exact **6339bbc6ea34f429f7771ea6d0afd1a1dc3712b5**, completed with **all 12 jobs successful**. No failures required fixes, retries, skips, timeout changes or relaxed assertions.

Fresh artifact audits confirm **2,775 Python tests, 69 exact-source executed notebooks and 2,268 browser cases per dependency stack**, all without failures/errors/skips. Both core stacks have the expected pins and lack browser extras. Source/wheel 2D and 3D smoke/import checks agree on versions and publications [1, 1]; all 35 runtime assets and the 4,611-byte README equal exact qualified Git. Hosted Node 22 confirms **1,075 passed**, zero failed/skipped.

All eight browser shards pass 567 cases each (**4,536 total**). Full JUnit IDs equal frontend and selected/passed coverage IDs; every frontend is closed/error-free, all 16 lifecycle logs are clean, and exact-source aggregate coverage matches the hosted summary. Generated evidence stays ignored under `build/quality/cleanup-qualification-final`.

This publication changes only this results document. All 148 selected implementation/test/course/package/CI inputs match the fully qualified Git and current worktree. The results-only commit uses GitHub's documented [`[skip ci]` directive](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/skip-workflow-runs) to avoid launching another identical full matrix. Qualification remains explicitly attached to 6339bbc; the documentation commit is not claimed to have a separate completed run. The workflow and test selection are unchanged. No pull request is open on this branch at publication; a future merge requiring checks on the documentation head needs an ordinary workflow run for that head.

**Rating: 4.7/5**, unchanged (category mean 4.74). Repeated qualification confirms stability without establishing new performance or deployed-platform evidence. There are zero confirmed correctness fixes remaining from this review. Representative latency/memory budgets, private integrations and native-platform/AT/GPU verification remain the meaningful limits; the previously bounded substantive local work remains approximately 3–6 focused Codex hours plus CI or discovered failures.
