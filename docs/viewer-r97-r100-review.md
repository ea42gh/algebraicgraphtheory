# Independent review of R97-R100 and the private Panel boundary

Reviewed source: 25dbe16 (implementation through 89dd9b1), against baseline
5b6f09e and the [R97-R100 plan](viewer-r97-r100-plan.md). This review does not
change production code. The original four corrections work in their tested
histories, but four additional P2 findings prevent treating the lifecycle
boundary as complete. No P0/P1 issue was established in this review.

## Findings

### R101 - P2: an active native pending-update drain can dispatch after close

Location: alg_graphs/alg_graphs/viewport.js:10-24, especially the entry guard
around _apply_pending_updates. Installed Panel models/plotly.ts:460-482 contains
the native async drain on both endpoints.

The wrapper checks terminal state only when entering the native method. Once
that method is awaiting its first Plotly operation, removing the view does not
stop the native loop from dispatching its next operation. Guarding the entry
point again cannot intercept an already-running continuation.

Native 2D/3D probes stage an ordered pending array-insertion history, hold the
first real Plotly.relayout completion, invoke public close, verify Bokeh abort
and destroyed state, then release the first completion. The next native relayout
still dispatches against the purged container and rejects with a TypeError in
both engines/stacks. There is one new native dispatch after purge. A drain not
yet entered is correctly blocked by the existing guard.

The probe stages native pending state rather than claiming an ordinary GUI
control always creates this timing. Repeated annotations[0] insertions are valid
ordered entries: Panel's queue_update deliberately preserves item-array writes.
This is distinct from cancelling an already-issued Plotly operation: the failure
is a new dispatch after terminal removal. Existing R97 tests hold initial/react
completion or invoke a drain after removal, not a drain already in progress.

Require terminal checks at each continuation/dispatch boundary, preferably in an
upstream cooperative native lifecycle contract. Preserve native queue ordering
and error propagation; do not fix this by globally intercepting Plotly calls.

### R102 - P2: final publication drops newer intent without adapter replacement

Location: alg_graphs/alg_graphs/viewport.js:103-110 and :125-128.

Final commitment sets applying=false while _settingViewport remains true. If a
synchronous viewport observer submits a different range in that interval, the
same adapter's update method treats it as self-observation and returns without
queuing it. Nothing resubmits that accepted model value after the flag clears.

Both endpoint engines reproduce one relayout with model range [7,9] but native
range [1,3], after both chains settle. The R100 replacement case passes because
retirement releases the old flag and installs a different closure. That does not
cover a newer request handled by the current adapter. No replacement, fault
injection or failed native provider is required for this counterexample.

Suppress the exact owned publication echo, while accepting distinct newer intent.
Require model/display convergence for both the same generation and replacement,
including equal-native-range and later recovery controls.

### R103 - P2: failed camera installation leaves live, unowned callbacks

Location: alg_graphs/alg_graphs/camera_pane.js:103-113 and :176-179.

DOM/Plotly listeners are acquired before the disposer and method bindings are
published, with no installation rollback. If a later registration throws after
its effect, the install exits with no disposer for those earlier resources.
Framework retirement cannot mark their closure retired. A subsequent successful
installation owns different functions and cannot remove the orphaned listeners.

A native one-shot failure after container.on registers the first camera listener
leaves six DOM listeners without a helper. A retained wheel callback publishes a
camera observation after framework retirement; a fresh install followed by
public close still leaves those original six DOM listeners, and that old callback
publishes once more even after public close. The shipped-source
probe reproduces the same missing ownership, including publication and surviving
listeners after retry. This is an existing installation gap exposed by the new
retirement contract, not a new Plotly algorithm bug.

Make acquisition transactional: establish cleanup ownership before externally
observable registration, roll back every acquired stage on failure, retain
retriable incomplete ownership if rollback fails, and preserve the original
installation error alongside rollback failures. Test before/after-effect failures
at each registration/publication stage, then retire, retry and close.

### R104 - P2: camera cleanup is retryable but not reentrancy-safe

Location: alg_graphs/alg_graphs/camera_pane.js:120-128 and :145.

A stage is marked completed only after its external cleanup action returns.
During that action, cleanupComplete is still false. If a caller's cleanup hook
reenters the same disposer, it starts the same stage recursively. The immediate
retired flag stops gestures but does not stop recursive disposal.

Wrapping wheel removeEventListener to reenter the disposer yields more than
1,000 recursive detach calls and stack exhaustion on both stacks/engines. Errors
surface as RangeError or AggregateError containing RangeErrors. Restoring the
hook and retrying then succeeds. No recursion cap is injected in the native
probe. This requires synchronous cleanup interposition; an ordinary unwrapped
DOM listener removal does not itself reenter.

This is a regression in the R99 transition from retired-only early return to
cleanupComplete-only early return. The same controlled reentrant hook invokes
wheel cleanup once without error against pre-R99 c9664e1, versus repeated calls
against the reviewed source. Add explicit in-progress disposal/stage
ownership while retaining retry after the outer call unwinds. Active, disposing,
retired-incomplete and complete are different states. Reentrant cleanup should
join/defer to the current attempt, not recurse or declare unfinished work done.

## Comparison with the plan

| Step | Confirmed result | Remaining gap |
| --- | --- | --- |
| R97 | Stable native guard identity, live replacement, terminal entry dispatch and initial/refresh completion controls pass. | R101: an already-entered native drain has unguarded subsequent dispatches. |
| R98 | Real parent publication continues and exact cleanup errors remain observable; explicit disposer retry still works. | No new reporting-channel defect established; failed native-provider repair remains outside its documented guarantee. |
| R99 | Old callbacks are inert after successful installation retirement; staged detach failures retry and preserve later owners. | R103 installation ownership is not atomic; R104 in-progress cleanup reentrancy is missing. |
| R100 | Final-commit replacement accepts newer intent and old completion preserves later flag ownership. | R102: distinct newer intent in the same generation is still mistaken for an echo. |

Per-step notebooks, tests and pushes were recorded. The issue is the acceptance
state space, not absence of implementation. Sequential dispose/retry and
replacement tests do not prove reentrant disposal or same-generation final
intent. A guarded async entry does not prove all its later native dispatches.

## Private overrides and hack audit

The [boundary inventory](viewer-panel-boundary.md) is useful and candid about
maintenance debt. Static inspection and fresh endpoint probes found no new global
prototype patch, dependency source fork, forced click, gesture sleep or production
error filter in R97-R100. R98's queueMicrotask reports the original error or a
typed aggregate; it does not silence failures. Negative test recorders remain
active through context closure and assert expected errors. The camera frame loop
is interaction-bounded, not permanent polling.

The integration nevertheless contains substantial per-native-view monkeypatching:
full viewport-method replacement and native promise-chain coordination; persistent
render/resize/completion guards; scene-camera reads/layout interception; shared
tab header hooks; and Python model acquisition/link/cleanup overrides. Numeric
buffer preservation and NaN-aware serialization are sensible measured boundaries,
but their private contracts still need endpoint qualification. The trusted tab
factory's new Function isolates ReactiveHTML scope; it is a deliberate dynamic
code boundary with the normal CustomJS/CSP deployment constraint, not arbitrary
user-input evaluation.

Private use is not automatically a defect, but method-entry wrappers cannot
supply cancellation inside native async code. R101 demonstrates that architectural
limit. Camera and viewport adapters also have partially different ownership/state
protocols; R103/R104 show why adding isolated flags is not enough. Prefer a small,
explicit lifecycle protocol and verified upstream hooks. An owned frontend is a
separate cost/maintenance decision, not an automatically safer rewrite.

Additional nonblocking debt: essential native guard methods are skipped when
missing (viewport.js:14), while package bounds admit later Panel/Bokeh releases.
Both tested endpoints currently expose the expected hooks. Capability/contract
checks should make future incompatible changes explicit, rather than silently
claiming a partially installed boundary. The compatibility guide's introductory
three-assets/33-cases wording is stale; its later history is not a substitute for
a current inventory. The source/wheel smoke imports slider_commits (which loads
its asset) but its explicit asset report omits slider_commits.js. Neither
observation establishes a missing packaged asset in the tested wheels.

## Verification and limitations

Fresh review checks pass on both endpoints:

- All 198 shipped frontend cases pass.
- 93 browser-configuration and 210 focused model/ownership Python checks pass per
  stack (303 per stack). Existing deprecation warnings remain visible.
- 43 existing affected browser cases pass per engine/stack (172 passes total;
  341 other browser cases deselected per job), with strict frontend recording
  through context close and acknowledged backend shutdown.
- Companion, lifecycle and signal/camera notebooks execute on each endpoint;
  all 52 notebook/template sources validate.
- All 34 installed Python/JS source hashes match the reviewed checkout. The
  expected private Python hooks are present on both endpoints. Installed Panel
  native source snapshots are retained. No dependency bound changed.

Five final native scenarios per engine/stack reproduce the four findings
(20 reproduced counterexample histories total), including both dimensions for
R101. They use actual native views and Plotly operations; R101 stages valid native
pending array-insertion state, R103 injects a one-shot after-effect registration
failure, and R104 supplies a reentrant cleanup hook. Those conditions are explicit,
not ordinary-control failure-frequency claims. Awaited failures are retained in
the reports; there is no production error filter or recovery shim. Every native
context closes, its page-error/crash record remains empty, and each probe server
acknowledges zero connections and exits zero. The defects are demonstrated by
the state/dispatch/rejection records, not by ignoring unexpected runtime errors.

The initial exploratory queue used repeated scalar title writes; final evidence
uses item-array insertions that Panel deliberately preserves in order. An initial
probe assumed stack exhaustion always appeared as a root RangeError; the native
channel can aggregate it, so final checks inspect typed aggregate leaves. Initial
logs remain distinguishable from final acceptance evidence. The additional R103
post-public-close publication is also verified in all four final native jobs.

This review did not rerun the entire 2,016-test Python suite, rebuild unchanged
wheels, run every browser case, or perform fresh full latency/heap benchmarks.
The preceding implementation evidence covers its full Python/package checks;
these fresh checks and source fingerprints qualify the reviewed runtime scope.
Numerical/headless notebook success alone does not establish frontend correctness.

Raw shipped-source probes, regression-origin comparison, native app/driver/server,
final JSON records, backend logs, executed notebooks, source/version fingerprints,
Panel source snapshots and ordinary frontend records are retained under ignored
build/quality/review-r97-r100-evidence/. The archives also contain historical
frontend records, not all of which are current passing acceptance evidence. The
review-started compatibility containers are stopped; existing course/build
services and unrelated main-checkout changes are preserved.

Hosted pipeline for reviewed 25dbe16:
[3222656638](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3222656638).
All seven jobs have failure_reason=ci_quota_exceeded and started_at=null. This is
an execution blocker, not green hosted CI. No billing, runner or gate changed.
Deployed OS, spoken assistive-technology, physical-GPU lifecycle and full p95/
retained-memory release gates remain open.

## Rating and improvement priorities

Independent engineering judgment using the same seven equally weighted criteria;
this is not a formal certification. Mean 26.5/7 = 3.79, rounded to **3.8/5**.
It credits the original corrections and stronger real-parent evidence, while
accounting for these additional histories. The implementation's 4.0 was a
self-assessment before these probes.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 3.9 | Original cases pass, but terminal dispatch and final intent are not complete. |
| Ownership/recovery | 3.8 | Parent reporting and retries improve; acquisition rollback and reentrant cleanup remain incomplete. |
| Performance architecture | 4.0 | Bounded camera segments remain useful; terminal work can still dispatch and full p95/heap gates remain unqualified. |
| Maintainability | 3.3 | Documented scoped boundaries help, but asynchronous internals and differing lifetime protocols remain complex. |
| Test effectiveness | 4.4 | Strong native negative controls and both endpoints; missing phase combinations still admit counterexamples. |
| Dependency compatibility | 4.1 | Current hooks and assets match both endpoints; not the whole permitted version Cartesian product. |
| Release confidence | 3.0 | Hosted execution and deployed OS/AT/physical-GPU qualification remain open. |

First address R101-R104 with desired-behavior regressions and native/model/cleanup
invariants tested together. Add model-based whole-lifetime sequences across
installation, pending native work, dimensions, observers, faults, reentrant
retirement and replacement, rather than only one new happy path per finding.
This could support about 4.2 after independent verification.

For a durable higher rating, obtain public/upstream render/removal/settled-camera
contracts, test each hook with its local workaround removed, and fail explicitly
when required capabilities change. Refresh the compatibility inventory and keep
fresh isolated-package evidence. A 4.5+ release assessment also needs green hosted
jobs without weakened gates, full deployed browser/OS checks, spoken accessibility
and physical-GPU lifecycle checks, plus representative full input-to-paint p95 and
retained-memory measurements. Passing counts alone cannot supply those claims.
