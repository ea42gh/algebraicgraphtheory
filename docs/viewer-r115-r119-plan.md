# R115–R119 implementation plan

Baseline: 52b7b51. Findings: [independent review](viewer-r111-r114-review.md).
Execute the five corrections in the order below; preserve public APIs, exact
error identities, independent release and strict frontend/backend error guards.

## CI preflight

[Follow-up run 50582006364](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50582006364)
passed six jobs but failed two 3D camera retirement assertions on minimum WebKit
(539 passed, two failed). Investigate the fault/retry boundary rather than treating
the earlier green run as proof of repeatability. Qualify the correction on both
engines and stacks and include it with the first implementation checkpoint.

## Ordered steps

1. **R115: whole-axis reset provenance.** Inventory flat/indexed/nested range,
   autorange, null-axis and empty-axis inputs plus non-range style/resize controls.
   Recognize intentional whole-axis resets using Plotly effective ranges. Test
   older owned operations and stale native renders, policy changes and replacement;
   retain style projections as subordinate work.
2. **R116: retry retained-model restoration.** Retire intent logically before
   cleanup, but retain an exact sequence/snapshot release until the model write
   succeeds. Reconcile before/after-effect faults, synchronous observers and newer
   owners; a stale retry must never overwrite newer intent. Independently cancel
   timers, listeners and queued work even when restoration fails.
3. **R117: staged slider acquisition.** Publish ownership before subscriptions or
   model acquisition can have effects. Roll back the initializer, subscriptions,
   model/wrapper caches independently, preserving primary and cleanup errors.
   Cover before/after faults, cancellation, reentrant close, remount and two roots.
4. **R118: identity-safe recursive cleanup.** Retry the original journal entries,
   skipping entries completed by a nested pass. Do not recreate stale actions.
   Cover sibling completion, nested failure and once-only successful releases.
5. **R119: terminal watcher installation.** Recheck liveness after retry/release,
   after acquisition and before commit. Roll back partial installations on
   reentrant close and preserve the terminal RuntimeError instead of incidental
   missing-control errors. Cover both subscription ledgers and reentrant providers.

## Verification and checkpoints

For each step: establish a failing regression on this baseline (or the preceding
step), run focused unit tests, execute the companion notebook plus lifecycle and
signal notebooks on both pinned Linux environments, and run affected native
Chromium/WebKit cases on both. Extend existing test files. Commit cleared notebook
sources only; raw logs, traces and executed notebooks remain ignored. Record
commands/counts/source revisions in [results](viewer-r115-r119-results.md), then
commit and push each step to GitLab and verify the native GitHub mirror. Finish
with full Python/JavaScript, notebook source and fresh package checks and the
hosted matrix. Do not cancel a run being used as final acceptance evidence.

Add a small independent deterministic transition oracle for viewport owner,
publication, retirement and restore transitions; verify the model, accepted state,
surviving displays and outstanding resources against it. Counts alone do not
replace cross-phase assertions.

## Rating policy

Reassess the same seven equally weighted review criteria after measured results.
The baseline is 4.0/5. Successful corrections should improve correctness and
recovery; hosted CI now exists but its follow-up flakiness remains evidence to
address. Keep private Panel adapters, broader dependency/platform qualification,
spoken assistive technology, physical GPU disposal and representative p95/heap
budgets as explicit limitations. Do not award five stars from test counts alone.


## Cross-phase acceptance follow-through

During R119 qualification, a source-failing JS history exposed an additional R116
interaction: retained-but-unpublished restoration was omitted from the native
projection pending predicate. After completing the five ordered checkpoints,
include that state in the pending contract, retain actual newer-input controls,
and rerun native restoration/notebook checks on both stacks before final hosted
acceptance. This is a viewer-owned state transition, not an upstream rendering bug.


## Completion

All five ordered checkpoints and the cross-phase acceptance correction are
implemented, individually committed and pushed. The final code at 22f0ef0 passes
all seven jobs in [run 50631538336](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50631538336).
See [the result tables, commit record and 4.3/5 assessment](viewer-r115-r119-results.md)
for exact scope and the remaining improvement roadmap.
