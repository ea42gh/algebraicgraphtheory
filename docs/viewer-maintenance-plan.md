# Viewer lifecycle maintenance plan

Baseline: reviewed 4e43096 runtime/test/course source 165436e, with review documentation in local 3ed621c. The [R172–R173 review](viewer-r172-r173-review.md) and its full hosted artifact audit remain source-labelled predecessor evidence.

1. Promote the three positive review probes into the existing shipped JavaScript suite: distinct overlapping-ticket cancellation, failed old cancellation/new-ticket isolation, and handle zero. Use isolated mutation controls to show the tests reject global cancellation fencing, stale callback consumption and handle truthiness mistakes. These pin existing behavior rather than claim a new bug fix.
2. Simplify only proven redundant lifecycle state: use the per-view lifecycle record as the authoritative retired/closing state, and derive the count of in-flight observations from its exact root set. Preserve busy/ready, ticket guards, callback ownership, observation uncertainty, reconciliation serials and generation gates. Verify the existing reentry/failure tests throughout.
3. Extend the existing cleared companion and browser suite with the three maintenance histories. Use real native frames, scoped zero-handle translation, healthy GUI controls and independent caller-frame checks. Verify cancellation, observation, generation reentry, camera, remount and close on both stacks.
4. Freeze source once and run full Python, JavaScript, notebook metadata/execution and source/isolated-wheel checks. Run independent stacks/checks concurrently. Audit fresh native/frontend/backend evidence and exact Git/container parity, document results/rating, commit and push one verified batch to canonical GitLab and its native GitHub mirror. Identify the new exact-head Actions run separately from predecessor acceptance.

No dependency-floor change, new public API, general resource framework, new scheduler contract, private adapter retirement or upstream submission is part of this pass. The native handle-or-no-effect acquisition contract and the distinction between Python disposal, logical safety and physical acknowledgement remain intact. Timings are work estimates rather than benchmark results.


## Completion

Implementation is bab17bb2eeb237063a94844956f528f7661ad9b3. The three review probes and two focused observation cases pass in the shipped suite; duplicate state removal and both-stack notebook/browser/package qualification are recorded in [results](viewer-maintenance-results.md). The final documentation commit records exact-source audits and publication status without changing runtime behavior.
