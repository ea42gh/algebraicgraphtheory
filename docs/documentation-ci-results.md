# Documentation CI results

Implementation and local verification are complete. Follow the [plan](documentation-ci-plan.md) and [CI contract](documentation-ci.md). Hosted full and report-only results will be recorded separately at their exact source revisions. No head status is claimed before its run completes.

## Implemented behavior

GitHub now classifies complete Git push ranges and PR merge-base diffs. The report-only whitelist accepts added/modified ordinary, non-executable UTF-8 Markdown under docs/. Both sides must be text; removals, renames, type changes, binary/symlink/executable content, other paths and unavailable/empty comparisons retain full validation. Manual dispatch always selects full qualification. Inputs are passed as Git argument arrays with NUL-delimited paths, not interpolated into shell commands or limited to an API file page.

`changes` and `documentation` retain source-labelled artifacts. The documentation checker validates UTF-8, conflicts outside fenced examples, newline/trailing whitespace and common local inline/reference links; it does not fetch external links, validate every Markdown construct/anchor or inspect incoming links from unchanged files. The documentation job rejects source mismatch and disagreement between the classification output and artifact.

The always-running `viewer-ci` aggregate requires the exact selected successful role set. Full mode retains the existing two Python endpoints, eight browser shards, Node suites, coverage receipts, pins, timeouts and evidence. Documentation mode requires successful classification/validation and intentionally skipped heavy jobs. Failed, cancelled, missing or unexpected results cannot yield green. No global workflow path filter, continue-on-error, status spoofing or skip directive is added. GitLab keeps its existing full pipeline and shared heavy-role parity tests remain in force.

Branch protection is unchanged. An owner may choose the stable aggregate as a required check; requiring every conditional matrix job is not the recommended configuration. A docs-head success qualifies that documentation path, not a fresh runtime matrix. The full implementation result stays source-labelled.

## Local verification and findings resolved

Both pinned core stacks pass the full **2,839-test Python suite**, zero failures/errors/skips, followed by a focused recheck of the strengthened CLI failure probe. That probe executes with `-I -S`, verifying standard-library-only operation without project/site-package imports. Both stacks also pass 70 notebook/template metadata checks. Runtime dependencies, viewer code and notebook sources are unchanged.

Regression histories cover report edits/additions, code/README/CI/dependency/package/notebook and mixed multi-commit pushes, PR-only/merge-base and synthetic merge provenance, missing/zero/unavailable bases, manual dispatch, empty ranges, deletions/renames, symlink/executable/binary changes on both sides, noncanonical paths, local links/formatting, stale/malformed scope, output/artifact mismatch, gate dependency failures/cancellation and real CLI exit behavior. Existing canonical/mirror parity assertions retain every shared full command and environment.

Initial tests revealed a fixture no-op for README and a case-insensitive Windows filename collision; both fixture errors were corrected. The initial focused Linux run had 54 passes and one fixture failure per stack. Those logs are retained. The final focused and full checks pass without skips or timeout changes.

The initial host suite exposed a pre-existing cold Matplotlib font-cache diagnostic preceding notebook stdout JSON. The existing kernel smoke test now joins stdout streams specifically, preserving strict JSON, actual PNG rendering and interpreter assertions. Four focused regressions reject missing/malformed stdout and verify stderr separation. The host cold-kernel/reader selection passes all five cases.

The initial minimum full suite passed 2,836 cases. The initial current suite had 2,835 passes and one pre-existing probabilistic community-label assertion failure: independent draws may be equal. The invalid inequality is replaced by a controlled sampler regression checking provider arguments, explicit node order and input-copy behavior. Production graph code is unchanged. Final full suites pass 2,839 cases on each stack (7,083 minimum/7,072 current existing dependency warnings). These failures were corrected and retained as evidence, not hidden by retries or skips.

Generated logs, JUnit and local report checks remain ignored under `build/quality/documentation-ci` and corresponding container paths. The implementation is published normally so its workflow/script/test changes must trigger full hosted validation. After that passes, a normal results-only commit will verify the lightweight path and real aggregate head status.

## Assessment checkpoint

Baseline overall rating remains 4.7/5 pending hosted proof of both routes. Automating head checks is a genuine process improvement; it is not evidence of faster viewer updates or native-platform acceptance. Performance/memory budgets, remaining private integrations and external platform/AT/GPU verification remain separate gates. No upstream submission or repository permission change is made.


## First hosted full-path proof

[Actions 53007608728](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53007608728), exact **cfbf20343a64d48e01b305c06a8602df08f54fab**, completed all **15 jobs successfully**, including the natural `viewer-ci` head check. Classification selected full mode for ten changed paths; documentation checked all five reports with zero errors. No commit-message skip was used.

Downloaded artifacts independently confirm **2,839 Python tests and 69 exact-source executed notebooks per stack**, correct pins/core isolation and source/wheel smoke checks. All 35 runtime assets and the 4,611-byte README equal exact Git. Both engines pass 1,134 browser cases per stack (**4,536 total**); all eight 567-case shards have closed/error-free frontends, clean lifecycle logs and complete source-qualified aggregate coverage. Hosted Node 22 confirms 1,075 passed. This is fresh full-source qualification, not an inference from the prior viewer run.

The audit found a test-harness isolation issue: the CLI regression could inherit the hosted step-summary filename. Actual aggregate statuses and coverage were correct, but the probe should not append its simulated documentation result to a compatibility job summary. The fixture now redirects GITHUB_STEP_SUMMARY to its own temporary file and asserts that file's exact contents, matching its already-isolated output/event/report paths. Focused CLI checks pass on both stacks. This tests-only follow-up deliberately triggers another full matrix; it is not misclassified as documentation. The lightweight publication demonstration follows that qualification.


## Provider bootstrap follow-up

The new temporary-Git regressions also require Git in the canonical slim Python images. GitHub already prepares Git before checkout; GitLab compatibility jobs now explicitly install Git and CA certificates before the unchanged Python checks. A provider-bootstrap regression guards this requirement. Python dependencies, matrix pins, timeouts and heavy validation commands remain unchanged. The contribution guide records the tool requirement.

The in-flight d19b5f4 test-isolation run selected full mode correctly for its tests-only change. It is superseded by this combined bootstrap/isolation source before completion, not claimed as passing qualification. The completed cfbf203 full-path evidence remains separately labelled. Final-source full and documentation paths still require hosted completion.


## Final-source full qualification

[Actions 53014551903](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53014551903), exact **ab18e6891047f96719b7e57ba32ea53fb6714c04**, completed all **15 jobs successfully**, including the natural `viewer-ci` head check. Classification selected full mode for configuration/test inputs; documentation validated the changed report without errors. The superseded d19b5f4 run is cancelled, not passing evidence.

Fresh independent artifact audits confirm **2,840 Python tests and 69 exact-source notebook executions per stack**, with zero failures/errors/skips, correct pins and no browser extras in the core environments. Source/wheel 2D and 3D smoke/import checks agree on versions and publications [1, 1]; all 35 runtime assets and the 4,611-byte README equal exact Git. Both engines pass 1,134 browser cases per stack (**4,536 total**); full JUnit/frontend/coverage identities agree across all eight 567-case shards, every frontend is closed/error-free, all 16 lifecycle logs are clean, and aggregate coverage matches the hosted summary. Hosted Node 22 confirms 1,075 passed, zero failed/skipped.

Both pinned local root suites also pass 324 cases after the bootstrap/isolation follow-up. All 154 selected source files match committed Git and both verification containers. No viewer code, notebook source, runtime dependency floor or repository permission changed. GitLab bootstrap/parity is verified in configuration and regression tests; no new hosted GitLab runner result is claimed.

The following normal results-only push exercises the report-only path without a skip directive. Its changed file is ordinary Markdown under docs/, while all implementation/test/package/CI inputs remain identical to ab18e68. The documentation-head run is recorded separately after completion; full runtime results above remain attached to their actual source revision. Final rating awaits confirmation of that head check.


## Hosted documentation-head proof and final assessment

[Actions 53020683725](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53020683725), exact **9392027be16addf83302e40496c2d14970192f71**, passed the normal documentation path without a skip directive. `changes`, `documentation` and `viewer-ci` completed successfully; the four heavy job roles were intentionally skipped. The workflow completed successfully and the GitHub Checks API reports `viewer-ci` success on that exact head.

The retained reports both name 9392027, select docs mode, list only docs/documentation-ci-results.md, and contain no validation errors. The full tracked-tree delta from ab18e68 is exactly that results Markdown file. All 149 selected implementation/test/course/package/CI inputs remain identical to the fully qualified code. This head check qualifies the report path; full runtime results remain attached to ab18e68 and are not represented as re-executed on the documentation head.

Observed workflow wall time, from run creation to the final job completion, was **38 seconds for the documentation path**, compared with **2,343 seconds (39 minutes 3 seconds) for the final full path**. These are individual CI workflow observations, including scheduling, not matched viewer-performance benchmarks or latency/memory improvements. Native mirror propagation is separate from workflow runtime.

The following normal results-only publication records this completed proof and must take the same lightweight path. No skip directive, workflow-level path filter or permission/branch-protection change is used. Contributors should use the always-reported `viewer-ci` aggregate if an owner elects to require a check. Manual dispatch still forces the full matrix.

**Overall rating: 4.8/5**, up from 4.7 after both hosted paths are proven. Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.8, performance evidence 4.6 and compatibility qualification 4.8 average to 4.76. Maintainability improves because manual skip discipline is replaced by a tested classifier, real head validation and a fail-closed aggregate while full code coverage remains intact. This is a genuine process change, not a score increase for repeating unchanged tests.

All planned CI implementation and verification steps are complete. No new correctness fix remains from this task. Representative viewer update/observer p50/p95 and retained-memory budgets, one measured optimization if justified and the bounded camera investigation remain approximately 3–6 focused local Codex hours plus CI/discovered failures. Private API retirement and native Windows/macOS, spoken screen-reader and physical GPU verification remain separate external gates. This work does not claim their completion or a full-release date.
