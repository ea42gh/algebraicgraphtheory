# Independent review of R115–R119

Reviewed revision: 2ca6e49; production implementation: 22f0ef0. Compared with
[the ordered plan](viewer-r115-r119-plan.md), its 52b7b51 baseline, all six
implementation commits and [the implementation results](viewer-r115-r119-results.md).
This review leaves production code and shipped tests unchanged.

## Findings, in priority order

### R120 — P2, conditional: after-effect callback registration is still unowned

Locations: [subscriptions.py:108](../alg_graphs/alg_graphs/subscriptions.py#L108),
[slider_commits.py:73](../alg_graphs/alg_graphs/slider_commits.py#L73).

The ledger records a disconnector only after param.watch, button.on_click or
pane.watch_change returns. A provider that installs the callback and then raises
leaves no recorded release. R119's post-return terminal check cannot cover that
history. R117 stages the initializer and ledger, but the ledger cannot release an
acquisition whose native handle never returned.

Both pinned Python stacks reproduce all three registration routes in a mounted
GUI. After disconnecting its old watchers, narrowly fail the exact native provider
after registration during _install_watchers. The original ValueError is reported,
watchers_installed is false and the ledger is empty, yet one owned callback remains.
Changing that source still changes the open GUI: node color becomes #123456,
force_3d changes from true to false, or height changes from 600 to 610. Repeated
public close leaves the unrecorded callback registered; the closed-owner guard
correctly makes it inert at that point. Before-effect controls leave no callback
and no parameter change.

A separate public view().get_root(Document()) probe fails the native commit
watcher registration after its effect. Failed initializer models are drained and
disposed, but its commit watcher remains registered even after a successful
remount and two public closes. The old slider IDs are no longer current, so this
probe does not establish a successful stale slider commit against the remounted
GUI. It does establish incomplete explicit subscription release.

This registration boundary predates R119. The new guards improve returned-handle
reentry but do not make native acquisition atomic. The R117 test's subscription
fault wraps _Subscriptions.watch after that method has already recorded ownership,
so it misses the earlier native-provider boundary. This is scoped provider fault
injection, not evidence that healthy Param normally throws after registration.
Captured widgets/initializers are deliberately retained for observation; no
process-wide graph-buffer leak is claimed.

Prepare exact callback ownership before calling the provider. On failure, release
only that prepared callback/handle, preserving caller and reentrant foreign
registrations and original/rollback errors. Cover native Param, click and Bokeh
before/after effects, open-owner failure, terminal reentry and remount. A broad
before/after watcher-list difference is insufficient ownership attribution.

### R121 — P2, conditional: rollback cancellation loses unenrolled cleanup stages

Locations: [slider_commits.py:100](../alg_graphs/alg_graphs/slider_commits.py#L100),
[lifecycle.py:16](../alg_graphs/alg_graphs/lifecycle.py#L16).

The slider cleanup journal is populated by sequential run calls. Its local
CleanupErrors catches Exception, while construction rollback opts into
BaseException only outside that routine. If the first subscription release raises
KeyboardInterrupt, execution exits before initializer disposal, initializer model
cleanup and wrapper-cache cleanup have even been enrolled.

After repairing the provider, the next retry completes only the enrolled release.
The empty journal is then treated as complete and root/initializer ownership maps
are discarded. Both stacks reproduce this for before- and after-effect unwatch
cancellation during rollback of a deliberately failed model acquisition. After
two repaired public closes: closed=true, pending=0 and service_roots=0, while the
captured slider service still has one cached model and the captured initializer
has one model with disposed=false. Its commit watcher is gone. Ordinary
RuntimeError cleanup-fault controls finish all stages and drain those caches.

The initial acquisition and cancellation errors are reported; this is not silent
error swallowing. The defect is false completion after a later repair. It does
not require actual process termination: the diagnostic raises and catches one
exact cancellation object. It does not establish an orphan frontend renderer,
because the failed mount was never published. The sequential journal-enrollment
assumption predates R117; the new staged rollback still fails this cancellation
boundary despite the plan's cancellation/retry goals.

Enroll the complete release inventory before invoking any fallible stage. Apply
an explicit cancellation policy throughout acquisition rollback, preserve the
primary and independent cleanup failures, and discard owner maps only after all
stages finish. Test repair followed by public close, inspecting disposed state,
model caches, roots and pending inventories rather than only pending_count.

### R122 — P2, conditional: native viewport publication commits before its effect

Location: [viewport.js:161](../alg_graphs/alg_graphs/viewport.js#L161).

publishViewport marks published=true, clears the owner and advances committed
before assigning model.viewport. If that exact write fails before effect, the
shared protocol state claims publication that never occurred. Repairing the
setter and repeating termination does not repair it: retirement sees a published
ownerless input and there is no restoration release to retry.

Real Plotly/Bokeh diagnostics on Chromium and WebKit on both stacks establish:

1. Publish [1,3] under continuous policy, or [2,4] as the committed prime of a
   throttled publisher.
2. Submit real native [7,9] input. Narrowly fail its model setter before effect;
   for throttle, invoke the captured native timer under the same exact error check.
3. Repair, terminate the publishing native owner twice, and settle surviving views.
4. The model and both surviving displays retain [1,3] or [2,4], but accepted and
   committed snapshots are [7,9], published=true and restorationPending=false.

No-fault and after-effect controls converge at [7,9], with the original injected
error still reported for the after-effect case. Across the four engine/stack
combinations this is 24 native histories: eight counterexamples and 16 controls.
Every context closes without unexpected frontend errors, and all four owned
servers acknowledge zero connections. The shipped-JS diagnostic independently
has one failing before-effect case and one passing after-effect control.

This regular publication path predates R116. R116 repairs retained-model
restoration, including the later projection interaction, but does not cover this
adjacent publisher's false commitment. The probe deliberately injects a property
provider failure; it is not a claim that ordinary zoom commonly fails.

Treat publication as an owned transaction. Commit only an effective write, while
preserving newer intent submitted synchronously by observers. Distinguish
before/after effects, retain unfinished work until repair or supersession, and
keep exact errors and independent cancellation observable. Simply moving flags
after assignment without sequence checks would break observer reentry.

### R123 — P3, conditional: a handle added during release escapes terminal rollback

Locations: [subscriptions.py:139](../alg_graphs/alg_graphs/subscriptions.py#L139),
[graphvisualization_gui.py:783](../alg_graphs/alg_graphs/graphvisualization_gui.py#L783).

The release phase snapshots disconnectors. An exact unwatch provider can remove
its old handle, register a different owned handle while the owner is still open,
and then close the GUI. No provider throws in this history. Recursive close
correctly joins the active release, but the outer snapshot never visits the new
handle. The post-release closed-state check is outside the installation rollback
try block, so installation stops without arranging release of that late handle.

Both GUI and pane ledgers reproduce this on both stacks. Reconnect reports the
expected terminal RuntimeError; after two more public closes, installed=false and
pending=0, but that ledger still has one disconnector and its late watcher is
registered. The closed-owner guard makes the callback inert. This is an internal
reconnect/provider-reentry diagnostic, not an observed ordinary control failure
or measured graph-buffer leak. It extends R119's existing release/close case with
one successful owned acquisition before close.

Make the installation/release transaction account for handles acquired during
release. Define whether such acquisitions are rejected or explicitly staged,
and never report a release complete while owned entries remain. Preserve caller
registrations and recursive joining. Cover both ledgers and repeat public close.

## Comparison with the plan and regressions

| Planned work | Review assessment |
| --- | --- |
| R115 | Listed flat/indexed/nested range, autorange and whole-axis reset inventory passes, including owned/native-render overlap. Non-range controls remain subordinate in tested histories. |
| R116 | Exact retained restoration, before/after effects, getter/setter reentry, supersession and retained projection follow-through pass. Normal native publication still has R122. |
| R117 | Staged model ownership, ordinary cleanup failures, primary cancellation, two roots and late effects pass. Native registration and cancellation during cleanup remain incomplete (R120–R121). |
| R118 | Original-entry retry and shared attempt identities fix completed-sibling duplication. Nested failures wait for a later pass; no new helper-level counterexample was established. |
| R119 | Returned-handle liveness and commit checks stop the original missing-control error. Registration throws and acquisition during release remain outside complete rollback (R120/R123). |

The original fixes remain useful; this review establishes no ordinary happy-path
regression in them. The findings are remaining failure/reentry boundaries, with
pre-existing mechanisms called out above rather than attributing every adjacent
issue to the new changes.

The independent retainedOracle is genuinely separate from adapter machinery, but
it folds only commit/input/retire events to an accepted range. It does not model
failed physical writes, pending restoration, publication flags or cleanup-stage
inventory. Existing tests inspect some of those separately, but this is a small
logical oracle, not the full cross-phase protocol model needed to prevent the
remaining gaps. The implementation report correctly disclaims exhaustive modeling.

## Hacks, dependency coupling and performance

Existing maintained compatibility workarounds remain substantial: native viewport
publisher/throttle replacement, private promise/flag/queue guards, exact detached
pending-array truncation, private Panel model/serialization/cleanup hooks and
Plotly scene capture. Their semantic dependence matters more than method-name
availability. Passing Panel 1.11.0 and 1.11.2 does not establish the whole allowed
Panel/Bokeh range or target platforms.

The reviewed changes add explicit state/ownership rather than a production global
prototype patch, dependency-source edit, browser-version sniff, forced click or
permanent polling loop. No new broad frontend error filter or skipped gate was
found. The cancellation hole is an inconsistent inner error policy, not a hidden
error filter. Scope-limited provider faults in tests/probes restore their exact
provider in finally and are diagnostic instrumentation.

The camera CI fixture correction is justified: hold the exact detach fault until
explicit repair, then check retirement/recovery. A one-shot fault could legitimately
finish on an asynchronous retry before the old pending-state assertion. The new
test checks every observed negative error against the expected camera failure;
strict unrelated frontend/backend error guards remain. This does not prove that
all future frontend timing combinations are deterministic.

Palette immutability, bounded caches and numeric-buffer ownership are unchanged.
The new retained snapshot is axis-sized, and retry/acquisition work is at lifecycle
boundaries. No new graph-sized copy was added to the normal color-map update path.
Structural/GC tests establish their tested ownership properties; they do not
measure representative p95, retained browser heap or physical GPU bytes. The
counterexamples above are viewer-owned contracts, not established upstream
Plotly/HoloViews defects.

## Rating: 4.2/5

Same seven equally weighted criteria: 29.1 / 7 = 4.16, rounded to **4.2/5**.
This is below the implementation's 4.3 self-assessment and above the preceding
independent review's 4.0. Input handling and hosted qualification improved;
conditional ownership/publication gaps limit the stronger completion claim.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.5 | Original reset/restoration histories converge; failed ordinary publication can still claim a nonexistent commit. |
| Ownership/recovery | 4.2 | Staged ownership and terminal guards help; unreturned registrations, incomplete inventories and late handles remain. |
| Performance architecture | 4.0 | Bounded healthy caches/buffers remain; no fresh representative latency/heap/GPU budgets were qualified. |
| Maintainability | 3.7 | Explicit journals improve reasoning; private coupling and cross-phase completion contracts remain complex. |
| Test effectiveness | 4.5 | Strict dual-stack native coverage is strong, but fault location/type and late enrollment combinations still escape. |
| Dependency compatibility | 4.4 | Qualified endpoints and fresh packages pass; broader allowed versions/platforms remain unqualified. |
| Release confidence | 3.8 | Hosted CI exists; spoken accessibility, target-platform, physical GPU/performance and author license/release gates remain. |

Fix R120–R123 with before/after-effect and reentrant regression controls. Enroll
resources before their first possible effect; commit logical success only after
physical success; report unfinished inventories honestly. Expand the independent
oracle with physical write/effect/failure/retirement/retry and resource states,
checking intermediate states as well as final ranges. Useful completion invariants
include: failed open-owner installation leaves no newly active owned callback;
repaired successful close leaves no undisposed model cache outside a retry
inventory; published viewport state matches the effective model write; and a
terminal release cannot claim completion while its owned ledger still has handles.

For 4.5+, define supported upstream publication/cancellation/lifecycle contracts
and prove private adapters removable. Qualify broader versions or bound release
support to tested combinations. Complete native Windows/macOS and spoken AT
checks, physical GPU disposal and matched representative 2D/3D p95/retained-heap
budgets including shared roots/prewarm. Reduce redundant expensive browser
histories through stronger protocol-model tests while retaining real payload and
error/shutdown boundaries. More isolated tests alone do not justify five stars.

## Follow-up CI and fresh verification

Follow-up [50636413699](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50636413699)
completed **all seven jobs successfully** at documentation-only revision
2ca6e49. The code is unchanged from the preceding green 22f0ef0 run. Both stacks
pass 2,088 Python tests, 57 source checks, all 56 notebook executions and fresh
package smoke. Each of four browser jobs passes all 597 cases, including shutdown;
the Node 22 job passes all 495 shipped JavaScript cases. This independently
repeats the formerly intermittent minimum WebKit camera-retirement cases.

These hosted passes establish the shipped regression inventory, not the absence
of the new counterexamples above. This review commit changes documentation only;
its automatically triggered workflow is a separate run from this completed result.

| Fresh local check | Current | Minimum |
| --- | --- | --- |
| Full Python suite | 2,088 passed | 2,088 passed |
| Notebook/template source checks | 57 passed | 57 passed |
| Companion, lifecycle, signal notebooks | 3 executed | 3 executed |
| Affected Chromium matrix | 84 passed | 84 passed |
| Affected WebKit matrix | 84 passed | 84 passed |
| Fresh editable / isolated-wheel smoke | Passed | Passed |
| Installed/fresh-wheel Python/JS source assets | 34 files match | 34 files match |

All 495 shipped JavaScript tests pass. The separate publication diagnostic has one
failing case and one passing control. Across both pinned stacks, qualified Python
probes have 16 counterexamples and 12 controls; native publication probes have
eight counterexamples and 16 controls. These are deliberately injected boundary
histories, distinct from passing shipped regressions and performance samples.
Raw probes, logs, JUnit, executed notebooks and fingerprints remain ignored under
build/quality and build/executed. No failed counterexample was converted into a
passing correctness assertion in the shipped suite.


The fresh regression and diagnostic servers have separate shutdown proofs: four
owned servers per stack (eight total) acknowledge zero connections and pass the
strict backend log check. Diagnostic contexts all close without unexpected
frontend errors. The task-started compatibility containers were returned to their
original stopped state after evidence collection; existing course/build services
and unrelated main-checkout work were preserved.
