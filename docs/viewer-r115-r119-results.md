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
