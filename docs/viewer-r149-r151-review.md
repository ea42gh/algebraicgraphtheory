# Independent review of R149–R151

Reviewed source: **2238567801e0f5584b28b5049ca7e1053c21dd2c**, including R149
85dbbdd and R150 98e9b05. Compare the [implementation plan](viewer-r149-r151-plan.md),
[implementation evidence](viewer-r149-r151-results.md) and
[deferred upstream/retirement register](viewer-upstream-retirement.md).
The review changes documentation only; production, tests, constraints, workflows
and source notebooks still match the recorded implementation manifest.

## Findings, in priority order

### R152 — P2: failed late registration removes caller notebook dispatch

In [subscriptions.py](../alg_graphs/alg_graphs/subscriptions.py), lines 103–113,
the current-stack watch_change registers its callback, releases every existing
root dispatcher, and only then asks Panel to wrap the rebuilt registry. If that
provider rejects registration before taking effect, the subscription acquisition
rollback removes the new owned handler, but does not restore the already-released
foreign dispatchers. The ledger reports no outstanding disconnector even though
the caller's live notebook behavior has changed.

Reproduction: mount one size-like Slider with a caller on_change callback and a
real Document/Comm. Before the failure, changing its value calls the notebook
push provider once. Inject a before-effect failure at the wrapping provider while
acquiring an owned subscription, repair the provider, then edit the existing
model again. Its caller body runs, but there are **zero notebook pushes**; the
original dispatcher has become a plain function. A successful subsequent
registration rebuilds dispatch, which confirms the lost wrapper is the cause.
The failure is reported correctly; caller preservation is the broken guarantee.

The equivalent legacy-path before-effect failure preserves dispatch on the
minimum stack. The existing mounted/decorator tests cover successful acquisition
and disconnect, not failure while rewrapping pre-existing caller callbacks.
This is a local adapter regression, not evidence that Panel's released lifetime
implementation itself is defective.

Remediation: make the late registration transaction preserve existing dispatch
until acquisition succeeds. Prefer incremental acquisition over releasing every
root. Retain enough exact ownership for before/mid/after-effect rollback, report
provider errors, and verify caller push behavior before and after repair. Cover
both exception and cancellation histories, live roots and caller observers.

### R153 — P2: exact disconnect misses a replacement dispatcher from another pane

In subscriptions.py, lines 116–127, the resolver recognizes only wrapper objects
in this pane's own upstream ledger. A second pane using the same model in the
same Document but a different Comm can replace the active callback with its own
dispatcher. That object is absent from the first pane's lookup. Disconnect then
returns successfully without removing the callback.

A minimal **same-document, different-Comm** probe leaves one registered callback
on the current stack, versus zero on the minimum stack. Direct watch_change
also delivers the callback after its returned disconnector has been called.
Through _Subscriptions, the retired guard prevents logical delivery, but physical
removal still fails and the ledger nevertheless becomes empty. Do not equate
these two delivery outcomes or claim an ordinary closed GUI continues rendering.
The same-document/shared-Comm control passes.

Cross-document sharing also exposes this behavior, but the
[lifecycle contract](viewer-lifecycle.md) explicitly excludes simultaneous
cross-document GUI mounts; that unsupported case is **not** counted as a public
API regression. This is a narrow adapter/composition boundary, not a failure of
the normal single-pane size controls. The new one/two-root regression tests use
one pane, so they cannot expose a dispatcher supplied by a second pane.

Remediation: preserve exact ownership when an upstream dispatcher is replaced by
another context, or reject an unsupported context combination before modifying
it and document the boundary. Do not unwrap arbitrary caller metadata or import
a private upstream callback class as a shortcut. Verify same/different Comm,
supported shared roots, direct disconnect, guarded subscriptions, partial cleanup
and retained caller callbacks.

A promising retirement investigation for R152/R153 is replacing the **two raw
Bokeh size sliders**, the only production consumers of _OwnedBokeh, with ordinary
Panel sliders. Verify throttling, public size behavior, caller observations,
keyboard/labels, update counts and cleanup on both stacks before choosing that
route. This could remove the adapter instead of adding another ownership layer.
It is an option to qualify, not a change made by this review.

### R154 — P2, open reliability investigation: camera timeout remains unlocalized

The implementation correctly preserves its earlier 99-pass/one-timeout run as
failed evidence. The test at
[test_controls.py](../tests/browser/test_controls.py), lines 573–587, now verifies
an actual radius-4 native seed and visible slider seed, sends the same two rapid
keys, and requires radius 4.2 before and after a style publication. Those stronger
checks and the public-Param projection repair are valid improvements.

This review exercised that unchanged sequence **16 fresh-page histories per
stack** in WebKit, eight starting from each dimension. All **32 histories passed**.
Observers recorded two native commit values, **4.1 then 4.2**, their source,
sequence and revision, plus native slider set/change and model value events.
No delay, timeout increase, forced backend value or replacement gesture was
introduced into the original test. These are exploratory repeated observations,
not 32 additional independently parametrized CI cases or a proof of absence of
a timing defect. All histories were retained; this was not retry-until-pass.

The original timeout was not reproduced, and the callback correction has no
established causal link to it. The failure assertion does not save the combined
native camera, model/slider value, accepted backend camera, current epoch, last
commit and command/relayout receipt history needed to distinguish a lost native
step, rejected stale revision, value echo or delayed camera application. CI
retains Playwright traces, but the earlier local validation invocation did not
retain that trace, and the current assertion gives only the failed predicate.

Remediation: attach those state/receipt snapshots on failure and retain local
traces. Then introduce deterministic held-provider/transport histories to test
only ordering hypotheses supported by the evidence. Keep the radius seed and
4.2 target. Do not mark the timeout fixed because later runs are green or blame
Panel/Plotly/WebKit without an isolated reproduction.

### R155 — P3: the matched retirement measurement has no committed rerun harness

The R150 measurement is carefully scoped and its arithmetic is consistent. It
compares the old recursive-copy preparation with supported extraction using the
same graph, arrays and layout; it does not claim whole-viewer/browser latency or
retained GPU-memory gains. The results explicitly retain both dependency labels.

However, the exact matched benchmark and baseline extraction scripts exist only
under ignored build/quality paths (results lines 98–105). A fresh checkout has the
general viewer benchmark entry point, but no committed command implementing this
particular paired comparison. Reproducing its 36–50% result requires rebuilding
the harness from the prose and commit history. This is maintainability and
reproducibility debt, not a rendering regression or a false timing claim. The
plan explicitly allowed probe scripts to remain ignored; the measurement step
was completed, while the higher industry-standard reproducibility bar remains.

Remediation: commit a small reusable paired benchmark with explicit seeds,
reference/preparation implementations, warmups, alternating repetitions, buffer
and payload correctness checks, and separate tracemalloc samples. Keep raw
measurements ignored and avoid machine-time thresholds in CI.

## Comparison with the ordered plan

| Step | Assessment |
| --- | --- |
| R149 | Met. Successful rename is the explicit commitment point; effect-then-raise errors propagate and retain the exact completed payload/file identity. Precommit failures, unrelated evidence, recovery and contradictory-policy sensitivity controls remain distinct. No new rollback/retry mechanism or crash-durability claim was introduced. |
| R150 | Met for the narrow retirement. The supported extraction supplies safe nested/object-list handling; independent layout copying and numerical buffer ownership remain. Behavioral tests replace the private container-identity test. The additional camera projection repair and stronger native seed checks are documented, rather than silently changing the expected radius. The unmatched camera timeout is still open; R155 improves rerun reproducibility. |
| R151 | Core endpoint refresh and local qualification met. Minimum pins and root bounds remain unchanged, current core/browser environments are separate, and the protocol split reflects the actual Panel 1.12 change. Transactional caller preservation and exact disconnect are incomplete at R152/R153. Sharding preserves every CI selection and the 60-minute budget; full final-source hosted acceptance remains pending until all browser shards and the coverage gate complete. |
| Upstream/retirement work | Deferred register saved, no issue/PR filed. R150 removes one redundant workaround; the legacy/current callback split reduces one obsolete current path but still relies on private Panel APIs. The two new callback findings are local responsibilities until a bare upstream defect is established. |

## Active hacks and integration debt

The new code contains no observed global monkey patch, swallowed callback error,
compatibility skip, gesture retry or enlarged browser timeout. Private integration
still carries substantial maintenance risk:

| Mechanism | Judgment and retirement direction |
| --- | --- |
| Legacy callback snapshots/WeakSet dispatcher identity; current root-ledger inspection and capability-selected classes | Real compatibility adapters, with the two failures above. Prefer removing the two raw Bokeh-control consumers if parity is proven; otherwise require an explicit supported acquisition/disposal protocol. |
| Camera capture, native Plotly scene access and viewport/provider promise adapters | Necessary current integration, not proved upstream defects. Public per-view state/readiness/receipt APIs or a qualified framework fix are the retirement gates. |
| Native noUiSlider commit bridge | Bypasses the inability of a numeric property alone to identify equal/repeated releases. Preserve per-mount sequence/revision/caller ownership when migrating to public native-event support. |
| Tab-header method wrappers and trusted factory compilation | Among the highest-risk remaining private mechanisms, especially for framework changes and CSP deployment. Require bare framework reproduction and native focus/remount parity before removing. |
| NaN/dtype source comparison, independent layout snapshots, widget/null/label overrides, accessibility reconciliation, private widget/figure hooks | Separate application ownership/policy from generic framework corrections. Do not reintroduce the retired trace copy or old transport/GridBox patches. The deferred register lists narrower removal gates. |
| Test-only explicit callback signature in the metadata-copy regression | Explains a real new upstream callable-object signature difference and keeps Bokeh input valid. It is not a production monkey patch; it also does not qualify every user decorator around private upstream dispatchers. |

No new Panel, Plotly, Bokeh or Param submission is justified by attributing the
local ownership gaps or the unlocalized camera timeout to those libraries.
HoloViews is not the active rendering path. Keep saved PR possibilities deferred
until the requested later consideration and latest bare-framework reproductions.

## Independent verification and hosted status

Fresh review checks, using installed imports and isolated ignored probes:

- **72 existing targeted regressions per stack**, covering callback/decorator
  identity, public camera projection, safe extraction and shard/coverage behavior:
  all pass. They do not cover the new failure histories by themselves.
- **Three new regression probes** for R152 and direct/guarded R153: **three failures
  on current, three passes on minimum**. These intentional failures establish the
  findings and are not included in positive counts.
- **32 WebKit camera histories**, all pass with recorded native commit/model
  observations. An initial observer tried to read an unset value_throttled field;
  that invalid probe was corrected and its failure logs are excluded from viewer
  acceptance. Production code and the original gesture/target were unchanged.
- **934 JavaScript tests**, zero failures/skips.
- The updated review/status navigation passes **three Python and four native
  browser cases per stack**, with all frontend records closed and error-free.
- The prior source-qualified local evidence remains 2,639 Python passes, 100
  affected browser cases and 64 full notebook executions per stack, package/source/
  isolated-wheel checks and 34 matching runtime assets. It is inherited evidence,
  not a claim that this review freshly repeated all those complete matrices.
  The runtime/test/CI manifest still matches; both 63-notebook canonical source
  inventories match their executed copies.

As of **2026-12-28T15:25:14.283277+00:00**, [Actions run 52321849193](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52321849193)
for exact source **2238567** is **in progress**. Both compatibility jobs and the
JavaScript job are successful. All eight browser shards are still in progress;
there is no reported failed job. The dependent coverage gate has not yet run.
Do not describe this as a completed twelve-job qualification.

Both newly downloaded hosted core artifacts were independently audited:
**2,639 Python passes and 63 actual executed notebooks per stack**, zero
failures/errors/skips, no optional browser extras in core, expected pinned
Python/dependency versions, source/isolated-wheel smoke and matching **34 runtime
assets and 4,611-byte canonical README**. All nonempty notebook code cells
executed and their source matches the exact commit after normalizing JSON source
line grouping. The completed hosted JavaScript log has **934 passes**, zero
failures/skips. Full browser execution and coverage-gate artifact audits remain
pending; a passing core job cannot establish them.

Raw probes, JSON, JUnit and command logs stay ignored under
build/quality/review-r149-r151-*. No generated notebook output is committed.
The review is recorded locally without pushing another ref update while that
implementation run is active, so the review does not cancel its qualification.

## Rating and improving it

**4.5/5 for the locally qualified Linux endpoints**, with the new confirmed
ownership findings and the pending hosted gate. Runtime behavior 4.8,
ownership/recovery 4.4, performance 4.0, maintainability 4.3, tests 4.7,
compatibility 4.7 and release confidence 4.5 sum to **31.4 / 7 = 4.49**, rounded.
The retirement and stronger tests are sound, but the successful-acquisition
coverage previously overstated confidence in the new callback failure boundary.

First close R152 and R153 with regressions that preserve actual caller notebook
pushes and physical removal. Prefer the smaller size-control retirement if it
can satisfy the same semantics. Add the R154 diagnostic/fault histories before
claiming the camera problem solved, and complete/audit the exact-source hosted
matrix. Then ship the R155 rerun harness, measure representative end-to-end
2D/3D latency and retained memory, and qualify native Windows/macOS focus,
spoken screen readers and physical GPU lifecycle. Those are meaningful steps
toward five stars; adding more passing happy-path counts alone is not.
