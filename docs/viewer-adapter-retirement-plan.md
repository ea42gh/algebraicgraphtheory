# Private adapter retirement plan

Baseline ba92340 plus independent R156–R159 review. Keep public viewer APIs,
settings, camera target 4.2, native gestures and both dependency floors.

1. Replace raw Height/Width Bokeh Sliders with Panel IntSlider and owned Param
   value_throttled watchers. Delete both _OwnedBokeh/_LegacyOwnedBokeh subclasses,
   dispatcher indexes/wrappers and _Subscriptions.change; no dead compatibility
   stub in the active package. Update field IDs through the existing per-root
   widget path. Port lifecycle/acquisition/caller tests and browser fault fixtures
   to the actual new route. Replace obsolete private-wrapper tests with public
   widget behavior and mounted/shared/notebook ownership tests. Update verification
   companions referencing the retired private classes and raw slider properties;
   retain their historical purpose and cleared outputs. Verify labels/focus, native size,
   settings, reconnect, failure/recovery and cleanup on both stacks.
2. Close R161 with a public pytest deferred-finalizer owner and staged listener/
   handle release. Close R162 with safe bounded error formatting. Add sensitive
   unit/native tests and inspect real diagnostic bundles in the notebook.
3. Evaluate public existing-widget identity lookup without using pn.Param.widget
   as a getter. Retire only when exact identities, dynamic labels, visibility and
   one-publication ownership pass both endpoints. Keep any unsupported boundary
   explicitly listed; do not substitute a speculative renderer/tab rewrite.
4. Run full Python/notebook, JS, package/import and relevant native checks on both
   stacks. Recheck/audit Actions; record exact source, failures, results, remaining
   gates and rating. Commit verified blocks, push canonical and synchronize the
   existing GitHub mirror. Generated evidence stays ignored; no upstream PR.

Camera/viewport, tab and LiteralInput/null projections still need public API
parity or separately qualified implementations. Their detailed retirement gates
remain in viewer-upstream-retirement.md. No dependency bump or removal of behavior
is used to declare those integrations retired.


## Completion mapping

Steps 1–3 are implemented. The source change removes both raw Bokeh pane adapters,
their dispatcher indexes and the private existing-widget lookup; the remaining
Param teardown is explicitly gated rather than renamed as a public adapter.
Step 2 also addresses the newly observed R163 acceptance race with a fresh
RESTORE receipt and frontend revision readiness, qualified by a held-revision
counterexample. This does not change pre-acknowledgement gesture policy.
Final step-4 evidence and hosted status are recorded in the results document.
