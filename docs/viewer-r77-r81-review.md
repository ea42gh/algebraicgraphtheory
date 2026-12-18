# Review of R77-R81 and the supported dependency floor

Date: 2026-12-18 (America/New_York). Reviewed HEAD:
11ae35059d8130b093d6a2be1bc8354206a25eac; implementation 9a9d60f.
Compared f51c57a..11ae350 with the R77-R81 acceptance criteria, earlier lifecycle
contracts, package metadata, CI matrices, constraints, notebook cells and browser
fixtures. Production code, tracked tests and dependency files were not changed
by this review. Independent probes and raw results remain ignored under
build/quality/.

## Findings, in priority order

### R82 — P2: final GUI accessibility refresh escapes acquisition rollback

Location: alg_graphs/alg_graphs/accessibility.py:213-218 and
alg_graphs/alg_graphs/lifecycle.py:137-152.

_AccessibleViewerRow._get_model calls the protected lifecycle implementation,
then publishes another accessibility refresh after that implementation has
committed the mount and removed its pending context. Exceptions or reentrant
close during this last observable refresh therefore escape its rollback and
closed-state checks. R79's exact allocation attribution is correct inside its
transaction, but that transaction ends too early for the complete row build.

Reproduced on both supported stacks using an ordinary labels observer with
onlychanged=False, with no product method patching. Raise on the second labels
notification: get_root raises ValueError but leaves a row model, mount, tab
lifetime and two session-destroy callbacks. Calling get_root again can accumulate
another otherwise unreachable root. Instead call owner.close() on that second
notification: get_root returns normally and Panel registers the returned root
in pn.state._views after the owner has closed. Repeated close cannot remove this
new entry because it is already terminal.

Extend the acquisition boundary through subclass finalization and root
publication. Preserve original failures and prior/nested roots; roll back the
exact newly acquired root and recheck terminal state after observable work.
Regression histories should include error, cancellation and normal-return close
at the final refresh, with/without an existing mount and a successful retry.
Evidence: review_final_refresh_observer.py and review-final-refresh-{current,minimum312}.log.

### R83 — P2: standalone camera-pane acquisition can leak or publish after close

Location: alg_graphs/alg_graphs/camera_pane.py:111-127 and 199-214.

The pane obtains its inner Plotly model before recording the initializer,
wrapper, plot-model entry or mount. Bootstrap construction has no rollback and
no post-call disposed-state check. GUI row rollback provides some outer
protection, but a public standalone GraphVisualization.view().get_root path has
no such transaction.

Fault injection at CameraInitializer._get_model, after its normal allocation,
reproduces both cases on both supported stacks. A bootstrap exception leaves an
inner model in pane._models with no mount or initializer ledger entry; subsequent
renderer.close() leaves that cached model. If the callback closes the renderer
and returns normally, get_root still returns a model: the renderer and pane are
closed, but the pane acquires a new model, initializer, mount and session callback.
Repeated close leaves all of them registered. This is a pre-existing ownership
gap adjacent to R79, not a regression caused by the new Panel floor.

Give pane acquisition exact pending ownership and cancellation-safe rollback;
record partial resources before observable bootstrap work and reject publication
after disposal. Cover standalone and GUI use, first and additional roots,
bootstrap error/cancellation/close, caller resources and disposal after failure.
Do not reintroduce broad new-cache-key ownership inference.
Evidence: review_camera_construction.py and review-camera-construction-{current,minimum312}.log.

### R84 — P2: new disconnect browser cases ignore frontend exceptions

Location: tests/browser/test_controls.py:2169-2200 and the page-only fixture path
in tests/browser/conftest.py. The regular viewer fixture checks pageerror, but
these new tests use page directly and create additional context pages. Neither
the probe pages nor the survivor are covered by that fixture's error assertion.
Backend severity checks cannot detect JavaScript exceptions confined to a page.

An independent Chromium plugin attached listeners and injected an asynchronous
Error into every document without changing product code. The unmodified plain
Panel disconnect test still passed despite 11 observed injected page errors and
clean owned backend shutdown. Thus its claim about a healthy surviving native
session is weaker than its successful trace assertion suggests. This does not
invalidate the deterministic upstream partial-frame regression or prove an actual
frontend error in normal operation.

Install context-wide pageerror recording before any probe page is created,
include the existing page, assert errors after cleanup and preserve diagnostics.
Add a negative regression proving that a frontend failure makes the workflow fail.
Keep the strict backend error/severity checks independently enabled.
Evidence: review_r81_frontend_fault.py and review-r81-frontend-fault.log.

### R85 — P3: retained legacy queue still deadlocks before native forwarding

Location: alg_graphs/alg_graphs/tab_headers.js:29-39 and 52-65.

R78 correctly keeps native entry consumed after forwarding. Its bypass still
assumes the first retained-handle call made by a synchronous caller hook is the
hook's native delegate. A notification emitted before that delegate consumes the
entry instead. The subsequent actual delegate queues behind the job that is
waiting for its returned promise: the queue has a dependency cycle.

Reproduction: retain generation A's update handle; close A; install a caller hook
that first calls the retained handle with a notification, then returns a retained
call for its original request; bind B and invoke B. Only the notification reaches
the native method. The request never settles and pending remains two, even with
an immediately resolving native method. This directly misses the plan's explicit
'before/inside/after' notification acceptance condition. Existing new tests cover
notifications after forwarding, not before.

Important scope: both supported Panel 1.11 endpoints provide _children_update,
so the normal Panel Tabs path bypasses this legacy queue. No supported ordinary
Panel interaction was observed to stall. This is a lower-priority compatibility
and maintenance issue, not a claim that the new minimum regresses tab selection.
Audit whether the raised floor permits retiring the legacy queue entirely. If it
remains a supported custom-view capability, define the forwarding contract and
cover pre-forward notifications and multiple wrapper layers without timing hacks.
Evidence: review_r78.cjs; result STALLED, native calls [notification-before-forward], pending=2.

## Comparison with the remediation plan

| Step | Assessment |
| --- | --- |
| R77 | The failed-wait branch now attempts bounded kill/reap and preserves original/body/log errors. No recurrence found in focused tests or inspection. |
| R78 | Post-forward native-entry consumption fixes the reviewed overlap. The broader before-forward acceptance condition remains incomplete (R85); its normal runtime path is now superseded by Panel's native queue. |
| R79 | Exact model/root capture replaces broad cache-key inference and preserves tested nested successful roots. Entire acquisition/finalization is still not atomic (R82), and standalone pane ownership remains inconsistent (R83). |
| R80 | Bare async diagnostics and severity-only errors are detected. The recorder is confined to the owned child process, not application logging. No new suppression or recurrence found. Frontend errors are a distinct gap (R84). |
| R81 | The approved dependency floor is consistently applied and directly tests installed partial-frame behavior. Transport evidence is honestly qualified; normal native controls on the replacement minimum passed fresh checks. |

All five implementation commits were made in order with per-step records and
separate commits. R79's original-minimum failure is retained, and final R81 checks
use the replacement minimum; the report does not relabel the old failure as a
pass. The remaining findings qualify broad completion claims, rather than erase
the fixes that did meet their narrowly tested contracts.

## Dependency-floor and workaround audit

Root metadata requires Python >=3.12 and Panel >=1.11.0,<2. Both CI matrices pin
the same official Python 3.12.16 image digest. Minimum constraints resolve Panel
1.11.0 / Bokeh 3.10.0 / Param 2.1.0 / Plotly 5.24.0, with the added transitive
packages pinned. Current constraints remain a separate frozen endpoint. The root
project remains the installation source of truth; historical nested packaging is
not used. The existing course container uses Python 3.13.15, so its interpreter
is not invalidated by the new Python floor; it is not fresh new-floor build proof.

[Panel 1.11.0 metadata](https://pypi.org/pypi/panel/1.11.0/json) confirms Python
>=3.12 and Bokeh >=3.10.0,<3.11. Its dispatcher returns earlier write futures when
a later frame fails synchronously. The five fault-injected frame-boundary tests
exercise that installed contract, including binary buffers, and deliberately
retrieve their own failed test futures. This is an appropriate dependency boundary
fix. No local transport patch, site-packages edit, version-string exception or
error filter was found. New nh3 0.3.8 also publishes a Windows ARM64 abi3 wheel;
the new transitive dependency is not, by itself, the earlier source-only parser
blocker. See [nh3 release files](https://pypi.org/pypi/nh3/0.3.8/json).

The native disconnect barrier establishes callback entry and close-during-work;
it does not deterministically prove an actual mid-frame failure. The original
stack sometimes passed it, as documented. Keep the deterministic dispatcher test
and the native smoke checks as complementary evidence, not equivalent proof.

The factory compiled with new Function is trusted package source used to isolate
native closures from ReactiveHTML lexical owners. It is not user code evaluation,
but remains a private integration boundary with maintenance cost. Method adapters
are scoped and restored by identity. queue.tail's rejection handler only keeps
the scheduling chain usable; the caller receives the original rejection. The
owned launcher's forced logging configuration is confined to its child process.
Bounded polling/sleep occurs in test fault barriers and shutdown checks, not as a
production gesture delay. No source-path injection, generated output commit,
global Plotly monkey patch or new unbounded colormap cache was introduced.
The superseded legacy queue is now the clearest candidate for simplification.

## Fresh verification and limitations

| Fresh check | Result |
| --- | --- |
| Focused configuration/lifecycle regressions | 117 passed per supported stack; 260/273 visible warnings |
| All four shipped frontend suites | 116 passed, zero skipped |
| Native selected controls on minimum/current, Chromium/WebKit | 20 passed per engine/stack, 80 total |
| Notebook/template source validation | 47 passed |
| Host Windows environment | pip check clean |
| GUI final-refresh probes | Both failure/close histories reproduce on both stacks |
| Standalone camera acquisition probes | Both failure/close histories reproduce on both stacks |
| Legacy pre-forward queue probe | Reproduced stalled dependency cycle |
| Frontend fault negative probe | Existing test incorrectly passes with 11 injected page errors |

The 20 native cases cover every tab's WCAG A/AA audit and native focus traversal,
arrow/home/end tab keys, settings download/upload/error recovery, signal
visibility/bars/legend, and edge/arrow controls, in 2D and 3D. Backend strict error
checks and acknowledged shutdown remain enabled. This is selected browser coverage,
not all 269 cases. No product test was weakened or skipped. Probe failures were
measured separately from the green existing test suites.

The preceding implementation's 1,848 full Python passes per stack, package
smoke and three executed notebooks remain valid historical evidence on unchanged
implementation code. Full Python, isolated wheel rebuild, full-course execution
and notebook kernel/browser integration were not repeated during this review.
No fresh performance/memory comparison or physical GPU/VRAM claim is made.
Raw review logs and probe sources are under build/quality/review-*. Final server
logs are retained there and in the containers' ignored build directories. Both
review-started compatibility containers were restored to stopped state; the course
and build-helper containers were preserved.

[Hosted pipeline 3219944142](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3219944142)
for reviewed HEAD was rechecked: all seven jobs report ci_quota_exceeded, and
none started. Hosted green CI, deployed Safari/macOS, real spoken assistive
technology, physical GPU lifecycle and the separately tracked 100 ms p95 target
remain independent release gates. No billing, runner or gate configuration was
changed by this review.

## Ratings and recommended direction

These are engineering review judgments, not certification scores. Equal-weight
criteria average to 3.7/5 overall.

| Criterion | Stars / 5 | Reason |
| --- | --- | --- |
| API/functionality correctness | 4.0 | Normal controls pass; construction failure histories remain incomplete. |
| Resource ownership and failure recovery | 3.5 | Exact root tracking is improved; two acquisition gaps reproduce. |
| Performance architecture | 4.0 | Scoped updates and bounded immutable caches remain; no new benchmark or latency-goal proof. |
| Maintainability | 3.5 | Private boundaries are localized, but superseded compatibility code and layered finalization remain complex. |
| Test effectiveness | 4.0 | Strong regression breadth; finalization and multipage frontend-error histories are missing. |
| Dependency/compatibility policy | 4.0 | Correct explicit floor and matching tested pins; platform scope remains qualified. |
| Release confidence | 3.0 | Hosted and deployed/hardware gates remain open. |

Address R82/R83 acquisition boundaries first, then make the R84 negative browser
probe fail reliably and simplify or qualify R85's legacy contract. Retain the
correct new dependency floor. Rating gains should follow evidence: exact rollback
regressions, clean multipage frontend/backend checks, then full hosted and real
platform qualification. Another round of passing ordinary cleanup tests alone
will not close these specific histories or justify five stars.
