# Documentation CI remediation results

Follow the [ordered plan](documentation-ci-remediation-plan.md) and original [review](documentation-ci-review.md). This report records DCI-1 and DCI-2 separately; later qualification entries supersede intermediate pending states.

## DCI-1: semantic Markdown routing

The classifier now protects seven semantic Markdown inputs: viewer API/status plus all five current status-navigation destinations. They require full checks for both push and PR comparisons while remaining in changed-Markdown link/format QA. A docs-mode artifact naming a protected input is rejected. The consumer-inventory regression resolves the status page's actual role targets, so future unprotected target changes fail full CI.

The inventory audit covered Python/browser tests, library and verification scripts, default notebook code cells and package metadata. Root entrypoints and the package README already require full checks. No executable Markdown consumer was found in the default notebook cells, library or verification scripts. Ordinary report prose links remain eligible; this is explicit policy, not inferred dependencies. The [routing guide](documentation-ci.md) records each protected input and consumer.

All 17 new semantic regression cases failed on the preceding implementation. They cover seven paths on push/PR, the actual target inventory and both actual R140 entrypoint cases: valid existing URLs cannot hide a broken required label. After the fix, **81 focused cases pass per pinned stack** (minimum: 13 warnings; current: none). Existing gate/CLI, Git range, provider-bootstrap and stdout-isolation checks remain included. The initial container attempt caught old status-page copies; documentation/entrypoint inputs were refreshed before the successful rerun. No assertion was weakened or skipped.

Evidence remains ignored under build/quality/documentation-ci-review/: semantic-before.log, semantic-minimum.log and semantic-current.log. Final root/library and hosted qualification remain pending at this first work-block checkpoint.

## DCI-2: parenthesized link destinations

The link extractor now scans destinations with an iterative parenthesis-depth counter. Escaped ASCII punctuation is decoded without changing depth, angle-bracket destinations can contain spaces, and whitespace separates optional titles. Both inline and reference destinations use the same scanner. No renderer/runtime dependency was added; full CommonMark, multiline constructs, anchors and remote links remain outside the stated QA scope. Existing local containment, missing-target, fence and inline-code behavior is retained.

Of 28 new parser regression cases, **15 failed and 13 passed before the fix**. Afterward **109 focused checks pass per pinned stack** (minimum: 13 warnings; current: none), including all 45 new semantic/parser cases. Coverage includes three nested levels, escaped parentheses/brackets, a literal escaped unmatched parenthesis, angle-bracket spaces, URL-encoded parentheses with an anchor, all three title delimiters, two same-line links, excluded examples, and genuinely missing/outside targets. Evidence: parentheses-before.log, parentheses-minimum.log and parentheses-current.log under the same ignored evidence directory. Final broader verification and publication are recorded below after completion.

## Final local qualification and publication

Implementation source **237e9db092d011891f9af7e7649e5258201add6e** includes DCI-1 (393b2f5) followed by DCI-2 (237e9db), the recorded plan (bf39b73), and the previously local review (fa99f93). The following results-only commit does not change those implementation or semantic inputs.

| Verification | Minimum | Current |
| --- | --- | --- |
| Full root/library Python suite | 2,885 passed; 7,083 warnings | 2,885 passed; 7,072 warnings |
| JUnit failures / errors / skips | 0 / 0 / 0 | 0 / 0 / 0 |
| Focused CI regressions | 109 passed | 109 passed |
| Chromium + WebKit rendered status navigation | 4 passed | 4 passed |
| Independent MarkdownIt destination comparison | 16 matched | 16 matched |
| Notebook structure/kernel/cleared-output checks | 69 notebooks + template passed | 69 notebooks + template passed |
| Exact Git/source input audit | 156 matched | 156 matched |

Minimum identity: Python 3.12.16, Panel 1.11.0, Param 2.1.0, Plotly 5.24.0, Bokeh 3.10.2, NumPy 1.26.0, NetworkX 3.2. Current identity: Python 3.15.3, Panel 1.12.0, Param 2.6.0, Plotly 7.3.0, Bokeh 3.10.2, NumPy 2.5.5, NetworkX 3.7. Dependency pins were not changed. Warnings are retained, not suppressed as skips or failures. Browser navigation selected four cases per stack; it does not represent rerunning all 4,536 browser cases. Notebook checks here are structural, not fresh execution of every notebook.

The 156-input audit compares committed Git blobs, the host worktree and both containers, including all seven protected Markdown inputs. Independent rendered hrefs agree with the scanner for all 16 inline/reference examples. The actual R140 semantic-break histories prove generic link QA cannot authorize omitting semantic checks. Existing role failure/cancellation, synthetic PR provenance, CLI artifact isolation and conservative-range tests remain passing. The publication range from f29c63a correctly selects full CI and all changed Markdown passes generic QA.

Local evidence is under ignored build/quality/documentation-ci-review/: full-current/minimum.xml and logs, navigation-current/minimum.log, notebooks-current/minimum.log, remediation-source-manifest.json, source/renderer audit scripts and the failure-before/fix-after logs. No generated outputs, viewer runtime changes, notebook edits, private overrides or branch-protection changes are included.

The canonical push includes fa99f93 and all ordered remediation commits. Native GitHub synchronization and the new full run must be checked after publication. The previous fully green hosted source remains ab18e68 ([Actions 53014551903](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53014551903)); its notebook/full-browser results are not relabelled as fresh qualification of this correction. New hosted results are pending until their own exact-source jobs complete. Avoid publishing another report while that full run is active, because branch concurrency cancels superseded runs.

**Rating: provisionally 4.8/5**, up from the review's 4.7: both confirmed defects are closed with regression sensitivity, both-stack full Python checks and rendered documentation verification. Full hosted acceptance remains pending. Higher ratings still require the previously identified representative viewer latency/retained-memory and external native platform/screen-reader/GPU evidence. The custom extractor remains a bounded subset of Markdown, and the semantic-input policy requires maintenance when consumers change; neither is a full renderer or automatic dependency graph. Remaining viewer performance/camera work is approximately 3-6 focused Codex hours, plus hosted waits and any newly discovered failures; external qualification has no reliable implementation-only deadline.
