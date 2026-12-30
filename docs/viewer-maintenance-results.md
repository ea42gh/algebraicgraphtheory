# Viewer lifecycle maintenance results

Implementation and local qualification are complete. Follow the [plan](viewer-maintenance-plan.md) and [predecessor review](viewer-r172-r173-review.md). Prior hosted acceptance at 4e43096 is labelled separately from this source.

## Changes and justification

The three review probes are shipped in slider_commits.test.cjs: concurrent distinct-ticket cancellation, failed old cancellation/new-ticket isolation, and a valid zero-valued handle. They pin existing behavior. Isolated mutations make exactly one of these tests fail for each targeted mistake: an installation-wide cancellation guard, stale callback consumption and handle truthiness. Two additional before/after-effect cases verify nested distinct-root observations defer physical disconnection until every provider returns; a premature-disconnect mutation makes both fail. Controls mutate isolated copies, never the production source or browser environment.

Three redundant scalar variables are removed. The existing per-view lifecycle record is now authoritative for retired and closing state; the initializer's disposed Param remains intact. In-flight observation count is derived from observingRoots.size, since same-root acquisition is guarded and each provider scope removes its exact root in finally. Busy remains a depth counter, and ready, frame ticket guards, callback ownership, confirmed/pending roots and reconciliation serial remain distinct obligations. No generic framework, public API, scheduler contract, dependency floor or new private override is introduced.

| Removed duplicate | Authoritative state | Why equivalent |
| --- | --- | --- |
| Local disposed boolean | lifecycle.retired | Every write previously set both together; all per-view retirement reads now agree. |
| Local closing boolean | lifecycle.closing | Both previously bracketed the same terminal release call and finally block. |
| In-flight observation counter | observingRoots.size | Same-root entry is guarded; each exact root is added before and removed after its provider call, including failure/reentry. |

All 1,068 shipped JavaScript tests pass locally on Node 25.2.1, including the three promoted probes and two focused observation cases. The new browser selection passes 12 cases on each stack across Chromium/WebKit and 2D/3D. It uses actual frame handles; the zero case translates one real handle to zero only within the scoped test scheduler. Owned late/pending work is zero after close, terminal phases are coherent, post-close caller scheduling works, and normal native Height input still updates the live viewer. A pre-existing caller frame is covered by the promoted Node probe; the subsequent review identifies a native before-cleanup witness as a follow-up. Both actual core kernels execute the companion with 12 fresh maintenance packets each. Native packets are acceptance evidence only after source, frontend, JUnit and clean backend provenance checks.

The existing companion is extended, output-cleared and preserved under its original name; no new course notebook is added. Linux software-rendered browser tests do not establish native desktop, spoken AT or physical GPU qualification. Python close remains a disposal request rather than a cross-language physical acknowledgement; out-of-contract effect-then-throw scheduler wrappers retain logical safety only. Saved upstream candidates and retired adapters remain unchanged.

## Final qualification

Both stacks pass 2,773 Python tests with zero failures/errors/skips and execute all 69 course/viewer notebooks with exact source cells, every nonempty code cell run and no error outputs. Metadata/template checks cover 70 files. Actual core interpreter paths and absence of browser extras are verified for every launched kernel. The companion also executes with 12 fresh maintenance packets per stack.

Source and isolated-wheel smoke pass installed imports and 2D/3D GUI construction with one publication per dimension and matching pinned versions. All 35 runtime Python/JavaScript assets and the 4,611-byte README match source. Independent final audits pass both stacks. Existing dependency/kernel warnings remain visible.

| Stack | Python | Panel | Param | Plotly |
| --- | --- | --- | --- | --- |
| Minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 |
| Current | 3.15.3 | 1.12.0 | 2.6.0 | 7.3.0 |

Both stacks pass 124 affected browser executions: 12 new maintenance cases and 112 adjacent generation, frame, observer, camera, remount and close histories. There are zero failures/errors/skips, 124 fresh closed/error-free frontend receipts per stack and two clean backend logs per stack with acknowledged connections=0 shutdown. Independent audit matches fresh native packet identities with frontend receipts and actual JUnit IDs. Each of the three maintenance modes has four native witnesses per stack. The companion inspects these 12 fresh packets using the actual pinned core interpreter without browser extras.

Runtime/test/course source is **bab17bb2eeb237063a94844956f528f7661ad9b3**. All 148 selected runtime/test/course/packaging/CI files match exact Git and both containers after normalized text comparison. The following qualification commit changes documentation only. Generated logs, XML/JSON, executed notebooks, distributions and sensitivity copies remain ignored under build/quality/maintenance and the corresponding container result directories.

Publication is one verified batch to canonical GitLab followed by its native GitHub mirror. The new exact-head Actions run remains a distinct gate after publication; predecessor hosted success does not qualify this source. Local JavaScript uses Node 25.2.1; the new hosted Node 22 run must pass independently.

## Assessment

**4.7/5 overall**, unchanged after rounding. Correctness 4.8, lifecycle/failure handling 4.8, maintainability 4.6, performance evidence 4.6 and compatibility qualification 4.8 average to 4.72. Maintainability improves from 4.5: three duplicate state variables are removed with explicit invariants and focused regression/sensitivity coverage. This is an implementation assessment, not an independent review or release certification.

The maintenance package is complete in this Codex session. The initial local-work estimate was 30–60 minutes. Measured local implementation and qualification took approximately 16 minutes from plan creation through publication preparation; hosted CI runs separately after push. This is wall-clock task timing, not a latency benchmark or billing estimate. No new latency/memory improvement is claimed from removing duplicate state. Remaining focused work is measured performance/memory profiling and a capped camera-timeout investigation. Hardware qualification and public-adapter retirement remain separate dependencies.


## Subsequent independent review

The [maintenance review](viewer-maintenance-review.md) confirms the state simplification and identifies two low-priority witness-timing improvements: native pre-existing caller-frame survival and the exact outer-observation return boundary. No production regression was confirmed. It retains the 4.7/5 rating and records current Actions status plus practical Codex session budgets; the earlier implementation assessment and local timing above remain dated evidence.


## Witness timing follow-up

The [timing plan](viewer-witness-timing-plan.md) and [results](viewer-witness-timing-results.md) address the pre-existing caller-frame and outer-observation boundary findings. They also record the final predecessor Actions failure and the CSS-readiness correction. Earlier in-progress checkpoints above remain dated evidence. Production and packaging are unchanged by this follow-up.
