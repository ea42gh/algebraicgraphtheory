# R128–R131 ordered plan

Baseline f0662e8 (review documentation), runtime bff381d. Findings and conditional
fault scope: [independent review](viewer-r124-r127-review.md). Preserve completed
[follow-up CI](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50667328214)
before the first implementation push. It has now completed: six successful jobs;
current WebKit failed one keyboard-entry focus-indicator assertion (754 passed).
Retain that failure and investigate it separately from the provider fixes; do not
claim full hosted acceptance from targeted reruns.

1. **R128 — late physical effect repair.** Keep an exact model-repair obligation
   when a retired publication writes after newer accepted input. Repair from the
   current confirmed policy, never confirm the retired frame or overwrite newer
   pending intent. Suppress only exact repair echoes. Retain failed repair through
   explicit retry, preserve errors, and release transient frames/leases. Regress
   native/owned, equal/distinct newer input, successful/throwing old setters and
   repair before/after-effect failure; verify surviving native shared-root ranges.
2. **R129 — coherent owned acceptance.** Capture one detached owned-input snapshot
   with a pre-read ordering boundary. If synchronous inspection accepts successor
   input, discard stale outer work. Pass the same snapshot/token through guards,
   acceptance and enqueue. Define supported finite synchronous provider reentry;
   test single/shared roots, detached payload and reentry at meaningful inspection
   boundaries, plus native acceptance and camera/viewport controls.
3. **R130 — resumable nested close.** Keep terminal objects closed while retaining
   physical release journals inside pane and renderer. Enroll independent work
   before effects; retry only unfinished exact hook/model/buffer releases through
   ordinary errors and cancellation. Cover standalone pane/renderer and GUI-owned
   renderer with separately mounted linked view, native partial hook restoration,
   repaired public retry, caller Figure weak references and surviving caller UI.
4. **R131 — bounded physical/reference histories.** Extend deterministic reference
   coverage over supported request/read/write/retirement/repair boundaries. Model
   physical model value, accepted and confirmed state, per-root rendered state,
   and terminal versus fully released ownership independently. Generate bounded
   legal histories and compare intermediate and repaired states; prove relevant
   assertions fail on the earlier source. Keep a small representative browser
   witness set and explicit limits rather than claiming exhaustive verification.

For each step: add expected-state regressions first, capture baseline failures,
implement, run relevant shipped suites, execute the cleared companion notebook
and lifecycle/signal notebooks on both pinned dependency stacks, and run affected
native Chromium/WebKit interactions on both stacks under unchanged strict error
and acknowledged zero-connection shutdown gates. Document completed counts,
limitations and provider contracts; commit and push canonically once per step,
verify GitHub mirror parity. Do not mistake counterexample probes for passing
correct-behavior regressions.

Finish with complete Python/JavaScript suites, all notebook checks/executions and
fresh editable/isolated-wheel package smoke on both stacks. Trigger the unchanged
hosted matrix and report its exact revision/status separately from completed
local checks. Do not weaken CI, add skip/xfail escape, reset terminal flags,
force browser controls, change dependency bounds or touch unrelated main-checkout
work. Generated output stays ignored. Assess the same seven equally weighted
criteria against the independent 4.3/5 baseline. Target platform/AT/GPU,
representative latency/heap budgets and author license choice remain release gates.


## Additional compatibility acceptance

The bounded histories must include successor-before-retirement as well as
retirement-before-successor. The full-suite completed-child observer contract
also remains mandatory: propagate the first observer failure, then acknowledge
already-completed child release without replaying that observer. An unfinished
terminal child must still retry. These constraints were verified rather than
relaxing the existing R45 assertion or allowing the hosted focus failure.


## Completion

R128, R129, R130 and R131 were implemented in order with separate verified
checkpoints and canonical pushes. The bounded histories additionally exposed
successor-before-retirement and reentrant parent/child acknowledgement gaps;
completed-child observer compatibility remained mandatory. Full final local
Python suites, all notebooks, native witnesses on both stacks/engines and fresh
package smoke pass. The final results and 4.4/5 assessment are recorded in
[results](viewer-r128-r131-results.md). Hosted qualification is reported separately
from local acceptance; native platform/AT/GPU, representative performance budgets
and the author's license decision remain release gates.
