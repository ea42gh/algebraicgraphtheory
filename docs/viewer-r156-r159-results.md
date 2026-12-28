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

## R158 — bounded observation-error history

Errors have a separate 128-entry ring and dropped_errors counter. Recovery
retains prior failure visibility. Event copies are prepared before eviction, so
an unserializable observation cannot evict a valid event. Retired observers do
not read model properties even if physical release is pending.

Eight new JS histories cover error counts 0/1/127/128/129/300, recovery, failed
serialization at a full event ring and inert retirement. Seven fail on the prior
observer and all eight pass after correction; all 958 JS tests pass. Fifteen
Python checks per stack exercise the actual committed notebook count reader,
including bool/nonfinite/negative counts, oversized histories and inconsistent
retained/dropped fields. It reports total observation failures explicitly rather
than accepting a bounded error list as evidence of success.

Both stacks pass 36 native cases: original camera/style ordering, held-provider
and intentional failure evidence, real signal ownership faults and a real
throwing Bokeh getter producing 200 controlled observation errors. The last case
retains 128 messages and reports 72 dropped, then observes recovery and disposes
all handlers while subsequent controls remain healthy. The full companion
executes on both core kernels with 12 normal camera, 16 observer recovery and
four bounded-error packets per stack. Frontend and acknowledged backend cleanup
are clean. Artifacts remain ignored under build/quality/r158-*.

Predecessor run 52388864521 has now completed: ten successful jobs, the single
current/WebKit-0 failed job and the dependent coverage job skipped. Independently
audited eight browser artifacts contain 3,895 passes and the one known close-ack
failure, zero errors/skips, 3,896 closed/error-free frontend records and clean
acknowledged backend logs. Receipts match source 1f67dc0 and the independent
coverage validator correctly rejects the failed invocation. The stricter close
acknowledgement and its 24-case checks were committed with R157; this failed
predecessor is not substituted for final-source qualification.
