# Independent review of R120–R123

Reviewed revision: **10f3de20a82669fd22acf3bd0697b7e18ebcab0c**, 2026-12-20.
Comparison baseline: d62294e; [ordered plan](viewer-r120-r123-plan.md) and
[implementation results/self-assessment](viewer-r120-r123-results.md).

**Assessment: 4.2/5.** Three reproducible medium-priority defects remain, plus one
lower-priority recovery-policy/testing gap. The original fixes improve ownership
and publication substantially. This review found no unexplained normal-workflow
regression, CI bypass or newly introduced global production monkeypatch. The
findings below concern specific failure/configuration histories; they are not a
claim that ordinary native Param registration or Bokeh setters routinely fail.

## Hosted follow-up

[Run 50647250475](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50647250475)
completed **all seven jobs successfully at the reviewed revision**:

| Hosted check | Result |
| --- | --- |
| Minimum/current compatibility | 2,146 Python tests per stack |
| Notebook/template source checks | 58 per stack |
| Complete notebook execution | 57 per stack |
| Fresh editable/isolated-wheel smoke | Both stacks passed |
| Minimum/current Chromium | 705 cases per job |
| Minimum/current WebKit | 705 cases per job |
| Node 22 shipped JavaScript | 529 cases passed |

The workflow, dependency constraints and root dependency bounds did not change
in R120–R123. This closes the previously pending hosted acceptance gate for those
commits. It does not qualify all allowed versions, Windows/macOS, spoken assistive
technology, physical GPU disposal or representative latency/heap budgets.

## Findings

### R124 — P2: failed rollback retains an active callback while the owner is open

Source: [guard](../alg_graphs/alg_graphs/subscriptions.py#L93) and
[acquisition rollback](../alg_graphs/alg_graphs/subscriptions.py#L134).

If native registration installs the prepared watcher and raises, then its exact
unwatch also fails, the ledger correctly retains the handle and reports both
errors. However, the guard checks only owner lifetime/projection, not whether this
registration failed or was retired. The callback remains callable while the GUI
is open and `_watchers_installed` is false.

Extend the [existing failed-rollback test](../alg_graphs/tests/test_cleanup_retries.py#L524):
before closing the GUI, edit the captured source. The review used
`source.value = '#123456'`. Both stacks produce:

- installed=false, one pending release and one owned disconnector;
- renderer node color changes from rgb(173,216,230) to #123456;
- real 2D/3D browser traces change to the equivalent rgb(18,52,86);
- caller callbacks survive, and repaired public close subsequently drains ownership.

Before-effect registration failure and successful rollback controls remain inert.
The current test checks preservation and eventual drain after close, leaving this
open-owner interval untested. The reconnection probe uses the same private
installation transaction exercised by R120 tests and construction; it is not a
claim that the viewer exposes a public reconnect API.

**Fix direction:** give each registration a phase/liveness token. Retire it before
rollback or release can call a provider, and keep failed physical release owned
without continuing logical delivery. Define when staged callbacks become active,
including synchronous delivery during acquisition. Do not treat a pending release
as permission to keep dispatching. Test source edits before repair, after repair
but before retry, during clear, and after successful reinstallation.

This is a residual R120/R123 ownership gap, not a new happy-path regression. The
pre-R120 code had less ownership information for the same failed acquisition.

### R125 — P2: public close can latch closed before the remaining inventory exists

Source: [terminal/retry branch](../alg_graphs/alg_graphs/graphvisualization_gui.py#L2945),
[component discovery](../alg_graphs/alg_graphs/graphvisualization_gui.py#L2959) and
[widget disabling](../alg_graphs/alg_graphs/graphvisualization_gui.py#L2969).

R121 correctly enrolls the complete slider-root inventory. The outer GUI close
still runs fallible discovery and widget mutation directly, after setting
`_closed=True` and completing its first three retained releases. If either raw
operation raises, later graph/model cleanup was never queued. Repaired repeated
close only retries an empty journal and returns.

This also reproduces without replacing a provider. Mount the GUI, retain its
renderer/pane/layout, then use ordinary Param metadata on an exposed control:

```python
widget = next(w for w in gui.controls.select(pn.widgets.Widget)
              if w.label == 'Node size')
previous = widget.param.disabled.constant
widget.param.disabled.constant = True
try:
    gui.close()  # TypeError: Constant parameter 'disabled' cannot be modified
finally:
    widget.param.disabled.constant = previous
gui.close()
gui.close()
```

On both stacks the observed state remains closed=true, renderer.closed=false,
one pane model, one layout model and zero pending retries. In Chromium and WebKit
on both stacks, the graph is still visible after those repeated public closes.
The unchanged-metadata controls remove it normally. Temporary ordinary/cancellation
failures in native component discovery produce the same result before or after
calling the original discovery implementation.

**Fix direction:** build/retain a complete GUI teardown plan, or explicit retryable
stages for inventory discovery and all later work, before terminal commitment can
strand them. Treat disabling as an independent stage so a locked widget cannot
prevent model/renderer cleanup. Preserve references to unfinished owners and
allow public close to resume. Add discovery and constant/readonly-widget controls
to the public-close tests. A blanket catch followed by dropping references would
hide the incomplete cleanup rather than repair it.

These raw operations predate R121; the three-line GUI change did not introduce
them. The slider cancellation correction is valid, but the broader complete-close
claim still needs this qualification. The lifecycle document excludes arbitrary
third-party teardown failures; this finding includes an ordinary, reversible Param
configuration and a public retry that cannot make progress after it is repaired.

### R126 — P2: newer accepted input can erase an earlier effective publication

Source: [sequence-gated commit](../alg_graphs/alg_graphs/viewport.js#L95) and
[retirement from the committed snapshot](../alg_graphs/alg_graphs/viewport.js#L108).

In one root, an outer viewport write takes effect, then synchronously submits a
newer native publication before outer confirmation. If the newer setter fails
before its effect, the outer frame's sequence is stale. `commitPublication`
therefore discards its contribution to the last effective write as well as to
accepted intent. Retirement restores the older snapshot, losing the intervening
effective value.

| Transition | Model | Accepted intent | Committed snapshot |
| --- | --- | --- | --- |
| Baseline | [1,3] | [1,3] | [1,3] |
| Outer write takes effect | [7,9] | [7,9] | [1,3] |
| Nested [11,13] fails before effect | [7,9] | [11,13] | [1,3] |
| Outer confirmation rejects stale sequence | [7,9] | [11,13] | [1,3] |
| Retirement | [1,3] | [1,3] | [1,3] |

Discarding unpublished [11,13] should retain the effective [7,9], without promoting
that older frame to the latest accepted intent. Shared-root controls retain [7,9]
because another root observes and confirms the write. A last-effective snapshot
must not depend on that incidental observer. Newer effective/healthy write
controls retain [11,13]. Both caught and propagated nested errors reproduce the
single-root gap in the shipped-JS fixture.

Real browser probes on both engines/stacks reproduce the model/history outcome
using Plotly relayout, a native Bokeh descriptor and controlled synchronous calls
to the actual view's native publisher and retirement helper. This is a protocol
boundary probe, not a claim of reproduction by ordinary pointer gestures alone.
The retired source view is not counted as a surviving display.

**Fix direction:** separate accepted-intent order from effective-write history.
Keep enough sequenced publication information to acknowledge an older effective
write without overwriting a newer pending intent or a later effective commit.
Model nested before/after effects, caught/propagated failures, one/shared roots,
retirement, supersession and retry as transitions, not just a final expected range.

The baseline also fails this history: it falsely commits the failed newer [11,13].
R122 fixes the shared-root case and changes the single-root failure to restoring
[1,3]. This is not a regression from an otherwise correct baseline; it is an
unresolved overlap contract with a changed retirement outcome.

### R127 — P3: effect-inspection failure needs an explicit recovery policy

Source: [effect inspection](../alg_graphs/alg_graphs/viewport.js#L99),
[unconditional frame retirement](../alg_graphs/alg_graphs/viewport.js#L194) and
[the current getter-fault test](../alg_graphs/tests/viewport.test.cjs#L1237).

After an effective single-root [7,9] write, make the confirmation getter throw
once. The error is correctly reported, including the original setter error when
present. However, the frame is removed, committed remains [1,3], and later
retirement restores [1,3] even after the provider is repaired. Shared-root controls
retain [7,9], having received independent confirmation. Both setter-success and
after-effect setter-error histories were observed in both browsers/stacks.

This is **a policy/coverage gap, not a separately proven wrong choice of recovery**.
Cancelling unconfirmed input can be a valid conservative policy. Retaining a frame
for later confirmation can also be a valid policy if that is the intended
last-effective-write contract. The plan/results do not resolve this distinction;
the existing test supplies newer [11,13] input, proving supersession rather than
repair of the indeterminate write.

Choose and document the supported policy and expose/retain the corresponding
unfinished state if necessary. Test repair without newer input, retirement before
repair, a second confirmation failure and newer supersession. Preserve exact error
identities and release transient setting leases/echo frames under either policy.
Do not simply label a failed read successful or indefinitely retain every frame.

## Comparison with the plan

| Step | Implemented and verified | Remaining qualification |
| --- | --- | --- |
| R120 | Prepared exact guard/release, unreturned native handle discovery, caller preservation and rollback ownership | R124: retained failed acquisition is still logically active while owner is open |
| R121 | All four slider stages enrolled before effects, cancellation-aware independent cleanup and multi-root retry | R125: outer public GUI close still has unjournaled fallible stages |
| R122 | Before/after write reconciliation, sequence checks around getters, stale echo protection and exact error reporting | R126: accepted intent and effective history are conflated; R127: indeterminate confirmation policy |
| R123 | New acquisitions rejected during clear; generation invalidates in-flight effects; terminal/joined release controls pass | No separate new defect found in that mechanism; R124 still affects retained callback delivery |

The promised per-step commits, native notebook/browser checks, cleared notebook
and fresh package qualification are present. Hosted acceptance has now completed.
The broad atomicity/recovery claims exceed the transition combinations currently
covered; the table separates implementation completion from the remaining gaps.

## Hacks, regressions and maintainability

No new arbitrary sleeps, forced clicks, widened browser error filters, skip/xfail
escape, source-path import hack, dependency-floor change or CI weakening was found
in the delta. Native fault injection is test/notebook instrumentation restored in
finally blocks. Production uses explicit BaseException aggregation at designated
rollback/close boundaries and reports collected failures rather than swallowing
them. The new shared publication marker is viewer-owned transient protocol state,
not an upstream Panel override or evidence of a new upstream bug.

Prepared callback identity, traceable weak Bokeh dispatch wrappers and exact Param
watchers are defensible ownership mechanisms. They preserve foreign handlers
without broad before/after set differences. Release generation is a reasonable
synchronous invalidation mechanism. The new cleanup enrollment API is preferable
to enrolling stages as they execute.

The remaining maintainability concern is distributed phase state: callback
keepers/disconnectors/generations, GUI terminal flags and several nested journals,
plus accepted/published/committed/retained viewport state and per-view/shared
frames. These states lack one independently checked transition model. Additional
one-off guards will make the protocol harder to audit. R124–R127 should tighten
phase and transaction contracts rather than add unrelated fallback branches.
Private Panel/Bokeh hooks remain a compatibility cost; passing pinned endpoints
does not make those hooks public or eliminate their need. These findings are
application ownership/state-policy issues, not demonstrated Plotly or HoloViews
bugs. A package move or dependency upgrade alone is not their fix.

The delta adds callback identity scans on acquisition release/rollback, not to
colormap sampling or signal-array update loops. Viewport publication adds detached
snapshots and equality checks; healthy structural tests remain green. No new
representative latency, retained-heap or physical GPU budget was measured in this
review, so the performance score is unchanged. Full hosted browser jobs take
roughly 32–45 minutes. Keep real integration boundaries while using stronger pure
protocol tests to avoid multiplying equivalent expensive histories.

## Fresh review evidence

Production source and shipped tests were unchanged during this review.
Both pinned containers used the same installed package/source as the reviewed
revision; no sys.path modification or dependency change was used.

| Fresh local review check | Current | Minimum |
| --- | --- | --- |
| Existing cleanup regression suite | 114 passed | 114 passed |
| Notebook/template source checks | 58 passed | 58 passed |
| R120–R123, lifecycle and signal notebooks | 3 executed | 3 executed |
| Python diagnostic histories | 9 observed | 9 observed |
| Chromium diagnostic histories | 22 completed | 22 completed |
| WebKit diagnostic histories | 22 completed | 22 completed |
| Owned diagnostic server shutdowns | 4, zero connections | 4, zero connections |

All 529 shipped JavaScript cases pass locally. The independent nested-publication
experiment has two failing assertions and ten passing controls; two additional
inspection histories are policy observations, not extra correctness defects.
On the old viewport source the nested experiment has four failing checks and
eight controls, supporting the regression classification above.

Across the Python probes, twelve counterexample observations and six controls
were recorded. Across the native browser probes, there are 28 counterexample
observations, 44 controls and 16 inspection-policy observations (88 histories).
Repeated reproductions across dimensions/engines/stacks are observations, not
28 distinct bugs. All repaired diagnostic contexts close and pass strict frontend
and backend shutdown checks. A first diagnostic harness attempt had an incorrect
session callback capture and an over-specific hex color check; those harness
errors were corrected before the reported successful runs. No production error
filter was changed. Diagnostic-only forced disposal after recording the failed
public-close retry is cleanup hygiene, not a supported workaround for R125.

Raw logs, browser state packets, executable probes and executed notebooks remain
ignored in build/quality and build/executed. The new unshipped diagnostic assertions
are not represented as passing shipped regressions. The hosted full-suite results
at the top remain distinct from these fresh targeted observations.

## Rating and how to improve

Same seven equally weighted criteria: **29.5 / 7 = 4.21**, rounded to **4.2/5**.
This is below the implementation's 4.3 self-assessment. Good hosted compatibility
and original-case recovery are offset by the newly demonstrated gaps. It is an
engineering review score, not a standard or certification.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.5 | Original cases pass; nested failed publication can still lose effective viewport history |
| Ownership/recovery | 4.3 | Exact ownership/enrollment improved; open-owner callback retirement and complete public close remain incomplete |
| Performance architecture | 4.0 | Hot paths remain structured; no fresh representative p95/heap/GPU qualification |
| Maintainability | 3.7 | Intentional mechanisms, but distributed phase state and private integration remain complex |
| Test effectiveness | 4.5 | Strong native/error/shutdown gates; delivery and overlapping-failure transitions still escape |
| Dependency compatibility | 4.5 | All seven hosted jobs green on both pinned endpoints, including fresh packaging |
| Release confidence | 4.0 | Full hosted acceptance completed; target desktop, spoken AT, physical GPU and author release/license gates remain |

First address R124–R127 with explicit registration phases, a resumable complete
GUI cleanup inventory, distinct effective-write history and a documented
indeterminate-confirmation policy. Build a small independent reference model for
register/effect/error/deliver/retire/repair and accept/write/confirm/supersede/close
transitions; check intermediate ownership and model state as well as final values.
Retain focused native regressions at every external boundary. This supports a
credible move toward 4.4 without claiming hypothetical failures are normal usage.

For 4.5+, define upstream lifecycle/publication/cancellation contracts and prove
private adapters removable against those same histories. Broaden qualification
or bound published support to tested combinations. Complete Windows/macOS native
keyboard/focus, spoken screen-reader and physical GPU checks. Set matched
representative 2D/3D p95 and retained-heap budgets, including shared roots/prewarm,
and make explicit release decisions about regressions. Increasing test counts or
adding more provider-specific guards alone will not establish five-star readiness.
