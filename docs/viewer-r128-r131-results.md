# R128–R131 results

See the [ordered plan](viewer-r128-r131-plan.md) and
[baseline review](viewer-r124-r127-review.md). Baseline follow-up
[50667328214](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50667328214)
completed before implementation pushes: six successful jobs; current WebKit
failed the 2D Node color keyboard-entry computed focus-indicator assertion after
successful keyboard focus (754 passed). Both compatibility jobs passed 2,177
Python tests, 59 source checks, 58 notebook executions and fresh package smoke;
the other three browser jobs passed 755 cases each, JavaScript passed 600.
That full hosted run is not green. Its trace/screenshot are retained separately.

## R128 — late physical effect repair

Retired frames retain physical repair ownership after newer input supersedes the
original retirement. The repair reads current confirmed policy, preserves newer
unpublished input and projects an exact echo without accepting it. Failed
before/after-effect repair keeps ownership for public native retry; exact errors
and transient frame/lease cleanup remain visible. Finite synchronous successor
input retargets the obligation. The policy is documented in viewer-lifecycle.md.

Twenty-six expected-state JavaScript cases cover native/owned, equal/distinct
successor ranges, old setter failure, repair before/after-effect failure and newer
throttled pending input. Eighteen fail and eight controls pass on bff381d; all 626
shipped JavaScript cases pass with the change. An initial real-Plotly baseline
witness also fails with model=[7,9] while confirmed/display=[11,13]. The committed
browser probe calls the real native publisher synchronously so the failing
provider is repaired before independent asynchronous projections run; unrelated
queued provider errors are not injected or filtered out.

Both stacks pass 26 selected Chromium and 26 WebKit cases, including twelve new
late-effect/repair histories, eight retained late-effect controls and six keyboard
color-entry controls. Strict frontend/backend shutdown gates remain unchanged.
The hosted focus failure did not reproduce in this targeted run; that alone does
not establish a cause or close the hosted gate. Both stacks also pass all 145 cleanup tests, 60 notebook/template source checks
and three companion/lifecycle/signal notebook executions. Generated outputs stay
ignored; all owned native servers acknowledge zero connections on shutdown.


## R129 — coherent owned input capture

Owned inspection now captures and detaches the payload once under a pre-read
sequence boundary. Successor input during either model inspection or nested wire
container copying invalidates stale outer work. Guards, acceptance and enqueue
use the same snapshot; no reread can assign a successor token to an older payload.

Sixteen JavaScript cases cover both inspection boundaries, owned/native successor,
single/shared roots and continuous/throttled policy. Six fail and ten controls
pass on R128; all 642 shipped JavaScript cases pass after the change. The browser
matrix includes eight new real Bokeh/Plotly inspection histories and the retained
late-effect and conservative-confirmation controls. Kernel cells exercise repeated
backend viewport/style updates separately from native synchronous reentry.


Both stacks pass 42 Chromium and 42 WebKit cases, all 145 cleanup regressions,
60 source checks and three companion/lifecycle/signal notebook executions.
All owned servers pass strict error checks and acknowledged zero-connection
shutdown. R128's canonical push and GitHub mirror match at 09a1d2d before this
next implementation checkpoint.


## R130 — resumable nested physical disposal

Pane and renderer close now retain unfinished work behind their terminal latches.
Figure hooks release individually with exact identity checks; renderer buffers
and parameter resets are independent stages. Mount disposal keeps root actions
after live-map removal, and pane resource journals keep exact native sources,
models, wrappers and initializers until release succeeds. Repaired methods resolve
at retry time. Cancellation joins ordinary errors in independent cleanup; terminal
flags are never reset. Successful physical effects are observed before retrying
an after-effect fault. Caller replacements and retained Figure contents survive.

Fifty-eight new Python cases cover standalone pane/renderer and GUI composition,
whole/native partial hook failures, before/after effects, RuntimeError and
KeyboardInterrupt, mount/source failures, locked renderer settings and weak
collection with caller-retained Figures. Forty-six fail and twelve controls pass
on the preceding source; all 203 cleanup tests pass with the changes. Public-parent
retry assertions precede any explicit child cleanup. New native browser cases
exercise linked views, native Figure/source releases, 2D/3D, ordinary/cancellation
failures, repaired public GUI close and surviving independent caller input.


Both stacks pass all 203 cleanup tests, 34 Chromium and 34 WebKit cases, 60 source
checks and three companion/lifecycle/signal notebook executions. All 642 shipped
JavaScript cases still pass. Strict frontend/backend/zero-connection shutdown
checks remain unchanged. The R129 canonical and mirror refs match at 90854ce.
This checkpoint expands cleanup ownership rather than using flag resets or
manual child cleanup to make the parent retry appear successful.


## R131 — bounded physical and release reference histories

An independent physical viewport model now distinguishes model value, accepted
intent, confirmed history and per-root rendered ranges. Physical effects happen
even after retirement. A bounded legal transition grammar yields seven programs,
expanded into 168 histories with equal/distinct values, one/two surviving roots,
old setter failure and repair before/after-effect failure. Twenty-four owned
inspection/next-input histories explicitly model invalidated capture and a later
usable queue. A separate bounded release grammar yields four programs, expanded
into 96 Python histories across resource, effect, error and ownership boundaries;
it distinguishes terminal state, physical hook/buffer/model release and release
acknowledgement. Two grammar checks validate bounds/uniqueness.

The viewport generator uncovered an additional valid order: successor acceptance
before old-owner retirement. All in-flight owner frames now acquire retirement
ownership even when their intent was superseded before close or confirmation
fails. Their eventual physical effect still reconciles current policy. Existing
confirmation and exact-error tests remain intact. On R130 source, 60 of the 193
new JavaScript checks fail and 133 controls pass; all 835 shipped JavaScript cases
pass with the correction. This is one additional ordering gap observed through
multiple histories, not sixty distinct defects.

The 97 new Python model/grammar checks pass with R130. Replaying them before R130
produces 84 failures and 13 controls, consistent with the already-fixed nested
release problem. The real native successor-before-retirement witness also fails
on the earlier viewport adapter. Eight new native witnesses cover that order and
unpublished successors on both sides of retirement, including exact old errors
and repair failure. Native timer tests retain the actual scheduled callback and
clear its owned timer before deterministic execution; kernel execution alone does
not establish browser protocol behavior.

These finite generators are regression models over declared provider phases,
not exhaustive proofs, arbitrary-property fault support or a GPU/platform model.
Expensive browser histories are representative witnesses rather than a duplicate
of every generated unit case. Generated logs and executed outputs stay ignored.


The full Python sweep exposed one existing compatibility expectation on both
stacks: after a child finishes close successfully and a later close observer
raises, a second parent close must not replay that observer. The initial sweeps
reported that single failure (2,331 passed); it was not skipped or reclassified
as an existing external failure. Explicit backend cleanup acknowledgement now
distinguishes completed children from terminal-but-unfinished children. The first
observer error is preserved; a later parent retry skips only acknowledged complete
release. Four new ordinary/cancellation regressions fail on R130, and those four
plus the existing R45 regression pass with the correction. Four native 2D/3D
witnesses keep the failing observer installed during public-parent retry. The
notebook includes the same compatibility check. Acknowledgement is not a claim
of measured physical GPU deallocation.


A public child-close reentry check then exposed a further acknowledgement gap:
a child still inside its release provider can return a temporary no-op to its
parent. Twelve additional ordinary/cancellation regressions cover renderer-owned,
GUI-linked and GUI-owned panes, on both sides of native hook/source effects. All
twelve fail on the acknowledgement-only implementation. Internal deferred
completion now propagates through release journals, root disposal and GUI cleanup
inventory; public close still returns None. Parents retain unfinished stages
without inventing a new provider error. A later public retry either resumes the
child or observes its completed acknowledgement. GUI generic cleanup delegates
pane-owned buffers to that pane's resource journal, avoiding duplicate releases
during reentry. Eight additional 2D/3D native witnesses and the notebook check
both ownership routes. Superseded final sweeps were explicitly interrupted before
restarting validation against this corrected source; partial notebook runs are
not counted as completed acceptance.


## Hosted follow-through and browser readiness

The intermediate R130 [run 50674377101](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50674377101)
completed while the local work continued. Both compatibility jobs failed the
same completed-child R45 regression (2,234 passed each); R131 addresses it with
explicit acknowledgement and regression coverage. JavaScript and three browser
jobs passed. Minimum WebKit failed one of 791 cases: the dynamic 3D General panel
was visible before its first native child was found by an immediate count query.
This is separate from the initial run's focus-indicator failure.

Saved screenshots show the expected controls and focus indicator after the
immediate assertions. The two affected tests now await their existing native
readiness conditions with bounded Playwright expectations. The original field
count, focus-visible/solid-outline/width threshold and complete native keyboard
traversal remain asserted. There is no fixed sleep, forced focus/click, whole-test
retry, error filter change, skip or CI command reduction. Ten focus/tab-order cases
pass in each engine on both stacks. A new full hosted run remains necessary;
selected reruns and screenshots alone are not a completed hosted qualification.

## Final acceptance

Current: Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0.
Minimum: Python 3.12.16 / Panel 1.11.0 / Param 2.1.0 / Plotly 5.24.0.
Both use Bokeh 3.10.2. Dependency floors, pinned constraints and workflow commands
are unchanged.

| Check | Current | Minimum |
| --- | --- | --- |
| Full Python suite on final runtime source | 2,348 passed | 2,348 passed |
| Notebook/template source checks | 60 passed | 60 passed |
| Complete notebook execution | 59 executed | 59 executed |
| R128 Chromium / WebKit | 26 / 26 passed | 26 / 26 passed |
| R129 Chromium / WebKit | 42 / 42 passed | 42 / 42 passed |
| R130 Chromium / WebKit | 34 / 34 passed | 34 / 34 passed |
| R131 viewport/reference native matrix | 50 / 50 passed | 50 / 50 passed |
| R131 final acknowledgement/reentry native recheck | 34 / 34 passed | 34 / 34 passed |
| Hosted focus/tab readiness recheck | 10 / 10 passed | 10 / 10 passed |
| Fresh editable / isolated-wheel smoke | Passed | Passed |
| Tested Python/JS assets vs fresh wheel | 34 files match | 34 files match |

All 835 shipped JavaScript cases pass locally on Node 25.2.1. There are 171 new
Python cases, 235 new JavaScript checks and 56 new native browser cases; the full
browser inventory is 811. Targeted matrices above total 784 successful executions
including repeated controls across stacks/engines, not 784 distinct browser tests.
The full Python suite includes all 316 cleanup cases. Each step verifies the
companion, lifecycle and signal notebooks on both stacks; the final complete sweep
uses the corrected source, including acknowledgement and deferred completion.
Notebook kernel checks and real native browser interactions remain distinct.

Ignored evidence under build/quality includes baseline failures, JUnit, versions,
strict frontend/backend/zero-connection shutdown reports, hosted logs/screenshots,
and source/wheel hashes. Executed notebook copies remain under build/executed.
Generated outputs are not committed; unrelated main-checkout work is untouched.


## Rating: 4.4/5

Using the same seven equally weighted criteria: **31.0 / 7 = 4.43**, rounded to
**4.4/5**, up from the independent review's 4.3. Correctness and ownership improve
through coherent capture, physical repair and explicit completion/defer protocols.
The rating reflects completed local evidence; it is not a green hosted release
claim or certification.

| Criterion | Stars / 5 | Basis and remaining limit |
| --- | --- | --- |
| Correctness | 4.8 | Late physical effects, coherent capture and both retirement/supersession orders covered |
| Ownership/recovery | 4.8 | Exact nested release, completed-child acknowledgement and in-flight deferral; retained-Figure collection verified |
| Performance architecture | 4.0 | Graph-array/color-map update paths preserved; representative p95/heap/GPU budgets unqualified |
| Maintainability | 4.1 | Shared acknowledgement/defer protocol and independent references; private adapters and lifecycle complexity remain |
| Test effectiveness | 4.8 | Bounded physical/release histories, intermediate states, preserved legacy assertions and dual-stack native witnesses |
| Dependency compatibility | 4.4 | Both pinned endpoints and fresh packages pass; broader permitted versions/platforms unqualified |
| Release confidence | 4.1 | Complete local acceptance; final hosted matrix and external release gates remain |

For 4.5+, complete the final-source hosted matrix and confirm the observed WebKit
readiness failures stay resolved without relaxing native keyboard/focus checks.
Keep public ownership contracts explicit and move compatibility integration to
supported upstream lifecycle/publication hooks when available. Qualify advertised
dependency combinations or narrow support. Complete native Windows/macOS, spoken
screen-reader and physical GPU checks, and set matched representative 2D/3D p95
and retained-heap release budgets. The license remains the author's decision.

These changes address local ownership and test-readiness contracts. They do not
establish an upstream Plotly or HoloViews bug, and add no global production
monkeypatch. Existing private Panel integration remains compatibility debt.

## Reproduction and source qualification

Use the pinned endpoints in ci/constraints-minimum.txt and ci/constraints-current.txt,
with the unchanged workflow commands. Relevant focused checks include:

```text
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/slider_commits.test.cjs alg_graphs/tests/viewport.test.cjs
python -m pytest alg_graphs/tests/test_cleanup_retries.py
python -m pytest tests/browser --ui --browser chromium -k "bounded_protocol or owned_viewport_capture or retired_late_write or nested_public_close"
python -m pytest tests/browser --ui --browser webkit -k "tab_order_enters_active_panel_and_exits_without_header_cycle or keyboard_color_entry_is"
python -m pytest tests alg_graphs/tests
python scripts/check_notebooks.py --execute
```

R128 (09a1d2d), R129 (90854ce) and R130 (ea744b2) were committed and canonically
pushed in order. R131 and this final report share the next implementation commit.
The GitHub mirror receives the canonical objects; the new full hosted run is
triggered after push and must be checked against its exact revision. Its status
is separate from the completed local acceptance above and the recorded earlier
hosted failures. Generated outputs are not committed.
