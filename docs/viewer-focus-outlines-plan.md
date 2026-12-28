# Per-field focus-outline verification plan

Baseline: 3cdb765 plus local repeat review ec91750. The
[R145 repeat review](viewer-r145-review.md#repeat-review-of-3cdb765) found current
field outlines healthy but identified that the committed audit checks only the
last reached control. This closes that coverage limitation; no production CSS
or private Panel change is indicated.

1. Add native early-control CSS faults to the shared real audit: no outline on
   every tab/dimension, a 1px outline on General, and an accepted 2px General
   boundary. Forward actual axe/keyboard work, restore only the owned CSS
   property, and record the actual fault/cleanup packet. Demonstrate the old
   final-only check accepts the negative histories and fails the new regressions.
2. Capture computed outline style/width and rendered state in the existing
   deepest-active-element snapshot on every marked Tab stop. Assert the existing
   minimum 2px condition before accepting that field as reached. Retain all
   requested-panel, axe, traversal, cycle and handle-disposal checks. Remove the
   redundant terminal-only assertion. Publish a completed per-field ledger only
   after the entire native traversal succeeds; include actual field identity and
   observations, not input values. Add no extra driver round trip per field.
3. Extend the cleared companion's 2D/3D notebook protocol with an explicit
   per-field outline inspection cell and a public core-only control inventory.
   Distinguish model inventory from actual browser/CSS/AT evidence. Preserve
   stable IDs, installed imports, independent caller and idempotent close.
4. Verify full clean-core suites, source checks and actual guarded core kernels
   on both pinned stacks. Run both native engines with the affected audits,
   negative/threshold controls and related tab/camera/cleanup histories. In
   isolated processes, restore legacy final-only behavior: all negative early-
   field regressions must fail for the intended missing rejection. Validate
   completed ledgers, actual CSS faults, strict frontend/backend cleanup and
   unchanged runtime bytes. Recheck shipped JavaScript and contributor links.
5. Document exact results and rating; commit the local review and verified work,
   push canonically, verify GitHub mirror parity and identify the new full hosted
   handoff. The preceding 3cdb765 seven-job run is already fully green. Do not
   infer physical GPU, spoken AT or arbitrary platform/contrast/clipping coverage.

No dependency, packaging, workflow, existing timeout, runtime or license change
is planned. Raw output and executed notebooks remain ignored. Full browser CI
has limited capacity margin; coverage and cleanup gates remain mandatory.


## Refinement and completion

Browser evidence refined two fixture assumptions: none-style can retain 3px
computed width, and 2D Camera has a single control. Style and width are therefore
checked independently; the normal suite retains all tab/dimension cases while
legacy early-field sensitivity uses thirteen multi-control histories per engine.
Completed validation includes full core suites, eight actual notebook executions,
416 native/related browser passes, 52 intended legacy violations and successful
analysis of 64 archived native focus ledgers in the core kernels. Exact source,
cleanup, boundary and rating records are in the [results](viewer-focus-outlines-results.md).
The source is committed and pushed after this verified block, with a separate
full hosted qualification handoff.
