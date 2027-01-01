# Review of the conflict-marker line-coordinate fix

Qualification update: the full reviewed-source run has now completed successfully. See the [completed hosted results](documentation-ci-lines-results.md#completed-hosted-qualification) for the final both-stack audit and rating. The snapshot below records the review before that completion.

Reviewed source: **3e40b2745d3994ed744567071fcd91c957eae370**, including implementation 9af4312 and plan 83d9eba. Compare the [plan](documentation-ci-lines-plan.md), [results](documentation-ci-lines-results.md), [previous finding](documentation-ci-parser-review.md) and [current contract](documentation-ci.md). This review adds documentation and ignored probes; it changes no application or validation code.

## Findings

**No new correctness defect, regression or required code fix was found in the reviewed change.** The previous mismatch is resolved: the marker scan and formatting diagnostics use the same CommonMark line model as parser token maps. The full hosted browser/aggregate result is still pending at this review snapshot, so final hosted acceptance is not claimed.

The helper at scripts/check_ci_changes.py:110 normalizes CRLF before remaining CR and then separates LF lines. That order preserves CRLF as one boundary and handles adjacent/mixed endings. It does not split or remove LS, PS, NEL, vertical tab or form feed. This matches the [CommonMark line rules](https://spec.commonmark.org/0.31.2/#characters-and-lines), rather than Python's broader splitlines behavior.

Both relevant callers use that helper, at lines 136 and 173. Code-block ranges stay zero-based and end-exclusive; the scanner's one-based diagnostic number is correctly converted with minus one for membership. Link/reference diagnostics already come from parser maps, so formatting/marker locations now agree with them. No remaining splitlines call exists in this checker.

The terminal empty string returned for an input ending in LF does not create a marker or formatting error. Missing final LF remains a separate check on the original text: LF/CRLF pass, and lone-CR endings still fail the declared file policy. Empty input, mixed endings, terminal/nonterminal fences and Unicode prose remain consistent with those responsibilities. NUL rejection and target/path checks are unchanged.

## Regression coverage and independent review probes

The 64 committed cases are relevant observable checks, not a copy of the normalization implementation. They cover all five separator categories, LF/CRLF/CR, outside markers adjacent to fences, legitimate fenced/indented/prose examples, complete unresolved conflicts, formatting/link line numbers, the original newline policy and the actual CLI's failure exit with retained diagnostics. Byte writes preserve fixture endings across platforms. The recorded 61 failures before the fix and three passing policy controls provide sensitivity evidence.

Fresh focused runs pass **203 cases per stack**, with 13 minimum-stack warnings and none on current. These include the prior parser/helper/routing/gate tests and R140 cases. The original complete-conflict history is rejected with markers at physical lines 2 and 6; legitimate examples do not invent conflicts.

Additional ignored review probes compare normalization against an independent CR/LF grammar expressed as a regular expression. All **37,449 strings of length zero through five over the representative eight-character alphabet** agree on each stack. This is a bounded corpus, not a claim of exhaustive Unicode or Markdown conformance.

A further **630 structured cases per stack** cover mixed line-ending pairs, all five separator classes, markers before/after fences, long fences containing shorter literal fences, unterminated fences, indented examples and presence/absence of a final line ending. All pass. The independent grammar and parser-boundary checks support the helper's order and EOF behavior without changing repository tests solely to increase their count.

Evidence is ignored under build/quality/documentation-ci-lines-review/: boundary-review.py, probe-current/minimum.json, focused logs and hosted core artifacts/audit. This review did not rerun the unchanged full Python/browser suites locally; fresh hosted core results are audited below.

## Hacks, scope and maintainability

This is one shared line-policy helper and two caller replacements. There is no Unicode blacklist, magic index correction, altered parser token map, fallback lexer, exception swallowing, retry/sleep workaround or test-specific production branch. The previous custom link lexer and module-global filename patch remain retired. The explicit-root test helper and pinned Markdown dependency setup are unchanged.

The helper uses standard string operations with linear work. It replaces two existing line-splitting passes; no cache, subscription, retained viewer state or asynchronous owner was introduced. A terminal empty line adds no meaningful new cost. No viewer latency or memory optimization is claimed without benchmarks.

The parser import remains lazy; classify/gate stay standard-library-only. The semantic inventory, strict role-result gate, source/output/artifact checks and normal workflow triggers remain intact. Missing/failed/cancelled roles still cannot produce a successful aggregate. Dependency versions, Docker images, runtime APIs, notebooks and private framework adapters were not changed by the implementation.

Existing policy limits remain explicit: code examples are excluded from marker checks; this is not a complete Git-merge or site validator. Raw HTML hrefs, plugins/GFM extensions, anchors and remote/incoming-link health remain outside target QA. None is a new regression introduced by line normalization. No Panel/Plotly/HoloViews patch or upstream PR is needed for this correction.

## Plan comparison and Actions

The planned implementation, failing-before regressions, local both-stack verification, provenance documentation, canonical push and native mirror synchronization are complete. Full routing and documentation QA have succeeded on the actual hosted head. The remaining part of final qualification is completion of the browser matrix, coverage and aggregate; a passing predecessor is not substituted for that result.

[Actions 53157565727](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53157565727), exact 3e40b27, is **in progress**. Classification, documentation, JavaScript and both compatibility jobs are successful. Browser shards are still progressing, with no reported failure in the checked snapshot. The exact-head Checks API has no successful viewer-ci check yet because its dependencies have not all completed.

Fresh downloaded core audits verify **2,977 Python tests and 69 source-matched executed notebooks per stack**, zero failures/errors/skips, pinned Python/dependency identities, absent browser extras, agreeing source/wheel 2D/3D smoke checks, all 35 runtime assets equal to Git and the 4,611-byte README description. These results belong to 3e40b27. No new complete browser count or aggregate success is claimed before its jobs finish.

[Previous full Actions 53064762753](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53064762753) and [documentation proof 53155435156](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53155435156) are separately labelled green predecessors. Keep this review commit local while the new full run is active, then publish normally after qualification to preserve it. No skip directive or permission/branch-protection change is needed.

## Rating and updated work estimate

**4.8/5, provisional until the exact-source hosted full run completes.** The medium-severity regression is fixed with a small standards-based change, meaningful failure-before/fix-after tests and both-stack core qualification. The review found no new defect to justify another checker rewrite or remediation sequence.

The previous 45-90 minute line-coordinate coding block is complete. No additional required coding is queued from this review. Immediate remaining work is the active hosted browser/coverage/head-gate completion and any concrete failure it uncovers, followed by normal review publication. CI queue/runtime is additional elapsed time, not coding effort or a guaranteed remaining duration.

The separate representative viewer performance/camera work remains approximately **3-6 focused Codex hours**, plus CI waits/discovered failures. Native Windows/macOS, spoken screen-reader, physical GPU and upstream/private-adapter retirement gates retain external dependencies and have no reliable implementation-only deadline. Higher ratings should follow that measured and platform-specific evidence, not repetition of unchanged checks.

## Re-review of completed qualification

Reviewed publication: **340c9eb**. Both the full 3e40b27 [Actions run](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53157565727) and its report-only [follow-up](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53162287012) are green. The tree delta is exactly the two review/results Markdown files; all other tracked inputs remain unchanged. The earlier pending/provisional text above describes the review-time snapshot, not an outstanding current failure.

No new finding was uncovered. The source change remains one shared CommonMark line view and two callers, with no Unicode blacklist, magic offsets, silent fallback or global state patch. The 64 targeted regression cases and the earlier independent probes cover the known failure, mixed endings, legitimate examples and EOF behavior. Qualification evidence separates the 2,977 tests and 69 executed notebooks per stack, 4,536 browser cases, 4,536 closed/error-free frontend receipts, 16 lifecycle logs and 1,075 JavaScript tests at 3e40b27 from the three successful lightweight jobs at 340c9eb. The source-qualified coverage, JUnit and frontend identities agree; clean lifecycle evidence uses the strict source validator without exception allowlists.

The plan is complete for this fix and qualification. **Rating: 4.8/5.** No new code changes or regression additions are required by this re-review; unchanged full suites were not rerun merely to repeat their result. Remaining performance/camera engineering is still approximately 3-6 focused hours, with CI waits and external platform/screen-reader/GPU qualification separate. Existing declared documentation-QA limits remain unchanged and do not constitute a newly introduced regression.
