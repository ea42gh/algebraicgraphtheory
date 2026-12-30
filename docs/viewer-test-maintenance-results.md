# CSS and nested-observation test maintenance results

Implementation and local qualification are complete. Follow the [plan](viewer-test-maintenance-plan.md) and [review](viewer-witness-timing-review.md). Changes are confined to tests, the existing notebook and documentation; production, packaging, dependency floors and private adapters remain unchanged from f952ca0.

## Implementation

The linked-projection browser test and held-CSS probe share `_assert_linked_projection`, an undecorated helper. Neither test calls another test. The held-CSS probe saves the bound page method and monkeypatches only that page instance, delegating to its real readiness polling. It still samples the baseline only after stylesheet readiness and issues exactly one trusted click. Other pages and the Page class are untouched. The core ordering regression extracts both wrapper and helper without importing browser extras; a new coupling regression rejects the preceding test source. It checks both helper reuse and page-scoped interception.

Nested-observation fallback cleanup now calls a small test-only JavaScript helper. Every caller, disposer, observer and host release is attempted independently. An existing primary Error is rethrown with its identity preserved; otherwise cleanup failures are reported together as AggregateError. Acceptance snapshots remain before fallback cleanup. The actual production disposer is unchanged.

Native regression cases deliberately fail disposal and the first observer disconnect. They require both observers and both hosts to be attempted, the caller cancelled and no hosts left connected. After cleanup, mutations in the detached shadow roots must queue zero records, proving physical observer disconnection. Cases with an original witness error require that exact object to survive; cases without one require both cleanup errors in order. These controlled failures are expected regression inputs, not hidden product failures. An isolated Node comparison passes healthy helper behavior and rejects both preceding sequential-cleanup histories. No test-only fault is installed in production.

The existing cleared companion notebook inspects `observation-cleanup` packets alongside exact nested-observation ledgers. A new Markdown cell has a stable cell ID. No new notebook is added and the 69-notebook inventory is unchanged.

## Fresh local qualification

| Check | Minimum stack | Current stack |
| --- | --- | --- |
| Root integration | 260 passed | 260 passed |
| Notebook/template metadata | 70 valid | 70 valid |
| Affected native cases, Chromium/WebKit and 2D/3D | 36 passed | 36 passed |
| Stronger post-cleanup mutation verification | 8 passed | 8 passed |
| Companion with fresh observation/cleanup evidence | 16 packets executed | 16 packets executed |

The stacks remain Python 3.12.16/Panel 1.11.0/Param 2.1.0/Plotly 5.24.0 and Python 3.15.3/Panel 1.12.0/Param 2.6.0/Plotly 7.3.0; Bokeh 3.10.2 on both. Actual pinned core kernels execute the notebook without browser extras. Final metadata checks and companion execution include the stable cell ID; committed outputs are cleared.

The initial affected selection comprises 12 linked-projection cases, eight document/shadow CSS probes, eight observation-boundary cases and eight cleanup-failure cases. All pass. The last eight are rerun after strengthening the physical-disconnection assertion: final-source acceptance therefore covers **36 distinct cases per stack**, with **44 successful executions per stack** recorded across the two selections. The first run's weaker cleanup observations are superseded by the final eight-case receipts. No failure, error or skip occurs. Existing pytest class-fixture deprecation warnings remain reported, not suppressed.

All 44 frontend receipts per stack are closed/error-free. Both server groups per stack acknowledge zero connections and have clean lifecycle logs. Audit matches actual JUnit IDs, frontend identities and native packet filename hashes. The companion receives eight nested-observation packets and eight final cleanup packets. It does not confuse intentional fault evidence with healthy caller acceptance.

The new coupling regression was run against isolated predecessor source and rejected it. The isolated cleanup control rejects both old sequential-release histories; the healthy helper passes. Source checks cover all 148 selected runtime/test/course/packaging/CI files across the worktree and both containers. Exact committed-source qualification is recorded below. Generated traces, JUnit, receipts, executed notebooks, downloaded hosted artifacts and controls remain ignored under `build/quality/test-maintenance` and corresponding container directories.

## Hosted evidence and scope

Follow-up [Actions 52838769821](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52838769821) targets f952ca0, before this maintenance change. Both core jobs and hosted JavaScript have succeeded. Their downloaded core artifacts independently confirm **2,774 Python tests, 69 exact-source executed notebooks, correct pins and no browser extras per stack**. Source/wheel 2D/3D smoke checks pass, and all 35 runtime assets plus the 4,611-byte README match exact predecessor Git. This is predecessor evidence for unchanged production/package assets, not a fresh full-library run of these revised tests. Browser and aggregate final conclusions are recorded at publication below.

Production and dependency changes did not justify rerunning the identical full local library/package matrix. New-source affected root/notebook/browser checks above are fresh. The newly triggered exact-head hosted matrix after push remains a separate qualification gate. No passing predecessor is relabelled as final-source acceptance.

## Assessment

**4.7/5 overall**, unchanged after rounding. Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.7, performance evidence 4.6 and compatibility qualification 4.7 average to 4.72. Maintainability improves: shared assertions no longer depend on a decorated test or a class-wide interception, and failed test cleanup attempts all resources while retaining the original failure. No runtime workaround, public API change or new private adapter was added. Existing adapter debt stays in the retirement register; no new upstream defect or submission is established.

These two review findings are complete. There are zero confirmed production fixes from that review remaining. Measured performance/observer/retained-memory budgets and the bounded camera-timeout investigation are the next useful work, roughly 3–6 focused local Codex hours including one justified optimization, plus hosted CI or discovered failures. Native Windows/macOS controls, spoken screen readers and physical GPU behavior remain external qualification gates. Linux software-rendered browser tests cannot establish those results. Further test permutations alone would not raise the rating materially.


## Final source and predecessor qualification

Implementation/test/notebook source is **9b9e797c10b3ca8c90d95478e8df6d0a8f3b031b**. All 148 selected files match exact committed Git and both verified containers after normalized text comparison. The committed companion is output-cleared; runtime, package metadata and CI compare unchanged with f952ca0. This qualification commit changes documentation only.

Predecessor Actions **52838769821 is fully green: all 12 jobs succeeded**. All eight downloaded browser JUnit reports independently pass **564 cases each, 4,512 total**, with zero failures/errors/skips, 4,512 matching closed/error-free frontend receipts and 16 clean backend lifecycle logs. The eight source-qualified shard receipts pass the repository's exact-source coverage validator; its result matches the hosted aggregate summary. Both predecessor core artifacts pass the independent package/notebook audit described above. This completes hosted qualification of the preceding caller-frame, nested-observation and CSS-readiness fixes at f952ca0.

Publish the local review, implementation and qualification together to canonical GitLab and synchronize the native GitHub mirror. The new exact-head Actions workflow triggered by that publication remains a separate pending gate for this test-maintenance source. No further runtime or dependency change is included. Overall rating remains **4.7/5**; completed predecessor CI improves qualification confidence without establishing the remaining performance or native-platform gates.
