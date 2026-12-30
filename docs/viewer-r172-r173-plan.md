# R172–R173 implementation plan

Baseline: 86ecdd8 runtime/test/course source 56b866e, reviewed in local 75f68bb. [Actions 52774653679](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52774653679) has passed all twelve jobs. Audit its artifacts separately from new-source qualification. Preserve supported dependency floors, public APIs, callback/observer ownership and all retired adapters.

1. **R172 — ticket-specific cancellation ownership.** Add sensitive before/after-effect tests for cancellation reentry through reconcile, dispose and notification, including primary failure/recovery, independent callers and newer tickets. Fence only the ticket's physical cancellation in flight, retaining retry ownership on error. Keep acquisition and generation guards unchanged. Verify with real native frame handles, healthy size controls, close/remount and a cleared companion on both stacks; commit the verified step locally.
2. **R173 — explicit native scheduler contract.** Require requestAnimationFrame to return its cancellation handle or fail without queuing work. Preserve reporting and retry after supported acquisition failure. Document that a custom effect-then-throw wrapper without a handle is outside this contract; its late callback must remain logically inert, while physical completion is not certified. Add contract/recovery and bounded out-of-contract safety tests, including close/reentry. This is a contract clarification, not a new native scheduler mechanism; tests pin existing semantics rather than manufacture a runtime change. Verify the companion and actual frames/controls on both stacks, then commit locally.

## Accelerated qualification and publication

Run independent minimum/current checks concurrently. Freeze the final source once; run full Python, JavaScript, notebook metadata/execution and source/isolated-wheel checks at that source. Per-step browser selections cover changed histories plus adjacent ownership/camera/remount behavior; avoid repeating an identical full browser matrix locally when exact-source hosted CI supplies that broader gate. Retain sensitive failure-before-fix evidence for R172; R173 documents existing behavior and its tests are positive contract controls. Reuse unchanged predecessor evidence only with its original source label.

Record exact revisions, versions, counts, clean frontend/backend receipts, source parity and limitations in [results](viewer-r172-r173-results.md). Push one verified batch to canonical GitLab, synchronize its native GitHub mirror and identify new exact-head Actions separately from the green predecessor. Reassess the 4.7/5 rating. No upstream submission is made.

The immediate findings are one small code fix plus one contract clarification. Target one focused implementation/qualification session; subsequent work should be prioritized by measured performance, the retained camera timeout and platform evidence. Replace the previous broad serial schedule with 1–2 days for maintenance/invariant cleanup, 2–3 days for matched performance/memory work and a capped 1-day camera investigation, then re-estimate from findings. Upstream retirement and platform access remain separate external dependencies.


## Completion

The steps were implemented in order as cc90a54 (R172) and 165436e (R173), each after both-stack notebook/browser acceptance. R173 adopts the native handle-or-no-effect acquisition contract and pins existing logical safety outside it; it does not claim support for physically cancelling an unknown handle. Final qualification, publication and rating are recorded in [results](viewer-r172-r173-results.md).
