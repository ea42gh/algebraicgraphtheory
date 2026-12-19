# R105–R107 results

Baseline: 2384bac. See [the ordered plan](viewer-r105-r107-plan.md) and [the companion notebook](../notebooks/viewer_r105_r107_remediation.ipynb). Raw execution logs, browser lifecycle records, built packages and executed notebooks remain under ignored build/quality and build/executed.

## R105: native viewport publication

Native publication now owns a detached echo snapshot and restores its setting flag in a finally scope. Native and adapter writers share identity-based flag leases: a finishing older writer cannot clear a later owner. Distinct synchronous observer intent enters the existing serialized update queue. The native policy factory owns a cancellable leading/latest-trailing throttle; reconfiguration, abort and terminal removal invalidate callbacks as well as cancelling pending timers. Adapter replacement does not retire the native view publisher.

This is a local replacement of Panel's private viewport publisher factory. It addresses its missing exception-safe restoration and cancellation, while the exact-echo/intent protocol belongs to this viewer. It does not patch Plotly or HoloViews. No dependency floor, batching or public API changed. The private contract is documented in [the boundary inventory](viewer-panel-boundary.md).

Eight new shipped-source cases cover all three policies, exact observer error/accepted-intent recovery, timer cancellation, latest trailing delivery, factory reconfiguration and native abort. The initial four cases fail on the previous implementation. Thirteen native browser cases use actual Plotly relayout, Model observers and public close; timer instrumentation records physical cancellation and checks a released callback without sleeping.


R105 verification: 275 shipped frontend tests pass. Each stack passes 93 browser
configuration and 224 focused ownership/model checks, executes companion/lifecycle/
signal notebooks, and passes fresh source/isolated-wheel smoke. Initial browser
runs pass 54 cases per engine/stack; after writer leases and expanded native
histories, final-source runs pass 22 affected cases per engine/stack (88 passes).
All 54 source notebooks/templates validate and all 34 installed source/asset hashes
match on both endpoints. Strict browser recorders report no unexpected errors and
owned servers complete shutdown. Existing warnings remain visible. Evidence:
build/quality/r105-*. Interim assessment: about 4.0/5, with R106/R107 still open.


## R106: viewport cleanup attempt ownership

Viewport cleanup now owns an in-progress try/finally scope. A synchronous nested
request joins the outer attempt instead of recursively restoring the same binding.
Failure releases that scope for later retry; independent stages and identity
checks still preserve errors and later owners. This aligns the viewport disposal
phase with the camera protocol; R107 will share acquisition/release machinery for
the viewport and native installers, whose lifetimes remain distinct.

All eighteen new shipped-source cases fail on d10bdff and pass with the correction.
They cover both dimensions, update/remove restoration, submit/helper deletion, before/after-effect failures,
retry and saved retired handles preserving successors. Six native browser cases
use uncapped synchronous setter interposition in 2D/3D, then refresh and public
close with a surviving independent caller.


R106 verification: all 293 frontend tests pass. Both stacks execute all three
notebooks and pass fresh source/isolated-wheel smoke. All 34 installed hashes and
wheel/source bytes match (the wheel was rebuilt after a formatting-only edit).
Chromium and WebKit each pass 37 affected cases per stack (148 passes), with strict
error and server-shutdown checks intact. Evidence: build/quality/r106-*. Interim
assessment remains about 4.0/5; transactional installation is the remaining finding.


## R107: transactional viewport and native installation

Both installers now use one acquisition journal. They publish rollback ownership
before providers run, record attempted resources before effects, check cancellation
after provider return, defer physical cleanup while installing, and join reentrant
cleanup. Successful stages complete once; failed releases remain retryable. Original
setup and rollback errors retain their identities in an AggregateError. An incomplete
native attempt blocks viewport acquisition and another native guard layer. Only
successful native installation persists for the view lifetime; adapter retirement
continues to leave those native guards in place.

The native journal owns abort registration, method guards, the publisher factory
and generated setter, plus timer cancellation. Failed attempts restore exact prior
identities without cancelling unrelated live native pending arrays. Saved failed
callbacks are inert. The viewport journal owns queue/flag leases, update/remove/
submit bindings and its cleanup handle. Original-method getters run after ownership
publication. Initializer request delivery requires an active adapter and its exact
submit delegate; a caller's restored submit function is not an initializer target.

Forty-two added shipped-source histories cover all attempted bindings, abort
registration/removal, before/after effects, cancellation, repeated failures, setup
plus rollback errors, blocked replacement, later owners, getter reentry and prior
submit ownership. Against e264dcf, 39 reproduce failures and three remain passing
negative controls; all pass with the correction. The last two also fail against
the earlier R107 implementation before active-delegate request gating. All 336
frontend tests pass. Eighteen native browser cases use the actual viewport-only
initializer, Model request signals, original method identities, saved failed
callbacks, subsequent successful retry, refresh and public close in 2D/3D. The
rollback-failure cases also verify no delivery to a restored caller submit owner.
Native guard acquisition injection uses shipped-source Node tests with a real
AbortController; native live/terminal guard behavior is additionally exercised by
the combined ordinary browser histories.

The initial 18 native transaction cases passed in current Chromium. A subsequent
combined run was deliberately interrupted through pytest SIGINT after the added
submit-ownership finding; fixture finalizers closed its contexts and server. Its
logs remain as superseded evidence, not passing final acceptance. Final-source
notebook/package/browser runs use distinct r107-final paths.



A further structural regression exercises 50 publisher reconfigurations and asserts
one pending timer, one native guard layer and one abort subscription, followed by
zero timers/subscriptions on abort. Journal acquisitions are bounded per installation;
reconfiguration does not append journal resources. Viewport snapshots scale with
axis-range state, not graph size, and no numeric graph buffer or color-map pipeline
changed. These are structural checks, not a fresh full latency/heap benchmark.


## Rating criteria and improvement path

Use the same seven equally weighted criteria as the independent 3.8/5 review.
The engineering self-assessment is **4.1/5**, mean 28.4/7 = 4.057, rounded to one decimal. These
changes directly improve correctness and recovery and share two installation
protocols. They do not remove the private Panel surface or establish new full
latency/heap budgets. Camera acquisition still has its earlier separate protocol;
essential-hook capability checks and the permitted intermediate-version matrix
remain further work.

| Criterion | Stars / 5 | Basis |
| --- | --- | --- |
| Correctness | 4.5 | Native and adapter publication converge; exact errors and recovery pass the targeted histories. |
| Ownership/recovery | 4.5 | Shared attempted-resource transactions, independent releases, deferred/reentrant retirement and retry are verified. |
| Performance architecture | 4.0 | Bounded resources and numeric-buffer design are preserved; no fresh full p95/heap qualification. |
| Maintainability | 3.6 | Two installers now share one journal; camera and substantial private compatibility code remain. |
| Test effectiveness | 4.6 | New producer/phase and multi-fault histories, strict native browser records and complete Python suites pass. |
| Dependency compatibility | 4.2 | Both pinned endpoints and isolated wheels match; not every permitted intermediate/future version is qualified. |
| Release confidence | 3.0 | Hosted execution, deployed OS/spoken AT/physical GPU and full performance gates remain open. |

To improve release confidence further, obtain hosted execution without weakening
gates, then qualify target Windows/macOS browsers, spoken NVDA/VoiceOver behavior
and physical-GPU lifecycle. Rerun representative input-to-paint p95 and retained
CPU/GPU-memory benchmarks, including hidden prewarm cost. These are independent
release gates, not conclusions from Linux headless success.

To improve maintainability, qualify and adopt upstream/public cancellation,
exception-safe viewport publication and settled-camera/lifecycle contracts; remove
one private adapter at a time against the same regression histories. Consolidate
the remaining camera lifecycle implementation only with equivalent failure and
replacement coverage. Compare a small owned frontend prototype with the current
boundary before choosing another rewrite, including binary transport, multi-root
sharing, notebook integration, accessibility and measured performance costs. No
upstream messages, dependency forks or deployed changes are part of this work.


## Final verification


| Stack | Python | Panel | Param | Plotly | Bokeh |
| --- | --- | --- | --- | --- | --- |
| minimum | 3.12.16 | 1.11.0 | 2.1.0 | 5.24.0 | 3.10.2 |
| current | 3.15.3 | 1.11.2 | 2.5.0 | 7.2.0 | 3.10.2 |

R107 final source passes 336 shipped frontend tests. Each dependency stack passes
2,030 full Python tests, plus 93 browser-configuration and 224 focused ownership
checks. Companion, lifecycle and signal notebooks execute on both endpoints; all
54 source notebooks/templates validate. Chromium and WebKit each pass 126 affected
cases per stack (504 passes). The remaining 341 browser cases per engine/stack
were deselected, not claimed as executed. Existing warnings remain visible.
Final-only manifests cover 252 ordinary contexts per stack (504 total), all closed
without unexpected frontend errors. All four owned servers acknowledge shutdown
with zero connections.

All 34 installed Python/JS hashes match the checkout and isolated-smoke wheel bytes
on both endpoints, including six JavaScript assets. Native Panel source contracts
and version snapshots are retained. No dependency floor changed. The structural
resource regression is not a new input-to-paint or retained-GPU benchmark.

Raw logs, failing-source controls, source/wheel/version fingerprints, executed
notebooks and frontend/backend records are retained under ignored
build/quality/r105-r107-evidence/. Final-only proof manifests distinguish ordinary
strict final contexts/server logs from historical, expected-negative and deliberately
interrupted records in the archives. No production error filter, framework remove
recovery shim, forced click, gesture sleep or dependency source fork was added.

This is local Linux headless verification and a scoped engineering assessment;
it does not establish hosted CI, deployed OS, spoken accessibility or physical-GPU
qualification. Private Panel contracts and a separate camera lifecycle implementation
remain the main maintainability limits. The review findings are addressed within
the stated scope; the broader improvement path remains explicit above.


## Commits, hosted execution and workspace state

Implemented and pushed in order on codex/viewer-colormap-pipeline:

- R105: d10bdff — native publication and throttle ownership.
- R106: e264dcf — reentrant viewport cleanup.
- R107: 92a96c4 — transactional native/viewport installation and active request ownership.

Hosted [pipeline 3223040945](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223040945) for source revision
92a96c4 is blocked: all seven jobs report failure_reason=ci_quota_exceeded with
started_at=null. No runner, billing or gate was changed. Local verification is
passing; hosted execution is not green. The final audit documentation adds no
production change and does not substitute for hosted qualification.

Final-only proof manifests contain 504 clean closed ordinary frontend contexts and
four clean acknowledged backend shutdown logs. The two compatibility containers
started for this task are stopped again. Pre-existing course/build services and
unrelated main-checkout edits are preserved. Generated outputs remain ignored;
the committed companion notebook is cleared with Python kernel metadata. No
license choice, public API change or dependency-floor change was made.
