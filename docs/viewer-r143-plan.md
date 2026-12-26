# R143: owned camera-witness completion

Baseline: 86668f6 plus local review d9fe58e. The
[review finding](viewer-r141-r142-followup-review.md#re-review-at-86668f6)
identifies two unexplained eight-iteration promise drains in native test probes.
The preceding Actions run 52009231537 is still active at the initial check:
JavaScript and both core compatibility jobs pass; four browser jobs remain.
Keep the branch unpushed until those conclusions are available.

1. Document completion ownership. A relayout submission returns the operation's
   result promise; that operation awaits the native Plotly provider before
   returning. Coalesced submissions can share that result. Each witness must
   await all of its submitted promises, propagate rejection and then capture
   native state. A later mutable _plot_promise may represent independent work
   and is not part of this witness's completion boundary.
2. Add deterministic native regressions for both helpers and all three receipt
   inspection boundaries. Gate a real provider before and after its effect;
   prove the witness cannot finish while its provider promise remains pending.
   After all native submission results settle, publish a separately held promise
   as the view's current pointer; the witness must finish while that independent
   work remains held. Preserve native geometry, independent caller and cleanup
   assertions. Verify a baseline failure with the old extra drains retained.
3. Remove both extra drains, document the owned-promise contract beside each
   wait, and retain every existing state/loss/error/ownership assertion. Extend
   the cleared companion notebook with completion-ownership explanation and a
   deterministic gated asynchronous experiment, separating it from browser
   native-render acceptance. No runtime, dependency or workflow change.
4. Verify clean core/import isolation, notebook sources and affected actual
   core-kernel notebook executions on both pinned stacks. Run both native
   engines with new gates, existing receipt/multifield/loss/readiness/callback
   histories and contributor navigation. Run shipped JavaScript; inspect JUnit,
   frontend and acknowledged backend teardown evidence. Record the preceding
   full hosted run's exact source separately from final local acceptance.
5. Document results and remaining release limits; reassess the same seven
   equally weighted criteria. Commit and canonically push the local review and
   R143 work, confirm native GitHub mirror parity, and identify the new run.
   A new final-source hosted run is a separate acceptance result.

All generated evidence and executed notebook copies remain ignored. No skips,
error-log filtering, arbitrary replacement drain count or timeout increase is
part of this change. Performance/platform/AT/GPU and author release decisions
remain separate gates.

## Completion

Both extra drains are removed. The two original-drain baseline failures and
final dual-stack core/notebook/native acceptance are recorded in the
[results](viewer-r143-results.md). The new native matrix covers both witnesses,
all three inspection boundaries and before/after-effect gates. The preceding hosted run 52009231537 completed all seven jobs successfully at
exact 86668f6. Independent core/browser artifact audits pass. Canonical/mirror
delivery follows that completed qualification. No runtime, dependency, packaging or workflow change
was required.
