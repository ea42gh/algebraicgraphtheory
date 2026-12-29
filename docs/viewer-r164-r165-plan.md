# R164–R165 remediation plan

Baseline: da07122 (independent review), runtime 9240afd. Preserve public widgets,
settings schema, dependency floors, camera target/timeouts and exact caller-owned
callbacks. Follow the [review](viewer-adapter-retirement-review.md).

1. Audit completed Actions run 52570360213: all exact-source receipts, executed
   notebooks, source/wheel assets, frontend closure and backend shutdown. Record
   completed predecessor evidence separately from qualification of new changes.
2. **R164:** public IntSlider value/value_throttled properties cannot distinguish
   repeated native releases after Python settings projection. Reuse the existing
   native commit service for the two size widgets; do not restore raw Bokeh pane
   classes, write read-only frontend properties or add another event service.
   Place the shared service in the stable viewer row so it can observe all five
   existing widgets before tab selection. Keep camera epochs camera-specific;
   size releases validate live source, integer value, sequence and disabled state.
   Deduplicate numeric property echoes using successfully published size state,
   retaining repair after rendering/publication failure and one publication per
   actual size change. Test repeated settings/public projections, both fields,
   keyboard/pointer, both dimensions and global throttling; prove caller handlers,
   remount and close survive. Add sensitive Python/native regressions and a cleared
   verification notebook. Verify both pinned stacks, document and commit this block.
3. **R165:** centralize bounded nonthrowing Python exception formatting for primary
   metadata, independent captures, cleanup errors and fallback logging. Preserve
   the original exception object and deferred unfinished cleanup ownership.
   Test exploding/long string conversion, capture/cleanup/write/logging failures,
   cancellation, native before/after-effect cleanup repair and healthy controls.
   Extend the notebook to inspect fresh diagnostic evidence on both actual core
   kernels without importing optional browser dependencies. Document and commit
   this block after both-stack verification.
4. Run full Python/notebook, JavaScript and source/isolated-wheel checks at the
   frozen runtime source. Retain generated evidence under ignored build/ only;
   audit source parity with both containers. Reassess the rating and remaining
   private-hook/platform/performance gates. Push canonical GitLab, synchronize its
   GitHub mirror and verify the exact new Actions head. No upstream submission.

The existing native release service remains a documented integration boundary,
not a claimed public Panel release-event API. Readiness must not be inferred from
SAVED or a mutable Plotly promise. The rare older rapid-camera timeout and native
desktop/AT/physical-GPU qualification remain separate gates.


## Completion

Both implementation steps and all planned local gates are complete. R164 and
R165 are separate verified commits; source-qualified counts, sensitive negative
controls and remaining hosted/platform gates are in the
[results](viewer-r164-r165-results.md). Canonical/mirror publication starts a new
exact-head Actions run; only that run's completed receipts can qualify new hosted
coverage. The predecessor's successful full run is independently audited.
