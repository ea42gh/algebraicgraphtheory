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
