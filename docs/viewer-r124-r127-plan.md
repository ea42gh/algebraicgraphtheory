# R124–R127 ordered plan

Baseline bf69aed; findings: [R120–R123 review](viewer-r120-r123-review.md).
Check [follow-up CI](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50658901068)
before work; preserve its completed outcome before the first implementation push.

1. **R124: registration phases.** Prepare a callback phase before registration.
   Delivery starts only after that registration commits; acquisition-time events
   are ignored. Retire every owned callback before clear/rollback effects, even
   when physical unwatch fails. Preserve exact release ownership, foreign handlers
   and weak owner semantics. Test Param/click/Bokeh delivery during acquisition,
   failed rollback, provider repair before retry, clear reentry and reinstallation.
2. **R125: resumable full GUI close.** Enroll independent releases before invoking
   providers. Retain discovery and later control/model cleanup as retryable owned
   work. A constant/readonly disabled parameter must not block renderer/model
   retirement. Preserve unfinished references until success; repeat close retries
   only unfinished actions. Cover discovery faults, cancellation, locked widgets,
   native models, caller survival and reentrant close.
3. **R126: independent effective-write history.** Track the sequence of confirmed
   writes separately from latest accepted input. An older effective frame can
   advance history while newer input remains unpublished, but cannot replace a
   later confirmed commit. Add an independent transition oracle for nested
   before/after failures, caught/propagated errors, one/shared roots, retirement,
   supersession and repair. Verify actual native Bokeh/Plotly histories.
4. **R127: explicit confirmation policy.** Cancel unconfirmed native input on
   retirement and restore the latest confirmed snapshot. A repaired getter alone
   does not retroactively confirm an abandoned frame. Another root's successful
   observation is independent confirmation; newer input supersedes uncertainty.
   Document this conservative policy and test repair without newer input,
   retirement before repair, repeated inspection errors and newer supersession.
   Keep exact errors, transient-frame cleanup and setting-lease restoration.

For each step: establish a failing regression (or explicit policy characterization
for R127), run relevant existing/new tests, execute the cleared companion plus
lifecycle/signal notebooks on both pinned stacks, and verify affected native
controls in Chromium and WebKit on both stacks. Record completed results and
limitations, commit separately, push canonically and verify the GitHub mirror.
Finish with full Python/JavaScript suites, notebook source/execution checks and
fresh package smoke. Trigger the unchanged full hosted matrix; distinguish its
post-push status from completed local and baseline-hosted evidence.

No dependency-floor, CI-filter or skip changes are planned. Preserve unrelated
main-checkout work, public APIs, caller-owned data/resources and cleared notebook
sources. Assess the same seven equally weighted criteria from the 4.2/5 review;
external platform/AT/GPU and representative performance budgets remain separate
release gates. See [results](viewer-r124-r127-results.md).

## Completion

R124, R125, R126 and R127 were implemented in order with separate verified
checkpoints and canonical pushes. The baseline follow-up finished all seven jobs
before implementation pushes. Per-step regressions, notebook/native browser
checks on both stacks, final full local suites and package smoke are recorded in
[results](viewer-r124-r127-results.md). R127 selected and implemented conservative
cancellation of unconfirmed input, including acceptance-read and reentry guards.
Post-push hosted status is reported separately from completed baseline/local
acceptance; target platform/performance release gates remain explicit.
