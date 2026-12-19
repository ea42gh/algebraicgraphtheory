# Independent review of R105–R107 and private Panel overrides

Reviewed revision: 0ab69a8 (production implementation through 92a96c4), against
[the R105–R107 plan](viewer-r105-r107-plan.md) and baseline 2384bac. This review
changes documentation only. The original fixes are confirmed, but three P2 gaps
remain. R108 includes a normal delayed-publication history; R109/R110 require
explicit provider fault injection and are not claims about ordinary failure rates.
No P0/P1 defect was established.

## Findings

### R108 — P2: native and owned viewport intents still lack a common order

Locations: [viewport.js](../alg_graphs/alg_graphs/viewport.js), especially lines
85–112, 217–277 and 281–292.

An older native throttle callback can overwrite a newer completed explicit viewport
request. Reproduction on both stacks and both engines:

1. A real Plotly relayout publishes [1,3] under the throttle policy.
2. Another real relayout to [7,9] schedules the native trailing publisher.
3. An explicit model viewport request [11,13] is accepted and fully applied.
   Model and display both equal [11,13].
4. Release the actual older trailing callback, while observing cancellation. It
   was not cancelled: model becomes [7,9], display stays [11,13], setting flag false.

The timer is controlled to establish ordering, not replaced with a synthetic
publisher. The probe respects cancellation and does not force a cancelled callback
to run. There is no injected exception in this history. A real trailing timer can
naturally run after an intervening explicit request; the public shared-viewport
contract therefore still permits model/display divergence. Another root can also
receive that stale model publication.

The publisher generation only changes at configuration/termination. Accepting a
newer owned viewport request does not supersede the pending native publication.
Its later model write is classified as a native echo and suppressed locally even
though the display now belongs to a newer request. The shared flag lease prevents
another writer's flag from being cleared, but is not an intent-ordering protocol.

A second, controlled overlap history exposes the other direction. Hold completion
of a real owned relayout to [1,3], then perform another unmarked real Plotly relayout
to [7,9]. The native publisher returns because _settingViewport is true. After the
owned completion is released, model remains [1,3], display [7,9], flag false. This
history deliberately extends the async completion window; it is not a measured
claim about gesture frequency or native promise timing on every platform.

These are remaining coordination gaps, rather than failures of R105's original
synchronous observer/echo tests. Use one ordering contract for accepted native and
owned intent. A pending older native publication must not overwrite newer accepted
intent, and an independent newer native observation must not be discarded merely
because another writer holds the flag. Cover both directions, shared roots,
replacement and recovery. Do not fix one direction with blanket native suppression
or indiscriminate timer cancellation that drops a newer observation.

### R109 — P2: active publisher reconfiguration is outside the transaction

Location: viewport.js:96–113, compared with initial acquisition at :150–194.

R107 journals the first factory/generated-setter installation. Later policy changes
and native render completions invoke configureViewport directly. It cancels the old
publisher generation and sets the new publisher variable before assigning
this._setViewport. A before-effect assignment failure leaves the old function in
place but permanently invalidates its generation. The controller still reports
ready=true.

Native reproduction injects a one-shot before-effect _setViewport setter failure,
then changes the actual model policy to continuous. The exact original Error is
observable, but a subsequent real Plotly relayout changes display [1,3] → [7,9]
while model remains [1,3]. The old setter is inert. Restoring the provider and
explicitly invoking the factory again recovers publication to [11,13].

All four endpoint/engine jobs reproduce the same state. This requires an injected
binding-provider failure; an ordinary writable native property does not throw.
The new generation invalidation introduces the loss of the previously usable
publisher on this path. Initial acquisition tests and the healthy 50-reconfiguration
resource-budget test do not exercise the active configuration failure phase.

Make active reconfiguration a prepare/commit/retire transition owned by the
persistent native controller, or retain a clearly owned incomplete configuration
with observable failure and retry. Do not unwind the entire native guard lifetime
for a recoverable publisher replacement failure. Preserve the last
usable publisher until replacement can commit, without reviving obsolete timers or
losing newer intent. Cover before/after effects, pending trailing work, policy/render
entry points, later owners and recovery. This is viewer-owned logic in the new
private factory override, not a Plotly/HoloViews rendering bug.

### R110 — P2: timer cancellation failure skips independent native drain cancellation

Location: viewport.js:115–121 and :135–139.

cancelDrains calls cancelViewport before truncating tracked active pending-array
leases and the current native queue. If clearTimeout throws, neither array stage
runs. Terminal state is already set, so new guarded entry points stop, but an
already-running original Panel drain can still issue its next native operation.

The shipped-source probe holds the first operation of a two-item native drain,
queues a native trailing publisher, then faults timer cancellation. Termination
throws the exact expected Error, but releasing the first operation runs the second.
Native browser probes repeat this using Panel's actual _apply_pending_updates and
two real Plotly annotation relayouts: calls=['first','second'], ready=false.
Both 2D and 3D native views reproduce this on both engines/stacks. The 3D probe
explicitly constructs the pending viewport timer through the native setter; it is
not evidence that ordinary 3D camera gestures generate Cartesian throttle timers.

The global timer-provider fault is scoped to the current owned timer ID and is
restored before public close. The diagnostic catches the exact failure directly
at terminate; it demonstrates dispatch after terminal intent, not an observed
post-purge browser crash. Public close afterward and the independent caller both
work. Normal clearTimeout does not throw; this is the documented independent-
cleanup contract under an injected provider fault.

This is a regression in the earlier active-drain cancellation guarantee: R105
places a new potentially failing cleanup stage before the old lease cancellation.
Attempt timer and queue/lease cancellation independently, preserve all failures,
retain timer retry ownership and keep released callbacks inert. Exercise active
and queued arrays, native abort and parent removal, relayout/restyle/mixed batches,
2D/3D and multiple simultaneous cleanup faults.

## Comparison with the plan

| Step | Confirmed | Remaining boundary |
| --- | --- | --- |
| R105 | Exact detached native/owned echoes, distinct synchronous observer intent, exception-safe flag release, writer leases, terminal timer cancellation and healthy reconfiguration all pass. | Flag ownership does not order delayed/native versus owned intent (R108). Active factory replacement can invalidate the live publisher before commit (R109). Timer failure can prevent independent queue cancellation (R110). |
| R106 | Viewport restoration/deletion reentry joins one cleanup attempt; before/after-effect failures remain retryable and preserve successors. | No new counterexample established for the reviewed disposer cases. The common acquisition journal retains this behavior. |
| R107 | Native/viewport acquisition shares attempted-resource journaling, prepublished rollback ownership, deferred retirement, exact aggregate failures and retry. Incomplete setup blocks stacking and caller submit forwarding. | The active factory configuration phase is still a separate success-only protocol (R109). Independent retirement effects do not all share the same error-attempt boundary (R110). |

The implementation was committed/pushed in order and the per-step evidence agrees
with the plan's original acceptance cases. This review credits those corrections.
The missing histories cross publishers and phases; increasing tests around first
installation alone cannot establish the complete native-view lifetime contract.

## Hack and architecture audit

The code contains deliberate private compatibility workarounds. The active native
pending-array lease truncation is particularly implementation-dependent: it relies
on Panel detaching the exact array synchronously and checking its remaining length
between awaited operations. It avoids copying/forking the native queue, but it is
not a public cancellation API. Keep it version-qualified and removable.

R105 now replaces Panel's private publisher factory/generated setter and implements
its own cancellable leading/latest-trailing throttle. This is a small local owned
algorithm, not a global throttle/prototype patch, but it increases the maintained
frontend contract. R109 demonstrates why active replacement needs the same rigor
as installation. The installed Panel implementation lacks the exception-safe flag
and cancellable throttle contracts required here; upgrading the transport floor to
Python 3.12 / Panel 1.11 does not itself provide those unrelated viewport guarantees.

Other private boundaries remain model/root/parent acquisition and cache leases,
serialization/source equality, figure message hooks, camera layout/scene reads,
viewport/native promise coordination, and accessibility/focus/tab render adapters.
Inspection of the Python compatibility modules found no new production change in
R105–R107 and no new numerical-buffer/color-map materialization path. Container
copies still detach mutable wire structures while retaining numeric buffers; the
viewport snapshot is small axis state, not a graph-sized copy.

The shared journal improves two installers. Camera acquisition still has an earlier
separate implementation of the phase protocol, and active publisher replacement
still has no transaction. These parallel protocols are the main maintainability
weakness. Essential native methods also continue to be skipped if absent instead
of failing an explicit capability contract; the plan already records that debt.

No new global prototype patch, dependency source fork, forced click, production
error filter or gesture sleep was found. Error aggregation/microtask reporting
preserves native parent progress and error observability; it is not an error
filter. Accessibility's local keyboard preventDefault handlers are ordinary key
handling, not global error suppression. The trusted tab factory's new Function
isolates ReactiveHTML scope and retains the existing CustomJS/CSP constraints;
this review found no user-input source evaluation in it. The camera frame loop is
interaction-bounded, not permanent polling. These observations do not make the
private surface low risk or establish all platforms/CSP deployments.

## Verification

Fresh review verification:

- All 336 shipped frontend tests pass on Node 25.2.1.
- Both endpoints pass 93 browser-configuration and 224 focused model/ownership
  Python checks (317 per stack).
- Chromium and WebKit each pass all 126 existing affected cases per stack
  (504 passes; 341 other browser cases deselected per job).
- The companion, lifecycle and signal notebooks execute on both stacks. All
  54 source notebooks/templates validate; existing warnings remain visible.
- All 34 installed Python/JS hashes match the checkout on both endpoints. The
  preceding isolated-smoke wheels still match every source/asset byte and their
  recorded wheel hashes. Native Panel source/contract fingerprints are retained.
  No package source, asset or dependency bound changed in this review.

Both endpoints use Bokeh 3.10.2 / Playwright 1.66. Minimum is Python 3.12.16,
Panel 1.11.0, Param 2.1 and Plotly 5.24; current is Python 3.15.3, Panel 1.11.2,
Param 2.5 and Plotly 7.2. Endpoint results do not qualify every permitted later
Panel/Bokeh release or the full version Cartesian product.

Five native diagnostic histories per endpoint/engine reproduce the findings
(20 histories): stale trailing publication, the controlled native-during-owned
window, active setter replacement failure, and timer/drain failure in 2D/3D.
Actual Plotly operations, Model policy/viewport signals and native Panel drains
are used. Expected provider errors are caught exactly by the diagnostic caller;
no production error filter or remove recovery wrapper is installed. Recovery
and subsequent public close/independent caller survival are checked explicitly.
These diagnostics establish counterexamples, not passing desired-behavior tests.
The first timer-fault attempt targeted an obsolete timer already replaced by a
native callback and acted as a cancellation control; final instrumentation tracks
the current timer through the first native operation. Initial logs remain retained.

Final review-only proof manifests cover 252 clean closed ordinary frontend contexts
per stack (504 total), plus four clean acknowledged ordinary server shutdown logs.
All 20 diagnostic contexts close with no unexpected frontend errors, and the four
owned diagnostic servers acknowledge zero connections and exit zero. Contexts
containing deliberately expected error controls in the existing suite retain their
separate strict negative assertions; historical archives are not all passing
current acceptance records.

The complete 2,030-case Python suites, fresh wheel builds/installations, full
467-case browser suite, and latency/retained-memory benchmarks were not rerun for
this review. Previous implementation evidence covers its full Python/package
checks, and fresh hashes/byte comparisons confirm the same source and wheels.
This review's fresh checks qualify the stated scope, not target OS, spoken AT,
physical GPU or every allowed dependency version.

Raw native app/driver/server sources, Node probes, typed result/strict error JSON,
ordinary acceptance records, executed notebooks, source/wheel comparisons and
hosted status are retained under ignored build/quality/review-r105-r107-evidence/.
Production code and passing tests remain unchanged.

## Rating: 3.9/5

Engineering judgment using the same seven equally weighted criteria. Mean 27.3/7
= **3.9/5**. The prior 4.1 was an implementation self-assessment before these new
histories. Original fixes are credited; ordinary delayed-publication divergence
and the two conditional recovery regressions reduce confidence in the full boundary.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| Correctness | 4.1 | Original cases pass; cross-producer viewport histories still diverge. |
| Ownership/recovery | 4.0 | Shared acquisition/reentrant cleanup improves; active replacement and independent cancellation remain incomplete. |
| Performance architecture | 4.0 | Bounded healthy resources and numeric buffers are preserved; no new full p95/heap qualification. |
| Maintainability | 3.5 | Two installers share a journal, but private coupling and parallel active/camera protocols remain. |
| Test effectiveness | 4.5 | Strong strict multi-stack checks; producer/phase combinations still escape existing tests. |
| Dependency compatibility | 4.2 | Both pinned native contracts match; not the complete permitted version/platform space. |
| Release confidence | 3.0 | Hosted quota, deployed OS/spoken AT/physical GPU and full performance gates remain open. |

## How to improve the rating

Address R108 first with an explicit accepted-intent ordering model across native
and owned producers. Then make active publisher reconfiguration transactional
(R109), and split independent terminal cancellation stages (R110). Turn the exact
counterexamples into desired-behavior regressions, including replacement, shared
roots, trailing callbacks, real native drains, fault recovery and error identities.
Keep the supported provider-fault/reentrancy model explicit and finite: R109/R110
are judged against the plan’s broad recovery guarantees, not ordinary native API
failure rates. Any intentional narrowing should be documented and reflected in
those guarantees. R108 needs no injected throwing provider.
A corrected and independently verified boundary could support roughly 4.2/5;
additional passing test counts alone do not justify that increase.

For 4.5+, reduce the private contract surface using qualified public/upstream
cancellation, publication and settled-camera APIs, with removal tests for each
adapter. Consolidate the remaining phase implementations only with equivalent
lifetime/failure coverage. Obtain hosted execution without weakening gates, verify
target Windows/macOS browsers and spoken AT, test physical-GPU disposal, and rerun
representative input-to-paint p95 and retained CPU/GPU-memory budgets, including
prewarm cost. Compare an owned frontend prototype against those complete transport,
sharing, notebook, accessibility and performance requirements before choosing a
further rewrite. No upstream messages or deployments are part of this review.


Reviewed-revision hosted [pipeline 3223043062](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3223043062)
remains blocked: all seven jobs report ci_quota_exceeded with started_at=null.
No runner, billing or gate was changed. Local acceptance is not green hosted CI.
Review-started compatibility containers are restored to stopped state after evidence
collection; pre-existing course/build services and unrelated main-checkout edits
are preserved. No generated notebook outputs are committed.
