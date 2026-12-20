# Quality follow-through and independent review

Started 2026-12-16 against `5edab26`, following the
[quality priorities](viewer-interaction-quality.md). Preserve prior plans/reviews
as dated evidence, public APIs, caller-owned configuration and explicit graph
ordering. Do not select a license, change billing/runner configuration or claim
unobserved GPU/accessibility behavior.

## Ordered work

1. Reproduce duplicate native camera-slider releases, investigate supported
   interfaces, then add a small owned commit-identity adapter only if needed.
   Keep native rendering, release-only updates, global throttling policy, stale
   event rejection, remount/multiple-root isolation and idempotent disposal.
   Add Python/JS and real keyboard/pointer regressions on both pinned stacks;
   execute a new cumulative quality notebook and commit/push the verified step.
2. Remove duplicate settings-to-widget writes after shared decoding; project
   committed canonical styles through the existing owner. Preserve non-style
   GUI settings/migration and single publication. Remove inert private bridge
   machinery and localize state-changing transport failure policy. Add failure,
   observer, partial-load, custom/mixed-style and cleanup tests; verify notebook /
   browser behavior, then commit/push.
3. Run matched 3D-first browser profiles on available target hardware with a
   visible foreground window; choose a measured optimization, retain exact
   fallback and repeat under matched conditions. Separate timing and memory
   passes. Exercise an additional engine and available real screen-reader/GPU
   checks without inferring results from DOM/heap observations. Record unavailable
   tooling or external gates explicitly. Commit/push implementation and evidence.
4. Check the actual hosted pipeline and run complete local endpoint, packaging,
   notebook and browser checks. Do not weaken CI to bypass infrastructure quota.
5. Independently review the resulting code and changes against all remediation
   contracts, checking for hacks, regressions, ownership and performance costs.
   Reproduce suspected issues; document remaining findings and a prioritized
   corrective plan. Reassess stars from evidence, with release limits intact.

Raw probes/reports stay ignored under `build/quality/`. Notebook sources are
cleared and portable. Each completed implementation block receives its own
regression/notebook/browser verification and commit/push; final audit records
both successful and blocked checks. Scope changes discovered during profiling
are documented rather than disguised as an unrelated rewrite.

## Results

Results follow as each block completes.


### Block 1 — native slider commit identity

The repeat-target RESTORE browser regression failed on the baseline with host
throttling both off/on. Panel documents `value_throttled` as release-updated;
Bokeh's public `ValueSubmit` is text-input-only. The existing native noUiSlider
has a documented user `change` event distinct from programmatic `set`, with
namespaced event ownership. The adapter binds that interface, preserving native
widgets, IDs, rendering and global configuration. It never writes read-only
release properties, replaces widget methods or adds an overlay control.

Each mount owns its initializer, synchronized sequence, source IDs, handlers and
observer; cleanup unsubscribes only its namespace and releases detached roots.
An external presentation epoch rejects obsolete gestures while slider commands
retain their own rapid release stream. Python edits remain supported, and the
canonical numeric widget value is synchronized even with host throttling enabled.
Thirty-six selected Python ownership/replay/close cases and seven new shipped
JavaScript protocol/disposal cases pass. Both pinned endpoints pass nine real
keyboard/pointer/rapid/repeat/remount workflows and execute the new quality
notebook. Ordinary camera/SAVE and unrelated native handlers remain covered.
Final complete queues and package smoke follow the remaining blocks.

Sources: [Panel slider](https://panel.holoviz.org/reference/widgets/FloatSlider.html),
[Bokeh ValueSubmit](https://docs.bokeh.org/en/3.5.2/_modules/bokeh/events.html),
[native noUiSlider event contract](https://refreshless.com/nouislider/events-callbacks/).


Panel preflight flags three existing browser-fixture helpers for multiple
`gui.vis` assignments. They edit renderer inputs, then call the existing atomic
GUI owner, rather than issuing independent widget/pane redraws. Exact publication
regressions cover these routes; no global throttling or extra render owner was
introduced to satisfy a syntax-only lint. The Windows root browser extra was
installed with existing dependencies constrained for native target-browser work;
core dependency ranges/pins were not changed.


### Block 2 — settings projection and transport policy

Mixed node-size/edge-width loads previously notified observers with fabricated
scalar defaults before the final mixed value. Two observer regressions reproduced
this on the prior implementation. Loading now uses shared decoding and the
single committed style projection, removing roughly 100 lines of duplicate writes
and retry assignments. Non-style GUI migration and Param widgets remain intact.
Removed the disabled hidden camera bridge and its unregistered raw callbacks.
The owned camera pane already supports explicit relayout; unexpected send errors
now propagate, with no secondary update attempt or fabricated inbound event.
A failure/recovery regression verifies this boundary.

Windows and minimum-stack selected settings/camera/projection tests pass 231
cases. Current Chromium passes the 31 pre-existing selected workflows and both
new real mixed-style upload/uniform-edit cases; the cumulative notebook executes.
Final full endpoint queues also cover this change. Initial test-authoring errors
(scalar-only opacity, fixture node count, and scalar-vs-array display assertion)
were corrected to documented contracts without changing product behavior.


The minimum-stack first-drag SAVE/RESTORE check exposed an additional real
sequence collision: an intermediate settled camera and final inertia camera
shared one gesture sequence, so Python accepted the first and rejected the last
as a replay. Captured raw/accepted cameras confirmed this rather than assuming
a timeout. Sequence allocation now occurs for each settled observation while
the gesture retains its original command revision. The new shipped-JS regression
fails before the change (sequence 1 reused instead of 2); all 28 camera-JS cases
pass afterward. This preserves stale-revision/replay rejection and model/view
counter lifetime. Minimum-stack real first-drag checks are rerun before commit.


### Block 3 — measured validation optimization and platform observations

A mounted 1,000-node/2,000-edge, eight-style 3D cProfile run identified repeated
256-stop Plotly colorscale preflight as a material Python cost. The existing
bounded immutable Palette now owns its cached validated table. Live assignment
still invokes Plotly validation; failed tables are validated before any staged
layer changes. No figure, signal, graph or caller object enters a new shared
cache. Two structural regressions fail before the optimization; two invalid-table
atomicity/recovery cases and the existing exact/fallback suites pass afterward.
Fifty mounted edits reduce sampled Python time from 1.920 s to 1.594 s (17%).
Colorscale validations fall from 100 to 52, including two cold preflights.

The driver now supports explicit installed Chromium executables, hardware/software
rendering and separate CDP CPU profiles. Hardware requires a visible foreground
window. Defaults remain software Chromium. Native Windows memory observations
query only CDP-owned process IDs, reporting working set/private bytes and OS
GPU shared/dedicated accounting separately from Linux RSS and JS heap. An initial
stdin parsing error produced empty PID observations; it was corrected and checked
against the live Python PID before repeating hardware cycles. Empty observations
are not evidence of zero memory.

Windows ARM64, Edge 159, Qualcomm Adreno X1-85 / ANGLE D3D11, 1280x900,
1,000 nodes, 2,000 edges, eight exact styles, 30 samples plus two warmups:

| Run | 2D before/after p95 ms | 3D before/after p95 ms |
| --- | ---: | ---: |
| 1 | 168.48 / 133.36 | 142.37 / 149.95 |
| 2 | 146.68 / 154.22 | 150.70 / 150.64 |

These are fresh unsampled runs with matching pins/workload, no concurrent
correctness jobs or forced GC. All runs are retained under ignored build/quality.
They do **not** establish overall 3D latency improvement or meet the 100 ms goal.
2D Python medians decrease from 30.01/31.44 to 25.07/26.54 ms; 3D and browser
work show substantial variability. Separate CDP profiles show Plotly/native DOM
work in 2D and WebGL readPixels/buffer work in 3D; sampling is not GPU execution
profiling. Do not compare these hardware numbers as speedups over old SwiftShader
results. Remaining optimization should focus on publication and browser rendering.

A separate three-cycle hardware memory pass returns zero visible canvases and
released benchmark hooks in every measured close. Corrected native observation
(after two warm cycles, one measured close per dimension) sees three owned native
processes, dedicated GPU accounting 0 and shared GPU accounting 198,078,464 bytes
(2D) / 200,187,904 bytes (3D), after close. These are isolated-browser process
accounting, including persistent renderer/driver caches, **not viewer VRAM** or a
proof of reclaimed physical allocation. Raw native reports include before/after
process working sets, private bytes, heap and DOM counters.

### Blocks 4–5 — final checks and independent review

Windows, minimum and current stacks each pass 1,505 Python tests; all 50 shipped
JavaScript tests pass. Both endpoints execute the full source notebook/template
queue including the new quality notebook. The running course receives only
repository-recognized installed sources and executes that notebook successfully
in a fresh graph-gsp-colors kernel; existing user kernels/notebooks are preserved.
Current Chromium passes all 136 browser cases. Minimum Chromium passes 135 but
fails the close/memory driver with Bokeh unknown-reference errors; a focused rerun
reproduces it. This is an open release issue, not a passing endpoint. No assertion,
timeout, skip or required job was weakened. Detailed findings, follow-up acceptance
criteria and the rating are in [the independent review](viewer-quality-followthrough-review.md).


Fresh source/wheel builds and isolated editable/wheel import/assets/2D/3D/settings/
cleanup smoke pass on both endpoints. WebKit initially failed to launch because
the test fixture passed Chromium-only flags. The fixture now scopes those flags
to Chromium; all four selected real WebKit 2D/3D mixed-settings and repeated-slider
cases pass. This is additional-engine interaction evidence, not a full WebKit
suite or spoken screen-reader certification. No real spoken-output validation
was completed, and Narrator was not left running.

Implementation ce02427 was pushed. GitLab pipeline
[3213892781](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3213892781)
failed before execution; hosted job reasons are recorded separately below.

All five hosted jobs report `ci_quota_exceeded`; none executed. Temporary
compatibility/proxy containers were returned to their initial stopped state.
The user’s running course container and existing kernels remain running.

R39 follow-up: the [parent-owned teardown fix](viewer-r39-teardown.md) resolves
the minimum-stack unknown-reference failure. Both endpoints now pass all 136
browser cases, 1,507 Python tests and notebook/package checks. R40–R42 remain open.

R40 follow-up: the [projection failure fix](viewer-r40-projection.md) removes
silent projection retries and artificial notifications, restores nested suppression,
and keeps observer failures outside expected frontend render validation. Both
endpoints pass 1,520 Python tests, 144 browser cases and all 35 notebook/template
checks; Windows, shipped JavaScript and isolated package checks also pass.
R41–R42 remain open.


R41 follow-up: [matched notebook/native-browser profiling](viewer-r41-performance.md)
identified repeated Plotly property traversal and unused widget restoration work.
Read-only stored-layout matching retains the original default-property fallback;
public Param batching retains observer semantics. Final ABBA runs on both stacks
show lower 3D kernel medians (about 4–24%), with mixed native browser outcomes and
slower candidate observations retained. The 100 ms p95 goal is still unmet.
All 1,525 Python tests, 50 JS tests, 145 browser cases per stack, 36 notebook/template
checks per stack and fresh package smoke pass; the course project kernel also
executes the new cleared notebook. R42 and residual latency acceptance remain open.


R42 follow-up: [hosted/deployed-platform verification](viewer-r42-platform-verification.md)
adds required Chromium/WebKit coverage on both pinned endpoints, borrowed-server
and native GPU browser options, eight ownership/configuration regressions, a native
primary-button contrast fix and a cleared lifecycle/settings notebook. Broader
engine runs also exposed diagnostic-message test races, now synchronized without
relaxing exact publication counts. Both pinned Python suites pass 1,533 tests and
all 50 shipped JS tests pass. R42 remains open: hosted jobs cannot start with the
observed project quota; spoken output capture is unavailable in this session;
WebKit native color controls and headed focus verification have unresolved
platform failures. Native GPU counters are process accounting, not viewer VRAM.
See the report for full per-platform results, failures and ordered acceptance work.


R43 follow-up: [keyboard color entry and native focus](viewer-r43-keyboard-focus.md)
retains pointer pickers and adds ordinary keyboard/AT text routes through the
existing update owner, settings conversion and subscription ledger. It strengthens
focus rings without weakening the native assertions and adds sidebar bounds and
pair-disposal regressions. See the report for the final matched minimum/current
browser and notebook results. Hosted quota, actual speech and the separate R42
layout/performance/graphics limitations remain open.


R44 follow-up: [bounded Signal scrolling](viewer-r44-signal-overflow.md) prevents
Signal controls from overlapping following application content. A native Panel
scroll viewport follows the existing viewer height through the shared controls
size owner. Regressions cover pointer/keyboard access, real hit testing, resize,
settings, model identity and cleanup on both stacks. See the report for final
verification counts; independent hosted, spoken and performance gates remain open.


The subsequent R45–R49 findings and their ordered implementation/verification
record are in [the R45–R49 remediation plan](viewer-r45-r49-plan.md). That queue
covers interrupted close, exact weighted diameter, server-driven tab semantics,
all-tab short-height containment and live palette registries. It preserves the
separate hosted/deployed, latency and GPU allocation acceptance gates.


The R50–R55 queue is recorded in [the ordered remediation plan](viewer-r50-r55-plan.md).
It covers masked signals, live accessible names, consistent single-source paths,
finite weighted costs, native tab order and case-insensitive palette reversal.
Per-step notebook/browser evidence and the consolidated audit are recorded there;
independent hosted/deployed, latency, speech and GPU gates remain separate.


The next independent review findings are tracked in [the R56–R60 plan](viewer-r56-r60-plan.md): shortest-path arithmetic, trustworthy backend cleanup checks, explicit validation semantics, nested subscription retirement and saved-state contrast.

The subsequent [WebKit tab reliability fix](viewer-webkit-tab-reliability.md)
addresses the retained minimum-stack tab-selection/remount failures with stable
native header identity, scoped child-build serialization and root-owned cleanup
across temporary view removal. See its notebook, deterministic pointer regressions
and cross-stack validation record.

The next independent review findings are tracked in the [R61–R66 remediation plan](viewer-r61-r66-plan.md): generated-script scope isolation, in-flight queue retirement, callback acquisition rollback, caller ARIA restoration, disabled tabs and vertical navigation.

R61-R66 are implemented and verified in order; the [final validation record](viewer-r61-r66-plan.md#final-validation-and-release-limits) distinguishes final-code rechecks, the broad baseline run and the still-blocked hosted/deployed release gates.

The [R67-R71 remediation plan](viewer-r67-r71-plan.md) addresses shared native queue ownership, retained-hook generations, cancellation/reentrant acquisition and supplemental color attributes.

R67-R71 are implemented and pushed in order. The [final validation and release limits](viewer-r67-r71-plan.md#final-validation-and-release-limits) record the complete Python/notebook checks, selected cross-stack browser coverage, package checks and hosted quota block. The observed current-stack WebKit transport assertion was subsequently isolated to test-server teardown ordering; see the [WebSocket teardown follow-up](viewer-websocket-teardown.md) for the correction, failing regressions and cross-stack verification. Hosted and deployed-platform release gates remain separate.

The [R72-R76 remediation plan](viewer-r72-r76-plan.md) addresses the independent review of owned server ordering, retained synchronous native updates, pending construction cleanup, grouped tracebacks and unsuccessful server shutdown.

R72-R76 are implemented and pushed in order. The [final validation and release limits](viewer-r72-r76-plan.md#final-validation-and-release-limits) record 1,809 Python passes per stack, 114 frontend passes, per-step notebook verification, matched native checks and acknowledged server shutdown. Hosted CI remains quota-blocked; deployed-platform and other independent release gates remain open.

The [R77-R81 remediation plan](viewer-r77-r81-plan.md) addresses interrupted reaping, consumed delegation ownership, exact nested-root attribution, async diagnostics and in-flight disconnect compatibility.


R77-R81 are complete in order. The [final validation record](viewer-r77-r81-plan.md#r81---complete-final-supported-stack-validation)
records 1,848 Python passes per supported stack, 116 frontend passes, matched
notebook and selected native Chromium/WebKit checks, and editable/wheel smoke.
The approved supported floor is now Python 3.12 / Panel 1.11. Hosted pipeline
3219940535 remains blocked before execution by ci_quota_exceeded; deployed,
spoken-accessibility, physical-GPU and latency acceptance gates remain open.


The subsequent [R77-R81 independent review](viewer-r77-r81-review.md) records
four remaining findings (R82-R85): final GUI refresh acquisition, standalone
camera-pane construction, multipage frontend-error assertions and a pre-forward
legacy queue stall. The approved Python 3.12 / Panel 1.11 floor is sound; ordinary
selected controls passed on both supported stacks and both browser engines.
The review rates the result 3.7/5 and preserves the separate hosted/platform gates.


The [R82-R85 remediation plan](viewer-r82-r85-plan.md) tracks complete acquisition
finalization, partial pane ownership, multipage frontend-error assertions and
retirement of the superseded legacy update queue.


R82-R85 are implemented and pushed in order; see the [consolidated verification](viewer-r82-r85-plan.md#consolidated-final-verification-and-release-limits).
Both supported stacks pass 1,908 Python cases, all 105 shipped frontend cases
pass, and final-code selected browser checks cover 44 distinct cases per engine/
stack with clean frontend/backend shutdown. Per-step notebooks, final camera
notebook and editable/wheel smoke pass. Hosted pipeline 3220298722 remains blocked
before execution by ci_quota_exceeded; deployed, speech, GPU and latency release
gates remain separate. The legacy child-update backport is retired under the
unchanged Python 3.12 / Panel 1.11 supported floor.


The subsequent [R82-R85 independent review](viewer-r82-r85-review.md) rates the
result 3.8/5 and records three remaining issues: R86 indirect nested parent mounts
can overwrite public acquisition attribution; R87 same-root reuse can expose an
unfinished inner pane model and strand a parent; R88 renderer crashes bypass the
pageerror-only guard. Model/native probes reproduce these gaps on both supported
stacks. Fresh focused tests and selected normal native workflows pass; R85's
legacy-queue retirement is sound. Hosted/platform release gates remain separate.


The [R86-R88 remediation plan](viewer-r86-r88-plan.md) addresses primary public
acquisition identity, pending same-root reuse and renderer-crash detection.


R86-R88 are implemented in order; see the [consolidated validation](viewer-r86-r88-plan.md#consolidated-validation-and-remaining-limits).
Both supported stacks pass 1,954 Python tests, affected notebook executions and
fresh editable/wheel smoke. All 115 shipped frontend tests pass. Each final
browser matrix job passes 43 selected cases (41 in its selected engine and two
explicit Chromium crash probes), with acknowledged clean shutdown. The R87
Cartesian shared-view compatibility boundary is local and covered by regression
tests. Hosted/deployed, spoken-AT, physical-GPU and latency gates remain separate;
the earlier intermittent minimum-WebKit camera timeout is retained in the report.


The R88 implementation [hosted pipeline 3220860439](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3220860439)
was rechecked: all seven jobs failed before starting with ci_quota_exceeded.
Local matched-stack validation passes; hosted green CI remains unestablished.
Task-started compatibility containers are stopped and pre-existing services remain
running. Per-step commits and raw-evidence locations are recorded in the plan.


The subsequent [R86-R88 independent review](viewer-r86-r88-review.md) rates the
result 3.6/5 and records R89-R92: pending parent-cache reuse can omit caller
controls; busy viewport requests can lose the latest state; dimensional changes
miss adapter installation; composed camera cleanup overwrites later caller
methods. All four reproduce on both supported stacks and both browser engines.
R86's primary-token attribution and R88's typed crash observation meet their
reviewed acceptance histories. Hosted/platform release gates remain separate.


The [R89-R92 implementation plan](viewer-r89-r92-plan.md) addresses parent
publication reentrancy, eventual viewport updates, dimensional adapter behavior
and composed cleanup ownership in that order.


R89-R92 are implemented in order; the [plan, results and rating reassessment](viewer-r89-r92-plan.md)
record 1,981 Python passes per stack, 141 shipped frontend passes, affected
notebooks and fresh package smoke, and 48 selected checks per final browser job
(46 selected-engine cases plus two explicitly Chromium-only crash probes).
Original counterexamples now pass in both engines/stacks. The implementation
reassessment improves from 3.6 to 4.1/5; private framework integration and external
release/performance gates remain explicit limits.


R92 implementation [pipeline 3221228866](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3221228866)
remains blocked before execution in all seven jobs by ci_quota_exceeded. Hosted
green CI is unestablished. Task-started compatibility containers are stopped;
pre-existing course/build services remain running. Per-step hashes and evidence
locations are recorded in the plan.


The subsequent [independent R89-R92 review](viewer-r89-r92-review.md) rates the
result 3.8/5. Original counterexamples are corrected; R93-R96 identify queued
replacement deadlock, remaining FlexBox/Tabs primary-parent reentry gaps,
unbounded camera backlog, and incomplete viewport-stage failure cleanup. Fresh
focused tests pass while the additional diagnostics reproduce on both stacks and
both engines. Hosted/platform/performance release gates remain separate.


The [R93-R96 remediation results](viewer-r93-r96-results.md) record ordered,
per-step pushed fixes and a 4.0/5 reassessment. Final local evidence is 2,016 Python
passes per stack, 169 frontend passes, 35 selected cases per stack/browser job,
three executed notebooks and fresh source/isolated-wheel checks. Bokeh now requires
3.10.2. Camera bursts retain one compatible pending operation; construction-time
container limits and Panel terminal-removal compatibility remain explicit. Hosted
CI is still quota-blocked; deployed platform, spoken-AT, physical-GPU and full
latency/memory release gates remain open.


The subsequent [independent R93-R96 review](viewer-r93-r96-review.md) rates the
result 3.7/5. Original fixes work within their stated scope, but R97-R100 identify
post-terminal native work, aborted unmodified parent publication after cleanup
failure, non-retriable camera listeners that can still publish, and viewport
intent lost during final-commit replacement. All four reproduce in Chromium and
WebKit on both endpoints while the existing focused checks pass. The recovery-
capable fault-test caller is a separate contract from production parent cleanup.
Hosted/platform/accessibility/GPU and full performance gates remain open.


The [R97-R100 remediation results](viewer-r97-r100-results.md) record ordered,
per-step pushed native-lifetime, parent-error, camera-retry and commit-phase
ownership fixes. Final evidence: 2,016 Python passes per stack, 198 frontend
passes, 43 affected cases per stack/engine, three executed notebooks, 52 source
notebook/template checks and fresh source/isolated-wheel checks. The reassessment
is 4.0/5; private boundaries are inventoried with removal criteria. Hosted jobs
remain quota-blocked; deployed OS/AT/physical-GPU and full performance release
gates remain open. No dependency floor changed in this round.


The [independent R97-R100 review](viewer-r97-r100-review.md) rates the result
3.8/5. Original corrections pass their histories, but R101-R104 reproduce active
native-drain dispatch after close, newer same-generation viewport intent dropped
during final publication, unowned callbacks after partial camera installation,
and a cleanup reentrancy regression introduced by R99. All four reproduce in
Chromium/WebKit on both endpoints while 198 frontend, 303 focused Python per
stack, three executed notebooks and 43 selected browser cases per engine/stack
pass. Private boundary documentation helps but does not replace whole-lifetime
contracts. Hosted/platform/AT/GPU and full performance gates remain open.


The [R101-R104 remediation results](viewer-r101-r104-results.md) record ordered,
per-step pushed fixes for active native-drain cancellation, exact viewport echo
ownership, transactional camera acquisition and reentrant cleanup attempts.
Validation additionally exposed and corrected the unguarded hidden prewarm pane,
with main/auxiliary construction coverage. Final evidence: 2,030 Python tests per
stack, 267 frontend tests, 89 combined browser cases per engine/stack, three
executed notebooks per endpoint, 53 source notebook/template checks, fresh
source/isolated-wheel smoke and matching installed/wheel source fingerprints.
The reassessment is 4.0/5. Private compatibility contracts, hosted quota, deployed
OS/AT/physical-GPU and full performance gates remain explicit limitations.


The [independent R101-R104 review](viewer-r101-r104-review.md) rates the result
3.8/5. Original cases pass, but R105-R107 reproduce unowned native viewport
publication (lost intent, stranded flag and throttled post-close writes), viewport
cleanup recursion, and nontransactional viewport/native guard installation.
The camera protocol improvements are confirmed; the parallel viewport/native
protocols remain incomplete. Fresh evidence: 267 frontend tests, 317 focused Python
checks per stack, 89 existing browser cases per engine/stack, three executed
notebooks per stack, and 24 native counterexample histories across both endpoints
and engines. Hosted quota and deployed OS/AT/GPU/performance gates remain open.


The [R105–R107 plan](viewer-r105-r107-plan.md) is implemented in order. Native
viewport publication now uses exact echo snapshots and flag leases with cancellable
throttles; viewport cleanup joins reentrant attempts; native/viewport installers
share transactional acquisition and retry ownership. [Results and rating](viewer-r105-r107-results.md):
4.1/5, 336 frontend tests, 2,030 full Python tests per stack, three executed notebooks
per stack, 126 affected cases per engine/stack, 54 source notebooks/templates and
34 matching installed/wheel source hashes. Private compatibility code and external
hosted/platform/AT/GPU/performance gates remain limits; no dependency floor changed.

Hosted [pipeline 3223040945](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223040945) for 92a96c4 remains blocked by ci_quota_exceeded in all seven jobs before runner start. Local acceptance and external hosted qualification remain separate.


The [independent R105–R107 review](viewer-r105-r107-review.md) rates the result
3.9/5. Original cases pass, but R108 reproduces incomplete ordering between native
and owned viewport intent; R109 leaves active publisher replacement outside the
transaction; R110 lets a timer-cancellation error skip independent native drain
cancellation. R109/R110 require provider faults. Fresh review evidence: 336 frontend
tests, 317 focused Python checks per stack, 126 affected browser cases per engine/
stack, three notebook executions per stack, 54 source checks and 20 native diagnostic
histories. Source/previous wheel bytes match. Hosted and deployed release gates
remain open; no production code changed.


R108-R110 follow the [ordered remediation plan](viewer-r108-r110-plan.md): shared
native/owned capture order, transactional active publisher replacement, and
independent native cancellation with retryable timer ownership. Final validation
also caught and corrected another root's projection superseding unpublished
native input. [Results and rating](viewer-r108-r110-results.md): 4.1/5, 402 frontend
tests, 2,030 full Python tests per stack, 317 final-source focused checks per stack,
three executed notebooks per stack, 157 affected cases per engine/stack, 55 source
notebooks/templates, and all 34 installed/wheel source/assets matching. Original
failed controls and superseded runs remain retained separately from final proof.
Private Panel coupling and hosted/platform/AT/GPU/performance gates remain limits;
no dependency floor or public Python API changed.

Hosted [pipeline 3223228632](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223228632) for R110 source 4ff5397 remains quota-blocked in all seven jobs before runner start. The local acceptance and external release gates remain distinct.


The [R108-R110 review](viewer-r108-r110-review.md) rates the result 3.9/5.
Original R109/R110 acceptance histories pass, but R111 leaves shared unpublished
intent pending after its publishing root retires, R112 loses published input to an
older native render without an owned barrier, and R113 misses nested axis input.
R114 is a pre-existing conditional Python subscription-cleanup gap. Fresh review
verification: 402 frontend tests, 2,030 Python tests per stack, three executed
notebooks per stack, 157 affected cases per engine/stack, 55 source checks and all
34 installed/fresh-wheel source/assets matching. Twenty native diagnostic histories
separately establish twelve counterexamples and eight controls; both Python
unwatch-fault probes also reproduce the cleanup gap. No production code changed.
Hosted and deployed release gates remain open.


R111-R114 follow the [ordered plan](viewer-r111-r114-plan.md): retire native
intent with its owner, reconcile published input after stale native renders,
normalize equivalent axis-input provenance, and independently release/retry Python
subscriptions after terminal close. R114 also guards all declared dependencies
against retained callbacks reading the released graph. [Results](viewer-r111-r114-results.md)
rate the implementation 4.2/5, with private coupling and external release gates
remaining. Final qualification: 466 frontend tests, 2,055 full Python tests per
stack, three executed notebooks per stack, 43 affected cases per engine/stack,
56 source notebook/template checks and all 34 installed/fresh-wheel source/assets
matching. A preceding broader matrix passes 196 cases per engine/stack before the
last terminal guards; its source record remains separate from final acceptance.
Hosted GitLab jobs remain quota-blocked before runner start; moving the repository
to GitLab is unnecessary because it already resides there.

Pushed R114 production ffcc3ae has quota-blocked
[pipeline 3223430154](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223430154):
all seven jobs failed before runner start. This follow-up records hosted status;
production source and its completed local acceptance remain unchanged.


The [R111-R114 follow-up review](viewer-r111-r114-review.md) rates the result 4.0/5.
Original corrections pass fresh dual-stack verification, but R115 misses valid
whole-axis resets, R116 cannot retry a failed retained-model restoration, R117
leaves slider acquisition outside rollback ownership, and R118/R119 expose narrower
recursive-journal/reconnect liveness gaps. The review distinguishes normal input
loss, conditional fault histories and helper-only impact. Fresh evidence includes
466 frontend tests, 2,055 Python tests per stack, three notebooks per stack,
43 cases per browser engine/stack, 56 source checks and all 34 installed/wheel
source/assets matching; 32 separate native diagnostic histories give 20
counterexamples and 12 controls. A GitHub Actions mirror/pilot could unblock hosted
public-repository CI; migration and other external release gates remain unexecuted.
