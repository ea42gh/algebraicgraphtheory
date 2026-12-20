# R120–R123 ordered implementation plan

Baseline d62294e; findings: [independent review](viewer-r115-r119-review.md).
The [review follow-up CI](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50641085323)
is checked before work and its completed outcome will be recorded before pushing
an implementation checkpoint, preserving that run as acceptance evidence.

1. **R120 — Own registration before effects.** Prepare a unique guarded callback
   and exact release before native Param/click/Bokeh registration. On failure,
   release only that registration, preserving callers and reentrant foreign
   callbacks. Keep failed rollback owned and preserve primary/cleanup identities.
   Test native before/after effects, cleanup failures, terminal reentry, notebook
   dispatch wrappers, public slider mount failure and clean remount.
2. **R121 — Enroll the whole cleanup inventory.** Separate enrollment from release
   execution. Slider rollback must know every stage before a provider can cancel.
   Continue independent stages under an explicit rollback cancellation policy,
   retain failures for repair, and discard root maps only when the full inventory
   completes. Test primary failure plus ordinary/cancellation cleanup faults,
   before/after effects, multiple roots and repeated public close.
3. **R122 — Commit effective viewport publication.** Keep native intent owned
   until its model write takes effect. Reconcile before/after-effect errors using
   the exact sequence and snapshot, preserving synchronous newer input. Report
   original errors and leave cancellation/retirement recoverable. Test continuous
   and throttled publication, one/shared roots, reentry, repair and supersession;
   use actual Plotly/Bokeh browser histories and an independent transition oracle.
4. **R123 — Bound late registration during release.** Define acquisitions during
   ledger release as rejected before effect, and retain terminal rollback for any
   in-flight acquisition that crosses close. Never claim completed release while
   owned handles remain. Cover both ledgers, caller preservation, returned/throwing
   providers, reentrant close and repeated public close without duplicate release.

For each step, add regressions to existing suites and establish a baseline failure,
execute a cleared companion notebook plus lifecycle/signal notebooks on both pinned
stacks, and run affected Chromium/WebKit interactions on each. Record source-aware
results in [the results](viewer-r120-r123-results.md), then individually commit and
push to canonical GitLab and verify the GitHub mirror. Finish with complete Python
and shipped JS suites, notebook source checks/execution, fresh isolated-wheel smoke
and full hosted CI. Preserve strict frontend/backend shutdown/error guards, public
APIs, caller resources, existing dependency pins and cleared notebook sources.

Assess the same seven equally weighted review criteria. The reviewed baseline is
4.2/5. Improve correctness/recovery with demonstrated invariants, not counts alone.
Private Panel coupling, broad version/platform qualification, spoken AT, physical
GPU disposal and representative p95/heap budgets remain release limitations.

## Checkpoint outcome

All four implementation steps completed in order with added regressions and
notebook plus Chromium/WebKit verification on both pinned stacks. See the
[results and rating](viewer-r120-r123-results.md) for baseline counterexamples,
per-step acceptance, full local checks and remaining release gates. The original
follow-up hosted run completed all seven jobs before implementation pushes began.
Each implementation has a separate commit and canonical push; the GitHub mirror
retains that ordered history. Post-push hosted status is reported separately from
completed local and baseline-hosted acceptance.
