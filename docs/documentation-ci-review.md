# Review of lightweight documentation CI

Reviewed source: f29c63af6e70fdb4e92fe9d9304d928aefe424fb. This is a review of the completed [implementation plan](documentation-ci-plan.md), [routing contract](documentation-ci.md) and [qualification results](documentation-ci-results.md). Findings below are not implemented by this review.

## Findings

### DCI-1: test-consumed Markdown can skip its semantic tests (medium)

The report-path whitelist in scripts/check_ci_changes.py:22 accepts every ordinary Markdown file under docs/. That includes docs/viewer-status.md and docs/viewer-api.md, which are structured inputs to existing tests, rather than only reports. Link existence and whitespace do not establish their required contents.

An isolated temporary Git history copied the real current status page and extracted the actual R140 test function from tests/test_course_setup.py:213 without its parametrization decorator. Both entrypoint cases passed before the change. Changing only the implementation-plan link label to a shorter label preserved all URLs and files, selected docs mode, produced no documentation errors and satisfied the aggregate's successful-documentation/skipped-heavy contract. Both actual R140 entrypoint cases then failed on the missing required role. No tracked input was altered to run this probe.

The same classification policy also omits the R148 status-language contract and the public API inventory test when only their Markdown input changes. Thus the claim that test inputs retain full validation is too broad. This is a routing coverage gap; the aggregate correctly enforces the route it receives.

Remediation: inventory Markdown read by tests, browser checks, packaging and scripts; explicitly force semantic inputs through full qualification, or run their complete semantic contracts on the lightweight path. Add temporary-history regressions using the actual known inputs, including a change that passes generic link QA but breaks an existing semantic assertion. Do not remove the existing semantic tests to accommodate routing.

### DCI-2: valid parenthesized inline destinations fail link QA (low)

The inline-link regular expression in scripts/check_ci_changes.py:117 stops at the first closing parenthesis. A link to an existing note(v1).md file is truncated to note(v1 and rejected as missing. The isolated Git probe selected docs mode and reproduced this false failure with the actual classifier and checker. Balanced unescaped parentheses are supported by [CommonMark link destinations](https://spec.commonmark.org/0.31.2/#link-destination).

The documented absence of a full renderer is reasonable, but this case incorrectly rejects an ordinary valid destination rather than leaving an unsupported construct unchecked. Fix destination tokenization, retaining safe local-path resolution and the intended small dependency footprint. Regressions should cover balanced and nested parentheses, escapes, angle-bracket destinations, optional titles and genuinely missing targets.

## Head-status and classification assessment

No additional aggregate bypass was found in the reviewed implementation. check_gate requires exactly six roles, a valid literal mode, success for classification/documentation, success for every heavy role in full mode, and intentional skips for all heavy roles in docs mode. Existing tests mutate each role through failure, cancellation and incorrect skip/success results. The actual CLI also checks source-labelled artifacts and output-mode agreement before documentation can succeed.

The workflow triggers are unconditional, the aggregate uses always(), and there is no continue-on-error, status API spoofing, new write permission or commit-message skip. Missing classifier output retains heavy execution and cannot pass the aggregate. Full-role names and dependencies remain explicit; matrix jobs must succeed before the aggregate can succeed. Artifact/report failures fail their jobs. An owner must still configure the aggregate as a required check if branch protection is desired; this implementation does not configure repository protection.

Whole-push comparisons, PR merge-base comparisons and synthetic merge-checkout provenance are covered. Unknown ranges, initial pushes, manual dispatch, empty diffs, renames/deletions, executable/symlink/type changes, binary content and non-report paths select full qualification. The main defect is the assumption that every docs Markdown file is a report, rather than the Git range mechanics or gate result handling.

## Plan comparison and hacks

All five planned implementation/publication stages have evidence. Both full and lightweight hosted paths were exercised normally. The plan itself needs refinement: its broad directory/extension definition of report-only does not account for existing semantic Markdown consumers. The lightweight link-checking implementation also needs the bounded parsing correction above.

The custom standard-library Markdown extractor is the main shortcut: it is small and dependency-free, but its regex approximation creates DCI-2 and needs focused parser cases. The directory/extension whitelist is another simplifying assumption exposed by DCI-1. The aggregate's explicit role inventory is deliberate policy, not a bypass, and is guarded by workflow/parity tests. The GitLab Git bootstrap and test-summary isolation are justified harness fixes. No new Panel/Plotly override, private adapter, sleep/retry workaround, swallowed production error, runtime monkeypatch or dependency-floor change was introduced by documentation CI. Existing viewer compatibility adapters were not changed or newly retired by this review.

Anchor validation, external link health, incoming references from unchanged files and complete Markdown rendering remain explicitly limited. Those limitations should not be confused with the confirmed false failure above. No viewer production regression was found in the reviewed CI-only delta; notebook/browser results remain attached to their exact qualified source.

## Actions and verification

- Latest head [Actions 53021447551](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53021447551), f29c63a: success. changes, documentation and viewer-ci passed; all four heavy roles were intentionally skipped.
- First lightweight proof [Actions 53020683725](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53020683725), 9392027: success.
- Final full [Actions 53014551903](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53014551903), ab18e68: all 15 jobs succeeded. Its published artifact audit records 2,840 Python tests and 69 executed notebooks per stack, 4,536 browser cases across both stacks/engines, and 1,075 JavaScript tests. This review does not relabel those executions as fresh runs on f29c63a.
- Superseded [Actions 53013598891](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53013598891) is cancelled, not passing evidence. No remaining failing or pending run was found in the checked follow-ups.
- Fresh focused regression run: 64 passed per pinned stack. Minimum emitted 13 warnings; current emitted none. These are existing tests and do not yet protect against the two newly reproduced gaps.
- The complete tracked delta from the full-qualified ab18e68 to reviewed f29c63a is only docs/documentation-ci-results.md. Thus the actual published lightweight follow-ups did not exercise the problematic semantic Markdown change.
- Ignored local evidence: build/quality/documentation-ci-review/probes.json and its temporary Git history contain both reproductions. Browser controls and notebook source were not changed; this review used the existing source-labelled hosted qualification and did not rerun all viewer interactions.

## Rating and remaining work

Overall engineering rating: **4.7/5**, reduced from the prior 4.8 assessment because a concrete routing coverage gap remains. The aggregate's failure handling and the actual published qualification remain strong. The rating reflects correctness, test confidence, maintainability and the documented performance/platform evidence; it is an engineering assessment, not a certification.

Resolve DCI-1 first, then DCI-2, with regressions that fail before the fixes. Requalify both pinned stacks and the full hosted path, then verify a normal report-only follow-up still produces the genuine head check. Those bounded changes should restore approximately 4.8/5 if no further defects emerge. Higher confidence still requires representative latency/retained-memory budgets and the existing external platform/accessibility/GPU gates.

Estimate: approximately **1-2 focused Codex hours** for the two fixes, regression coverage, both-stack targeted validation and documentation, plus **40-60 minutes of hosted full CI** and mirror/queue time; allow more for newly discovered failures. The separately planned viewer performance/camera work remains approximately **3-6 focused hours**. Combined local work is approximately **4-8 focused hours**, with hosted waits partly overlapping. Native Windows/macOS, spoken screen-reader, physical GPU and upstream/private-adapter retirement gates have external dependencies and are not included in that implementation estimate. No new lifecycle rewrite is justified by this review.
