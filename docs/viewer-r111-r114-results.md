# R111-R114 results

Baseline f8471b7. Follow the [ordered plan](viewer-r111-r114-plan.md).
Raw evidence stays under ignored build/quality and build/executed.


## R111: owner-aware native intent retirement

Shared intent now has explicit owned/native/retained origins, an opaque owner token
and the last accepted model snapshot. Only a retiring root's current unpublished
native input is cancelled; it restores the retained model snapshot if an interim
projection displaced it. Published input and newer/non-owner input remain intact.
Logical retirement runs independently before timer/input/queue release. Shared
state retains no native view reference and stores only axis-sized snapshots.

Eleven new source cases give three failures and eight passing controls against
f8471b7, then pass with the fix. All 413 JS tests pass, including owner/non-owner,
before/after publication, abort/terminate, projection reentry and timer-failure
recovery. Four actual three-root browser cases cover cancellation and survivor
convergence. The forced-GC test now passes its script on stdin: the larger asset
exposed Windows command-line length limits in the old eval-based harness.


R111 acceptance: both stacks pass all three notebooks, editable/isolated-wheel
smoke, and 40 Chromium plus 40 WebKit cases per stack (160 browser checks).
All 34 installed/wheel source/assets match byte for byte; 56 notebook/template
sources validate. Strict errors and acknowledged server shutdown remain enabled.
R112-R114 remain pending; no completed-queue rating is claimed yet.
