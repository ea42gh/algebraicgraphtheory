# R172–R173 results

Implementation and local qualification are complete. Follow the [ordered plan](viewer-r172-r173-plan.md) and [independent review](viewer-r168-r171-review.md). The successful predecessor Actions run does not qualify new changes.

## Hosted predecessor audit

All twelve jobs of Actions 52774653679 pass at exact 86ecdd8. Independent artifact inspection confirms 2,773 Python tests and 68 executed exact-source notebooks per core lane; pinned versions, no optional browser extras in core, source/isolated-wheel 2D/3D smoke and all 35 runtime assets plus the 4,611-byte README match Git. All eight browser shards pass 546 actual cases each: 4,368 executions, zero failures/errors/skips, closed/error-free frontends and clean acknowledged connections=0 shutdown. Independent/embedded receipts agree with actual JUnit IDs and exact source; all four 1,092-case lanes have disjoint/full 546/546 coverage, independently recomputed equal to the hosted aggregate. Hosted Node 22 passes all 1,045 JavaScript cases. This qualifies the predecessor only.

## R172 — completed local step

Cancellation has a ticket-specific in-flight guard, cleared in finally. Reentrant reconciliation, disposal and notification cannot recursively cancel that ticket. Cancellation failure retains retry ownership; a dequeued old callback still cannot consume a newer ticket. No global busy return, framework method patch or new disposal mechanism is added.

Twelve new JavaScript cases pass (eight fail against the preceding script; four notification cases are positive controls). The full JavaScript suite passes 1,057 cases. Both stacks pass 40 browser cases: 24 real-frame reentry histories, eight adjacent R170 cases and eight remount/size/close cases. Each run has zero failures/errors/skips, 40 closed/error-free frontend receipts and clean acknowledged backend shutdown. Both actual pinned core kernels execute the cleared companion, including inspection of 24 fresh R172 packets per stack.

Initial new browser evidence writing failed with a missing hashlib import after interaction assertions passed; those runs were interrupted and the import corrected before the final clean 40-case runs. Initial companion cleanup checks dereferenced renderer/service through GUI attributes that close intentionally clears; the notebook now retains the exact child owners before close and verifies their released state. These are test/notebook authoring failures, not product defects; final validation does not hide them with skips. Raw attempts remain ignored.

R173 and final qualification are recorded below.

## R173 — completed local step

The production bridge continues to use native requestAnimationFrame/cancelAnimationFrame. Its source and lifecycle documentation now state the required acquisition contract: return the handle, or fail without queuing work. Supported no-effect acquisition failure is reported and later requests recover. A custom effect-then-throw wrapper without a handle lies outside the contract; its late callback is logically inert, while physical completion is not certified. Unknown opaque handles are not guessed. Python close remains a disposal request, not a cross-language physical acknowledgement.

Six added JavaScript tests pin supported request failures through no reentry, reconciliation, disposal and notification, plus unsupported late callbacks before/after close and newer-ticket isolation. They are positive controls for existing behavior, rather than a claim of a runtime change or failure-before-fix sensitivity. The full final JavaScript suite passes 1,063 cases on local Node 25.2.1. R173 changes comments/documentation and tests, without adding uncertain-work bookkeeping or altering native scheduling behavior.

Both stacks pass 48 browser cases: eight new R173 histories, 24 R171 observer/API cleanup histories and 16 repeated/rapid/angular/pointer camera histories. Each run has zero failures/errors/skips, 48 closed/error-free frontends and clean acknowledged connections=0 backend shutdown. Four new cases per stack exercise supported acquisition failure/recovery; four deliberately exercise unsupported wrappers and certify logical safety only. Both actual core kernels execute the companion with 32 matching native packets spanning R172/R173. Independent audit matches packet identities with fresh frontend receipts and actual JUnit IDs.

Final full-source qualification is recorded below.

## Final source qualification

Runtime/test/course source is **165436efb0cbc43a5bc453ff643d45d0388c28b6**. All 148 selected runtime, test, notebook, packaging and CI files match exact Git and both containers after normalized text comparison. The companion is output-cleared in Git. R172 is cc90a54; R173 is 165436e. The subsequent qualification commit changes documentation only. Raw JUnit, JSON, notebook execution copies, source/wheel artifacts, hosted downloads and sensitivity probes remain ignored under build/quality/r172-r173 and the corresponding container result directories.

Both stacks pass **2,773 Python tests**, with zero failures/errors/skips, and execute **69 exact-source notebooks**, with every nonempty code cell executed and no error outputs. Metadata/template checks pass for 70 files. Actual core interpreter proof and absence of browser extras are checked for each kernel. Source and isolated-wheel smoke pass both dimensions with one GUI publication each, matching pinned versions, all 35 Python/JavaScript assets and the 4,611-byte README equal to source. Independent final artifact audits pass both stacks. All **1,063 JavaScript tests** pass locally on Node 25.2.1.

The companion also executes on both actual core kernels against 32 fresh native packets per stack, with exact frontend/JUnit identity matching. Native acceptance comprises 24 R172 cancellation histories plus four supported R173 request histories; the four unsupported-wrapper histories qualify logical safety only. No physical-completion claim is made for those unsupported cases.

The verified batch is published to canonical GitLab and its native GitHub mirror at 4e43096. [Follow-up Actions 52785828250](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52785828250) now passes all twelve jobs. Independent audit confirms 2,773 Python tests and 69 executed exact-source notebooks per core lane, source/isolated-wheel equality, 1,063 Node 22 tests and 4,432 browser executions with clean teardown and full exact-source shard coverage. The [subsequent independent review](viewer-r172-r173-review.md) records the artifact audit, closed findings, 4.7/5 rating and updated remaining-work estimate. This supersedes the pending hosted status recorded at publication.

| Stack | Python | Panel | Param | Plotly |
| --- | --- | --- | --- | --- |
| Minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 |
| Current | 3.15.3 | 1.12.0 | 2.6.0 | 7.3.0 |

Per-step local browser selections total **88 actual executions per stack** across Chromium/WebKit and 2D/3D, without repeating identical R172 checks after R173's comment/contract-only production change. New histories cover cancellation reentry, supported acquisition failure, bounded unsupported-wrapper safety and adjacent frame, observer, camera, size, remount and close behavior. Each step's receipts and acknowledged backend shutdown were audited independently. Broad new-source browser coverage remains the new hosted matrix's responsibility; green predecessor artifacts are not relabelled as new-source acceptance.

Local platform: Linux aarch64 software rendering. No native desktop, spoken assistive-technology or physical GPU qualification is inferred. Existing dependency/kernel warnings remain visible. There is no new measured latency/memory claim, dependency floor change, public API break, framework patch or upstream submission. Saved Panel candidates remain deferred.

## Rating and accelerated remaining schedule

**4.7/5**, unchanged overall. Correctness 4.8, lifecycle/failure handling 4.8, maintainability 4.5, performance evidence 4.6 and compatibility qualification 4.8 average to 4.7. Confidence in cancellation ownership and the scheduler contract improves; the small boundary closure does not resolve private adapter debt, representative p95/retained-memory budgets, deployed-platform evidence or the older unlocalized rapid-camera timeout.

The immediate 1–2-day work package from the review is complete in this focused implementation/qualification session. Independent stacks/checks run concurrently, source is frozen once, browser selections cover affected boundaries, and a single publication batch avoids restarting hosted CI per local step. Contract scope is fixed; further synthetic fault permutations require evidence of a supported contract gap.

The remaining focused local schedule is **4–6 engineer days**, compared with the earlier broader 5–11-day estimate: 1–2 days for lifecycle invariant documentation/selective simplification, 2–3 days for matched observer/update latency and retained-memory budgets, and one capped day to reproduce/localize the retained camera timeout before re-estimating any fix. These are engineering-effort estimates, not measured execution times or a fixed quote. Reuse unchanged evidence with its source label and rerun checks when changes/failures justify them.

Native platform/AT/GPU qualification remains an additional 1–3 days with access; public adapter retirement remains a separate 2–6 engineer-week program with uncertain upstream agreement/release waits. Those dependencies cannot be removed by shortening a local test run. Improve the rating through supported public integration paths, measured performance and real deployed-platform evidence.
