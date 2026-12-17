# Viewer interaction and numeric remediation: R33–R38

Created 2026-12-16 against `c7edd24`, following the
[boundary review](viewer-boundary-review.md). Implement in this exact order. Each
step adds regressions that fail before its fix, executes cumulative notebook
cells, exercises real Chromium controls, records results, and commits/pushes
separately. Preserve explicit ordering, public APIs, canonical input semantics,
bounded palette caches, single GUI publication ownership and terminal disposal.
Generated logs and executed notebooks remain ignored under `build/interactions/`.

| Step | Finding | Design and acceptance |
| --- | --- | --- |
| 1 | R33 uniform edge color | Switch source and interpretation together through the current owner. Numeric/categorical modes become literal/auto, arrows follow the selected color, category history stays explicit, and the next picker edit works with one publication. Cover 2D/3D and settings histories. |
| 2 | R34 recreated camera views | Allocate interaction sequences for the lifetime of their model identity, shared across views and retained across removal/recreation. Keep revision/replay rejection and owned listener/frame cleanup. Exercise repeated dynamic host-tab remounts, first real drag, SAVE/RESTORE/style changes and independent mounts. |
| 3 | R35 callback projection | Suppress only feedback from the widgets being projected. Keep semantic GUI/renderer events queued through the existing update owner and external observers live. Cover observer changes, nested transactions, bounded publications and close during projection. |
| 4 | R36 scalar colors | Share canonical literal parsing. Opaque HSL/percentage RGB project accurate picker values; alpha and categorical/data inputs require explicit uniform replacement without losing sources or reexecuting callables. Cover node/edge/text and both dimensions. |
| 5 | R37 width normalization | Scale finite samples before bounded interpolation when raw subtraction would overflow. Validate results while retaining normal, equal-value and empty policies. Check opposite extremes in renderer helpers and actual edge-signal width controls in 2D/3D. |
| 6 | R38 direction geometry | Use scaled 3D norms, finite direction/geometry checks and atomic rejection when generated geometry is unrepresentable. Preserve ordinary arrow sizing and small-edge policy. Cover large finite direction/tangents, failed-edit retention/recovery and actual arrows in the browser. |

Use existing test modules and a new cleared-source
`notebooks/viewer_interactions.ipynb`. End with full Python/JavaScript checks,
minimum/current endpoint browser and notebook checks, and package smoke for
changed compatibility boundaries. Record exact coverage instead of promoting
historical checks to fresh results. No dependency, billing, runner, license or
release changes are required.

## Rating improvement assessment

After all six steps, reassess correctness, lifecycle, maintainability, efficiency,
verification, compatibility and interaction/accessibility independently. Ratings
are engineering judgments, not automatic rewards for completing a checklist.
Prioritize remaining work by observed impact and evidence: remove proven defects,
reduce duplicated ownership/compatibility workarounds with failure-history tests,
measure the latency bottleneck on target hardware, and complete hosted CI and
real accessibility/platform checks. Preserve the recorded latency/GPU/licensing
limits unless new evidence resolves them. A 5/5 rating requires substantially
stronger release evidence than local correctness tests alone.

## Results

Implementation results will be appended after each verified step.


### Step 1 — R33 complete

All four numeric/categorical × 2D/3D regressions failed before the fix. Edge picker
replacement now switches interpretation to auto before the existing owned update,
matching node behavior. Six selected Python cases pass, covering category-history
retention, exact edge/arrow colors, settings recovery and single publication.
Four actual Chromium mode/picker/arrow workflows pass; the new cumulative
interaction notebook executes both dimensions and modes. No history is reset and
no extra publication route is introduced.


### Step 2 — R34 complete

The two initial JavaScript remount/shared-view regressions failed before the fix;
the suite now has 27 passing camera cases, including full JS model recreation.
Interaction counters live in the per-mount synchronized initializer and a shared
live-model allocator; removal only releases view listeners/frames. This covers
minimum Bokeh recreating JS models as well as current Bokeh retaining them. Replay
and command-revision checks remain intact. Eight selected Python cases pass,
including independent mount cleanup and an identical late acknowledgement that
must not clear SAVED feedback (the latter also failed before its fix).
Both minimum/current stacks pass three actual camera workflows: first drag in
both entry dimensions and two dynamic-tab remount/SAVE/RESTORE/style histories.
Both execute the cumulative notebook. Browser waits follow accepted interaction
metadata and current diagnostics rather than stale HTML handles/animation alone.

A separate pre-existing native slider limit was exposed: after backend RESTORE,
a keyboard release at exactly the old `value_throttled` value can emit no new
commit because Bokeh retains that previous release value. Repeated remount checks
use genuine opposite-direction commands, and do not claim to resolve that
separate event-protocol issue. It remains explicit in the final rating priorities;
no read-only Bokeh property bypass or live-drag render workaround was added.


### Step 3 — R35 complete

All six automatic-renderer/GUI/other-widget × nested/unbatched observer cases
failed before the fix; close-from-observer already passed and remains covered.
Projection now scopes owned feedback suppression to the exact source widget,
with nested scope restoration and no retained widget references. Semantic updates
remain queued through the original GUI owner, including publication after an
outer transaction. Publication itself stays busy so observer updates cannot
reenter halfway through a stale control snapshot. Shared silent scalar/palette/
select helpers use the same source scope. External observers and Panel links
remain active. Forty-two selected projection/style/ownership/close tests pass;
six real Chromium linked-control/dimension/dense workflows pass with exact bounded
publication counts, and the cumulative notebook executes successfully.


### Step 4 — R36 complete

All 28 CSS/alpha/category × layer/dimension regressions failed before the fix.
A pure shared literal helper now parses with the renderer's existing CSS parser,
without sampling data/callables or adding a cache. Opaque HSL and percentage RGB
project accurate canonical RGB; alpha literals retain an RGB preview but require
explicit opaque replacement. Scalar categories stay data regardless of CSS-like
names. Thirty-nine selected Python cases pass, including source retention and
following edits; sixteen actual Chromium upload/picker/action workflows pass.
The cumulative notebook executes successfully. Public APIs and palette cache
ownership/bounds remain unchanged; the API guide records these semantics.


### Step 5 — R37 complete

Nine overflow/nonfinite/recovery regressions failed before the fix; two ordinary /
empty reference cases already passed. Shared normalization keeps its filtering,
equalizer-warning, empty and constant policies while using scaled ratios when
endpoint subtraction overflows, safe midpoint/interpolation arithmetic and finite
result validation. Thirteen selected helper/GUI cases pass, including native
finite extremes, opposite output bounds and failed-scale recovery. Two Chromium
workflows render widths [.5,3.25,6] and use the native Signal slider's keyboard End
command to obtain [.5,60.25,120]. The cumulative notebook executes both dimensions.
No color/palette/cache ownership or public signatures changed.


### Step 6 — R38 complete

All eight new large-direction/curve/loop/range/tail regressions failed before the
fix. Scaled geometry norms and safe midpoints preserve representable large
straight/reciprocal/loop directions. Finite checks cover generated control points,
tangents, cone coordinates, 2D arrow tails and padded locked scene ranges before
commit. Bounded screen-size compensation compares before dividing to avoid an
unnecessary overflow; ordinary sizing formulas and deliberate zero/tiny tangent
fallbacks remain. Unrepresentable derived geometry raises and retains the last
figure, effective spec and sizing diagnostics, with recovery tested.
Seventy-eight selected renderer/arrow cases pass. Two Chromium workflows exercise
actual reciprocal/loop controls on 1e6-scale 3D geometry, reject overflow without
publication, associate the inline error with the control, and recover finite
nonzero cone vectors. The cumulative notebook executes all six sections, checking
1e160 backend direction numerically and using 1e6 for the interactive GPU display.
No claim is made about WebGL rendering throughout float64's range.


## Implementation commits and next quality work

| Work | Pushed commit |
| --- | --- |
| Ordered plan | `a1c3625` |
| Step 1 / R33 | `36f44b4` |
| Step 2 / R34 | `2eef740` |
| Step 3 / R35 | `c242be3` |
| Step 4 / R36 | `9027a1e` |
| Step 5 / R37 | `f0370e2` |
| Step 6 / R38 | `d10cc69` |

The [quality assessment and prioritized roadmap](viewer-interaction-quality.md)
explains the post-remediation ratings, remaining native slider commit issue,
maintenance work with the best expected value, and external/hardware release
gates. The prior 3.5/5 review remains historical evidence; an increase is based on
demonstrated behavior rather than automatically closing a checklist.


## Final verification — 2026-12-16

All six steps were implemented in order with their own regression, notebook,
actual-browser check, result record and commit/push. Final checks use implementation
`d10cc69d322fb508ec78cd5e311fc1a9b539f4dc` with unchanged dependency ranges.

| Environment/check | Final result |
| --- | --- |
| Windows Python 3.14.2; Panel 1.11.2 / Param 2.5 / Plotly 6.9 | Complete `tests alg_graphs/tests`: 1,491 passed, 4,039 warnings, 186.84 s |
| Current Linux ARM64 Python 3.15.3; Panel 1.11.2 / Param 2.5 / Plotly 7.2 | Complete Python suite: 1,491 passed, 4,035 warnings, 133.02 s |
| Minimum Linux ARM64 Python 3.11.18; Panel 1.7.5 / Param 2.1 / Plotly 5.24 | Complete Python suite: 1,491 passed, 13 warnings, 230.53 s |
| All shipped JavaScript suites | 42 passed; zero skipped |
| Current Chromium complete browser suite | 126 passed, 1 warning, 381.13 s |
| Minimum Chromium complete browser suite | 126 passed, 1 warning, 419.00 s |
| Both endpoints: complete notebook queue | All 33 notebooks executed; template validated; source outputs remain cleared |
| Both endpoints: fresh source/wheel distributions and isolated package smoke | Passed editable/source and isolated wheel imports, assets, 2D/3D models and cleanup |
| Original independent review Python probes | All 11 pass unchanged (previously all failed) |
| Running course project kernel | All six interaction notebook sections executed successfully using `graph-gsp-colors` |

Raw logs, distributions, smoke JSON and executed copies remain ignored under
`build/interactions/` and the containers' `build/` directories. Dependency/kernel
warnings are retained/reported rather than hidden with new skips. Browser checks
use software Chromium/WebGL; the timing above describes correctness-suite duration,
not a matched latency benchmark. No new performance/memory improvement is claimed.

The running course snapshot's existing Python/JavaScript modules were checked
against known repository blobs before updating its installed source; independent
source edits were not overwritten. The new notebook is available at
`/home/jovyan/GSP_course/notebooks/viewer_interactions.ipynb`. Its executed copy is
under that container's `build/executed/`. Use the existing project kernel and
restart an already-running kernel to load updated modules; existing user kernels
were not interrupted. The original host workspace remains untouched. Temporary
minimum/current/proxy containers are returned to their initial stopped state;
the course container remains running.

[Hosted pipeline 3210864891](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210864891)
for the final implementation SHA above reports all five required jobs failed
before execution with `ci_quota_exceeded`. This is a hosted quota block, not a
passing pipeline or an executed test failure. No billing, runner, dependency,
allowed-failure or skip changes bypass it. The final docs-only commit records
these observed results and the [4/5 assessment](viewer-interaction-quality.md).
