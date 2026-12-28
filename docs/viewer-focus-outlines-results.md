# Per-field focus-outline verification results

Implements the [ordered plan](viewer-focus-outlines-plan.md) from the
[R145 repeat review](viewer-r145-review.md#repeat-review-of-3cdb765). Baseline
3cdb765 plus local review ec91750. This strengthens the browser audit and its
notebook verification; production CSS/library code, dependencies, packaging,
workflow, existing timeouts and license decisions remain unchanged.

## Per-stop assertion and completed ledger

The shared audit keeps R145's requested-header/panel identity and actual axe
checks. Its existing deepest-active-element observation now captures computed
outline style/width and rendered state for the same marked field, in one browser
snapshot. Every marked stop must be rendered, have a finite outline width of at
least 2 CSS pixels, and have a style other than none/hidden before it is accepted
as reached. The redundant final-only lookup/assertion is removed. No additional
driver round trip is added per control.

A successful complete traversal returns and writes `focus-*.json` with requested
tab/header/panel identity, minimum width, control count, reached indices and real
per-stop observations. Input values are not recorded. No completed ledger is
published after an early assertion failure. Existing raw axe and panel reports
remain separate and unchanged. JS handles still dispose through finally, and
all native reachability/cycle checks remain.

## Native regression and threshold controls

Every tab/dimension has a missing-outline first-control history. General also
has 1px rejection and an accepted 2px boundary in both dimensions: 16 new cases
per engine/stack. They forward actual keyboard input and real axe, mutate only
the first marked field's owned inline CSS property, and restore its previous
value/priority only while that same property is still owned. Actual before/after,
visits, control count and restoration are retained in `fault-*.json`, including
when a regression intentionally fails. No backend selection or fake engine
result satisfies these checks.

Two browser facts matter to the oracle: outline-style none can retain a computed
width of 3px, so missing style and insufficient width are tested independently;
and the 2D Camera panel has one critical control, so it is a single-control case,
not an early-versus-last history. The first baseline has 13 missed early-field
rejections and one old terminal-only rejection with the older diagnostic. Those
14 initial failures are not all counted as early-field sensitivity. The corrected
16-case Chromium selection passes, including exactly 2px.

Independent legacy-mode runs restore only the old final-field behavior while
leaving every regression assertion and actual browser provider intact. Their
13 multi-control negative cases must fail for missing rejection, with the bad
first record and healthy final record measured natively, complete traversal and
owned CSS restoration. The single-control Camera history remains in the normal
suite and is excluded only from this external early-field sensitivity experiment;
no committed test is skipped.

## Notebook verification

The existing [companion](../notebooks/viewer_r141_r142_remediation.ipynb) adds a
per-field manual native protocol, enabled public Python widget inventory and an
optional completed-ledger inspection cell before close. Default execution reads
no local artifact and downloads nothing. The core inventory is explicitly not
CSS or focus evidence. In parameterized verification, the same full companion
runs in its actual guarded core-only kernel against archived native-run ledgers,
including both dimensions/engines and the accepted 2px boundary. Execution-only
input paths are written only to ignored executed copies; committed outputs,
counts, stable IDs and Python metadata stay cleared/portable.

These checks establish computed-outline geometry and native traversal, not
physical clipping/contrast, spoken screen-reader behavior or physical GPU/OS
certification. Independent caller and idempotent close instructions remain.

## Completed dual-stack local validation

The existing pinned Linux endpoints remain minimum Python 3.12.16 / Panel 1.11.0 /
Param 2.1.0 / Plotly 5.24.0 and current Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 /
Plotly 7.2.0; both use Bokeh 3.10.2. Core-only venvs/kernels exclude axe,
Playwright and pytest-playwright. Browser tooling stays in separate interpreters.

| Check | Result |
| --- | --- |
| Full Python in both test directories | 2,532 passes per stack; zero errors/failures/skips |
| Dependency checks | All four core/browser pip checks pass |
| Cleared notebook/template source inventory | All 64 sources per stack |
| Default actual core-kernel notebook runs | Companion, lifecycle and signal books per stack; six executions |
| Parameterized full companion in actual core kernels | One per stack against 32 archived native ledgers each; two further executions |
| Shipped JavaScript | All 934 tests pass; zero failures/skips |
| Related browser/camera/tab/readiness/documentation matrix | 104 per engine/stack; 416 passes, zero errors/failures/skips |
| New focus controls within that matrix | 48 missing-style, eight 1px rejection and eight accepted 2px cases pass |
| Real axe/identity pairs in that matrix | All 120 pairs valid; raw axe results unchanged |
| Completed focus ledgers | All 64 cover every marked field with finite rendered outlines at least 2px |
| Actual CSS fault/restoration packets | All 64 validate the injected property, original healthy outline and owned restoration |
| External legacy final-only sensitivity | 13 genuine multi-control cases per engine/stack; all 52 fail for intended missing rejection, with zero errors/skips |
| Legacy experiment observations | All 52 retain the bad first field, healthy different final field, complete traversal and restored CSS |
| Strict frontend collection | All 468 matrix/sensitivity records closed without errors |
| Strict backend teardown | All eight corresponding server logs pass and acknowledge connections=0 |
| Final documentation navigation after documentation freeze | Two core entrypoint cases and four native browser cases per stack pass; all eight fresh frontend records close without errors |
| Runtime source integrity | All 34 runtime files per stack match the qualified unchanged canonical runtime |

The full companion executions consume 64 actual archived successful native
ledgers in total, including both dimensions/engines and the 2px boundary, then
execute idempotent close. Default execution remains artifact-independent. This
is kernel analysis of measured browser data, not a claim that the kernel can
measure live CSS. The notebook model/inventory and manual native checks retain
that distinction.

The initial corrected-fixture selection, initial model probe and collection-only
mutation precheck are supplemental, not added to final counts. A preliminary
validation process was stopped while fixture assumptions and the independent
validator were corrected; no partial acceptance is counted. Final source and
notebook hashes match both container copies. Existing kernel, pytest and upstream
deprecation warnings remain visible.

Raw logs, JUnit, installed inventories, source hashes, per-run actual axe/identity/
focus/fault packets and strict teardown records remain ignored under
build/quality/focus-outlines-*. Executed notebooks stay under
build/executed/focus-outlines-*. Native and intentionally invalid legacy ledgers
are archived separately; the notebook consumes only the native archives. No
generated output or absolute execution-only path is committed. The complete
browser inventory is now **958 cases**; the new full hosted matrix follows push.

## Preceding qualification and scope

[Actions 52141233978](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52141233978)
fully qualifies baseline 3cdb765: all seven jobs pass; 2,532 Python tests and
63 executed notebooks per stack; 942 tests per engine/stack (3,768 total);
934 JavaScript tests; matching installed-source/isolated-wheel imports, versions,
34 runtime files and canonical README. Its actual axe/identity and clean frontend/
owned-server records were independently re-audited. This preceding run qualifies
its own source, while the new per-field test/notebook source is verified locally
and handed off to a new full hosted run after push.

## Reassessment: 4.7/5

The per-field coverage limitation is closed, with explicit missing-style,
insufficient-width and accepted-boundary controls and independent legacy
sensitivity on both engines/stacks. The score remains **4.7/5**: runtime 4.9,
ownership/recovery 4.9, performance 4.0, maintainability 4.3, tests 4.9,
compatibility 4.8 and release confidence 4.8; **32.6 / 7 = 4.66** rounded.
The coverage improvement is concrete within that test-effectiveness score.
Viewer performance and private integration are unchanged, so a larger increase
is not supported by this work alone.

Native desktop/AT/GPU and broader intended version/platform qualification,
representative latency/retained-memory budgets and supported replacements for
private integration remain open. Outline style/width and rendered state do not
certify color contrast or ancestor clipping. CI lanes have limited margin under
their existing 60-minute budget; deterministic balanced sharding remains future
work with full coverage/cleanup gates preserved. The author retains license and
release decisions. No upstream Plotly, Panel or HoloViews defect is asserted.

## Reproduction and delivery

Use the separate pinned environments and root installation commands in
[compatibility](viewer-compatibility.md). In each core-only environment run
python -m pip check, python -m pytest tests alg_graphs/tests and
python scripts/check_notebooks.py. Restart/run the companion, lifecycle and
signal notebooks with the actual core kernel. After a native run, set the
companion's explicit focus_ledger_paths input to archived native-* successful
ledgers and rerun it; leave that list empty in committed portable source.

In each browser environment run:

```text
python -m pytest tests/browser --ui --browser chromium --browser webkit -k "tab_has_no_wcag or focus_outline_audit or r145 or tab_input_waits_for_document or tabs_support_arrow_home_end or disabled_tabs_skip_keyboard or repeated_publication_and_dynamic_remount or r144_camera or r143_camera or terminal_reconnect or r140_documentation"
```

Run the five shipped JavaScript suites in CONTRIBUTING.md. For independent
sensitivity, use an isolated test-process copy of the shared audit, removing only
the per-stop assertion and restoring the old terminal-only style/width check.
Preserve every regression assertion and select focus_outline_audit negative
histories, excluding minimum-width positive cases and the one-control 2D Camera
case. Require thirteen missing-rejection failures per engine, zero errors/skips,
actual bad-first/healthy-last packets and strict cleanup. Do not edit the installed
viewer or fake computed styles/axe results to produce a negative control.

Delivery includes local review ec91750 and this verified block. No runtime,
dependency, packaging, workflow, existing timeout or license changes are included.
Canonical GitLab push, native GitHub mirror parity and the new final-source
Actions handoff are checked after commit. A pending full 958-case hosted matrix
is distinct from this local selection and the all-green preceding 3cdb765 run.
