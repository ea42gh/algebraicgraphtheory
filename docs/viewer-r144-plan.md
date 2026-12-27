# R144: independent owned-receipt completion coverage

Baseline: e96459c plus local review cb3d0b8. The
[review finding](viewer-r143-review.md) identifies a coverage gap: R143's
aggregate gate is appropriate for later-pointer publication, but makes every
wrapped receipt wait for all original native results. It cannot independently
verify that a witness awaits every individual receipt. Published helpers already
use the correct Promise.all(work); no runtime fix is needed.

1. Retain the R143 provider-before/after-effect and later-independent-pointer
   tests. Add a separate asymmetric test to the existing browser module for
   both helpers and all three receipt-inspection boundaries. Hold only the outer
   request's returned receipt (sequence 2), leaving earlier receipts unchanged.
   Observe original native completion without using it to release the held
   receipt. Prove an earlier receipt has completed and the held receipt remains
   pending before checking the witness.
2. Add bounded wait-first negative controls. The normal witness must stay
   pending until the held receipt is explicitly released. A deliberate
   await-work[0] variant must violate that same pending assertion. Preserve the
   observed snapshot, independent native reference, caller/server barrier and
   close/error assertions. Restore only owned hooks and drain controlled work
   in finally. Record the old R143 mutation escape and the new positive test's
   rejection of that mutation. No sleeps, aggregate receipt barrier, substitute
   drain count or timeout increase is introduced.
3. Extend the existing cleared companion with two distinct owned futures: the
   first completed and the second held. Show that first-only completion differs
   from aggregate completion without changing either future's semantics. Keep
   the explicitly coalesced R143 model and distinguish Python models from the
   native browser experiment. Preserve filename, installed imports and metadata.
4. Verify full clean-core suites, core/browser dependency separation, source
   notebook checks and affected actual core-kernel notebook executions on both
   pinned stacks. Run both engines with R144, existing R143 gates and the related
   camera/loss/readiness/callback/navigation histories; run shipped JavaScript.
   Inspect JUnit, source hashes and strict frontend/acknowledged backend teardown.
5. Finish checking the preceding exact-source Actions run 52015971860 before
   pushing. Its core and JavaScript jobs pass initially; four full browser jobs
   are still active. Record all final conclusions separately from R144's local
   acceptance. Document results and the same seven-criterion rating, commit the
   local review plus verified work, push canonically, confirm mirror parity and
   identify the new final-source hosted run.

Production viewer code, dependency bounds, packaging, timeouts and CI gates
remain unchanged. Generated probes/reports and executed notebooks stay ignored.
No supported public API or existing notebook is removed. Representative
performance, private-integration, broader compatibility, native focus/spoken-AT/
GPU and author release/license gates remain separate qualification work.

## Completion

Independent receipt cases and explicit wait-first controls are implemented.
The positive tests reject the mutation on all four engine/stack combinations,
while normal witnesses and retained R143 gates pass. Full core, source checks,
actual notebook kernels, native/error/cleanup evidence and reassessment are
recorded in the [results](viewer-r144-results.md). Predecessor hosted closeout
and canonical/mirror delivery are completed before the final handoff. No runtime,
dependency, packaging or workflow change is required.


## Validation follow-up: initial stylesheet readiness

The preceding current WebKit job reports one failure / 911 passes in R119 before
its recovery action: the first Nodes click leaves the native tab unselected.
Retained trace/screencast evidence shows a visible Plotly scene while Panel's
imported stylesheets are still loading; the header changes position during the
physical gesture. Add an explicit document-idle/active-stylesheet readiness
predicate to the shared test tab helper, supporting Page and nested Locator
callers. Add core ordering checks without importing optional UI modules and
native delayed-CSS checks for document/shadow roots. Preserve one ordinary
physical click, native selection assertions and existing timeout budgets.
Verify terminal recovery and relevant tab/accessibility interactions on both
engines/stacks in addition to the R144 matrix. No production override, click
retry, forced selection or network-idle/sleep heuristic is introduced.

The final local acceptance includes this follow-up: 2,532 clean-core tests per
stack, six actual notebook executions and 125 native cases per engine/stack.
The predecessor minimum WebKit job timed out with partial evidence; final-source
full hosted completion remains a handoff requirement, separate from these local
passes. See the results for exact conclusions and sensitivity counts.
