# R145: qualify the requested accessibility panel before auditing

Baseline: dac6602 plus local review 8c1182a. The
[R144 review](viewer-r144-review.md) demonstrates that a missing tab gesture can
leave General selected while the audit reports another tab. The correction is
test validation; no user-visible viewer defect or upstream bug is established.

1. Retain the six-tab/two-dimension axe and native keyboard assertions. Extract
   their shared audit procedure for ordinary and fault-control callers. Add
   lost-click controls for all five nondefault tabs and association-corruption
   controls. Demonstrate rejection before axe or keyboard work, including a
   before-fix baseline. Do not select backend state or fabricate axe output.
2. Route the actual audit through the existing stylesheet-ready tab helper.
   Require the exact requested header selected and one visible panel whose id
   matches aria-controls and whose aria-labelledby names that header. Perform
   these checks before invoking axe and traversing controls in that same panel.
   Add a real imported-CSS boundary check on the full audit path. Preserve single
   native gestures, existing timeout budgets and strict error/cleanup collection.
3. Extend the cleared existing companion notebook with independent 2D/3D views,
   a core model check of titled panel identity and explicit manual native
   tab/panel, keyboard/focus and independent-caller checks. Label the kernel
   publication/model result separately from browser ARIA/axe evidence.
4. Verify clean-core suites, source notebook inventory and actual guarded core
   kernels on both pinned stacks. Run both native engines with every real audit,
   the new fault/readiness controls and related tab/remount/camera histories.
   Recheck shipped JavaScript and strict frontend/backend cleanup. Independently
   mutate the audit's prerequisites away: positive lost-input regressions must
   fail, with no error/skip or unrelated teardown failure accepted as sensitivity.
5. Finish checking Actions 52127758910 for exact dac6602 before pushing. Record
   every success, failure, cancellation and unavailable artifact accurately;
   don't cancel that same-branch qualification with a premature push. Document
   source-qualified results, remaining release limits and the seven-criterion
   rating, commit the local review plus verified work, push GitLab and verify
   native GitHub mirror parity and the new final-source Actions run.

No production, dependency, packaging, workflow, existing timeout or license
change is planned. Generated logs/reports and executed notebooks stay ignored.


## Completion

The shared audit validates native selection and reciprocal panel identity before
axe. Before-fix failures, omitted-input/association/CSS controls, independent
mutation rejection, actual guarded notebook kernels and both engine/stack
matrices qualify the correction. All seven predecessor Actions jobs pass, with
all four 926-case browser artifacts independently audited. Exact counts and the
4.6/5 reassessment are in the [results](viewer-r145-results.md). Canonical/mirror
delivery and a new final-source full hosted run follow this verified block;
no runtime, dependency, packaging, existing timeout or workflow change is needed.
