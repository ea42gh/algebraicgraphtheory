# Completed viewer rewrite: independent code review

Review date: 2026-12-16. Reviewed code: `7fb75fb` on
`codex/viewer-colormap-pipeline` (the implementation is `5b14450`; the later
commit records CI evidence). This is a review, not a corrective implementation.

## Assessment

**Overall: 3/5 stars.** The architecture and verification have improved
substantially. The rewrite is a useful, well-tested experimental viewer, but
completion of the numbered implementation queue does not establish release
readiness. Four independently checked gaps remain, alongside explicitly recorded
compatibility, latency and memory limitations. No critical security defect or
proven catastrophic data-loss issue was established in this review.

The stars are engineering judgment across correctness, reliability, performance,
maintainability, verification, compatibility and interaction/accessibility; they
are not a certification or a score prescribed by a standard.

| Criterion | Score / 5 | Reason |
| --- | ---: | --- |
| Functional correctness | 3.5 | Broad semantic coverage, explicit domains and settings; the signal enable gate and extreme color-domain arithmetic still fail independent probes. |
| Reliability and lifecycle | 4 | Explicit subscriptions, stable ownership, idempotent close and staged rendering; constructor still changes global Panel state. Validation atomicity has intentionally narrower guarantees than a general transaction. |
| Maintainability | 3 | Cohesive new helpers and inventories; a roughly 3,100-line GUI, duplicate widget synchronization, private integration hooks and numerous compatibility catches remain. |
| Performance efficiency | 3 | Measured Python/allocation improvements and bounded caches; exact style cardinality still matters, the browser p95 target is unmet, and native/GPU reclamation is not established. |
| Verification | 4 | Extensive semantic, lifecycle, package, notebook, JavaScript and browser work; fresh tests pass but independent probes expose coverage gaps. Hosted execution remains blocked. |
| Compatibility | 3 | Pinned local endpoint evidence is strong; it does not prove every dependency combination, target platform or browser, and hosted jobs have not run successfully. |
| Interaction and accessibility | 3.5 | Keyboard, names, focus, camera and alerts are covered; error-to-input association relies on presentation text and is incomplete. Chromium/axe is not screen-reader or cross-engine verification. |

Overall scoring is release-oriented rather than an arithmetic average. A 4/5
requires closing the correctness/control gaps and satisfying the relevant release
gates in the existing plan.

## Findings, in priority order

### R14 — P2: `allow_signal` does not consistently gate GUI signals

Locations: `graphvisualization_gui.py:89`, `:2278`, `:2817`.

`show_signal()` stores a validated payload and only requests rendering when
`allow_signal` is true. `_signal_presentation()` does not check that flag. It
checks the renderer's separate `show_signal`, Dense visibility and the domain's
signal enable setting instead.

Independent reproduction with the default three-node viewer:

1. `allow_signal` is false; `show_signal({0: 1., 1: 2., 2: 3.})` retains the base
   node color.
2. A later full rebuild applies numeric node colors while `allow_signal` remains
   false.
3. Enabling and then disabling `allow_signal` leaves those numeric colors active.

The same stored input therefore has different presentation depending on update
history. If this field is intended to enable controls rather than rendering, the
current render suppression in `show_signal()` still conflicts with that policy;
the controls are not disabled by this flag either.

Define one contract and apply it at the preparation boundary. Add history tests
for constructor signals, `show_signal`, unrelated full rebuilds, enable/disable,
settings restore, node/edge domains and both dimensions. Browser tests should
exercise the actual Allow signal checkbox, not only renderer `show_signal`.

### R15 — P2: finite color inputs can produce NaN normalization or infinite limits

Locations: `color_scales.py:172–194`, `:289–303`.

Validation checks the inputs but not all intermediate arithmetic or the resulting
domain. `(values - low) / (high - low)` can overflow for valid finite floats.
Automatic padding and centered-domain expansion can also overflow.

Independent results:

- `[-1e308, 0., 1e308]` produces overflow/invalid warnings; resolving CSS colors
  raises `ValueError: Palette sample positions must be finite`.
- Three copies of the largest finite float produce a domain ending at `inf` and
  normalized values all equal to zero.
- `[0., 1., 2.]` with a finite center at the largest float also produces an
  infinite upper limit and collapses the sampled colors.

This matters particularly for edge/stem CSS sampling versus native numeric node
markers: the shared color-domain contract should not depend on which channel
needs CSS colors. Infinite Plotly bounds are not a valid shared finite domain.

Use overflow-safe normalization and validate the final domain. If a centered or
constant domain cannot be represented, reject it explicitly before commitment.
Add boundary tests for automatic/explicit limits, centered/constant domains and
node/edge/signal source-to-export parity. Ordinary NaN/Inf rejection tests do not
cover arithmetic overflow from finite inputs.

### R16 — P2: viewer construction changes application-wide Panel behavior

Location: `graphvisualization_gui.py:155` (`pn.config.throttled = True`).

Independent reproduction: set `pn.config.throttled = False`, construct a GUI,
then close it. The setting becomes true on construction and remains true after
close. This violates CONTRIBUTING's instruction to keep Panel state local to the
viewer. Other notebook/app widgets can acquire different update semantics merely
because a graph viewer was constructed.

Prefer explicit widget event selection or a narrowly scoped configuration context
where construction requires it. Do not blindly restore a saved global setting at
close: multiple viewers and later application changes make that unsafe. Add a
regression with an unrelated widget and overlapping viewer lifetimes.

### R17 — P2: accessible validation association is based on label text, not identity

Locations: `accessibility.js:97–120`, `accessibility.py:35–45`,
`graphvisualization_gui.py:1207`, `:1325`, `:2780–2806`.

The adapter compares an underscored field name with a normalized visible label.
Those strings are not a stable mapping. For example, `node_opacity` becomes
`node opacity`, while its widget is labeled `Opacity`; `node_line_width` is
represented by `Outline width`. Font subfields likewise do not share one public
field label. Rendering exceptions can also reach the alert without a usable
field, and color preparation wraps scale/palette errors as the color attribute.

A probe using the shipped JavaScript harness, the actual `Opacity` label and a
`node_opacity` alert leaves only `aria-label="Opacity"`: no `aria-invalid` or
error description is associated. Existing browser coverage exercises the more
favorable Signal node color and Load settings label matches.

Keep the visible escaped alert, but introduce an explicit field-to-owned-widget
identity map and preserve the originating field through validation. Test actual
widget labels and palette/limit/font errors, including errors whose renderer
message does not start with the correct field. The independent probe establishes
the mapping defect; it is not a new live-browser verification of every error
route.

## Workarounds and hack audit

There are real framework workarounds. They are mostly localized, explained and
covered, rather than concealed substitutes for functionality:

- `camera_pane.js:29–77` replaces each view's private `_layout_data` and `remove`
  methods and reads Plotly's `_fullLayout.scene._scene.getCamera()`. It retains
  first-drag camera state, respects explicit camera revisions and restores hooks
  on disposal. This is a justified compatibility adapter with upgrade risk.
- `render_commit.py:64–125` relies on Plotly trace `_validate` and temporarily
  replaces six `_send_*_msg` hooks to prevent intermediate Panel publications.
  The hooks are restored in `finally`; prevalidation protects normal rendering
  failures. It does not roll back arbitrary exceptions after live mutation has
  begun. That boundary is documented and should not be advertised as a general
  database-style transaction.
- `accessibility.py:35–50` and `accessibility.js` depend on private model/view
  structure, traverse shadow roots and recognize framework DOM classes. The
  adapter is scoped and disposed; R17 shows why presentation-text inference
  should be replaced with explicit identities.
- GUI synchronization uses Panel `_widgets`, `_models` and frontend-event state.
  Those are named compatibility boundaries, not stable public APIs. Keep a
  compact adapter contract suite alongside end-to-end checks.
- Broad catches remain in optional warmup, camera payload normalization,
  diagnostics, widget synchronization and historical dimension-callable
  fallbacks. The release audit names these policies. No evidence was found that
  the main new renderer assignment helper retries unexpected failures as success.
  Further narrowing and observability remain worthwhile maintenance work.
- The global throttling assignment is an unjustified application-wide workaround
  in reusable library construction; R16 should be corrected.

The fresh full suite emitted **24,624 warnings**. A representative GUI test emits
36 pending deprecations, chiefly Panel's `Widget.name` to `label` migration.
Panel 2 is excluded by current dependency bounds, so this is not a present
support-range failure. Nevertheless, warning volume obscures new warnings;
handle compatibility centrally rather than adding blanket warning suppression.

## Comparison with the implementation plan

The active plan correctly points to the follow-up plan and release audit; older
milestones are historical. The source substantially implements the planned
architecture, but the new findings reopen parts of the acceptance inventory.

| Step | Review conclusion |
| --- | --- |
| 1 — GUI update ownership | Consolidated request/flush/publication ownership exists. Renderer/Dense gates are covered. Reopen the complete exposed-control contract for R14. |
| 2 — signal presets | Generic node preset aliases and explicit-field precedence exist; distinct node/edge APIs are documented. No additional defect established. |
| 3 — settings inventory | Shared conversion registries and explicit exclusions exist. Runtime graph/signal data exclusions are intentional, not missing persistence. R14 still affects the semantics of a persisted setting. |
| 4 — cumulative arrows | Effective arrow resolution/export and receiver-independent import exist, with history regressions. No additional defect established. |
| 5 — domains/undirected keys | Explicit signal domains and canonical undirected handling exist. Retain tuple-label and overlapping-domain regressions. |
| 6 — positions/empty dimension | Finite real validation and explicit empty-graph dimension behavior exist. Extreme color arithmetic is separate and remains R15. |
| 7 — atomic rendering | Derived-state staging and prevalidation exist, with recovery tests. Accepted Params may remain changed after failure; arbitrary callback/transport rollback is outside the contract. |
| 8 — bar legends | Literal bars avoid a misleading numeric color scale; signed geometry and raw hover are tested. |
| 9 — repeated width preparation | Prepared geometry/presentation and callable-count regressions remove duplicate work. |
| 10 — compatibility CI | Job definitions, pins and local endpoint/package evidence exist. Hosted acceptance remains open: the recorded five-job pipeline failed before runner start with `ci_quota_exceeded`. |
| 11 — browser/accessibility | Substantial automated control, keyboard, camera, settings and axe coverage exists. R17 reopens field association; no screen-reader/cross-engine certification follows from existing evidence. |
| 12 — performance/memory | Measured optimization is real. The documented latency exception is allowed by the plan, but the <100 ms p95 target is unmet; native/GPU memory evidence remains incomplete. |
| 13 — maintainability/release | Helper extraction, API/migration documentation and fallback inventory exist. R16, warning noise and private-hook dependence remain debt. The release audit appropriately retains open gates. |

Step 12 results should be read without conflating layers: Python 3D GUI p50/p95
improved from 51.63/61.23 to 18.92/32.12 ms and peak transient allocation from
11.50 to 2.51 MiB. On the recorded native browser workload, 3D median improved
from 162.15 to 146.15 ms while p95 worsened from 194.80 to 237.05 ms. Python
improvement is therefore not evidence that browser tail latency improved.
Twenty Python and ten Chromium lifecycle cycles per dimension establish observed
bounds, not indefinite-run or GPU-driver release guarantees. RSS growth and
unavailable GPU allocation measurements remain explicitly unresolved.

## Verification and limits of this review

Fresh checks against this checkout:

- `python -m pytest alg_graphs/tests tests -q --disable-warnings`:
  **1,338 passed**, 24,624 warnings, 156.03 seconds.
- Shipped `accessibility`, `camera_pane` and `benchmark_browser` Node suites:
  **33 passed**, zero skipped.
- Independent executable probes reproduced R14, R15 and R16.
- A probe against the shipped accessibility harness reproduced R17.
- A representative GUI test was rerun with warning details: passed, 36 warnings.

Raw probe scripts and logs are under ignored `build/review/`. Production code and
existing notebooks were not changed. Pre-existing modified legacy notebooks were
left untouched.

Previously recorded evidence was inspected separately: minimum/current Linux
compatibility runs, package smoke, 29 notebook executions and 43 browser cases
per endpoint. Those notebooks, browser runs and hosted jobs were **not rerun in
this review**. Passing Python/Node tests alone does not establish live display
correctness. The hosted quota status quoted above is the recorded audit result,
not a fresh remote status query.

## Recommended next work

1. Specify and fix R14 with history-based semantic tests and a real checkbox
   workflow in the notebook and browser.
2. Fix R15 with arithmetic boundary tests and source/browser/export parity.
3. Remove R16's global setting change and test independent widgets/viewers.
4. Replace R17's label inference with explicit error-field identities and expand
   actual-control browser regressions.
5. Close the external release gates: execute hosted jobs after quota/runner
   recovery; agree on measured supported latency exceptions or meet the target;
   obtain target-platform and native/GPU-memory evidence before stronger claims.
6. Reduce GUI synchronization duplication, isolate private framework access and
   address deprecations while preserving the minimum supported Panel version.

These are focused follow-ups. Another wholesale rewrite is not justified by the
review: the ownership, preparation, persistence and regression-test foundations
are valuable and should be retained.
