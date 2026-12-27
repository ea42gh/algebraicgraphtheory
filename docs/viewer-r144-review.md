# Review of R144

Reviewed exact `dac66020c7e0c1d0993641f8cf14399783ba6898` on 2026-12-27
against the [R144 plan](viewer-r144-plan.md),
[implementation results](viewer-r144-results.md), and baseline e96459c / review
cb3d0b8. This review changes documentation only. Runtime, dependency, packaging
and workflow files are unchanged by R144. Review-only perturbations run in
isolated test processes; none modifies the installed library or committed tests.

**Assessment: 4.6/5 (32.4 / 7 = 4.63).** The asymmetric receipt gap R144 is
addressed. No new runtime or cleanup regression was reproduced in the scoped
histories. One independently reproduced accessibility-test gap, R145, remains.
It predates R144; the initial-stylesheet investigation makes its consequence
particularly relevant. Full final-source hosted acceptance remains separate
from local and predecessor evidence.

## R145 (P2): accessibility audits can pass without activating the named tab

In [test_controls.py](../tests/browser/test_controls.py#L19), the audit uses a
direct `.bk-tab` click, bypassing the shared readiness/selection helper. Neither
that statement nor the following axe invocation asserts the requested tab's
`aria-selected` state. Lines 26–29 find whichever tabpanel is visible; they do
not establish that it belongs to the parameterized tab. The subsequent native
keyboard traversal consequently audits that same panel, whatever its identity.
A lost initial gesture can therefore produce an apparently successful Signal,
Camera, Nodes, Edges or Dense audit while actually inspecting General.

The review's isolated no-input control replaces only this first click with a
locator count. All existing axe, focus, keyboard, error and cleanup assertions
remain unchanged. An additional observer requires the actually selected tab to
remain General and records requested versus active names. This is a deliberately
missing test gesture, not a production tab-selection override or an alteration
to axe results. It tests whether the existing audit establishes its prerequisite.

All 12 cases accept this control per engine/stack: **48 accepted cases**,
including **40 cases labelled with a nondefault tab while General remains
selected**. Both dimensions are included on both engines and pinned stacks. Acceptance of that control
is evidence of a test-oracle gap, not evidence that the five other panels are
accessible or that a native tab failed on every unmodified run. No production
accessibility defect is asserted without a separate reproduction.

Follow-up: use the readiness-aware tab helper for this audit, assert the exact
requested header is selected, and bind the audited panel to that header's
`aria-controls` / `aria-labelledby` relationship before invoking axe or native
keyboard traversal. Preserve a lost/no-op input control that must fail at the
selection prerequisite for every nondefault tab. Exercise both dimensions,
engines and pinned stacks, including delayed CSS. Preserve the ordinary gesture,
actual axe results, error collection and cleanup. Do not retry clicks, select a
backend tab, or substitute General to obtain a pass.

## Comparison with the R144 plan

| Obligation | Review conclusion |
| --- | --- |
| Preserve R143 provider/later-pointer tests | Complete. No edits to those tests or to the correct aggregate-await helpers. |
| Independent outer receipt, earlier receipts unchanged | Complete. Sequence 2 alone receives an extra gate. Other calls return the original result. Promise.all(raw) observes native completion and never releases that gate. |
| Establish actual asymmetric state | Complete. The test requires earlier receipts, exactly one held receipt, distinct first/outer promises, native completion, and an unreleased/nonreturned outer receipt before checking capture. |
| Reject first-only waiting | Complete. Separate positive cases must stay pending; labelled fault cases must violate that same assertion. External mutation runs independently reject all six positive cases per engine/stack. |
| Preserve native state and independent caller | Complete within these finite histories. Multifield snapshots retain the separate reference; eye-only snapshots check layout and native values. Caller input, server echo, stable native state and close remain real interactions. |
| Ownership and controlled cleanup | Complete for the exercised success and deliberate early-capture histories. Finally releases the gate, restores only the exact submit-hook owner and waits for controlled completion; unexpected errors fail. This does not claim arbitrary failure-order coverage. |
| Notebook model | Complete. Two distinct futures demonstrate first-only versus aggregate completion without changing individual input semantics. The model is explicitly distinguished from real browser rendering. |
| Clean-core dependency separation | Preserved. Core tests compile only the two required AST fragments rather than importing optional browser/axe modules. Both core-only kernels and import guards remain qualified. |
| Initial stylesheet readiness follow-up | Implemented for shared tab-helper callers. Public document idle and active loaded stylesheet links, including open shadow roots, precede one ordinary click and native selection assertion. R145 identifies an existing direct-click audit that bypasses it. |
| Local dual-stack verification and delivery | Completed as documented: exact-source hashes, 2,532 core cases per stack, six notebook executions, 500 native passes, 24 expected mutation violations, clean frontend/backend records and canonical/mirror parity. |
| Final full hosted completion | Pending at the dated observation below; local matrices and the preceding failed/timed-out run are not substitutes. |

## Detailed implementation and hack assessment

The new receipt wrapper forwards the original receiver, payload and token. It
holds a returned receipt after native completion, rather than fabricating the
native effect or strengthening every earlier receipt with an aggregate gate.
The candidate still reads actual Plotly geometry. The synchronous nested calls
populate the work/raw arrays before either aggregate is observed. In these live
initialized requests, viewport.js resolves job.result after native relayout;
coalesced results may legitimately share an underlying native operation.

Holding one outer result intentionally makes the completion histories asymmetric
without requiring a production queue rewrite. The test explicitly checks that
this wrapper is distinct from the first result. The wait-first source replacement
is bounded by an exact one-occurrence guard and confined to a candidate test
string. Its expected assertion is narrowly matched. The separate healthy cases
and external mutation failures prevent a blanket expected-failure wrapper from
making the positive contract vacuous.

No new private Panel override, global prototype patch, swallowed production
failure, selected-state write, forced click, sleep, skip or existing timeout
increase appears. Exact-owner restoration preserves a successor hook. The
stylesheet predicate is test-only and fails closed if active CSS/document
readiness does not arrive; it does not fix a framework transport or render bug.
The synthetic CSS fixtures are explicitly test documents, supplemented by real
Panel/native histories, not presented as notebook rendering evidence.

The compatibility boundary is still private and version-sensitive: the existing
CameraPreservingPlotly model/update/cleanup methods and viewport integration
remain in use. Their bytes and dependency bounds are unchanged, so R144 neither
adds that debt nor removes it. Replacing supported integration hooks where
available remains preferable to adding more fallback overrides. Large existing
browser-test modules also remain a maintenance cost.

The notebook keeps its filename, installed-import path, stable unique cell IDs,
Python metadata and cleared outputs/counts. The R143 coalesced model remains.
The added asyncio experiment has no sleep, optional browser dependency, hidden
kernel setup or download. Its executed output in both actual core kernels was
re-audited alongside the source hash.

## Review verification and hosted status

Verification is recorded at closeout below. Re-audited implementation evidence
is explicitly distinguished from tests run afresh for this review. Raw review
logs, JUnit, requested/active-tab packets and strict frontend/server records stay
ignored under build/quality/review-r144-*.

## Rating and improvement priorities

| Criterion | / 5 | Basis and remaining limit |
| --- | --- | --- |
| Runtime correctness | 4.9 | Runtime unchanged; scoped native histories remain healthy |
| Ownership/recovery | 4.9 | Exact-owner restoration, receipt completion, independent caller and close are effective in the exercised histories |
| Performance architecture | 4.0 | Representative latency, retained-memory and physical GPU budgets remain open |
| Maintainability | 4.3 | No new production workaround; private integration and large test modules remain debt |
| Test effectiveness | 4.8 | R144 mutation sensitivity is effective; R145 permits audits of the wrong panel |
| Dependency compatibility | 4.8 | Two pinned endpoints qualify locally; intermediate/platform combinations remain unqualified |
| Release confidence | 4.7 | Exact-source full hosted results and hardware/platform release gates remain distinct requirements |

The test-effectiveness criterion returns from R144's proposed 4.9 to 4.8 because
of the independently demonstrated broader audit gap; the rounded overall rating
remains 4.6. This is not a runtime downgrade or a reason to undo the receipt tests.

First close R145 and prove its negative control is rejected. Then complete the
full exact-source hosted matrix, investigating failures/timeouts with retained
evidence rather than treating partial frontend records as a pass. These changes
improve validation confidence, but repeated pass counts alone do not justify a
large overall increase.

For a substantive increase, set and measure representative 2D/3D latency and
retained-memory budgets, including physical GPU lifecycle; replace private
framework hooks with supported extension points where available; qualify the
intended additional version/platform combinations or narrow advertised support;
and perform native Windows/macOS focus and spoken screen-reader acceptance.
Retain benchmark regressions and explicit release criteria. The author retains
the license and release decisions. No upstream Plotly, Panel or HoloViews defect
is newly established by R144 or this test-coverage finding.


## Verification closeout

Fresh review checks, using the unchanged R144 source in separate pinned Linux
minimum/current environments:

- 24 native cases per engine/stack pass: **96 passes**, zero failures/errors/skips.
  These cover R144 healthy/fault controls, delayed document/shadow stylesheets,
  arrow/Home/End focus, disabled tabs, dynamic remount, numeric/checkbox edits and
  layout/palette/symbol controls.
- The isolated missing-tab-input audit perturbation is accepted in all 12 cases
  per engine/stack: **48 accepted mutant cases**, 40 auditing General under a
  different tab's name. Every observer confirms General remains selected. This
  demonstrates R145; those passes do not qualify the other panels.
- All **144** matrix/perturbation frontend records are closed/error-free. All
  **eight** corresponding server logs pass strict lifecycle validation and
  acknowledge connections=0. Existing upstream pytest warnings remain visible.
- Core helper/optional-import guards: **10 passes per stack**. Contributor link
  tests also pass in both core environments. Only documented core AST fragments
  are loaded; browser tooling is not imported into those tests.

The earlier implementation acceptance was independently re-audited, not counted
as fresh reruns: source hashes; 2,532 Python tests per stack; 500 native passes;
24 exact wait-first mutation violations; six actual core-kernel notebook
executions; and unchanged runtime integrity. The notebook's executed R144 model
output was read in both actual kernels and the committed cells remain cleared.
No fresh performance, physical GPU, screen-reader or full 926-case local run is
claimed by this focused review.


Hosted observation: **2026-12-27 15:19 UTC**. The follow-up
[Actions run 52127758910](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52127758910)
checks exact dac66020c7e0c1d0993641f8cf14399783ba6898. The JavaScript job is
successful; its downloaded job log confirms **934 passes**, zero failures/skips.
Both compatibility jobs and all four full browser jobs remain in progress.
There is no observed completed failure in this follow-up snapshot, but no full
passing hosted conclusion either. Pending jobs/artifacts cannot qualify source/
wheel smoke or full browser completion yet. The earlier failed/canceled run is
accurately retained in the implementation results.

Final rendered-document navigation also passes: two entrypoints per engine/stack,
**eight additional browser cases**, with both core contributor-link cases passing
per stack. These are navigation checks, not additional viewer histories.

The review is committed locally and left unpushed while that same-branch hosted
run is active: its workflow uses cancel-in-progress, so a documentation push
would cancel the source qualification being reviewed. No production or test fix
for R145 is included in this review-only block.


## R145 disposition

The [R145 plan](viewer-r145-plan.md) and [implementation results](viewer-r145-results.md)
record the requested-panel prerequisites, real native identity packets, negative
controls and dual-stack qualification. The original R145 finding above remains
dated evidence about dac6602. The new audit rejects omitted input and inconsistent
associations before axe; kernel model checks remain separate from native browser
evidence. Subsequent hosted observations and delivery belong to the R145 results.
