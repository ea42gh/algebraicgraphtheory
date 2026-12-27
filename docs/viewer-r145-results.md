# R145 verification and assessment

Implements the [ordered plan](viewer-r145-plan.md) from the
[R144 review](viewer-r144-review.md). Baseline dac6602 plus local review 8c1182a.
This changes the accessibility audit's prerequisites and regression coverage;
production viewer code, dependency bounds, packaging, existing timeouts, CI
workflows and release/license decisions remain unchanged.

## Requested-panel qualification

The existing six-tab/two-dimension audit delegates to one shared procedure, used
by the ordinary tests and the regression controls. It first calls the existing
stylesheet-ready native tab helper, whose single ordinary click must select the
exact requested header. It requires nonempty header/controlled-panel IDs and
exactly one visible tabpanel. That panel's id must equal aria-controls, and its
aria-labelledby must name that same header. A role-and-exact-name locator binds
subsequent keyboard traversal to the requested panel. All of these checks precede
axe. The real axe response and native keyboard/focus assertions are preserved.

Each completed axe invocation retains its unmodified axe report plus a separate
requested/selected/header/panel identity packet. These ignored packets record
actual DOM attributes, not backend values or substituted audit results. Missing
or inconsistent identity fails rather than falling back to the currently visible
panel. Header, styles and panel identity are validated through browser-visible
state; a Python active-tab value cannot satisfy this contract.

## Regressions and sensitivity

Ten lost-input histories cover all five nondefault tabs in both dimensions.
Only the matching target locator's native click is omitted; selected state is
not changed. The real shared audit must fail its selected-tab prerequisite while
General remains selected, and a fail-fast axe sentinel ensures no audit starts.
The ordinary positive cases retain actual axe and keyboard work for all six tabs.

Four association controls cover both dimensions and both reciprocal identity
relationships. Faults are injected at the attribute-read boundary: either the
controlled-panel id or the header id is inconsistent with the actual visible
panel. This is intentionally a provider fault; direct DOM attribute edits can
be repaired by native reconciliation before the read. The check must reject the
inconsistent association before axe. No production provider is replaced.

Two full-audit imported-CSS histories cover 2D and 3D. A real stylesheet in the
native tab's shadow root stays pending until the actual audit invokes its
readiness wait. A test boundary observer verifies there has been no tab click,
releases that request, then forwards the unchanged real readiness predicate.
The actual audit and keyboard traversal complete, with exactly one trusted tab
click after the stylesheet has loaded. Generic document/shadow stylesheet tests
from R144 are also retained.

The before-fix extraction preserves the original direct-click behavior. All
14 lost-input/association regression cases fail because axe is reached before
the required validation. After the fix they must pass by rejecting the fault
before axe; neither expected failure accepts an axe result. Independent
sensitivity runs remove the audit prerequisites in isolated test-process copies,
preserving the native gesture and all regression assertions. Every nondefault
lost-input regression must then fail, with no errors/skips or unrelated teardown
failure counted as sensitivity. Final exact counts are recorded below.

## Notebook and environments

The cleared [companion](../notebooks/viewer_r141_r142_remediation.ipynb) keeps its filename and adds R145 objectives, public
2D/3D views, an independent caller and idempotent close. Its Bokeh-model check
requires all six named panels, distinct content models and corresponding active
model publication through the public controls object. The manual native protocol
checks visible content, reciprocal ARIA identity, keyboard/focus and graph edits.
This explicitly distinguishes kernel/model evidence from native axe, browser
focus, spoken screen-reader and rendering evidence. No hidden path injection,
optional browser import, download or timing sleep is added to course execution.

Both pinned Linux snapshots are the existing compatibility endpoints:

| Endpoint | Python | Panel | Param | Plotly | Bokeh |
| --- | --- | --- | --- | --- | --- |
| minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 | 3.10.2 |
| current | 3.15.3 | 1.11.2 | 2.5.0 | 7.2.0 | 3.10.2 |

Core-only venvs and actual notebook kernels exclude axe, Playwright and
pytest-playwright. Native automation uses separate interpreters. These snapshots
are not a claim about latest versions or every allowed version combination.

## Dual-stack local acceptance

| Check | Result |
| --- | --- |
| Full clean-core Python in both test directories | 2,532 passes per stack; zero errors/failures/skips |
| Core/browser dependency checks | All four pip checks pass; automation extras absent from both core environments |
| Cleared notebook/template source checks | All 64 sources per stack |
| Actual guarded core-kernel notebook executions | Companion, lifecycle and signal books per stack; six executions |
| Shipped JavaScript, all five suites | 934 passes; zero failures/skips |
| Related browser matrix | 88 per engine/stack; 352 passes, zero errors/failures/skips; includes eight documentation-navigation cases |
| Real six-tab axe and keyboard audits within that matrix | All 48 ordinary audits pass with matching native identity |
| New R145 controls within that matrix | 40 omitted-input, 16 association-read-fault and eight full-audit CSS cases pass |
| External prerequisite-removal sensitivity | Ten lost-input regressions per engine/stack; all 40 correctly fail before axe can be accepted; zero errors/skips |
| Final event-driven CSS route recheck | Four per stack across both engines/dimensions; eight further passes |
| Raw axe/identity pairs | All 56 matrix pairs plus eight CSS recheck pairs have no axe violations and matching requested/header/panel identity |
| Strict frontend collection | All 400 matrix/sensitivity/final-CSS records are closed/error-free |
| Strict backend teardown | All ten corresponding owned-server logs pass and acknowledge connections=0 |
| Final documentation navigation | Eight further browser cases and two core entrypoint cases per stack pass; eight further frontend records closed/error-free |
| Runtime source integrity | All 34 runtime files per stack match the unchanged qualified canonical runtime |

The full-audit CSS fixture was hardened to acknowledge route-handler execution
explicitly, rather than relying on an incidental driver round trip. A narrow
additional CSS run on every engine/stack qualifies that final observer change;
the shared audit procedure and all runtime code remain unchanged throughout the
matrix. These eight rechecks are separate repeated histories, not extra unique
parameter combinations. The initial corrected-fixture run and preliminary
model execution are supplemental and are not added to final matrix totals.

Actual core-only kernels are registered explicitly and guarded against optional
browser imports. The executed R145 title/active-model and close-cell outputs were
inspected in both environments. Committed source outputs and execution counts
remain cleared, with stable unique cell IDs and Python metadata. This is model/
publication and lifecycle evidence; native ARIA, axe and focus evidence comes
from the installed real-browser GUI, not headless notebook rendering.

No distributions are rebuilt for this test/notebook change. The preceding
exact-source source/wheel checks and runtime integrity audit qualify unchanged
packaging/runtime bytes. Raw JUnit, installed inventories, source hashes, actual
axe/identity packets, frontend records, shutdown logs and acceptance summaries
remain ignored under build/quality/r145-*. Executed notebooks stay under
build/executed/r145-*. Existing kernel, pytest and upstream deprecation warnings
remain visible. No skip, log filter, existing timeout increase, forced selection,
click retry or production workaround is introduced. The full browser inventory
is now 942 cases; final-source full hosted qualification is a separate handoff.

## Preceding hosted run

[52127758910](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52127758910)
qualifies exact dac66020c7e0c1d0993641f8cf14399783ba6898, before R145.
**All seven jobs pass**, checked after completion on 2026-12-27. JavaScript has
934 passes. Each of the four browser jobs passes all 926 cases with zero
errors/failures/skips; all 3,704 retained frontend records are closed/error-free.
The three owned-harness server log files per browser artifact pass strict
lifecycle checks and acknowledge connections=0. No failure or cancellation
is hidden by a local result or interrupted by this push.
The compatibility artifacts were independently audited: 2,532 tests per stack,
zero errors/failures/skips, 63 executed notebooks per stack, absent browser extras,
matching source/isolated-wheel smoke and versions, 34 exact runtime files and
4,611-byte canonical README integrity. All four browser artifacts and both compatibility artifacts were audited before
push. This completed predecessor qualifies its own source; R145's final-source
full 942-case hosted matrix remains the subsequent handoff.

## Reproduction and delivery

Use root installation commands and the separate pinned core/browser environments
in [compatibility](viewer-compatibility.md). In each core-only environment run
python -m pip check, python -m pytest tests alg_graphs/tests, and
python scripts/check_notebooks.py. Restart/run the companion, lifecycle and
signal notebooks with that actual core kernel. The full hosted compatibility
job executes all course/viewer notebooks and checks installed source/wheel imports.
In each browser environment run:

```text
python -m pytest tests/browser --ui --browser chromium --browser webkit -k "tab_has_no_wcag or r145 or tab_input_waits_for_document or tabs_support_arrow_home_end or disabled_tabs_skip_keyboard or repeated_publication_and_dynamic_remount or r144_camera or r143_camera or terminal_reconnect or r140_documentation"
```

Run the five shipped JavaScript suites from CONTRIBUTING.md. For independent
sensitivity, use an isolated test-process copy of the shared audit, replacing
only its prerequisite block before Axe().run with the original direct click and
unvalidated header/panel reads. Preserve all regression assertions and select
the ten omitted-input cases. Require ten exact before-axe sentinel failures per
engine, zero errors/skips, and clean frontend/backend teardown. Do not edit the
installed viewer or replace actual axe results to satisfy the negative control.

Canonical delivery includes local review 8c1182a and this verified R145 block.
Push follows the preceding run's completion; mirror parity and the new
final-source hosted handoff are checked afterward. The final source hash records
qualify both container copies. A pending new run is not full hosted acceptance.

## Reassessment: 4.6/5 and remaining limits

The demonstrated R145 gap is closed; test effectiveness improves from 4.8 to
4.9 with independent mutation rejection and actual requested-panel audits. Other criteria remain
runtime 4.9, ownership/recovery 4.9, performance 4.0, maintainability 4.3,
compatibility 4.8 and release confidence 4.7. The equally weighted total is 32.5 / 7 = 4.64,
**4.6/5 rounded**. The coverage improvement is real within the same rounded
rating; pending final-source hosted and platform gates still bound release confidence.

Larger gains require representative 2D/3D latency and retained-memory/GPU budgets,
supported replacements for private integration, intended additional version/
platform qualification or narrower support, and native Windows/macOS focus and
spoken screen-reader/physical GPU lifecycle acceptance. Axe plus automated
keyboard tests do not establish spoken AT behavior. The author retains release
and license decisions. No upstream Plotly, Panel or HoloViews defect is newly
asserted by this test-oracle correction.


## Independent follow-up review

The dated [R145 review](viewer-r145-review.md) confirms the audit correction,
with independent observation of real axe and trusted keyboard/focus work on both
engines/stacks. It records no new actionable defect and retains the 4.6/5 rating.
Subsequent hosted observations and remaining release qualifications are recorded
there; the implementation counts above retain their original acceptance scope.
