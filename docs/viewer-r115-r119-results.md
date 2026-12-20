# R115–R119 results

See the [ordered plan](viewer-r115-r119-plan.md). Baseline 52b7b51; plan 88ed321.
Raw outputs remain under ignored build/quality and build/executed.

## R115 — Whole-axis reset provenance and CI preflight

Null and empty axis replacements are intentional input, using the effective
Plotly range; nonempty styling patches remain subordinate projections. Extend the
existing policy/replacement/render matrix with null, empty and flat-reset payloads.
The added JS inventory fails 14 histories on the baseline (288/302 pass), then
passes all 302 viewport tests after correction; all 487 shipped JS tests pass.

The documentation-only follow-up [50582006364](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50582006364)
passed six jobs but failed two minimum WebKit camera-retirement assertions.
Their one-shot remover fault allowed legitimate asynchronous cleanup retries to
finish before the pending-ownership assertion. Keep the exact scoped provider
fault armed until explicit repair. Assert every observed negative error is the
expected camera failure; arbitrary frontend errors remain failures. No production
camera change, fixed delay, skip or broad error filter is added.

| Check | Current | Minimum |
| --- | --- | --- |
| Companion, lifecycle, signal notebooks | 3 executed | 3 executed |
| Focused Chromium (axis inventory + camera retirement) | 40 passed | 40 passed |
| Focused WebKit (same matrix) | 40 passed | 40 passed |

All browser runs include strict server shutdown and frontend guards. The camera
matrix includes 2D/3D, wheel/relayout and before/after-effect detach failures.
Notebook sources are cleared. Linux containers retain the qualified dependency
pins, including minimum Matplotlib 3.8 / IPython 9.15.

## R116 — Sequence-safe retained restoration

R115 checkpoint: 6272b18. Logical retirement now precedes cancellation, while an
exact sequence/snapshot release retains ownership of an unfinished model write.
Before-effect failures no longer claim successful publication. After-effect
failures reconcile without repeating an already effective write. Newer intent,
including synchronous setter/getter reentry, invalidates the stale release.

Six added fault histories fail on R115 and pass after correction. Seven new JS
cases use an independent logical committed-input/owner oracle and inspect model,
accepted state, both survivors, timer drainage and the restoration release. All
309 viewport tests pass. The native setter fault remains scoped and its original
exception is checked synchronously, so unexpected frontend errors still fail.

| Check | Current | Minimum |
| --- | --- | --- |
| Companion, lifecycle, signal notebooks | 3 executed | 3 executed |
| Chromium restoration + retirement/cancellation matrix | 36 passed | 36 passed |
| WebKit same matrix | 36 passed | 36 passed |

The oracle is intentionally small: it adds cross-phase ownership checks but is
not an exhaustive generated model of every private Panel/native render transition.

## R117 — Staged slider construction and rollback ownership

R116 checkpoint: 1bb600c. Register exact root/initializer/subscription/model owners
before the first provider can have effects. Liveness checks prevent late commits.
If a provider returns after reentrant close, reclaim its exact staged resources;
rollback failures stay in the GUI's public cleanup journal even after fields clear.
Repair unfinished roots without touching committed siblings. A reentrant sibling
cleanup may remove a retry snapshot entry; absent roots are skipped safely.

The initial 12-case addition produces ten baseline failures (two reentry controls
already pass). Additional late-effect cleanup-fault tests verify public retry on
an already closed GUI. A new two-root retry counterexample fails with KeyError
before the final sibling-presence correction, then passes on both stacks.

| Check | Current | Minimum |
| --- | --- | --- |
| Complete cleanup unit file, final source | 40 passed | 40 passed |
| Companion, lifecycle, signal notebooks, final source | 3 executed | 3 executed |
| Final staged-mount Chromium cases | 8 passed | 8 passed |
| Final staged-mount WebKit cases | 8 passed | 8 passed |
| Earlier mount + exact-release Chromium/WebKit qualification | 20 each | 20 each |

The first browser probe incorrectly queried outside Panel shadow roots and timed
out in four 3D cases; it was corrected to use the existing shadow-aware plot helper.
The final browser checks exercise real camera sliders, node-size edits, repeated
close and a still-live caller after ValueError/KeyboardInterrupt mount rollback.
No native error is filtered or skipped. Failed test-probe logs remain separate
from the accepted-source results.

## R118 — Recursive retry entry identity

R117 checkpoint: e37efb2. Retry snapshots now contain original entry identities,
not function/argument pairs that can recreate completed actions. Nested retries
share one attempted-entry journal until the outer pass finishes; a nested failure
is reported once and remains pending for a later explicit attempt. Successful
siblings run once. Pass identities remain strongly held until the pass ends,
preventing object-id reuse, and are released in finally even on cancellation.

The two recursive sibling histories fail on R117; the cancellation control passes.
All 43 cleanup tests pass after correction on both stacks. The companion,
lifecycle and signal notebooks execute on each. All 12 focused native cases pass
on Chromium and WebKit on both stacks (recursive journal recovery plus staged
slider remounts), including actual camera/node controls and caller-preserving
close. The native control flow is shared through a fixture helper, not copied
per remediation test. Strict frontend/backend error checks remain enabled.

## R119 — Terminal watcher-installation boundaries

R118 checkpoint: e98f2cd. Recheck open state after retry/release, on entry to owned
installation, after every watch/click/change acquisition and before commit. Record
returned handles before post-acquisition liveness validation so rollback can
release a handle returned across reentrant close. Construction and cleanup errors
remain visible; closed owners cannot be marked installed again.

All 13 new cases fail on R118. All 56 cleanup tests pass on current and minimum
stacks after correction. Three notebooks execute on each stack. All 38 focused
Chromium cases and 38 WebKit cases pass on each stack: 26 mounted terminal-install
histories plus the 12 staged-remount/recursive-retry controls. Mounted 2D/3D node
controls work before retirement; caller controls still work after it. Both ledgers,
returned Param/click/Bokeh handles, pending retries and the final commit boundary
are covered with before/after-effect variants.

All 494 shipped JS cases pass on this checkpoint. Full Python/package acceptance
is running separately. Cross-phase qualification found one additional retained
restoration/projection interaction, documented in the plan; its correction and
final hosted results follow below rather than being treated as a passing control.

## Cross-phase R116 follow-through and local acceptance

R119 checkpoint: 12c6092. A further failing JS history showed that the pending
predicate covered unpublished native input but omitted unpublished retained state.
A surviving native projection could therefore supersede a failed restoration.
Include both non-owned unpublished states. Intentional newer input still advances
its sequence and invalidates the old release; style/resize projections do not.

The additional test is red before the predicate correction and all 310 viewport
cases pass after it (495 shipped JS cases total). Native cases use an explicitly
marked Plotly property projection followed by a real tick-style relayout while
restoration is unfinished. Assert unchanged accepted sequence, repaired model and
both surviving displays, with and without genuine newer input. This is scoped
viewer protocol verification, not a claim of an ordinary failing mouse operation.

| Local acceptance | Current | Minimum |
| --- | --- | --- |
| Full Python suite at R119 checkpoint | 2,088 passed | 2,088 passed |
| Notebook/template source checks | 57 passed | 57 passed |
| Final companion/lifecycle/signal notebooks | 3 executed | 3 executed |
| Final restoration + camera Chromium matrix | 14 passed | 14 passed |
| Final restoration + camera WebKit matrix | 14 passed | 14 passed |
| Fresh editable/isolated-wheel smoke after final asset change | Passed | Passed |
| All shipped Python/JS files match fresh wheel bytes | 34 | 34 |

Accepted per-step JUnit reports total 296 native test executions per stack; all
12 owned servers per stack acknowledge shutdown with zero connections and pass
the strict backend guard. These are overlapping regression histories, not 592
independent statistical performance samples. Original failed probes remain
separate. Final hosted jobs rerun the full Python suite and all notebooks against
the exact final source, including the last one-line asset predicate change.

## Final hosted acceptance — 2026-12-20

[Run 50631538336](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50631538336)
completed all seven jobs successfully at final code revision
22f0ef08a46f1a726536ad9d7b78a015de26d6d1. This includes the minimum WebKit job
that failed in the documentation-only follow-up. No test is skipped to conceal a
failure; required commands and strict frontend/backend guards remain unchanged.
Intermediate push-triggered runs may cancel under the existing concurrency policy;
this final acceptance run completed uninterrupted.

| Hosted check | Current | Minimum |
| --- | --- | --- |
| Full Python suites | 2,088 passed | 2,088 passed |
| Notebook/template source checks | 57 passed | 57 passed |
| Full notebook execution | 56 passed | 56 passed |
| Chromium, including session shutdown | 597 passed | 597 passed |
| WebKit, including session shutdown | 597 passed | 597 passed |
| Editable / isolated-wheel imports, assets, 2D/3D models and cleanup | Passed | Passed |

The Node 22 job passes all 495 shipped JavaScript tests. Existing dependency,
kernel-transport and pytest-playwright warnings remain visible. Browser runtimes
vary with hosted runners; these durations do not measure viewer update latency.
Raw logs, JUnit, traces, executed copies and source/wheel fingerprints remain in
ignored build directories or the run's retained artifacts. No generated notebook
outputs are committed. Task-started local containers were restored to stopped
state, preserving the existing course and build services.

## Ordered commit record

| Work | Commit |
| --- | --- |
| Recorded plan | 88ed321 |
| R115 + follow-up CI fixture correction | 6272b18 |
| R116 | 1bb600c |
| R117 | e37efb2 |
| R118 | e98f2cd |
| R119 | 12c6092 |
| Cross-phase retained projection correction | 22f0ef0 |

Each implementation checkpoint was tested in notebooks and native browsers on
both stacks before its individual GitLab push. The native GitHub mirror receives
the canonical history. A later documentation-only commit records this completed
run; its automatic workflow is separate from the accepted code revision above.

## Engineering assessment: 4.3/5

Self-assessment using the independent review's seven equally weighted criteria:
29.8 / 7 = 4.26, rounded to **4.3/5**, versus the review's 4.0/5. This is an
engineering rubric, not a release certification or an independent audit.

| Criterion | Stars / 5 | Evidence and limits |
| --- | --- | --- |
| Correctness | 4.6 | Whole-axis resets, failed restoration and later projection/input histories now converge; all observed counterexamples have regressions. |
| Ownership/recovery | 4.6 | Staged acquisition, late effects, exact public retry, recursive joins and terminal installation are covered on both stacks. |
| Performance architecture | 4.0 | Bounded palette/buffer design is preserved; no new representative p95, retained-heap or physical GPU measurements were made. |
| Maintainability | 3.7 | Explicit ownership and entry identities help; substantial private Panel coupling and protocol complexity remain. |
| Test effectiveness | 4.7 | Baseline failures, a small independent logical oracle and strict dual-engine hosted coverage improve transition checks; the complete protocol is not exhaustively generated. |
| Dependency compatibility | 4.4 | Both pinned endpoints, notebooks and fresh packages pass locally and hosted; the full allowed version/platform range is not qualified. |
| Release confidence | 3.8 | Full hosted acceptance now exists; target-platform, spoken accessibility, physical GPU/performance and author license/release decisions remain open. |

### Improving toward 4.5+

1. Define supported publication, retirement and cancellation contracts with upstream
   components; prove existing private overrides removable with the same tests.
   Evaluate an owned frontend only against concrete transport, sharing,
   accessibility and performance requirements.
2. Extend the independent protocol model with deterministic generated histories
   across producer/owner/effect/publication/retirement/retry transitions. Check
   intermediate model, accepted intent, every surviving display, errors and resources.
   Use that model to reduce redundant expensive browser histories while preserving
   actual payload-boundary coverage and all error/shutdown guards.
3. Qualify broader dependency versions or explicitly restrict release support to
   tested combinations. Add target Windows/macOS browser and actual spoken
   assistive-technology evidence.
4. Establish matched representative 2D/3D p95 and retained browser-heap budgets,
   including shared roots/prewarm, and measure physical GPU allocation/disposal.

These fixes address viewer-owned state/ownership defects and a test-fixture race;
they do not establish new Plotly or HoloViews bugs. Existing maintained Panel
compatibility adapters remain. No colormap cache/buffer design or normal update
hot path was replaced. Cleanup journals retain only unfinished releases; pass
identities and staged acquisition entries are released after each attempt.
