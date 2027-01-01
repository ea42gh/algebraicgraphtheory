# Current viewer status

This is the shared contributor entry point from README and AGENTS. For the latest
corrective work, use the [implementation plan](viewer-falsy-cleanup-plan.md) and
[validation results](viewer-falsy-cleanup-results.md). The results own exact source
revisions, dependency snapshots, test counts and hosted conclusions;
this page deliberately does not duplicate those changing values.

The latest [independent review](viewer-falsy-cleanup-review.md) assesses the
falsy-value cleanup preservation and records findings, a rating and an updated work estimate.
The current
implementation results record which findings are now addressed and the updated
assessment. The linked results
distinguish completed checks for an exact source revision, predecessor evidence,
and pending hosted runs. Read their recorded source and run status before treating
checks as qualification. Earlier review reports and remediation results in docs
are dated evidence, not an active queue.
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


The [deferred upstream and retirement register](viewer-upstream-retirement.md)
saves Panel PR possibilities and removal gates for active compatibility code.
Those candidates are not authorization to file upstream submissions.

The [performance and camera investigation](viewer-performance-camera-results.md) records matched two-stack core/browser measurements, exact bulk-color optimization and a cleared verification notebook. The 100 ms software-rendered browser p95 goal remains unmet; the retained rare camera timeout was not reproduced in forty fixed native cases and remains unlocalized. Selected warmed close cycles released all tracked owned objects. These measurements do not close the native platform/GPU release gates.
