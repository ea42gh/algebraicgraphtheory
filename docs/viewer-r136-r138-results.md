# R136–R138 results

Scope and order: [plan](viewer-r136-r138-plan.md). Baseline runtime `3c711ca`;
[independent review](viewer-r132-r135-review.md) assessed it at 4.5/5.

## Hosted entry qualification

[Follow-up 50702878098](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50702878098)
completed successfully at exactly `3c711ca`: all seven required jobs passed.
Both dependency endpoints passed compatibility, all four browser jobs passed
851 cases each, and all 877 shipped JavaScript cases passed. This supersedes the
review checkpoint's five successes/two active jobs without rewriting that
historical observation. New remediation source requires its own hosted run.

## R136 — camera receipt order

Accepted commands receive local receipt order before payload/scheduler reads.
Pending scalar-camera fields retain the newest overlapping receipt and accept
older disjoint contributions. Metadata is bounded to the 11 supported camera/
revision fields per pending segment, cleared when work starts or is disposed.
Camera payload validation and enqueue use the same detached scalar snapshot.
Per-source token rejection, ordinary command/render/axis barriers, one pending
promise and rejection visibility remain intact. Arbitrary mutation of hidden
promise graphs is outside the finite supported inspection boundary.

The eight new expected-state JavaScript regressions produce two failures and six
controls on the baseline. All 885 shipped JavaScript cases pass after correction,
including existing burst/barrier/disposal tests. Both pinned stacks pass all 452
cleanup cases and 62 notebook/template source checks and execute the new companion,
lifecycle and signal notebooks. Eleven native camera cases per engine/endpoint
pass (44 executions), covering overlapping/disjoint reentry, bounded shared bursts
and first-drag/save/restore controls under unchanged strict error/shutdown gates.
The actual 3D camera is checked again after a caller/server round trip.

The companion's kernel publication experiment explicitly selects the owned
non-linked pane path. The initial draft used the default linked path, where
Panel owns publication and the owned initializer request is absent; its assertion
failed and was corrected before acceptance. This changes the experiment, not
production routing. Raw baseline/validation evidence stays ignored under
`build/quality/r136*` and `build/executed/r136-final`.
