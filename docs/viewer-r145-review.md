# Review of R145

Reviewed exact `7c8a520407a8dd66e44673910bb5a44e04609cc5` on 2026-12-27
against the [R145 plan](viewer-r145-plan.md),
[implementation results](viewer-r145-results.md), baseline dac6602 and review
8c1182a. Scope is the complete R145 diff, its shared audit/helper call paths,
notebook model/cleanup cells, core-isolation boundaries and qualification claims.
This review changes documentation only; review observers remain ignored artifacts.

**Latest review:** the [repeat review of 3cdb765](#repeat-review-of-3cdb765)
confirms the subsequent seven-job run is fully green and retains **4.7/5**.
The original review below preserves its earlier pending-CI assessment.


**Assessment: 4.6/5 (32.5 / 7 = 4.64). No new actionable correctness defect was
found in this scope. R145 is addressed.** No new remediation number is assigned.
The remaining work is release qualification, performance budgets and reducing
private integration debt, rather than a newly reproduced viewer regression.
Final-source full hosted completion is still a separate requirement.

## Findings and plan comparison

The original audit could silently inspect General under another requested tab's
name. It now uses the existing readiness-aware tab helper, requiring the exact
requested header selected. Before axe runs, nonempty header/panel IDs, one
visible panel, matching aria-controls and reciprocal aria-labelledby are checked.
The subsequent exact-name role locator binds keyboard traversal to the requested
panel. This establishes the identity prerequisite the original audit lacked.

| Planned obligation | Review conclusion |
| --- | --- |
| Keep all six tabs, both dimensions, actual axe and keyboard assertions | Complete. The original audits delegate to a shared procedure; raw axe results, every-control traversal and final focus assertion remain. Fresh independent observation confirms the healthy path actually runs both stages. |
| Reject lost input on every nondefault tab | Complete. All five names and both dimensions are covered. Only the matching native click is omitted; General remains selected and axe must not start. No backend selection is used to pass these cases. |
| Reject inconsistent panel associations | Complete within the documented read-provider fault model. Controlled-panel ID and header-ID inconsistencies must fail before axe. This is not a claim that arbitrary live DOM corruption remains unrepaired by the native accessibility owner. |
| Validate selection and reciprocal identity before auditing | Complete. The selected-tab assertion is in the existing tab helper; visible panel identity and exact accessible name are established before Axe().run. |
| Full-audit imported CSS history | Complete. Route execution is acknowledged explicitly; the pending sheet is released only at the actual readiness boundary. The unchanged predicate runs and exactly one trusted loaded-sheet tab gesture is required. |
| Notebook and core-only separation | Complete. Public 2D/3D Bokeh tab models check titles, distinct content and active publication; native/axe evidence is explicitly separate. Stable IDs, cleared outputs, public imports and actual core-only kernel guards remain. |
| Before-fix and independent sensitivity | Complete as recorded. Fourteen initial regression failures establish the old missing prerequisite. All forty final external prerequisite-removal violations reject the omitted-input contract without errors/skips or teardown errors replacing the intended failure. |
| Dual-stack validation and cleanup | Complete locally for the reported selection, with narrow final CSS rechecks after observer hardening. The raw artifacts and source hashes match the reviewed files; no full 942-case local run is inferred from a selected matrix. |
| Scope and delivery | Complete. No runtime, dependency, packaging, workflow, existing timeout or license changes. The preceding seven-job run passed before push; canonical/mirror parity and the new exact-source run were checked. |
| Final full hosted acceptance | Its dated observation is below. A green predecessor and a passing local selection are not the current run's eventual conclusion. |

## Hacks, failure handling and regression assessment

There is no new production Panel override, global prototype fallback, forced
click, selected-state write, log suppression, skip or arbitrary promise-drain
count. The reviewer found no new rendering, ownership, teardown or dependency
regression attributable to R145. All 34 runtime files and dependency/workflow
boundaries remain unchanged; this is test/notebook validation work.

The apparent overrides in the added tests are explicit fault injection in public
Playwright APIs, not replacement behavior shipped by the viewer. Locator faults
are constrained to the owning Page and target ID and delegate other calls to the
original method. Pytest restores those methods after each case. The CSS observer
forwards real readiness waits and releases only its owned request. There is no
fixture that writes the requested tab's selected state or forges an axe response.

The fail-fast axe sentinels raise pytest failure, not the narrowly expected
AssertionError. Consequently reaching axe too early cannot be accepted by the
precondition's expected-exception block. The independent mutation leaves those
assertions in place and demonstrates rejection of the old direct-click path.
The ordinary positive cases retain actual axe and native keyboard assertions;
they are not merely expected-failure controls.

The association cases intentionally fault attribute reads. Native reconciliation
can repair direct DOM edits before they are inspected, so those cases are a
specific provider-boundary test, accurately described in the results. Healthy
cases separately check actual browser-visible relationships. The added JSON
identity packet is separate from unchanged axe output; it does not rewrite the
engine's violation list to obtain a pass.

The imported-sheet test checks that the actual audit reaches readiness before
input. Its route acknowledgement avoids relying on one incidental driver round
trip. The final CSS-only reruns are correctly distinguished from the earlier
matrix; their repeated histories are not presented as additional unique cases.
The single-gesture and loaded-sheet checks are native observations, without a
retry or increased application timeout.

The helper's keyboard scan remains bounded to one native traversal, reads the
deepest active element through open shadow roots, and requires every marked
critical control reached. The scope is a fresh single-viewer test page. This is
not a claim about arbitrary moving controls or multiple simultaneous application
views. Separate composition, remount and caller histories remain important.

The notebook's public controls.active assignments establish kernel/model
publication only. They are never used to satisfy the browser selection checks.
Its explicit native protocol, independent caller and close cell preserve that
distinction. The title/content model and idempotent close cells executed in both
actual core kernels; source cells remain cleared with stable unique IDs. No
browser extras, hidden path injection or download was added to course execution.

Existing private CameraPreservingPlotly model/update/cleanup methods and viewport
integration remain version-sensitive debt. R145 neither introduces nor removes
those dependencies. Large existing browser-test modules remain a maintainability
limit; any later extraction should preserve core isolation and shared fixture
ownership rather than importing optional UI modules into default core tests.

## Review verification

Fresh review observations cover all twelve ordinary six-tab/dimension cases plus
the two full-audit CSS cases on each engine/stack: **56 passes**, zero failures,
errors or skips. A review-only observer forwards actual Axe().run, verifies
selected/header/panel relationships at invocation, and requires exactly one real
zero-violation engine result in each case. It delegates the real Keyboard.press,
observes trusted browser Tab events, and independently reads deepest-active-element
markers after each press. Every marked control in each requested panel is reached.
All six tab names and both dimensions appear in both native engines and stacks.

All **56** corresponding frontend records are closed/error-free. All **four**
owned-server logs pass strict lifecycle validation and acknowledge connections=0.
Fresh core helper/optional-import guards pass **10 cases per stack**. Existing
upstream warnings remain visible.

The first review observer listened for focusin on Window, which does not expose
these internal Shadow DOM focus transitions. Its added post-test assertions
failed while the candidate audits themselves completed. Only the corrected
observer runs above are counted as acceptance; source code was never changed to
satisfy that observer. Raw initial/final logs remain distinguishable under
build/quality/review-r145-*.

Implementation evidence was independently re-audited, not counted as fresh reruns:
2,532 core cases per stack; six actual guarded notebook executions; 352 selected
browser passes; eight final CSS rechecks; 40 intended mutation violations; the
real axe/identity packets, source hashes and strict cleanup records. The executed
R145 model and close cells were inspected in both kernels. Source/wheel/runtime
qualification remains accurately tied to its source and unchanged bytes.

Final rendered-document navigation is verified separately after this review is
linked from the shared status page. This review does not claim a fresh full
Python suite, full 942-case browser suite, new performance profile, physical GPU
measurement or spoken screen-reader acceptance.

## Rating and improvement priorities

| Criterion | / 5 | Basis and remaining limit |
| --- | --- | --- |
| Runtime correctness | 4.9 | Runtime unchanged; scoped real native histories remain healthy |
| Ownership/recovery | 4.9 | Fault scopes, real closure and independent caller/retirement qualification are preserved |
| Performance architecture | 4.0 | Representative latency, retained-memory and physical GPU budgets remain open |
| Maintainability | 4.3 | No new production workaround; private integration and large test modules remain debt |
| Test effectiveness | 4.9 | R145 is closed; real audit/focus stages and prerequisite sensitivity have independent evidence |
| Dependency compatibility | 4.8 | Both pinned endpoints qualify locally; intermediate/platform combinations remain unqualified |
| Release confidence | 4.7 | Full exact-source hosted completion and hardware/platform release gates remain distinct requirements |

The equally weighted score remains **32.5 / 7 = 4.64, or 4.6/5 rounded**. R145's
original P2 does not need another code-fix cycle based on this review. A passing
selected queue alone does not justify a large rating increase.

The next substantive improvements are:

1. Complete exact-source full hosted qualification and retain its artifacts.
   Investigate failures or job-budget exhaustion using evidence, preserving all
   gates rather than treating partial frontend records as a complete pass.
2. Define representative 2D/3D update-latency and retained-memory budgets for
   intended workloads. Measure warm edits, construction/remount, repeated close
   and physical GPU lifecycle with matched methodology and archive distributions,
   including slower observations. Structural and timing qualification are distinct.
3. Reduce private framework dependencies where supported extension points become
   available. Keep remaining adapters localized with explicit compatibility and
   failure/recovery contracts; avoid accumulating additional global fallbacks.
4. Qualify intended additional Python/dependency/platform combinations or narrow
   advertised support. Complete native Windows/macOS keyboard/focus and spoken
   screen-reader testing. Automated axe plus headless Linux keyboard tests are
   useful evidence, not a substitute for those platform checks.

The author retains license and release decisions. No upstream Plotly, Panel or
HoloViews defect is newly established by this correction or review.


## Hosted observation and review delivery

Checked **2026-12-27 16:13 UTC**:
[Actions 52133662372](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52133662372)
checks exact 7c8a520407a8dd66e44673910bb5a44e04609cc5. JavaScript and both
compatibility jobs pass. The downloaded JavaScript log has **934 passes**, zero
failures/skips. Each compatibility artifact independently qualifies
**2,532 tests**, zero errors/failures/skips, **63 executed notebooks**, absence
of browser extras, matching source/isolated-wheel smoke and versions, 34 exact
runtime assets and 4,611-byte canonical README integrity. Both executed R145
model cells are present and successful.

All four full browser jobs remain in progress.
There is no observed completed failure in this snapshot, and no full passing
conclusion is inferred for those pending jobs. Their final artifacts must be
checked afterward; neither the preceding all-green run nor this scoped review
replaces the full 942-case-per-browser qualification.

After linking this review, both core contributor entrypoint checks pass per
stack and both engines pass the two rendered entrypoint routes per stack:
**eight additional browser passes**, eight closed/error-free frontend records.
Together with the 56 viewer observations, that is 64 fresh clean frontend
histories, with four acknowledged viewer-server logs; documentation routes do
not create additional app servers.

The review is committed locally and left unpushed while the same-branch hosted
run is active. Its cancel-in-progress workflow would otherwise cancel the
source qualification being reviewed. No library, test or notebook change is
included in this review-only block.


## Delivery closeout

The [full hosted qualification](viewer-r145-results.md#full-hosted-qualification-and-review-delivery)
records the final all-green 7c8a520 run on both stacks, independent artifact
checks, review delivery and the updated 4.7/5 assessment. The earlier pending
observations and local-only delivery note are historical snapshots. Review
commit d78ba75 and the closeout are delivered together after that run completed;
no library, test, dependency or notebook fix was needed.


## Repeat review of 3cdb765

Reviewed exact `3cdb765586b3449a7c9faa922afa3f7edb91ab8f` on 2026-12-27,
including [Actions 52141233978](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/52141233978),
the complete R145 plan, shared audit/fault/readiness paths, notebook model and
cleanup checks, and qualification/reporting consistency. Only documentation
changed since implementation 7c8a520; library, dependencies, tests, notebooks and
workflow bytes are identical. This review changes no implementation.

**Conclusion: R145 satisfies its plan. No new functional regression, swallowed
failure or production workaround was reproduced. Rating remains 4.7/5.**
No new numbered correctness remediation is assigned.

### Evidence from the follow-up run

All seven exact-source jobs pass. Each core stack has 2,532 passing tests and
63 successfully executed notebooks, with no errors/failures/skips. Both artifact
sets retain absent automation extras, matching installed-source/isolated-wheel
smoke and versions, 34 exact runtime files and 4,611-byte canonical README.
The shipped JavaScript job has 934 passes and no failures/skips.

Each of the four browser jobs passes all 942 cases: **3,768 passes**, zero
errors/failures/skips, and 3,768 closed/error-free frontend records. All three
owned-harness log files per browser artifact pass strict lifecycle validation
and acknowledge connections=0. The 14 actual axe/identity pairs per artifact
make 56 qualifying pairs: all six tabs, both dimensions, both engines/stacks;
all have zero violations and consistent selected/header/panel relationships.
These are independently audited artifacts from this follow-up run, not reused
conclusions from the preceding source. Raw evidence stays ignored under
build/quality/review-r145-repeat/.

### Plan and hack assessment

| R145 commitment | Re-review result |
| --- | --- |
| Exact requested selection before axe | Satisfied by the existing native readiness-aware helper; no fallback to General or backend selection |
| Reciprocal header/panel identity | Nonempty IDs, one visible panel, matching aria-controls/aria-labelledby and exact accessible name precede axe |
| Real axe and native keyboard assertions | Retained; raw engine output is preserved and keyboard traversal uses the requested panel |
| Lost-input and association controls | All nondefault tabs/dimensions are covered; fail-fast sentinels cannot be swallowed by the narrowly expected AssertionError |
| CSS readiness on the full audit path | Acknowledged request handling, actual pending CSS, forwarded readiness wait and one trusted loaded-sheet gesture; no sleep, retry or increased application timeout |
| Notebook and dependency separation | Public 2D/3D model/title/publication checks and idempotent close; cleared source and actual core-only kernels; native evidence explicitly separate |
| Verification and delivery | Both consecutive full hosted matrices pass; original review/delivery sources and snapshots remain explicit |

The added Locator/Page overrides are scoped public test fault injection,
constrained to the owning Page/target and restored by pytest. They do not ship
as Panel behavior. Read-provider association faults are accurately distinguished
from live DOM mutation, which native reconciliation may repair. No selected-state
write or fabricated axe response makes a healthy test pass. No new skip, log
filter, global production patch or private framework adapter is added.

Existing CameraPreservingPlotly and viewport adapters remain private/version-
sensitive integration debt. Their bytes and dependency bounds did not change.
The audit assumes a fresh single-viewer test page; this review does not generalize
its global visible-panel count to arbitrary multi-view applications. Kernel
active-model publication is not used as a substitute for browser selection.

### Additional per-field focus investigation

The committed audit requires every marked critical control reached, but its
computed-outline assertion in [test_controls.py](../tests/browser/test_controls.py#L73)
checks the last reached control. That is a **non-blocking coverage limitation**,
not an unmet R145 requirement: the plan required retaining those existing checks.
Promoting a per-field outline assertion into the shared audit would protect
against a future field-specific focus-style regression.

To investigate current behavior, a review-only observer forwards real axe and
Keyboard.press calls, records trusted Tab events, reads deepest active elements
through open shadow roots, and measures the outline at each marked focused
field. All **56 fresh cases pass** across both engines/stacks, with **636 focus
observations**. Every marked control is represented; each is rendered and its
computed outline is at least **3 pixels**. Every case invokes real axe once with
zero violations. All 56 frontend records close without errors, and all four
viewer-server logs acknowledge connections=0 after strict lifecycle checks.
Thus no current field-outline defect was reproduced. Observations include repeat
focuses; they are not 636 distinct controls or physical screen-reader evidence.
The observer is an ignored review artifact and does not alter shipped test code.

### Remaining limits and rating

The equally weighted score remains **32.6 / 7 = 4.66, or 4.7/5 rounded**:
runtime 4.9, ownership/recovery 4.9, performance 4.0, maintainability 4.3, tests
4.9, compatibility 4.8 and release confidence 4.8. Another successful run of
unchanged code strengthens the existing evidence; it does not justify another
rating increase by itself.

The useful next improvements are per-field focus regression hardening,
deterministic balanced CI sharding with full coverage/cleanup preserved,
representative 2D/3D latency and retained-memory/physical GPU budgets, supported
replacements for private integration, and intended additional version/platform
qualification or narrower support. Browser lanes in this run took 40.00–53.03
minutes; the preceding run reached 56.55 minutes against a 60-minute budget.
This is a feedback-time/capacity limitation, not a failed run or a timing promise.
Native Windows/macOS focus and spoken screen-reader/GPU lifecycle checks remain
release qualifications. Computed outlines and headless Linux axe/keyboard checks
do not establish clipping/contrast/AT behavior on every target desktop.
The author retains license and release decisions.


## Per-field assertion follow-up

The [per-field plan](viewer-focus-outlines-plan.md) and
[verification results](viewer-focus-outlines-results.md) record implementation
of the non-blocking outline-coverage improvement identified in the repeat review.
The shared audit now checks every marked stop in its existing snapshot and
publishes a completed ledger only after successful full traversal. Native early-
style/width faults, the accepted 2px boundary, single-control behavior and
independent legacy sensitivity qualify it on both stacks/engines. The old
last-field-only observation above remains dated evidence about 3cdb765.
