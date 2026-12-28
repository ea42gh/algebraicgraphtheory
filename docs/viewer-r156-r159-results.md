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
