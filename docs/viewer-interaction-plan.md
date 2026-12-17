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
