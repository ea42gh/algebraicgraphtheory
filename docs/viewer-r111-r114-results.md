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


## R112: native render dispatch epochs

The existing plot guard records the accepted sequence at dispatch. Older render
completion and size snapshots remain observable projections after later input is
published, even with no owned axes pending. Successful settlement reconciles
current native/retained input through the existing serial barrier; it never awaits
that dependent repair from inside the native promise. Render values and exact
rejections are preserved. Rejected renders release their record and remain failed;
a later valid render/input provides recovery. No new native method is overridden.

Sixteen new JS histories give seven failures and nine controls against R111; all
429 frontend tests pass with the correction. Cases cover policies, before/after
effects, replacement, rejection, terminal intent, valid fresh layout axes and a
retained snapshot after the publishing peer aborts. Seven new real-browser cases
exercise single-view Refresh, no owned pending barrier, retained node size 29,
all policies, both effect phases, exact rejection and subsequent recovery.


R112 acceptance: both stacks pass the three executed notebooks, fresh package
smoke and 33 cases per browser engine (132 browser checks). All 34 installed and
wheel source/assets match the final source. No browser error filter or dependency
change was introduced; existing deprecations remain visible.


## R113: equivalent axis input payloads

Viewport provenance recognizes flat, indexed and nested range/autorange keys.
It still reads effective ranges from Plotly and retains only axis-sized state;
size and unrelated axis style changes remain projections. Reversed ranges,
replacement and overlapping native renders are covered. The 37 added JS cases
give 14 failures and 23 controls against R112; all 466 frontend tests pass.
Twenty real-browser cases cover both input policies and owned/native overlap.


R113 acceptance: both stacks execute all three notebooks and pass fresh package
smoke plus 46 Chromium and 46 WebKit cases each (184 browser checks). All 34
installed/wheel source/assets match byte for byte; 56 notebook/template sources
validate. The first minimum-stack packaging attempt used an incorrect constraint
file argument; the corrected complete run is the acceptance record. No dependency
pin or test expectation was changed.
