# Independent quality follow-through review

Reviewed 2026-12-17 against dc8d79e plus the measured palette/driver changes.
This reviews the resulting state, not just whether the planned commits exist.
Compared viewer-quality-execution.md, prior interaction/boundary plans, public API,
settings inventory, both viewer classes, source projection, signals/geometry,
atomic edits, palette caches, subscription/mount/disposal adapters, shipped JS,
notebook/browser fixtures, packaging and required CI gates. Independent raw probes
are retained under ignored build/quality. This is an engineering assessment.

## Findings and ordered corrective plan

R39 is resolved by the [parent-owned teardown fix](viewer-r39-teardown.md): both
pinned stacks now pass the full 136-case browser queue, 1,507 Python tests and
notebook/package checks. The original finding below is retained as review history.
R40 is also resolved by the [projection failure fix](viewer-r40-projection.md):
scoped single assignments, visible observer failures and explicit recovery pass
both complete endpoint queues. R41 now has [matched profiling and bounded optimizations](viewer-r41-performance.md).
The 100 ms browser p95 acceptance goal remains unmet; the report retains mixed
and slower observations. R42 external/deployed gates remain open.

**R39 — high: minimum-stack close/patch race remains reproducible.** The full
minimum Chromium queue and a focused rerun of
`test_browser_benchmark_memory_pass_closes_hooks_and_records_separate_domains`
fail with multiple `reference p… isn't known` browser errors. Current stack passes.
The benchmark closes viewers, clears model targets, then rapidly expires sessions;
Bokeh 3.5 receives references after removal. The exact dispatch source still needs
isolation; do not assert that a particular initializer is responsible without a
trace. First reduce to one mounted close, capture server/document patch ordering,
then make owned teardown/reference publication ordered on both endpoints. Add a
regression for the reduced history, retain pageerror assertions, and rerun the
entire minimum queue plus notebook, remount and package checks. No retries/skips
or longer expiration timers should substitute for fixing the ownership race.

**R40 — medium: state-changing projection still hides unexpected failures.**
`_set_panel_slider_value` retries and swallows exceptions; an independent probe
registering a widget observer that raises RuntimeError confirms the method returns
normally after that failure. `_set_widget_value_silent` and symbol synchronization
also retain broad catches. The camera transport retry chain is fixed, but this
part of the exception-policy audit is incomplete. After R39, use the existing
scoped projection owner, assign once, and propagate unexpected failures. Preserve
best-effort diagnostics separately. Add observer-failure, frontend validation,
recovery and close regressions, checking exact notification/publication counts.
Do not introduce a second update state machine.

**R41 — medium: performance target remains unmet.** The bounded immutable palette
preflight cache removes measured duplicate work without disabling live validation.
The matched browser runs do not establish a 3D p95 improvement and exceed 100 ms.
Next collect interleaved before/after runs with host power/thermal and foreground
conditions recorded, then profile publication/serialization and Plotly/WebGL with
browser tracing. Optimize only attributed costs; preserve raw values, labels,
trace identities, camera, exact fallback and explicit approximation opt-ins.
Separate timing, forced GC, native residency and GPU process accounting. Define
and demonstrate the intended classroom workload envelope before promising latency.

**R42 — release gate: deployed compatibility/accessibility evidence incomplete.**
Local endpoint tests do not replace actual hosted execution. Restore eligible
GitLab runner/quota through the project owner and require all five jobs on the
release candidate. Four selected WebKit interactions now pass; broaden that engine coverage and finish real screen-reader spoken
output/focus/error/settings/SAVE histories on Windows ARM. Native GPU process
counters improve evidence but do not establish viewer-specific allocation release.
Archive actual platform observations; do not infer spoken accessibility from axe
or declare zero VRAM from canvas/heap cleanup. License choice remains the author’s.

## Hacks and design assessment

No hidden graph approximation, global throttling override, sys.path import hack,
read-only slider-property write, caller graph cache or weakened gate was added.
The disabled camera bridge and duplicate load-time style writes were removed.
Native slider identity is a scoped adapter around documented noUiSlider change
and namespaced disposal, with per-mount Python ownership and stale revisions.
However, native view discovery and Bokeh/Panel private model caches remain real
compatibility debt. The camera adapter wraps private view methods; atomic edits
briefly suppress Plotly message hooks and restore exact ownership. These are
localized, regression-tested compatibility techniques, not portable public APIs.
The new settled-observation sequence fix addresses a reproduced final-inertia
collision; its current-revision/replay and view-recreation contracts remain vital.
Do not multiply these adapters or claim the dependency-upgrade risk is eliminated.

The existing immutable palette cache remains bounded at 64; the new cached
preflight retains only its already-owned immutable stop tuple. Invalid explicit
and immutable tables are checked before staged layer changes. Core synchronous
render atomicity is not asynchronous transport rollback. Public assignments remain
immediate on failures as documented. GUI ownership is clearer, though the large
class and remaining broad catches still lower maintainability.

## Plan comparison and rating

Native repeated-release identity, one-way committed style projection, inert bridge
removal, explicit camera send failure, measured palette optimization, notebook
cells and physical-GPU observations are implemented. The review uncovered and
fixed another final-inertia sequence collision. Minimum close ordering, broad
projection failure policy, reliable sub-100 ms latency, hosted execution and
spoken accessibility remain open; the plan is not unconditionally complete.

**Overall: 4.0/5 stars**, conditional experimental quality, not release approval.
Correctness 4; reliability 3.5 (R39); maintainability 4; performance 3.5;
verification 4.5; compatibility 3.5; interaction/accessibility 4.
These are judgments, not a certified standard or an arithmetic formula.

To reach 4.5, complete R39–R42 in that order, with a reproducing regression,
notebook/browser verification, documented evidence and a separate commit per
implementation. Hosted and platform gates must actually pass. To justify 5,
demonstrate sustained supported-version/deployed-session reliability and the
specified performance/memory envelope over releases; increasing test counts alone
is insufficient. Keep the current limitations visible until evidence changes.


R42 execution evidence is now in the
[platform verification report](viewer-r42-platform-verification.md). The hosted
matrix expands to seven required jobs. Both pinned Python suites pass, while
broader native/WebKit checks and attempted speech capture expose explicit
remaining acceptance blockers. R42 is not unconditionally resolved and this
evidence does not justify increasing the release rating.


R43 follow-up: [the keyboard/focus repair](viewer-r43-keyboard-focus.md) addresses
the measured WebKit color-picker traversal and native focus-width failures with
paired text routes and stronger visible focus. Final endpoint evidence and exact
coverage are in that report. Hosted execution, spoken accessibility and the
other R42 limitations remain separate; this repair alone is not release approval.


R44 follow-up: [the bounded Signal viewport](viewer-r44-signal-overflow.md)
addresses the remaining observed Signal-tab overflow. Both stacks pass the
recorded bounds, hit-testing, keyboard/pointer, resize and settings histories;
the report distinguishes full suites from selected native coverage. Hosted,
spoken-accessibility, graphics-allocation and latency gates remain independent.
