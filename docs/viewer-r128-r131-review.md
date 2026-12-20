# Independent R128–R131 review

Reviewed source: `effc844259c8019c55abd920bdd0e65cb0e10e48` on
`codex/viewer-colormap-pipeline`, against runtime baseline `bff381d` and the
[R128–R131 plan](viewer-r128-r131-plan.md). This review changes documentation
only. Production code, shipped tests, dependency bounds and workflows are intact.

## Findings

Three medium-priority conditional recovery gaps remain. None is demonstrated as
an ordinary keyboard, pointer or signal-refresh regression. The reproductions
use finite, synchronous provider reentry or temporary release failures, matching
the explicitly documented fault/recovery scope. Repeated cases across dependency
stacks and engines are evidence for the same findings, not additional bugs.

### R132 — P2: callback removal loses its exact ownership handle

`alg_graphs/alg_graphs/lifecycle.py:275–287`, especially the `roots.pop()` before
assigning `doc.session_destroyed_callbacks`; completion is then inferred by
`camera_pane.py:311–317` from the emptied registries and journals.

Mount a pane, renderer or GUI with a separately linked view. Make the exact
Document callback-set assignment fail before removing the owned callback. The
first public `close()` reports the original error. Restore the provider and call
`close()` twice: the parent journal drains and the pane reports completion, but
its session-destroy callback remains registered. A foreign callback is preserved.
The retry has the root but has lost the original `(doc, callback)` tuple, so
`discard()` sees no entry and acknowledges work it did not complete.

Both stacks reproduce ordinary errors and cancellation. Native 2D/3D mounted
witnesses reproduce the same outcome in Chromium and WebKit. After-effect failures
are negative controls: if removal happened before the error, no callback remains.
The callback uses a weak component reference; this is an orphan registration and
incorrect completion claim, not proof of an unreleased full graph or GPU context.
The pop-before-effect order predates R128; R130's new outer journal does not close
this remaining inner ownership gap.

Retain the exact callback obligation until removal succeeds or exact absence is
observed. Keep caller callbacks intact, preserve the first error, and include
registration rollback and reentrant acquisition in the ownership inventory.

### R133 — P2: scheduler inspection can overwrite a newer queued request

`alg_graphs/alg_graphs/viewport.js:535–547`, in the coalescing branch; compare the
new entry snapshot and token checks at lines 606–632.

Hold a native promise, enqueue owned range `[5, 6]`, then submit `[7, 9]`. During
inspection of `_plot_promise` or `_plot_scheduled`, synchronously submit the newer
owned range `[11, 13]`. That nested request correctly updates accepted/confirmed
state and coalesces into the pending segment. The stale outer call resumes and
overwrites that segment's payload and intent without checking ownership again.
When the barrier releases, the segment is rejected as stale. Nothing projects
the surviving newest request on this root.

After settling and an independent server/caller round trip, physical model,
accepted state and confirmed state all contain `[11, 13]`, publication is true,
and pending axes is zero, yet this plot still displays `[1, 3]`. In a three-root
view, the other two plots correctly display `[11, 13]`. Controls without successor
reentry display `[7, 9]` on every root.

This occurs in actual Chromium/WebKit Plotly views on both stacks, with controlled
accessors on the private provider fields. It is not an ordinary browser gesture
reproduction. Eight separate expected-behavior Node probes produce four failures
and four controls on both `effc844` and baseline `bff381d`; it is a remaining
contract gap rather than a newly introduced normal-workflow regression.

Recheck current intent and exact segment ownership after provider inspections and
before coalescing, canceling or replacing queued work. Preserve the newer request,
promise dependency ordering, camera merging and axis accounting. Extend the
coherent capture contract through the queue commit boundary.

### R134 — P2: two GUI teardown stages capture a failed provider permanently

`alg_graphs/alg_graphs/lifecycle.py:189–190`: `_GUIControlCleanup` captures the bound
`layout._mounts.dispose` and `layout._release_accessibility` methods. Other new
pane/renderer paths use `CleanupRetries.add_method()` to resolve repaired methods.

Temporarily replace either method with a failing wrapper before GUI `close()`.
The initial close reports its original exception. Restore the actual method and
repeat public close twice: the old wrapper is still invoked and the parent keeps
one pending cleanup plan. This persists for mounted/unmounted layouts,
before/after-effect errors, ordinary exceptions and cancellation. The plan retains
the discovered component tree even when the models are already gone.

Controls that repair the state of the same callable do drain successfully. The
gap specifically concerns replacing a failed provider, which the new dynamic
method protocol supports elsewhere. The raw captures predate this change set;
R130 improves nested pane disposal without making these GUI stages consistent.

Resolve the current owned methods on retry, while preserving acknowledgement of
successful releases and first-error reporting. Add whole-GUI recovery cases for
both methods. Rebinding private journal entries was diagnostic hygiene after
observation; it is not a supported user recovery workaround.

### R135 — P3: extend the bounded reference inventory to these boundaries

`alg_graphs/tests/test_cleanup_retries.py:1010–1080` tracks hooks, buffers and
models; `alg_graphs/tests/viewport.test.cjs:1426–1563` independently tracks physical,
accepted, confirmed and rendered state. These are useful, deliberately bounded
references. They do not inventory Document callback registration, scheduler
inspection/coalescing commit, or replacement of both GUI after-model providers.

The four release programs and seven retirement programs are not incorrect for
their stated grammar. Passing them cannot establish the broader release/capture
claims above. Extend the resource and transition grammar, retain intermediate
physical observations and negative controls, and prove expected-state assertions
fail on the reviewed source. This is a coverage/contract improvement, not a fourth
production defect or a claim of exhaustive model checking.

## Comparison with the plan

| Step | Implemented and supported by evidence | Remaining boundary |
| --- | --- | --- |
| R128 | Retired late-effect repair survives supersession, both retirement orders and before/after-effect repair failure | No new defect established in that targeted transition |
| R129 | One detached owned snapshot, pre-read sequence and paired payload/token protect model/snapshot inspection | R133: ownership is not checked again at scheduler/coalescing commit |
| R130 | Nested exact resource journals, terminal versus completed state, independent error aggregation and repaired public retries | R132 callback handle; R134 GUI provider replacement |
| R131 | Independent bounded physical/release references, native witnesses, completed-child and deferred reentrant acknowledgement | R135 expands resources and legal boundaries rather than multiplying existing parameter products |

All four steps are present in the planned order, with separate commits
`09a1d2d`, `90854ce`, `ea744b2`, `effc844`. The completed-child observer contract
remains asserted; the legacy R45 assertion was not relaxed. The additional
successor-before-retirement and deferred child completion corrections are justified
by concrete histories, not terminal flag resets.

## Hacks, compatibility and regression audit

No new global production monkeypatch, dependency-floor change, CI skip/xfail,
forced browser control, blanket exception suppression or error-allowlist change
was found in this change set. Core graph-array/color-map update loops are unchanged.
The readiness fixes await the same required mounted field, focus-visible and
outline predicates before retaining the original assertions. They do not replace
native keyboard traversal with scripted success. Final hosted browser qualification
must still be distinguished from those local checks.

`CleanupRetries._DEFERRED` and `_cleanup_complete` are explicit internal
completion protocols. Catching `BaseException` during owned teardown preserves
cancellation while attempting independent releases; errors are then raised. The
per-root journals retain resource identities until release acknowledgement.
Delegating buffer cleanup to a pane that owns `_cleanup_resources` prevents
conflicting duplicate release paths on the two qualified stacks.

Private Panel/Bokeh/view integration remains meaningful maintenance debt: native
promise/scheduled fields, model caches, Figure hooks and transient viewport frame
metadata must agree across Python and JavaScript. The new capability/completion
checks are internal protocols, not a promise of compatibility with every arbitrary
third-party pane. The three findings illustrate inconsistent ownership boundaries
within those protocols. They do not demonstrate an upstream Plotly or HoloViews
bug. Prefer supported upstream lifecycle/publication hooks when available and keep
adapter code isolated with conformance tests until then.

## Fresh review verification

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both use Bokeh 3.10.2; the floor remains Python 3.12 / Panel 1.11.

| Check | Result |
| --- | --- |
| Shipped JavaScript suites, Node 25.2.1 | 835 passed |
| Shipped cleanup Python suite | 316 passed per stack |
| Notebook/template source validation | 60 checked per stack |
| Executed companion/lifecycle/signal notebooks | Three per stack |
| Callback-release kernel diagnostics | 12 histories per stack: six counterexamples, six controls |
| GUI provider-repair kernel diagnostics | 24 histories per stack: 16 counterexamples, eight same-callable controls |
| Native diagnostic histories | 32 per engine/stack; 128 executions total |
| Native classification | 96 counterexample observations, 32 passing controls |
| Native lifecycle gates | 128 contexts closed; no unexpected frontend errors; eight servers acknowledged zero connections |
| Separate expected-behavior Node probes | Four failures, four passing controls on both reviewed and baseline source |

Diagnostics that assert the observed faulty outcome are evidence of a
counterexample, not passing correct-behavior regressions. Shipped tests remain
unchanged. The native cleanup witnesses cover 2D/3D; scheduler witnesses cover
single/shared 2D axes. Actual browser renders, kernel notebook execution and
synthetic Node assertions are separate evidence. Strict server/frontend gates
remain active. A diagnostic fixture initially used an unbound module-global name
in its own session callback; that fixture was corrected and both engine/stack
matrices rerun before the clean results above were counted.

Ignored evidence: `build/quality/review-r128-r131-*`, diagnostic scripts beginning
`review_r128_r131_`, and `build/executed/review-r128-r131`. No diagnostic or generated
notebook output is committed. Unrelated main-checkout work is untouched.

## Hosted follow-up

[Run 50694289331](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50694289331)
checks exactly `effc844`. Both compatibility jobs and camera-javascript have
succeeded. Completed compatibility logs confirm 2,348 Python tests per stack,
all notebook executions and fresh editable/isolated-wheel smoke; the JavaScript
job covers all 835 cases. The four browser jobs remain in progress at the review
checkpoint (2026-12-20, 18:52 Eastern / 23:52 UTC); this is not an all-green final-source hosted claim. Do not cancel the
run with a same-branch documentation push. Record its eventual browser outcome
separately, including any failures rather than substituting targeted reruns.

## Rating and improvement priorities

Same seven equally weighted criteria: **30.6 / 7 = 4.37**, rounded to **4.4/5**.
This is above the preceding independent 4.3 assessment and matches the rounded
implementation self-rating, with different evidence and explicit remaining gaps.
It is an engineering judgment, not release certification.

| Criterion | Stars / 5 | Basis |
| --- | --- | --- |
| Correctness | 4.6 | Targeted late-effect/capture fixes work; queue commit reentry remains |
| Ownership/recovery | 4.5 | Nested journals improve recovery; callback acknowledgement and GUI provider repair remain incomplete |
| Performance architecture | 4.0 | Existing hot paths preserved; representative p95/heap/GPU budgets unqualified |
| Maintainability | 4.0 | Shared completion/defer protocol helps; private adapters and overlapping state machines remain complex |
| Test effectiveness | 4.6 | Independent bounded references and dual-stack native evidence; missing resources/transition boundaries |
| Dependency compatibility | 4.6 | Both final-source hosted endpoint compatibility jobs succeed; broader combinations/platforms unqualified |
| Release confidence | 4.3 | Hosted compatibility and strong local checks; browser follow-up and external release gates outstanding |

First close R132–R134 with baseline-failing expected-state tests and native
controls, then expand R135's resource/transition model. Favor one consistent method
resolution/acknowledgement policy over more isolated wrappers. This should improve
correctness, recovery and maintainability together.

For 4.5+, complete the exact-source hosted browser matrix, qualify advertised
dependency combinations or narrow support, and reduce private integration through
supported upstream hooks. Establish matched representative 2D/3D latency and
retained-heap thresholds, then verify native Windows/macOS focus, spoken
screen-reader use and physical GPU lifecycle. No new performance benchmark or
hardware/assistive-technology qualification was performed in this review. The
remaining license decision belongs to the author.
