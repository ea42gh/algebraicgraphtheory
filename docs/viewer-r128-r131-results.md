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
