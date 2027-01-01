# Conflict-marker line-coordinate results

Follow the [plan](documentation-ci-lines-plan.md), [review finding](documentation-ci-parser-review.md) and [current contract](documentation-ci.md). Later qualification entries supersede intermediate pending states.

## Implementation and regression sensitivity

One shared CommonMark line view normalizes CRLF and lone CR to LF without splitting other Unicode characters. Conflict scanning and formatting diagnostics both use it, so their indices agree with parsed code-block exclusions and link/reference positions. The pinned parser, explicit-root helper, semantic inventory, strict gate, dependencies and workflow are unchanged. Unicode prose is preserved; no character blacklist or fallback lexer was introduced. Terminal-newline validation still uses the original text and requires terminal LF (including CRLF).

The 64 new regression cases cover all five additional Python splitlines separators, LF/CRLF/CR, outside markers before/after fences, valid fenced/indented/prose examples, complete unresolved conflicts, formatting/link line numbers, the original newline policy and the actual docs CLI's unsuccessful exit with its retained diagnostics. Byte writes preserve fixture line endings across platforms. **61 cases fail before the fix and three newline-policy controls pass.** Afterward **203 focused checks pass per pinned stack** (13 minimum warnings; none on current), including the existing parser/helper/routing/gate tests and R140 cases. The complete conflict now reports both markers on physical lines 2 and 6; legitimate examples do not invent conflicts.

Evidence is ignored under build/quality/documentation-ci-lines/: before.log and focused-current/minimum.log. Full qualification and publication follow after completion.

## Python and library provenance

The compatibility/browser interpreters come from the pinned official Python base images: minimum 3.12.16 and current 3.15.3. Their standard libraries are included. Project and test/notebook/browser packages are pip-installed from root metadata under the endpoint/browser constraints, not inherited as a scientific stack from the image. Local container image inspection and installed version reports agree with those endpoints. The documentation-only job instead uses runner Python and a separate two-package Markdown venv. See the [compatibility guide](viewer-compatibility.md) for the durable explanation. This change does not alter any image, package version, Python floor or installed environment.

## Final local qualification and publication

Implementation source **9af4312f105ed70fc6934bd303c173c0d618122d** follows the recorded plan (83d9eba). This results-only publication preserves those implementation inputs.

| Verification | Minimum | Current |
| --- | --- | --- |
| Full root/library Python suite | 2,977 passed; 7,083 warnings | 2,977 passed; 7,072 warnings |
| JUnit failures / errors / skips | 0 / 0 / 0 | 0 / 0 / 0 |
| Focused suite including R140 | 203 passed | 203 passed |
| Chromium + WebKit status navigation | 4 passed | 4 passed |
| Notebook structure/kernel/cleared-output checks | 69 notebooks + template passed | 69 notebooks + template passed |
| Exact Git/host/container input audit | 157 matched | 157 matched |
| Parser-only classify/docs/gate CLI proof | passed | passed |

The 64 new cases are included in those totals. Warnings are retained. The original review's unchanged complete-conflict Git history now returns the two expected diagnostics instead of its previous empty error list. The docs CLI exits with status 1 and retains source-labelled errors. Legitimate Unicode examples remain valid, and trailing-whitespace/link diagnostics agree on physical line numbers. LF/CRLF/lone-CR controls preserve the documented terminal-LF policy.

The minimum container still uses the image digest for Python 3.12.16, with Panel 1.11.0, Param 2.1.0, Plotly 5.24.0, Bokeh 3.10.2, NumPy 1.26.0 and NetworkX 3.2 installed under project constraints. Current remains Python 3.15.3, Panel 1.12.0, Param 2.6.0, Plotly 7.3.0, Bokeh 3.10.2, NumPy 2.5.5 and NetworkX 3.7. Endpoint results above run inside Docker; Windows host Python is used separately for file/audit orchestration. The parser-only venvs still contain pip plus markdown-it-py 4.4.0 and mdurl 0.1.2, with classify/gate working under -I -S.

No dependency install, version upgrade, viewer code, notebook source, private override, workflow or repository permission change was needed. The compatibility guide now explains interpreter, pip-library, OS/browser prerequisite and runner-tooling provenance. The native navigation cases include that updated semantic documentation. Local notebook checks are structural, not a fresh execution of every notebook; complete browser/notebook hosted results remain attached to their own source revisions.

Ignored evidence includes full-current/minimum.xml and logs, focused logs, the failure-before log, original-reproduction.json, source-manifest.json/audit, CLI proofs, native navigation logs and notebook logs. All 157 selected inputs match Git and both verification containers. The actual publication range selects full mode, including the semantic compatibility page, and changed Markdown passes QA. Generated outputs are not committed.

## Actions and rating

[Full Actions 53064762753](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53064762753), exact 80c00ae, passed all 15 jobs. Its audited evidence records 2,913 Python tests and 69 exact-source notebook executions per stack, 4,536 browser cases and 1,075 JavaScript tests. [Documentation Actions 53155435156](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53155435156), exact bc3c694, passed changes/documentation/viewer-ci with four heavy roles intentionally skipped. There were no remaining failed or pending follow-ups at the start of this correction. Their results are not relabelled as fresh full execution of the corrected source.

The new code/test/semantic-documentation push requires full CI. Native mirror/source parity, full routing and documentation QA must be checked after publication. Final hosted acceptance remains pending until that new exact-source run completes; no skip directive is used. Avoid superseding it with another report-only push while it is active.

**Rating: provisionally 4.8/5**, restored from 4.7 because the confirmed coordinate regression now has failure-before/fix-after sensitivity, complete-conflict CLI rejection and both-stack full local checks. The correction aligns with the standard parser instead of adding a Unicode blacklist or a second lexer. Higher ratings still require exact-source hosted completion and the previously recorded representative viewer performance/memory and external platform/screen-reader/GPU evidence. No additional line-coordinate fix is queued. Separate viewer performance/camera work remains approximately 3-6 focused Codex hours plus hosted waits/discovered failures; external qualification has no reliable implementation-only deadline.

## Completed hosted qualification

[Actions 53157565727](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53157565727), exact **3e40b2745d3994ed744567071fcd91c957eae370**, completed **all 15 jobs successfully**, including all eight browser shards, exact-source coverage and the natural viewer-ci head check. The final current-stack WebKit job passed. No failure fix, retry workaround, timeout change, skip or dependency adjustment was needed.

Both endpoint core artifacts confirm **2,977 Python tests and 69 source-matched executed notebooks per stack**, zero failures/errors/skips, correct pinned identities, absent browser extras, agreeing source/wheel 2D/3D smoke/import checks, all 35 runtime assets equal to committed Git and the 4,611-byte README description. These are fresh results for the corrected source, not a relabelled predecessor.

The independent browser audit checks full selected/passed coverage IDs, unique full JUnit case names and frontend receipt identities for each shard. Every shard has 567 passing cases and matching closed/error-free frontends. Across both stacks and engines this is **4,536 browser cases and 4,536 closed/error-free frontend receipts**, with **16 clean lifecycle logs**. Each endpoint passes 2,268 browser cases; each engine/endpoint lane contains 1,134 cases split evenly across its two shards. Reconstructed coverage equals the hosted source-labelled summary. Completed Node logs confirm **1,075 tests passed, zero failed**.

The existing source-qualified core audits are retained under build/quality/documentation-ci-lines-review/hosted/. New browser artifacts, exact-ID/lifecycle audit, merged coverage, complete run metadata and JavaScript log are under the ignored build/quality/documentation-ci-lines-qualification/. No generated artifacts are committed.

Review commit **9c9b247** is included in this normal publication, after waiting for full qualification so concurrency did not cancel it. The entire tree delta from qualified 3e40b27 consists of the review/results Markdown reports. Full implementation/test/course/package/CI and semantic inputs remain unchanged. The new documentation-head run must select docs mode, validate both reports and produce its own viewer-ci check; its heavy jobs are intentionally skipped rather than described as rerun. No commit-message skip, workflow filter or repository permission change is used.

**Current rating: 4.8/5, now supported by completed hosted qualification of the fix.** This supersedes the earlier provisional assessment. The review found no new correctness issue or hack; no further line-coordinate repair or CI failure is queued. Representative viewer performance/retained-memory and external native platform/screen-reader/GPU evidence remain the limits to a higher rating. Separate performance/camera work is still approximately 3-6 focused Codex hours plus CI waits/discovered failures; external verification has no implementation-only deadline.

## Documentation-head proof and qualification re-review

[Actions 53162287012](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53162287012), exact **340c9eba6f4219768971908ff2a9e17290dd296a**, passed changes, documentation and viewer-ci; the four heavy roles were intentionally skipped. Its retained classification names the complete 3e40b27-to-340c9eb range, selects docs mode and lists exactly the review/results reports. The documentation artifact names the same head and has no errors. Global Git tree comparison confirms that those are the only changed paths, so the full runtime qualification remains attached to 3e40b27 rather than being represented as rerun on the report head.

The follow-up review rechecked the normalization helper and both callers, code exclusions, raw terminal-LF policy, regression sensitivity, artifact source labels, full/selected/passed case identities, frontend closure/error records and strict lifecycle-log validator. No new correctness issue, regression, private override, test bypass or unreported failure was found. All three implementation/verification steps in the line-coordinate plan are complete. No further line-coordinate repair or qualification step is queued for the already-published fix/report sources.

**Rating remains 4.8/5, supported by completed full and lightweight hosted paths.** Immediate maintenance coding remaining from this review is zero. Separate representative viewer performance/camera work remains approximately 3-6 focused Codex hours plus CI waits/discovered failures. Native platform, spoken screen-reader, physical GPU and other externally owned release gates remain distinct and have no implementation-only deadline. Higher ratings require that additional evidence, not another rewrite of the checker or repetition of unchanged suites.

The following normal report-only publication records this completed proof and re-review; its own head check must remain distinct from the existing full-source execution. No code, tests, dependencies, workflow or permission setting is changed, and no skip directive is used.
