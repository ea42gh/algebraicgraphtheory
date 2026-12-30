# R172–R173 results

Implementation and qualification are in progress. Follow the [ordered plan](viewer-r172-r173-plan.md) and [independent review](viewer-r168-r171-review.md). The successful predecessor Actions run does not qualify new changes.

## Hosted predecessor audit

All twelve jobs of Actions 52774653679 pass at exact 86ecdd8. Independent artifact inspection confirms 2,773 Python tests and 68 executed exact-source notebooks per core lane; pinned versions, no optional browser extras in core, source/isolated-wheel 2D/3D smoke and all 35 runtime assets plus the 4,611-byte README match Git. All eight browser shards pass 546 actual cases each: 4,368 executions, zero failures/errors/skips, closed/error-free frontends and clean acknowledged connections=0 shutdown. Independent/embedded receipts agree with actual JUnit IDs and exact source; all four 1,092-case lanes have disjoint/full 546/546 coverage, independently recomputed equal to the hosted aggregate. Hosted Node 22 passes all 1,045 JavaScript cases. This qualifies the predecessor only.

## R172 — completed local step

Cancellation has a ticket-specific in-flight guard, cleared in finally. Reentrant reconciliation, disposal and notification cannot recursively cancel that ticket. Cancellation failure retains retry ownership; a dequeued old callback still cannot consume a newer ticket. No global busy return, framework method patch or new disposal mechanism is added.

Twelve new JavaScript cases pass (eight fail against the preceding script; four notification cases are positive controls). The full JavaScript suite passes 1,057 cases. Both stacks pass 40 browser cases: 24 real-frame reentry histories, eight adjacent R170 cases and eight remount/size/close cases. Each run has zero failures/errors/skips, 40 closed/error-free frontend receipts and clean acknowledged backend shutdown. Both actual pinned core kernels execute the cleared companion, including inspection of 24 fresh R172 packets per stack.

Initial new browser evidence writing failed with a missing hashlib import after interaction assertions passed; those runs were interrupted and the import corrected before the final clean 40-case runs. Initial companion cleanup checks dereferenced renderer/service through GUI attributes that close intentionally clears; the notebook now retains the exact child owners before close and verifies their released state. These are test/notebook authoring failures, not product defects; final validation does not hide them with skips. Raw attempts remain ignored.

R173 and final-source qualification remain in progress.

## R173 — completed local step

The production bridge continues to use native requestAnimationFrame/cancelAnimationFrame. Its source and lifecycle documentation now state the required acquisition contract: return the handle, or fail without queuing work. Supported no-effect acquisition failure is reported and later requests recover. A custom effect-then-throw wrapper without a handle lies outside the contract; its late callback is logically inert, while physical completion is not certified. Unknown opaque handles are not guessed. Python close remains a disposal request, not a cross-language physical acknowledgement.

Six added JavaScript tests pin supported request failures through no reentry, reconciliation, disposal and notification, plus unsupported late callbacks before/after close and newer-ticket isolation. They are positive controls for existing behavior, rather than a claim of a runtime change or failure-before-fix sensitivity. The full final JavaScript suite passes 1,063 cases on local Node 25.2.1. R173 changes comments/documentation and tests, without adding uncertain-work bookkeeping or altering native scheduling behavior.

Both stacks pass 48 browser cases: eight new R173 histories, 24 R171 observer/API cleanup histories and 16 repeated/rapid/angular/pointer camera histories. Each run has zero failures/errors/skips, 48 closed/error-free frontends and clean acknowledged connections=0 backend shutdown. Four new cases per stack exercise supported acquisition failure/recovery; four deliberately exercise unsupported wrappers and certify logical safety only. Both actual core kernels execute the companion with 32 matching native packets spanning R172/R173. Independent audit matches packet identities with fresh frontend receipts and actual JUnit IDs.

Final full-source qualification remains in progress.
