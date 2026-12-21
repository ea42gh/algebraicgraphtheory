# Independent review of R136–R138

Reviewed runtime `7b6ec9269d0eef256b23e6906f3287516c5a4530`, against
baseline `3c711ca`, prior independent review `7a3f50a`, and the
[R136–R138 plan](viewer-r136-r138-plan.md). Review date: 2026-12-21.
Production code and shipped tests were not modified during this review.

**Assessment: 4.6/5.** No new runtime correctness, ownership or recovery defect
was reproduced within the documented synchronous cleanup and finite camera
inspection contracts. The changes address all three preceding findings. Two
non-blocking test/documentation findings remain below. They are not evidence
that the new camera or cleanup behavior fails.

## Findings

### R139 — P3: native post-round-trip assertions cover only part of the camera

Location: `tests/browser/test_controls.py:4216–4221`,
`test_r136_camera_fields_keep_receipt_order_through_inspection`.

The test checks the newest eye coordinate and the disjoint center coordinate
immediately after the queue drains. After an independent caller/server round
trip it checks only `eye.x`. A later accidental center reset could therefore
escape this regression. Projection and revision fields also have no explicit
assertion in these newly added native receipt histories. The queue accepts
these scalar fields, so the public guarantee is wider than this native witness.
The host reference does independently compare entire render traces; this
finding concerns the final native stability boundary rather than its oracle.

Fresh review-only native probes on both stacks and engines passed with two
nested receipts, overlapping center/projection/revision values, an older
disjoint center contribution, and an independent caller round trip. Eye,
center, projection, revision and the normalized native up vector remained
unchanged. Thus this is a preventive regression-coverage improvement, with
no reproduced functional failure.

Recommended change: promote a small representative multi-field history into
the shipped browser suite and compare the relevant full camera plus revision
before/after the independent round trip. Keep the existing controls and strict
error/shutdown gates; avoid multiplying every existing test dimension.
Account for native Plotly camera orthonormalization instead of comparing the
rendered up vector directly with a raw submitted scalar.

### R140 — P3: the repository's top-level agent handoff is stale

Location: `AGENTS.md:3–11`. This pre-existing documentation issue was not introduced
by R136–R138.

The section headed “Current handoff (2026-12-16)” still directs a contributor to
an older six-step review, reports 1,372 Python/36 JavaScript tests, and describes
hosted CI quota as open. Current HEAD has 2,520 Python/934 JavaScript tests,
working hosted CI and substantially later ownership/compatibility contracts.
README points to the latest plan, but the repository's contributor entry point
presents contradictory status and can send a new maintainer to obsolete work.
The user's current project instructions remain authoritative.

Recommended change: replace the mutable handoff summary with a short pointer
to an authoritative current status document; explicitly label historical
counts and blockers as historical. Do not duplicate changing counts across
another handoff and several review documents. Preserve the actual project
working rules and teaching conventions.

## Plan comparison

| Step | Review conclusion |
| --- | --- |
| R136, `8d7f006` | Implemented. Receipt ordering starts before payload inspection; detached scalar fields merge by per-field receipt, preserving newer overlap and older disjoint input. Existing generic/render/axis barriers and consecutive same-source token rejection remain. Native witnesses pass; R139 would strengthen the shipped final stability assertion. |
| R137, `d3be63d` | Implemented. Public GUI/renderer/pane close and mount disposal share a synchronous pass. Callback journals alone opt in. Deferred results propagate through mount, pane and accessible layout ownership; failures remain pending for a later public retry. |
| R138, `7b6ec92` | Implemented. Independent accepted-camera/render references and exact physical callback counts cover the documented finite histories. Both desired-state baseline failures and passing controls are retained; actual rendering and cleanup are checked separately from journal/terminal flags. |
| Ordered delivery | Commit order, companion notebook, per-step minimum/current validation and canonical push checkpoints are recorded in the results. This review rechecked the final source rather than treating intermediate hosted runs as final acceptance. |
| Final acceptance | Both compatibility jobs and JavaScript job pass for the exact final SHA. The four complete hosted browser jobs remain running at the recorded check; targeted fresh dual-stack/browser checks pass locally. |

No dependency floor, workflow gate, frontend/backend error predicate, timeout,
original assertion or public close return value was relaxed by these fixes.
The plan deliberately promises finite scalar-camera reentry through payload
and scheduling inspection, not arbitrary mutation of hidden native promise
graphs. Ordinary generic/render/axis barriers retain their prior contract.
Callback attempt scoping does not silently expand into a once-per-pass policy
for every other provider or journal.

## Design and hack audit

- **Receipt ordering:** `viewport.js:534–566,650–661` captures an order before
  `Object.entries` can invoke user/provider getters. Reentered work can change
  the pending segment; recapture preserves the original receipt, and per-key
  stamps prevent the older outer submission from overwriting a newer field.
  The validated camera payload is detached once, avoiding a second getter read
  that could produce different accepted values. Other payload paths preserve
  their prior behavior.
- **Queue costs:** at most 11 receipt entries belong to a scalar-camera segment.
  Coalescing returns that segment's existing result promise. Metadata is dropped
  on job start and disposal. This is bounded per segment, not a claim of a
  globally bounded queue when callers insert noncommuting generic barriers.
  No graph-sized color conversion, trace rebuild or deep numeric-buffer copy
  was added to this path. No new latency or heap improvement is inferred from
  the correctness tests.
- **Shared cleanup state:** `lifecycle.py:71–95,158–194` uses a short-lived
  `ContextVar` pass, not a persistent viewer registry. Entry objects are retained
  during the pass so identity reuse cannot suppress a different resource.
  The outer finally marks the pass inactive, clears its references and resets
  the token, including exceptional/cancellation exits. A delayed copied or
  task-inherited context therefore starts a new pass rather than retaining a
  live attempt scope.
- **Physical ownership:** `lifecycle.py:283–388` preserves the exact callback
  entry and root when an attempted release is deferred. Pane `_cleanup`,
  `_LifecycleRow._cleanup` and the accessible row propagate that result.
  Parent journals cannot acknowledge a skipped release simply because no new
  exception was raised. Independent callbacks continue, original exception
  identities survive, and after-effect removal is detected without replaying
  the physical setter.
- **Compatibility surface:** the private Panel/Bokeh/Plotly adapters remain
  maintenance debt, catalogued in [compatibility](viewer-compatibility.md).
  R136–R138 add no production-wide class monkey patch and no version-sniffed
  private fallback. Owned-instance interception and exact foreign-owner
  preservation remain important constraints. These fixes repair local ordering
  and ownership contracts; they establish no new upstream Plotly or HoloViews
  bug. Native up-vector orthonormalization is expected camera behavior.
- **Tests:** fixture-level class setter interception is scoped by
  `pytest.MonkeyPatch.context()` and targets an exact document/callback. This is
  fault injection, not a shipped runtime override. The independent references
  track accepted/rendered values and physical effects instead of reading the
  implementation's stamp map or accepting terminal flags as cleanup proof.
  Full intermediate traces prevent a later healthy update from masking a lost
  earlier update. The finite grammars are not exhaustive formal verification.
- **Notebook and packaging:** the new notebook uses installed imports, explicit
  ordered positions, separate kernel publication/native interaction claims and
  cleared source outputs. The kernel publication cell deliberately owns its
  relayout path with `link_figure=False`; it does not claim to exercise the
  browser merely by assigning Python state. All 34 installed Python/JavaScript
  asset hashes match the reviewed worktree in both local endpoints.

## Fresh review evidence

Local current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Local minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both use Bokeh 3.10.2. These are reproducible pinned Linux endpoints, not proof
of every combination admitted by the dependency ranges.

| Fresh check | Result |
| --- | --- |
| Shipped JavaScript | 934 passed, zero skipped/failed |
| Cleanup Python suite | 488 passed per stack |
| Notebook/template source inventory | 62 checked per stack |
| Executed companion, lifecycle and signal notebooks | All three per stack |
| Shipped R136 camera and R137 callback native tests | 32 per engine/stack, 128 successful executions |
| Additional two-level multi-field VM probe | 12 passing cases across payload/promise/scheduled inspection and seeded/control histories |
| One-shot provider recovery probe | Four ownership surfaces × ordinary/cancellation error, eight passing cases per stack |
| Actual asyncio task inheriting the pass before outer exit | Delayed fresh scope, cleared old references and permitted later retry pass on both stacks |
| Additional multi-field native stability witnesses | Three inspection boundaries per engine/stack, 12 successful executions |
| Installed code integrity | All 34 Python/JavaScript files match per stack |

The native review probes retain the shipped frontend-error collector, backend
log checks and acknowledged zero-connection server shutdown. They verify actual
`_scene.getCamera()` geometry after an independent caller round trip and close
the plot. Their first draft incorrectly expected a raw submitted `up.z` of one
to survive native orthonormalization. The corrected diagnostic checks a unit up
vector orthogonal to eye-minus-center, the intended projection/revision/position,
and exact full native state stability. No shipped assertion was changed.

The one-shot fault becomes healthy immediately after its first before-effect
exception. The first public close still costs exactly one physical attempt and
retains the callback/error; the next public close removes it once, and the third
is inert. An inherited asyncio task created during the first pass executes its
retry only after that scope has exited. These are additional checks of the
stated contracts, not new shipped conformance inventory.

Prior baseline evidence was inspected rather than reclassified as success:
49 camera-reference cases gave 12 desired-state failures/37 controls on the
pre-R136 runtime; 64 callback histories gave 32 failures/32 controls on the exact
pre-R137 modules. The corrected implementation passes those assertions.
Ignored evidence is under `build/quality/review-r136-r138-*` and container
`build/executed/review-r136-r138-*`; generated outputs are not committed.

## Hosted follow-up

Run [50846295254](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50846295254)
builds exact SHA `7b6ec9269d0eef256b23e6906f3287516c5a4530`.
At the recorded check on 2026-12-21 at 11:47 Eastern (16:47 UTC), both compatibility jobs and the JavaScript
job succeeded. Each compatibility log records 2,520 Python passes and successful
editable/isolated-wheel imports, assets, 2D/3D model creation and cleanup; notebook
execution completed as part of those successful jobs. All four full browser jobs
are still in progress. No failure is currently reported; the final matrix is
not yet all green. Superseded/baseline successes do not qualify this final source.

This documentation review is kept local while that run is active. Pushing the
same branch would trigger the workflow's concurrency cancellation and discard
the very follow-up evidence being checked.

## Rating and how to improve it

The same seven equally weighted engineering criteria total **32.0 / 7 = 4.57**,
rounded to **4.6/5**. The review supports the implementation's rating rather than
automatically raising it for more tests or documentation. This is a judgment,
not a certification, benchmark score or release approval.

| Criterion | / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.9 | Receipt merging and barrier behavior survive independent frame histories and deeper native witnesses; supported boundaries are explicit. |
| Ownership/recovery | 4.9 | One physical callback attempt per enclosing pass, exact pending ownership, independent failures and repaired retry are verified. |
| Performance architecture | 4.0 | Small per-segment metadata and preserved coalescing; representative p95, retained-heap and physical GPU release budgets remain unqualified. |
| Maintainability | 4.2 | Explicit shared scope and localized ownership protocol; substantial private framework integration and stale handoff documentation remain. |
| Test effectiveness | 4.8 | Baseline sensitivity, independent references and both native engines/stacks; R139 is a small shipped witness gap. |
| Dependency compatibility | 4.7 | Both exact pinned endpoints pass hosted compatibility; wider dependency combinations and native platform behavior are not qualified. |
| Release confidence | 4.5 | Fresh targeted acceptance is strong; four complete hosted browser jobs and existing external release gates remain open. |

Prioritize measurable release confidence over adding another broad rewrite:

1. Finish the exact-SHA hosted browser matrix and retain each job's full
   inventory, strict shutdown acknowledgement and artifacts; investigate any
   failure without loosening gates.
2. Address R139 with a small shipped full-camera stability witness; address R140
   by making the contributor entry point direct maintainers to one current
   status source. No production redesign is needed for either finding.
3. Establish matched representative 2D/3D update p50/p95 and retained-heap/GPU
   budgets, including repeated mount/update/close. Set acceptance thresholds
   before optimizing and retain exact graph sizes, hardware and versions.
4. Reduce the private compatibility surface using supported upstream hooks as
   they become available. Keep each remaining hook's ownership, upstream
   reason, regression witness and removal criterion in one inventory. Qualify
   the intended dependency combinations or narrow the advertised support.
5. Complete native Windows/macOS keyboard/focus, spoken screen-reader and
   physical GPU lifecycle checks. The license remains the author's decision.
   Successful Linux headless rendering and axe checks do not close those gates.

There is no newly reproduced runtime blocker justifying another speculative
queue/cleanup patch. Advancing toward 4.8–5.0 requires these concrete portability,
performance, compatibility and release results, not increasingly exotic private
getter scenarios outside the stated contract.
