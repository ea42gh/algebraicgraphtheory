# R156–R159 implementation results

Work follows the [plan](viewer-r156-r159-plan.md) and addresses the
[independent review](viewer-r152-r155-review.md). Results are added only after
checks complete.

## Environments and predecessor

Minimum: Python 3.12.16, Panel 1.11.0, Param 2.1.0, Plotly 5.24.0.
Current: Python 3.15.3, Panel 1.12.0, Param 2.6.0, Plotly 7.3.0.
Use the actual isolated core interpreters for Python/notebooks and separate browser
interpreters for Playwright. Both local containers use Linux aarch64 and software
rendering; these checks do not qualify native desktop AT or physical GPUs.
Follow-up 52388864521 initially has successful JavaScript and both core jobs,
with browser shards still running. Final status is recorded below after recheck.

## R156 — exact restoration across late/shared mounts

The modern adapter adds a weak-key map from proven local dispatcher identities
to weak pane owners. After upstream cleanup, any owned pane can unwrap a revealed
local function whose owner has no live contexts. Active owner contexts and caller
decorators are preserved. No root/model/session is retained by the index; the
minimum-only legacy path is unchanged.

Nine new regressions cover late direct/guarded acquisition, same/different Comm,
both cleanup orders, exact caller decorators/registered functions, physical
explicit disconnect and weak collection. Four fail and five pass on the prior
current source; all nine pass after the fix on both stacks. The collection fixture
removes its own pn.state view entry, which raw Pane._cleanup does not own. The
current root-ledger cases check real held notebook publication with a model in
the Document; the minimum's legacy borrowed-pane protocol is not promoted to a
new live multi-pane notebook-delivery guarantee. Its exact final restoration and
ordinary single-pane GUI behavior remain tested.

Both stacks pass 46 focused callback tests, the complete new cleared companion
notebook and eight native cases (2D/3D, Chromium/WebKit). Actual size edits,
geometry, close and original rapid-camera/style behavior pass. Every frontend
record is closed/error-free; each server acknowledges connections=0. Early
fixture iterations patched only the older push path and retained their own raw
view entry; those fixtures were corrected before the final old-source sensitivity
run. Generated acceptance files remain under build/quality/r156-*.

## R157 — diagnostic acquisition, release and recovery

The test-only observer now returns an unattached handle. The Python context
manager owns it before attach can have effects. Exact releases are recorded
before signal/slider registration; attachment failure rolls back, cleanup tries
every resource, logical retirement precedes physical release, and unfinished
releases remain retryable. Reentrant release joins the active pass; late effects
after reentrant retirement are reclaimed for rollback. Original errors and
independent cleanup errors are preserved. Each observer has a unique noUiSlider
namespace so concurrently attached witnesses do not remove each other's hooks.

Fourteen new JS histories cover signal/slider before/after-effect failures,
independent mixed errors, repaired retry, concurrent/caller ownership and reentry.
The initial ten fault cases fail on the old observer and pass on the corrected
source; all 950 JS tests now pass. Two new Python cancellation/attachment cases
join the seven existing primary-error tests: nine pass on each stack.

Both stacks pass 32 final native diagnostic/camera cases, with real Bokeh signal
faults before/after acquisition/release, exact physical listener-absence checks,
a surviving caller, healthy subsequent controls and unchanged rapid camera,
held-provider and failure-bundle checks. The complete companion executes on each
core-only interpreter, inspecting 16 fresh observer-recovery packets and 12 camera
packets per stack. All native frontend records close without errors, and both
servers acknowledge connections=0. Earlier runs are superseded by r157-final-*.

The predecessor hosted current/WebKit shard exposed an independent R89 test race:
its wait for the word closed accepted the JSON key while its value was false.
The test now waits for the actual closed:true acknowledgement, without increasing
a timeout or repeating input. All 24 affected ownership cases pass on each stack.
No production shutdown implementation changed. Downloaded predecessor core
artifacts confirm 2,682 Python passes, 64 executed notebooks and source/wheel
integrity on both stacks; the predecessor browser failure is not reported green.

## R158 — bounded observation-error history

Errors have a separate 128-entry ring and dropped_errors counter. Recovery
retains prior failure visibility. Event copies are prepared before eviction, so
an unserializable observation cannot evict a valid event. Retired observers do
not read model properties even if physical release is pending.

Eight new JS histories cover error counts 0/1/127/128/129/300, recovery, failed
serialization at a full event ring and inert retirement. Seven fail on the prior
observer and all eight pass after correction; all 958 JS tests pass. Fifteen
Python checks per stack exercise the actual committed notebook count reader,
including bool/nonfinite/negative counts, oversized histories and inconsistent
retained/dropped fields. It reports total observation failures explicitly rather
than accepting a bounded error list as evidence of success.

Both stacks pass 36 native cases: original camera/style ordering, held-provider
and intentional failure evidence, real signal ownership faults and a real
throwing Bokeh getter producing 200 controlled observation errors. The last case
retains 128 messages and reports 72 dropped, then observes recovery and disposes
all handlers while subsequent controls remain healthy. The full companion
executes on both core kernels with 12 normal camera, 16 observer recovery and
four bounded-error packets per stack. Frontend and acknowledged backend cleanup
are clean. Artifacts remain ignored under build/quality/r158-*.

Predecessor run 52388864521 has now completed: ten successful jobs, the single
current/WebKit-0 failed job and the dependent coverage job skipped. Independently
audited eight browser artifacts contain 3,895 passes and the one known close-ack
failure, zero errors/skips, 3,896 closed/error-free frontend records and clean
acknowledged backend logs. Receipts match source 1f67dc0 and the independent
coverage validator correctly rejects the failed invocation. The stricter close
acknowledgement and its 24-case checks were committed with R157; this failed
predecessor is not substituted for final-source qualification.

## R159 — independent source-column correctness

The benchmark builds an iterative per-trace array-path inventory directly from
the committed figure before either provider runs. Each path records the exact
buffer and snapshots its shape/dtype; each preparation is validated separately
for complete trace/column keys and one buffer per column, then checked for wire
parity and unchanged source export. Repeated buffers keep distinct paths, and
ambiguous flattened wire paths fail. Inventory and validation are outside timed
and traced regions. Additive report fields source_columns_complete and
expected_source_columns expose the new gate.

Six public negative controls fail on both old stacks: symmetric loss of all/one
columns, buffer swapping, unexpected columns, duplicate column buffers and a
missing trace column group. All pass after the correction. Eleven new tests also
cover nested object lists, repeated buffers, empty-column traces, ambiguous paths
and independently captured shape/dtype. All 29 benchmark tests pass per stack,
including prior copying, CLI, tracing-ownership and failure-cleanup regressions.

The companion invokes the actual harness, checks the added report fields and
injects symmetric omission to establish rejection before timing. It executes on
both actual core kernels, including twelve freshly captured camera packets per
stack. Twenty-two final native cases pass on each stack: size geometry/close,
original rapid camera/style publication, held provider ordering, failure evidence
and the shipped browser benchmark/memory smoke. Every frontend record closes
without errors and each app server acknowledges connections=0.

The benchmark smoke uses its Chromium/CDP driver even when the enclosing pytest
case is parameterized as WebKit. It checks both dimensions with twelve nodes,
two edit samples and two memory cycles, closed hooks, zero visible canvases and
separate heap/DOM/resource domains. Native WebKit control checks are separate.
This is a functional browser-benchmark check, not a WebKit heap measurement,
physical GPU measurement or representative latency/memory budget certification.

### Quiet matched preparation samples

All task-owned full suites, notebook runs, package checks and browser jobs finished
before these sequential measurements. Each endpoint uses the same fixed
1,000-node/2,000-edge graph, graph/layout seeds 19/23, ten warmups, 101 alternating
pairs and five separate peak samples. The recorded source label is
c913d1c+R159-working-tree. The frozen harness SHA256 is
c0f64e3dffd2f7f1b0b7d2a2b456ac74b0a5d30ae53c5e6fd7da0c96980603e8.

| Pinned stack / dimension | Reference median, microseconds | Retired median, microseconds | Reference / retired peak traced bytes | Expected columns |
| --- | ---: | ---: | ---: | ---: |
| Panel 1.11.0 / 2D | 383.739 | 231.000 | 89,448 / 53,744 | 8 |
| Panel 1.11.0 / 3D | 425.654 | 269.972 | 92,272 / 56,568 | 10 |
| Panel 1.12.0 / 2D | 385.101 | 174.140 | 89,320 / 53,616 | 8 |
| Panel 1.12.0 / 3D | 322.054 | 172.566 | 92,144 / 56,440 | 10 |

These samples show 36.6–54.8% less scoped preparation time and 35,704 fewer peak
traced bytes for the previously retired copy. R159 strengthens validation; it
does not change either measured preparation algorithm or establish a new viewer
speedup. Medians/raw samples are observations, not confidence intervals or SLA
thresholds. Total rendering latency, retained browser/GPU memory and hardware
variation remain outside this measurement. Raw samples and final browser-driver
reports stay ignored under build/quality/r159-*.

## Final local qualification

Both final full suites pass **2,719 Python tests**, zero failures/errors/skips.
Both core-only kernels execute **all 65 notebooks**; each nonempty code cell
executes, cell source matches its committed source (apart from the injected
interpreter proof cell), and the source hashes agree. The 66-source inventory,
including the template, passes with cleared outputs and Python metadata.
All **958 JavaScript tests** pass. Current full-suite warnings include the two
intentional NumPy shape/dtype mutation fault probes; existing Panel button_type,
pyparsing and third-party pytest fixture deprecations remain visible.

Both source/isolated-wheel checks pass with exact endpoint versions, all **35
runtime files** byte-equal to source and the **4,611-byte README**. Pip reports
no broken dependencies. The final delivered runtime/test/notebook manifest has
44 matching files in both containers after portable newline normalization; the
JS suite itself runs against the same committed tests on the Windows host.
The final browser collection has 984 cases per engine, for 492-case hosted shards.

| Work block | Python target checks per stack | Native cases per stack | Notebook evidence |
| --- | ---: | ---: | --- |
| R156 | 46 callback cases | 8 | Full companion, exact late/shared restoration |
| R157 | 9 primary/attachment cases; 14 new JS histories | 32 | 16 observer recovery + 12 camera packets |
| Follow-up CI close acknowledgement | Existing ownership regression | 24 | Runtime unchanged; wait matches true flag |
| R158 | 15 actual notebook-consumer cases; 8 new JS histories | 36 | 4 bounded-error + 16 observer + 12 camera packets |
| R159 | 29 benchmark cases | 22 | Real benchmark, omission rejection + 12 fresh camera packets |

Selections overlap and include both dimensions/engines; rows are not counts of
distinct additional CI cases. Earlier R157 repeats are superseded by r157-final.
Executed copies, raw failures, source manifests, packet bundles, package outputs,
backend logs and browser receipts remain ignored. No generated output, dependency
floor change, license decision or upstream submission is committed.

## Handoff and reassessed rating

The ordered steps are committed separately on codex/viewer-r156-r159, following
local verification. Canonical publication and native GitHub mirror synchronization
follow this record. A new exact-head Actions result must be inspected after push;
the failed predecessor is not final-source acceptance. The independent review
commit d53e5db remains part of this history.

**4.7/5**, increased from the independent review's 4.6 after closing its four
reproduced findings with sensitive regressions and full local qualification.
Runtime correctness 4.8, ownership/recovery 4.8, performance evidence 4.1,
maintainability 4.5, tests 4.9, qualified compatibility 4.9 and release confidence
4.6 total **32.6 / 7 = 4.66**, rounded. Hosted qualification of the new source is
pending; this is not a five-star release or blanket dependency/platform claim.

To improve further, qualify the exact pushed head, migrate the two raw size
sliders after public-widget parity, reduce the remaining private Panel/Bokeh/
Plotly integration through the documented retirement gates, and establish
representative 2D/3D input-to-paint p50/p95 and retained-memory budgets. Native
Windows/macOS focus, spoken screen readers and physical GPU lifecycle remain
release gates. The original intermittent camera timeout is still unlocalized;
these diagnostics do not claim a root cause or fix. Saved Panel PR candidates
remain deferred, and the new local findings do not establish an upstream defect.
