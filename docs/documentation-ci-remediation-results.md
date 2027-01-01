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
