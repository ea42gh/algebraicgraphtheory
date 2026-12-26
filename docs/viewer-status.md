# Current viewer status

This is the shared contributor entry point from README and AGENTS. For the latest
corrective work, use the [implementation plan](viewer-r143-plan.md) and
[validation results](viewer-r143-results.md). The results own exact source
revisions, dependency snapshots, test counts, hosted conclusions and the rating;
this page deliberately does not duplicate those changing values.

The latest [independent review](viewer-r141-r142-followup-review.md) assesses R141–R142
and identifies R143 in the preceding implementation. It records the supported scope, observed
hosted state and remaining release qualification. Earlier review reports and
remediation results in docs are dated evidence, not an active queue.
[Historical handoffs](archive/viewer-handoffs.md) preserve the old contributor
notes and README index explicitly as history.

Consult [dependency compatibility](viewer-compatibility.md) before updating the
pinned stacks or private framework adapters. GitLab remains canonical; its native
[GitHub mirror](github-mirror.md) runs hosted CI. Qualify exact source commits;
a passing predecessor or an in-progress run is not final-source acceptance.

The remaining release gates include private-adapter maintenance, advertised
version/platform qualification, representative latency/retained-memory budgets,
native Windows/macOS keyboard/focus, spoken screen-reader and physical GPU lifecycle checks.
The author retains the license and release decisions. The linked results state
which checks have actually completed and which remain open.

For APIs and verification commands use [CONTRIBUTING](../CONTRIBUTING.md),
[viewer API](viewer-api.md), [lifecycle](viewer-lifecycle.md),
[control matrix](viewer-control-matrix.md) and
[settings inventory](viewer-settings-inventory.md).
