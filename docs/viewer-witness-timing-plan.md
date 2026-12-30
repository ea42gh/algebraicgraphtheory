# Caller-frame and nested-observation witness timing plan

Baseline: 33edec5 runtime/test/course implementation bab17bb, with review documentation in local 73652be. Follow [the maintenance review](viewer-maintenance-review.md). At planning time Actions 52808921276 was still running; its Node 22 job passed 1,068 tests. It has now completed with one linked-projection browser failure, diagnosed and corrected below. The [results](viewer-witness-timing-results.md) distinguish that predecessor failure from fresh corrected-source qualification.

1. Queue a native independent caller frame before owned cleanup in maintenance and adjacent R170/R172/R173 witnesses. Record that it was pending at the cleanup boundary, await a separate native barrier afterward and assert exactly one caller delivery. Keep test-owned cleanup separate from accepted snapshots. Add an intentional caller-cancellation control that demonstrates the witness rejects lost pending work without hanging on its cancelled promise.
2. Assert zero disconnects immediately after inner reconciliation returns while the outer observation provider is still in flight. Verify both before/after-effect cases reject early disconnect. Add real-native nested-observation browser witnesses with exact inner/outer/physical-disconnect boundary receipts.
3. Extend the existing cleared companion to distinguish healthy acceptance from intentional caller-sensitivity evidence. Verify relevant JavaScript, root integration/notebook metadata, companion execution and affected native controls on both dependency stacks. Production and packaging assets are unchanged; reuse unchanged full-library/package evidence with its source label and do not claim new full runs.
4. Audit fresh packet/frontend/JUnit identity and clean backend shutdown. Record source parity, results, limitations and rating; commit and push one verified batch to canonical GitLab and the native GitHub mirror. Check remaining predecessor Actions before publication and identify the new exact-head run separately.

No production behavior, public API, dependency floor, provider contract or private adapter is changed. Timed performance work remains a separate next step. This is one bounded test-witness follow-up.


## Hosted failure found during execution

Current-stack WebKit shard 1 of predecessor Actions 52808921276 reports a linked-projection timeout. Its retained trace shows initial state/publications unchanged, a click aimed at a 1,440px-wide button at x=720, and button.css completing during the click; the later screenshot shows a narrow left-aligned button. Reuse the existing document/imported-styles readiness condition before this test's baseline and single physical click. Add a sensitive no-browser-extras ordering regression and held document/shadow CSS native checks. Do not retry input, force state, change production, or increase timeouts. Record the predecessor failure separately from the corrected-source results.
