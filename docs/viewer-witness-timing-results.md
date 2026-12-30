# Witness timing results

Implementation and local qualification are complete. Follow the [plan](viewer-witness-timing-plan.md) and [maintenance review](viewer-maintenance-review.md). This follow-up changes tests, the existing notebook and documentation. Production assets, package metadata, dependency floors, public APIs and provider contracts are unchanged from 33edec5; no private adapter is added or restored.

## Corrected witnesses

R170, R172, R173 and maintenance browser witnesses now queue an independent native caller frame **before** the relevant reconcile/close operation. The R173 witness queues it after any awaited recovery, immediately before disposal. Each records that the caller is still pending at the cleanup boundary, awaits a separate native frame barrier afterward and requires exactly one caller delivery. Test-owned fallback cleanup follows the accepted snapshots. The barrier cannot hang merely because the controlled provider cancelled the caller.

Maintenance cases also exercise an intentionally bad, scoped cancellation provider. These must record zero caller deliveries and the exact expected acceptance rejection. Their packets use `caller-sensitivity`, separate from healthy `maintenance` acceptance. This is negative test evidence, never a successful caller-survival claim. An isolated control moves scheduling back after cleanup: all four targeted controls per stack fail as expected, proving that the corrected negative witness detects the original timing mistake. Temporary control modules are removed afterward and excluded from normal collection.

The existing two JavaScript nested-observation cases now assert zero disconnects immediately after inner reconciliation returns, while the outer provider is still in flight. An isolated early-disconnect mutation failed only one old case but fails both tightened cases; both healthy cases pass. New native tests use real MutationObserver and shadow roots with an external provider stack. Their exact ledger is inner close at depth 2/disconnects 0, outer-before-return at depth 1/disconnects 0, then physical disconnect at depth 0/disconnects 1. Both before/after-effect variants finish with zero observed roots and coherent terminal state. Native Height ArrowRight still changes the live plot once after the controlled histories.

The existing R172/R173 companion notebook inspects these packets, explicitly separating intentional rejection from healthy acceptance. It is committed with cleared outputs and Python metadata. No extra course notebook or framework is introduced.

## Remaining predecessor Actions

[Actions 52808921276](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52808921276), exact 33edec5, is complete: both core jobs, Node 22 and seven browser shards succeeded; current WebKit shard 1 failed. Aggregate browser coverage was skipped because a required shard failed. The downloaded eight browser JUnit reports contain **4,456 executions: 4,455 passed, one failed, zero errors/skips**. All 4,456 frontend receipts are closed/error-free and all 16 retained backend lifecycle logs pass cleanup checks. This is not a green predecessor workflow.

The sole failing case is `test_linked_projection_observers_update_actual_controls_and_layers[2D-webkit-gui]`. Its trace shows the GUI action stayed at its initial dimension/publication state. The browser aimed at the center of a 1,440px-wide button at x=720 while button.css finished loading during the click; the later screenshot shows a narrow left-aligned button. This identifies missing stylesheet readiness before physical input, rather than a backend projection or teardown failure.

The test now awaits the existing document/imported-styles readiness predicate before sampling its baseline and issuing its one trusted click. A no-browser-extras ordering regression fails on the previous test and passes with this correction. Native cases hold CSS in document and shadow roots, confirm no click precedes readiness, then require exactly one trusted loaded-style click and the actual projection result. No input retry, forced state, timeout increase or production patch is involved.

The first held-CSS test fixture raced its request event against the route handler: each initial stack run had 19 passes and one fixture assertion failure. Those results are retained. The final fixture waits for its explicit route-ready signal; the complete 20-case affected selection then passes on each stack. No failure is hidden with a skip or retried gesture.

Both predecessor core artifacts were separately audited: **2,773 Python tests and 69 exact-source notebook executions per stack**, correct pins and core kernels without browser extras, source/wheel 2D/3D smoke publication counts [1, 1], and exact Git provenance for all 35 runtime assets plus the 4,611-byte README. This is unchanged-runtime/package evidence at 33edec5, not a new full-library execution for the corrected tests.

## Fresh local qualification

| Stack | Python | Panel | Param | Plotly |
| --- | --- | --- | --- | --- |
| Minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 |
| Current | 3.15.3 | 1.12.0 | 2.6.0 | 7.3.0 |

Bokeh is 3.10.2 on both stacks. Core environments remain separate from browser extras. Fresh results:

| Check | Minimum | Current |
| --- | --- | --- |
| Root integration tests | 259 passed | 259 passed |
| Notebook/template metadata | 70 passed | 70 passed |
| Timing/observation browser cases | 32 passed | 32 passed |
| Adjacent R170–R173 browser cases | 64 passed | 64 passed |
| Projection/CSS-readiness browser cases | 20 passed | 20 passed |
| Existing companion executed with fresh packets | 72 packets | 72 packets |
| Intentionally late caller controls | 4 rejected as expected | 4 rejected as expected |

All **116 normal browser cases per stack** pass without failures/errors/skips across Chromium/WebKit and 2D/3D. Each has a matching closed/error-free frontend receipt; all three fresh server groups per stack acknowledge zero connections and have clean lifecycle logs. The 72 companion packets comprise 60 healthy caller witnesses (R170 8, R172 24, R173 8, maintenance 12, observation timing 8) and 12 intentional caller rejections. Fresh packet identity is matched against frontend receipts and actual JUnit IDs before notebook inspection. The actual pinned core interpreter executes the companion, without browser extras; source output cells remain cleared.

All **1,068 shipped JavaScript tests** pass locally on Node 25.2.1. The isolated early-disconnect sensitivity comparison rejects one old witness and both corrected witnesses; isolated copies are not acceptance sources. These mutation controls establish witness sensitivity, not new production defects.

All **148 selected runtime/test/course/packaging/CI files** match the worktree and both containers after normalized text comparison. Exact committed-source qualification is recorded below after the implementation commit. The revised tests add one root regression and browser coverage; full new-source hosted qualification must be checked separately after publication. The 69-notebook inventory is unchanged. Generated traces, logs, receipts, JUnit, executed notebooks and isolated controls remain ignored under `build/quality/witness-timing` locally and corresponding container directories.

## Assessment and remaining work

**4.7/5 overall**, unchanged after rounding. Correctness 4.8, lifecycle/test confidence 4.8, maintainability 4.6, performance evidence 4.6 and compatibility qualification 4.7 average to 4.70. Lifecycle evidence improves: the two identified timing gaps now have sensitive native and deterministic regressions. Hosted qualification of the corrected source remains pending; the predecessor failure is diagnosed rather than relabelled as success.

No new runtime hack or upstream bug workaround is introduced. Existing private integration debt remains tracked in the [retirement register](viewer-upstream-retirement.md). No upstream issue or PR is submitted. The browser checks run in Linux software-rendered containers; they do not establish native Windows/macOS input, spoken screen-reader or physical GPU lifecycle acceptance.

The maintenance timing queue is complete, with zero confirmed production fixes left from that review. The next useful work is representative update/observer p50/p95 and retained-memory budgets (45–90 focused Codex minutes), one bounded measured optimization if justified (1–3 hours), and the retained camera timeout investigation (60-minute cap). Allow roughly 3–6 focused local hours, plus hosted CI and external qualification; these are planning budgets, not a release date or billing estimate. Further speculative lifecycle permutations would not justify a higher rating. Improving performance evidence and replacing private integrations with supported APIs offer the strongest path toward 4.8–5.0.


## Exact source and publication

Implementation/test/notebook source is **058f92da9cbb5fb175c59cbfe720f7ace8f030ab**. All 148 selected files match exact committed Git and both verified containers after normalized text comparison; the committed companion has cleared output cells. Runtime, package metadata and CI compare unchanged with 33edec5. The following qualification commit changes this documentation only. Publish the review, implementation and qualification together to canonical GitLab and synchronize its native GitHub mirror. The newly triggered exact-head Actions workflow is a separate pending gate; check its completed results before claiming hosted acceptance.
