# Markdown parser and explicit-root test results

Follow the [plan](documentation-ci-parser-plan.md), [review](documentation-ci-remediation-review.md) and current [CI contract](documentation-ci.md). Later qualification entries supersede intermediate pending states.

## Parser and isolated tooling

The custom link-prefix regex and destination depth scanner are retired. Documentation QA uses markdown-it-py 4.4.0/CommonMark and mdurl 0.1.2, already installed at those versions on both stacks. Root pyproject.toml now declares the parser as dev tooling; the two-wheel hash lock and docs-job-only venv make installation explicit. Classification and gating still work under isolated Python with site packages disabled; the lazy parser import is only used for docs. No viewer runtime requirement, dependency-floor pin or private framework adapter changed.

Nested labels, numeric/named entities, odd/even escape parity, non-breaking spaces and links inside titles follow parsed semantics. Image sources and unused accepted reference definitions remain checked; unique URLs produce one target check. Fenced/indented/inline code does not invent dependencies. Existing formatting, conflict detection, source-labelled artifacts, local containment and head-gate behavior remain. Raw HTML hrefs, plugin extensions, anchors and remote/incoming-link validation remain outside the QA guarantee; block/reference-level diagnostic lines and target deduplication are documented.

Of 24 new parser/tooling cases, **14 failed and 10 passed before the fix**. Afterward **133 focused cases pass per stack** (13 minimum warnings; none on current). The existing broken-target and semantic-routing sensitivity cases remain included. Clean Python 3.12.16 and 3.15.3 venvs installed the two hash-verified wheels and contain only pip, the parser and mdurl. The actual CLI accepts the nested/entity/NBSP valid link, rejects a missing nested-label target, and successfully executes classify/gate with -I -S. There is no viewer install or silent parser fallback in that proof.

The small install adds dependency/network startup to the documentation job. This is an explicit tradeoff to remove the custom lexer, not a viewer-performance improvement or a new runtime download. Missing/corrupt tooling fails validation. Source-labelled hosted timing is pending; no new light-path wall-time figure is claimed.

Evidence remains under ignored build/quality/documentation-ci-parser/: parser-before.log, parser-current/minimum.log, install-current/minimum.log and cli-current/minimum.log. Test-root cleanup, full both-stack qualification and publication are pending at this checkpoint.

## Explicit-root status contract

The existing R140 inventory assertions now live in a single test helper accepting a Path/string root. The real-tree R140 cases and disposable routing histories call that same helper. The module-global __file__ patch and cross-test invocation are removed; the production classifier is unchanged by this refactor.

All four new independent-root cases fail before the helper exists and pass after extraction. They alternate valid/broken/valid roots for README and AGENTS, accept Path/string inputs, and assert that the importing module filename is unchanged. Broken-label routing sensitivity remains intact. **139 focused cases pass per stack** (13 minimum warnings; none on current), including the original R140 entrypoint cases and all parser/CI regressions. Root editable installs were refreshed from pyproject.toml under their existing constraints; both pip checks report no broken requirements and no runtime version was upgraded.

Evidence: helper-before.log and helper-current/minimum.log. Full qualification and exact-source publication follow below after completion.

## Final local qualification

Implementation source **5dbc31ade8b8db56f13b651aff8e35335c7fd966** includes the recorded plan (50f60e7), parser retirement/tooling (9fc3852) and explicit-root helper (5dbc31a), following the local review b6865d3. The final results-only commit preserves these implementation inputs.

| Verification | Minimum | Current |
| --- | --- | --- |
| Full root/library Python suite | 2,913 passed; 7,083 warnings | 2,913 passed; 7,072 warnings |
| JUnit failures / errors / skips | 0 / 0 / 0 | 0 / 0 / 0 |
| Focused suite including R140 | 139 passed | 139 passed |
| Previous review parser corpus | 20/20 matched | 20/20 matched |
| Chromium + WebKit parser scenarios | 8 passed | 8 passed |
| Existing rendered status navigation | 4 passed | 4 passed |
| Notebook structure/kernel/cleared-output checks | 69 notebooks + template passed | 69 notebooks + template passed |
| Git/host/container source audit | 157 inputs matched | 157 inputs matched |
| Clean parser-only CLI environment | passed | passed |
| Constrained root reinstall / pip check | passed | passed |
| Source/wheel build and optional-dev metadata | passed | passed |

There are 28 new regression cases: 24 parser/tooling and four explicit-root cases. The focused count includes existing tests, not 139 new tests. The 16 browser parser scenarios click real rendered links containing nested labels, entity references and NBSP, and verify that escaped markers create no link. Both engines finish with no frontend errors. The eight existing navigation cases remain distinct from that focused proof and from the complete hosted browser matrix. Notebook checks in this local pass are structural; fresh full notebook execution remains attached to its hosted source below.

Minimum identity remains Python 3.12.16, Panel 1.11.0, Param 2.1.0, Plotly 5.24.0, Bokeh 3.10.2, NumPy 1.26.0 and NetworkX 3.2. Current remains Python 3.15.3, Panel 1.12.0, Param 2.6.0, Plotly 7.3.0, Bokeh 3.10.2, NumPy 2.5.5 and NetworkX 3.7. Warnings are retained. The parser-only environments contain pip plus exactly markdown-it-py 4.4.0 and mdurl 0.1.2. Built wheel metadata places the parser requirement behind the dev extra and retains Requires-Python >=3.12.

All 157 selected implementation/semantic inputs match committed Git, the worktree and both containers. The actual publication range from a5dad81 selects full mode and its four changed Markdown files pass the new checker. Generic documentation QA and head-gate failure behavior remain strict. No viewer code, notebook source, private override, runtime dependency pin or owner repository setting changed.

Ignored evidence under build/quality/documentation-ci-parser/ includes full-current/minimum.xml and logs, helper/parser failure-before/fix-after logs, source-manifest.json/audit, standalone CLI/install and wheel metadata proofs, review-corpus JSON, browser-current/minimum.json, navigation logs and notebook logs. Generated outputs are not committed.

## Rating and remaining work

**Overall: provisionally 4.8/5 until the new exact-source hosted full run completes.** Maintainability improves by retiring the custom lexer/depth scanner and the module-global test patch; parser semantics now come from the pinned CommonMark implementation and status assertions have explicit ownership. The install/startup tradeoff is deliberate and bounded to the docs job. It is not a workaround for Panel/Plotly/HoloViews, and no upstream PR is needed for these repository-owned fixes.

Both low-severity items from the review are addressed; no additional parser or test-coupling fix is queued. Higher overall ratings still need the advertised native platform/screen-reader/GPU evidence, representative viewer latency/retained-memory budgets and final hosted source acceptance. The separate viewer performance/camera work remains approximately 3-6 focused Codex hours plus CI waits/discovered failures; external verification has no reliable implementation-only deadline. A new report-only hosted timing/proof follows full qualification, without cancelling it or using a skip directive.

## Completed previous hosted qualification and publication

[Actions 53060706630](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53060706630), exact **a5dad81603fc6043db0c50230bd5ce9635046a15**, completed **all 15 jobs successfully**, including the natural viewer-ci head check. No failed/cancelled job remains from that run. Publication of this correction was held until its final minimum-stack WebKit shards and aggregate finished, preserving the completed qualification.

Fresh core artifact audits confirm **2,885 Python tests and 69 exact-source executed notebooks per stack**, zero failures/errors/skips, pinned identities, absent browser extras, agreeing source/wheel 2D/3D smoke checks, all 35 runtime assets equal to Git, and the 4,611-byte README description. The exact-source browser coverage summary confirms 1,134 cases per engine/stack, balanced 567-case shards and **4,536 total cases**. All eight browser jobs and the coverage gate passed. Completed hosted Node logs record **1,075 passed, zero failed**. This pass did not independently reaudit every browser frontend/lifecycle artifact; the hosted gates and coverage summary are its browser evidence.

These full hosted results belong to a5dad81, preceding the current parser/helper correction; they do not replace the new source's own hosted run. The new push includes the previously local b6865d3 review and both ordered implementation commits. Its workflow/script/metadata/test changes require full CI. Native mirror/source parity, selected routing and the new documentation job must be checked after publication. Final hosted acceptance and the later normal report-only timing/proof remain pending until their exact-source jobs complete; no skip directive or permission/branch-protection change is used.

Prior-hosted evidence is retained under the ignored prior-hosted/ directory: run.json, core-integrity.json, core audit script and downloaded artifacts, source-qualified coverage summary and completed JavaScript log. The current source's fresh local results are in the table above. This separation preserves both dependency-stack qualification without relabelling predecessor executions as new results.
