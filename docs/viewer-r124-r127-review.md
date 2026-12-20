# Independent review of R124–R127

Reviewed revision: **bff381dd572ac073b80572db958ebb3ee55c6a8f**, 2026-12-20.
Comparison baseline: bf69aed. See the [ordered plan](viewer-r124-r127-plan.md)
and [implementation results/self-assessment](viewer-r124-r127-results.md).

**Assessment: 4.3/5.** Three reproducible P2 defects remain and one P3 test-model
improvement is recommended. The four planned fixes substantially improve callback
retirement, GUI cleanup inventory and effective-write confirmation. Their broader
recovery contract is incomplete at adjacent boundaries. This review found no
unexplained normal-workflow regression, new global production monkeypatch or CI
bypass. Injected synchronous provider faults/reentry are explicit test conditions;
these results do not claim ordinary user gestures routinely trigger such faults.

## Hosted follow-up

[Run 50667328214](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50667328214)
completed at the exact reviewed revision: six jobs passed and current-stack
WebKit failed one of 755 cases (754 passed). Both compatibility jobs passed 2,177
Python tests, 59 notebook/template source checks, 58 notebook executions and fresh
editable/isolated-wheel package smoke per stack. Both Chromium jobs and minimum
WebKit passed all 755 cases each; JavaScript passed all 600 cases.

The current WebKit failure is the 2D Node color keyboard-entry focus-visible /
computed-outline assertion, after the field was successfully reached and focused
(test_controls.py:1099). The trace and screenshot were retained. This is separate
from R128–R131's injected provider histories. Complete hosted acceptance remains
open; neither a passing targeted rerun nor six successful jobs makes this full run
green. The previously deferred review push can now proceed without canceling it.

The workflow, pinned constraints and root dependency bounds are unchanged from
bf69aed. Hosted compatibility success does not qualify every permitted dependency
combination, native Windows/macOS, spoken assistive technology, physical GPU
release or representative latency/heap budgets.

## Findings

### R128 — P2: retired publisher's late effect can outlive newer confirmed input

Source: [retired-frame completion](../alg_graphs/alg_graphs/viewport.js#L207).

The late-effect restoration path runs only while the retiring frame's retirement
sequence remains current and the origin remains retained. A newer native input
can supersede that retirement and confirm successfully before the old provider
performs its physical write. The old frame correctly cannot commit, but its late
physical write then has no repair owner. Model state can disagree with both the
latest accepted/confirmed state and the surviving display.

Reproduction uses shared roots and a controlled synchronous setter boundary:

1. Confirm and display range [11,13]. Retire an incidental third root so it cannot
   hide missing repair through another scheduled projection.
2. Root A starts publishing [7,9]. Its setter retires A before its write effect.
3. Surviving root B publishes its actual, unchanged native range [11,13]. This is
   a newer input token, even though the geometry is equivalent to the baseline.
4. A's original setter physically writes [7,9], then either returns or raises the
   exact injected error. Let plot work settle and repeat A's termination.

On both dependency stacks and engines: model=[7,9], accepted=[11,13],
confirmed=[11,13], published=true, surviving display=[11,13], restorationPending=false.
An independent caller edit/server echo and eight plot-promise settlements do not
repair this state. A corresponding owned-property input converges correctly.
The browser probe uses actual Plotly geometry for B's native publication; it does
not substitute an invented current range. Provider retirement/reentry is injected.

The pure-JavaScript expected-state assertions fail on both the reviewed source
and bf69aed. This is a remaining late-effect ownership gap, not a demonstrated new
regression introduced by R126/R127.

**Fix direction:** completion of a retired frame must account for its physical
side effect even after supersession. Retain an exact repair obligation and use
the current accepted/confirmed policy without confirming stale input or replacing
newer pending intent. Cover equal-value newer input, before/after errors, shared
roots and repeated retirement; prove successful repair drains the obligation.

### R129 — P2: owned viewport update can mix payload and acceptance token

Source: [owned update](../alg_graphs/alg_graphs/viewport.js#L581), especially the
[enqueue arguments](../alg_graphs/alg_graphs/viewport.js#L598).

The owned update path repeatedly reads this.model.viewport in guards and then
reads it separately for the queued payload and acceptViewport argument. A getter
that synchronously publishes newer owned input can cause an outer invocation to
resume with stale data and a different ordering token. R127 correctly protects
the native acceptance helper's internal inspection, but does not make this
calling path a coherent transaction.

Start at [1,3], assign owned [7,9], and inject a newer owned [11,13] during the
payload/acceptance read. Deterministic probes count reads of the armed [7,9]
value to exercise the separate boundaries, then restore the getter before
observation. Reentry is confirmed to occur inside update, not during diagnostics.
Representative stable outcomes on all four stack/engine combinations:

| Boundary | Root configuration | Observed wrong result |
| --- | --- | --- |
| Third armed read | Single | Model/display [7,9], accepted/confirmed [11,13], published=true |
| Third armed read | Shared | Model, metadata and all displays revert to [7,9] |
| Fourth armed read | Single | Model, metadata and display revert to [7,9] |
| Fourth armed read | Shared | Model/metadata [11,13], first display remains [1,3], other displays [11,13] |

Earlier-read controls converge to [11,13]. The failures persist after a separate
server echo and promise settlement. Both pure-JavaScript and real native Bokeh/
Plotly probes reproduce them. The same six failing JavaScript assertions across
R128/R129 also fail on bf69aed; six corresponding controls pass on each revision.

**Fix direction:** capture a detached owned-input payload and its ordering token
as one coherent operation. Guard the entire caller boundary against successor
input; stale outer work must not acquire a successor's token or replace its
queue entry. Test logical phase boundaries rather than fixing a particular
read count. Define the supported synchronous getter/provider reentry contract.

### R130 — P2: parent retry can accept an incompletely disposed child as released

Sources: [pane hook restoration](../alg_graphs/alg_graphs/camera_pane.py#L248),
[pane close](../alg_graphs/alg_graphs/camera_pane.py#L271),
[renderer close](../alg_graphs/alg_graphs/graphvisualization.py#L1937),
[parent component release](../alg_graphs/alg_graphs/lifecycle.py#L158).

R125 retains failed parent actions correctly, but child pane and renderer close
methods set terminal flags before release and immediately return on subsequent
calls. Their CleanupErrors defaults catch ordinary exceptions, not cancellation.
When a child release fails, the parent retry can call an already-terminal child,
receive a successful no-op and discard the pending action while physical resources
remain. Parent journaling cannot compensate for a non-resumable child contract.

Use the supported composition of a GUI-owned renderer plus a separately mounted
renderer.view(), whose pane links seven Plotly Figure methods. Inject a temporary
failure restoring those methods, repair the provider, then call public GUI close
twice and pane close again:

- An ordinary pre-effect failure leaves seven installed hooks and a retained
  figure, although the parent pending count goes from one to zero. Models retire.
- Cancellation before restoration leaves seven hooks, one native pane model and
  a visible plot despite repeated public close. Cancellation after complete hook
  restoration still leaves that model/visible plot.
- An ordinary failure after complete hook restoration is a passing control.

A second kernel probe leaves _restore_figure_links itself unmodified and injects
failure in the Figure attribute setter for one exact owned restoration. Failure
before that attribute effect leaves seven installed hooks; failure after it
leaves six, with seven ledger entries still retained. Repaired public retries
still drain the parent pending action without restoring the remaining hooks.
Cancellation also leaves the native model/visible pane. Healthy controls release
all resources. This demonstrates a partial native release, not only a synthetic
whole-method failure.

The weak-reference probe clears exception tracebacks and releases local owners:
with the caller retaining its Figure, failed hooks keep the pane alive. Manual
diagnostic hook release permits collection. Browser checks reproduce the
whole-method histories in 2D/3D on both engines/stacks. Diagnostic cleanup explicitly
finishes unfinished releases afterwards; it is evidence hygiene, not a public API
workaround. The pane/renderer early latches predate this change set. R125's parent
inventory is improved, but its claim of complete retry ownership does not extend
through these nested public close APIs.

**Fix direction:** separate logical terminal state from physical completion at
pane and renderer levels. Retain exact unfinished hook/model/buffer actions through
ordinary errors and cancellation. Repeated close must resume those actions without
reopening the object or repeating successful releases. Test standalone renderer,
standalone pane and GUI compositions, including partial hook restoration and
caller-retained Figure weak references.

### R131 — P3: extend the reference model beyond selected logical histories

Source: [EffectiveWriteOracle](../alg_graphs/tests/viewport.test.cjs#L1247).

The independent oracle is useful and valid for its selected request/effect/
cancellation scripts. It is not a complete physical/render lifecycle model. Its
effect transition ignores canceled entries; existing scripts do not follow a
cancellation with an old physical side effect and newer publication. It also does
not model frozen owned-input payloads, separate per-view projection completion or
nested child cleanup inventories. These are coverage limits, not proof that the
current oracle gives incorrect answers for its existing cases.

Add a bounded deterministic transition generator over explicitly supported phase
boundaries and fault contracts. Distinguish physical model value, accepted intent,
confirmed history and per-view rendered value; distinguish terminal from fully
released resources. Include intermediate-state assertions and successful repair,
not only error identity or eventual pending-count zero. Keep a small real-browser
witness set for each protocol boundary, rather than multiplying equivalent slow
histories. This is a lower-priority test-architecture improvement, not a fourth
production defect.

## Comparison with the ordered plan

| Step | Implemented and verified | Remaining qualification |
| --- | --- | --- |
| R124 registration phases | Preparing/active/retired phases; whole-snapshot retirement before release; exact rollback ownership | No new defect found in these changed paths |
| R125 full GUI cleanup inventory | Discovery, controls, models, layout and renderer actions enrolled before effects; repaired methods resolved on retry | R130: nested child close is not resumable through all failures |
| R126 effective-write history | Confirmed order independent of accepted order; nested frame inspection and independent scripted oracle | R128: late physical write after supersession lacks repair; R131 extends state coverage |
| R127 confirmation policy | Explicit conservative cancellation; failed native inspection and captured-token guards | R129: owned caller reads remain outside the coherent acceptance boundary |

The implementation order, separate checkpoints, dual-stack notebook/browser
verification and unchanged compatibility floor match the plan. These findings
qualify the completion claims; they do not erase the verified targeted fixes.

## Hacks, regressions and maintainability

No forced clicks, new skip/xfail, widened error filters, weakened CI gate, source
import-path workaround or dependency change was found in the delta. Registration
phases and strong identity keepers are justified by exact ownership/reentry needs;
the pending journal's retained identities avoid object-id reuse. Test provider
patches are explicit and restored, rather than silent production fallbacks.

The private Panel/Bokeh/Plotly integrations remain deliberate compatibility debt.
Additional per-view tokens, frames, leases and repair ownership increase the cost
of reasoning. Another isolated guard is less desirable than a documented small
transaction protocol that can explain both native and owned input and their
physical effects. Neither these findings nor the tests establish an upstream
Plotly or HoloViews bug. R130 exposes our own retry contract across wrapped layers.

No color-map/graph-array update hot loop changed in this series. Registration and
cleanup scans occur outside the main display-update path. No fresh representative
p95, retained-heap or physical GPU measurement was made in this review, so unchanged
hot loops alone are not a performance qualification.

## Fresh review verification

Current stack: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum stack: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both use Bokeh 3.10.2.

| Fresh check | Result |
| --- | --- |
| Shipped JavaScript suites | 600 passed |
| Cleanup Python regressions | 145 passed per stack |
| Notebook/template source checks | 59 passed per stack |
| Executed companion/lifecycle/signal notebooks | Three per stack |
| Native diagnostic histories | 20 per engine/stack; 80 executions total |
| Native diagnostic classification | 48 counterexample observations, 32 passing controls |
| Browser diagnostic lifecycle | 80 contexts closed, no unexpected frontend errors; eight servers acknowledged zero connections |
| Whole-method kernel cleanup probes | Eight histories: six counterexamples, two controls |
| Native per-hook setter kernel probes | Twelve histories: eight counterexamples, four controls |
| Unshipped JavaScript expected-state probes | Six failing assertions and six passing controls on both bff381d and bf69aed |

Repeated histories across engines/stacks are not distinct bugs. Diagnostic scripts
assert the observed counterexample state; their successful process exits must not
be described as passing correct-behavior regressions. The independent JavaScript
probes assert desired behavior and intentionally fail. Shipped suites are unchanged.

Ignored evidence is under build/quality/review-r124-r127-* and executed copies under
build/executed/review-r124-r127. The three executed notebooks are
viewer_r124_r127_remediation, viewer_step6_lifecycle and viewer_step3_signals.
Generated diagnostics, logs and notebook outputs are not committed. The main
checkout's unrelated work is untouched; this review changes documentation only.

## Rating and improvement priorities

Same seven equally weighted engineering criteria: **30.2 / 7 = 4.31**, rounded to
**4.3/5**. This is above the preceding independent 4.2 assessment and below the
implementation's 4.4 self-assessment because adjacent recovery contracts remain
incomplete. It is an engineering judgment, not certification.

| Criterion | Stars / 5 | Basis |
| --- | --- | --- |
| Correctness | 4.6 | Broad working behavior; two reproducible viewport transaction gaps |
| Ownership/recovery | 4.5 | Better parent inventory and callback phases; nested child release still incomplete |
| Performance architecture | 4.0 | Hot paths preserved; representative latency/heap budgets outstanding |
| Maintainability | 3.9 | Explicit contracts help; private integration and overlapping state machines remain costly |
| Test effectiveness | 4.6 | Dual-stack native evidence and useful oracle; missing physical/reentry compositions |
| Dependency compatibility | 4.5 | Both pinned endpoints pass compatibility jobs; broader versions/platforms unqualified |
| Release confidence | 4.1 | Hosted follow-up and strong local checks; platform/AT/GPU/performance/license gates remain |

First close R128–R130 with baseline-failing expected-state regressions, matched
native witnesses and documented provider contracts. Then implement R131's bounded
phase model and consolidate duplicated native/owned transaction reasoning without
relaxing failure visibility. These changes should improve correctness, recovery
and maintainability together, rather than only increasing test counts.

For 4.5+, complete hosted acceptance for each final source revision, prove private
adapters removable through supported upstream lifecycle/publication hooks, and
qualify advertised dependency combinations or narrow them. Finish native platform
keyboard/focus, spoken screen-reader and physical GPU checks. Establish matched
representative 2D/3D p95 and retained-heap budgets with explicit release thresholds.
The existing license decision remains the author's responsibility.
