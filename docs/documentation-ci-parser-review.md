# Review of pinned Markdown parsing and explicit-root tests

Reviewed implementation source: **80c00ae934be5142f4224bc679d2c13f68685d51**. Compare the [plan](documentation-ci-parser-plan.md), [results](documentation-ci-parser-results.md), [CI contract](documentation-ci.md) and [preceding review](documentation-ci-remediation-review.md). This review adds documentation and ignored probes; it does not implement the finding.

## Finding: conflicting line-coordinate rules can hide real merge markers (medium)

At scripts/check_ci_changes.py:128-132, code-block exclusions use MarkdownIt token line maps, but the marker scan enumerates Python str.splitlines(). Those are different coordinate systems. [CommonMark lines](https://spec.commonmark.org/0.31.2/#characters-and-lines) use LF, CR or CRLF; str.splitlines() additionally splits on U+2028, U+2029, NEL, vertical tab and form feed. A separator in earlier text shifts the scanner relative to the parser's excluded ranges.

A complete reproduced conflict uses a first paragraph containing five U+2028 separators, then actual LF-delimited opening marker, old content, separator, new content and closing marker, followed by a six-line fenced example. The parser correctly maps the fence to zero-based [6,12). Python's extra splitting moves the outside opening/closing markers to indices 6 and 10; the checker incorrectly treats both as inside that fence.

The actual current classifier chooses docs mode, documentation QA returns no errors, and the documentation-mode gate accepts the successful/skipped role set. The previous a5dad81 checker reports both markers. This is a new integration regression, not a markdown-it-py defect or a failure of the aggregate's role-result checks. The qualified published reports do not contain this reproducer, so their recorded Actions conclusions remain valid; the tests missed the boundary.

Both pinned stacks also reproduce missed outside markers for all five separator categories, and a false positive for a marker genuinely inside a fenced example after Unicode separators. LF, CRLF and CR controls without the additional separators still detect the outside marker. Formatting diagnostics at scripts/check_ci_changes.py:168 use the same broader splitlines policy and can disagree with parser line numbers too.

Remediation is one bounded integration fix: use a shared line view normalized according to CommonMark's CR/LF rules for scanning, exclusion membership and formatting diagnostics. Preserve the explicit terminal-newline policy. Add regressions for all five separator classes, complete conflicts before/after code blocks, legitimate fenced examples and LF/CRLF/CR controls. Do not reject valid Unicode prose or restore a custom link lexer as a workaround. Keep the pinned parser, explicit-root helper and strict gate.

Evidence under ignored build/quality/documentation-ci-parser-review/: line-boundaries.json, complete-conflict.json and its disposable Git history, boundaries-current/minimum.json, and the boundary proof scripts. Both opening and closing markers are missed in the complete-history reproduction; the inside-fence false positive and three ordinary line-ending controls are independently checked on each stack.

## Parser/dependency integration

The four previous link issues are addressed using CommonMark tokens: nested labels, decoded entities, escaped-marker parity and non-breaking-space destinations. Image sources and accepted unused reference definitions remain checked. Duplicate URLs are checked once, with documented block/reference-level diagnostics. Local existence and repository containment still apply after URL decoding; external targets are not fetched. Raw HTML hrefs, plugins/GFM extensions, anchors and incoming/remote-link health remain explicitly outside the guarantee.

The parser import is lazy. Classification and gating remain independent of installed third-party packages, and the CLI regressions still run them with site packages disabled. Documentation deliberately uses installed tooling. The development requirement in root metadata, both compatibility constraints and the two-wheel hash lock agree on markdown-it-py 4.4.0 and mdurl 0.1.2.

The hosted documentation log confirms those two packages were installed in its own venv and validation succeeded on the actual runner. The lock uses universal wheels and hash verification; dependency/import failure has no fallback that could manufacture success. The small dependency/network startup is documented rather than claimed as a viewer-performance improvement. No parser code is vendored or monkeypatched, and no new viewer runtime requirement or Python floor was introduced.

## Explicit-root helper and ownership

The status contract helper at tests/test_course_setup.py:212 takes its root explicitly. R140's real-tree wrapper and temporary routing histories share that helper. The previous module-global filename mutation and cross-test invocation are gone. Four regressions alternate valid/broken/valid roots for README/AGENTS and Path/string inputs, without changing the importing module filename. The existing required-role, containment and broken-label assertions remain intact.

No new helper ownership/state defect was found. The semantic Markdown inventory still protects all seven current consumers and checks the actual status-navigation destinations for drift. Future consumers must maintain that explicit inventory; this is declared policy, not automatic dependency inference.

## Gate, hacks and plan comparison

The head-status gate and conservative Git classification did not change. Full mode still requires every selected role; docs mode requires successful classification/documentation and intentionally skipped heavy roles. Missing, cancelled, failed or unexpected dependency results cannot pass. Source/output/artifact agreement remains checked. The line-coordinate finding makes QA's content result wrong for its reproducer; it does not change routing of code inputs or the gate's enforcement.

The former custom link lexer and test filename patch are retired. Remaining project-owned glue is the semantic input inventory, target extraction from public parser data, file validation, conflict scanning and aggregate policy. The inventory is deliberate policy; the line mismatch is an ordinary correctness bug. There is no new private Panel/Plotly/HoloViews override, silent projection fallback, retry/sleep workaround, status spoofing, new write permission or upstream-library patch to prepare.

Plan steps 1-3 and full both-stack qualification are complete. Hosted full validation is now complete too. The new post-parser normal report-only proof was still pending when this review began; publishing this review normally can exercise that path without cancelling a full run. Its successful report check would qualify the ordinary report path, not fix the finding or re-execute the full suite.

## Actions and fresh verification

[Actions 53064762753](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53064762753), exact 80c00ae, completed **all 15 jobs successfully**, including browser coverage and the natural viewer-ci head check. [The predecessor](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53060706630) is also green. No pending or failed follow-up run was found at the start of this review.

Fresh core-artifact audits verify **2,913 Python tests and 69 exact-source executed notebooks per stack**, zero failures/errors/skips, pinned Python/dependency identities, absent browser extras, agreeing source/wheel 2D/3D smoke checks, all 35 runtime assets equal to Git and the 4,611-byte README description. Coverage receipts report four engine/stack lanes of 1,134 cases, balanced 567-case shards, **4,536 browser cases total**. All eight browser jobs passed. Hosted Node logs show **1,075 passed, zero failed**. This review did not independently reaudit every browser frontend/lifecycle artifact; the successful hosted gates and source-qualified coverage summary are its browser evidence.

Fresh focused checks pass **139 cases per stack**, with 13 minimum-stack warnings and none on current. Those existing tests do not cover the new line-coordinate failure. The new ignored probes reproduce it on Python 3.12.16 and 3.15.3 using the pinned parser. No application or validation code was changed while reviewing.

Hosted artifacts, core audit script/JSON, source-qualified coverage summary and completed documentation/JavaScript logs are retained under the ignored hosted/ evidence directory. Full counts remain attached to 80c00ae; an ordinary documentation review head must keep its own check separate.

## Rating and work estimate

**Overall: 4.7/5**, reduced from the provisional 4.8 because a confirmed report-QA regression can produce a false green. The parser replacement, dependency isolation and helper design improve maintainability, and exact-source full qualification is strong. The specific coordinate mismatch should be fixed before treating conflict checks as reliable across valid Unicode report inputs. There is no justification for another parser rewrite or reopening the explicit-root refactor.

One normalization/coverage work block should take approximately **45-90 focused Codex minutes**, including both-stack regression/full local checks and documentation, plus approximately **40-60 minutes of hosted full CI** and mirror/queue time. Existing representative viewer performance/camera work remains approximately **3-6 focused hours**. Combined implementation work is approximately **4-8 focused hours** if no further defects emerge; CI waits are additional and can overlap. Native Windows/macOS, spoken screen-reader, physical GPU and upstream/private-adapter retirement gates retain external dependencies and have no reliable implementation-only deadline.

Fixing the coordinate integration with failing-before/passing-after Unicode and line-ending tests, then completing exact-source qualification, should restore approximately 4.8/5. Higher ratings require measured performance/memory and the remaining platform evidence, not repetition of unchanged suites.
