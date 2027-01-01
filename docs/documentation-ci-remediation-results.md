# Documentation CI remediation results

Follow the [ordered plan](documentation-ci-remediation-plan.md) and original [review](documentation-ci-review.md). This report records DCI-1 and DCI-2 separately; later qualification entries supersede intermediate pending states.

## DCI-1: semantic Markdown routing

The classifier now protects seven semantic Markdown inputs: viewer API/status plus all five current status-navigation destinations. They require full checks for both push and PR comparisons while remaining in changed-Markdown link/format QA. A docs-mode artifact naming a protected input is rejected. The consumer-inventory regression resolves the status page's actual role targets, so future unprotected target changes fail full CI.

The inventory audit covered Python/browser tests, library and verification scripts, default notebook code cells and package metadata. Root entrypoints and the package README already require full checks. No executable Markdown consumer was found in the default notebook cells, library or verification scripts. Ordinary report prose links remain eligible; this is explicit policy, not inferred dependencies. The [routing guide](documentation-ci.md) records each protected input and consumer.

All 17 new semantic regression cases failed on the preceding implementation. They cover seven paths on push/PR, the actual target inventory and both actual R140 entrypoint cases: valid existing URLs cannot hide a broken required label. After the fix, **81 focused cases pass per pinned stack** (minimum: 13 warnings; current: none). Existing gate/CLI, Git range, provider-bootstrap and stdout-isolation checks remain included. The initial container attempt caught old status-page copies; documentation/entrypoint inputs were refreshed before the successful rerun. No assertion was weakened or skipped.

Evidence remains ignored under build/quality/documentation-ci-review/: semantic-before.log, semantic-minimum.log and semantic-current.log. Final root/library and hosted qualification remain pending at this first work-block checkpoint.
