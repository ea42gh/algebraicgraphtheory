# Review after the R18–R25 follow-up

Date: 2026-12-16. Reviewed HEAD: `615312b` (implementation `3d08549`).
This is an independent review of the completed follow-up against
[its plan](viewer-followup-plan.md), the older thirteen-step queue and the
public API/settings/lifecycle contracts. Production code and tracked tests were
not changed. Isolated probes and raw logs are under ignored `build/review3/`.

## Assessment

**Overall: 3.5/5 stars.** The typed palette, owned accessibility child, public
Param actions, finite signal conversion and structured font errors are substantive
improvements. The documented positive workflows pass again. Ordinary camera
interaction and public-style synchronization still have correctness gaps; normal
standalone composition exposes incomplete close behavior. Shared mutable defaults
and two numeric conversion boundaries also remain. None of the findings below
establishes a critical security defect or catastrophic data loss.

The stars are an engineering judgment using common software-quality attributes,
not a certification or a scoring formula prescribed by a standard. The increase
from the prior 3/5 reflects demonstrated improvements; it does not declare the
release gates passed or award the plan's >=4/5 targets automatically.

| Criterion | Stars / 5 | Assessment |
| --- | ---: | --- |
| Functional correctness | 3 | Broad feature parity; SAVE can miss an actual drag and visible controls can disagree with the documented public update path. |
| Reliability/lifecycle | 3 | Staged rendering and terminal API checks remain useful; composition-sensitive teardown and shared-default aliasing violate isolation. |
| Performance efficiency | 3.5 | Palette history is bounded and successful font rendering adds no new validation work; the previously measured browser latency exception remains. |
| Maintainability | 3.5 | Shared converters and explicit owned subscriptions help; duplicated manual control state, large GUI methods and private model/message adapters remain costly. |
| Verification | 4 | Fresh 1,403 Python / 38 JavaScript / 18 production browser cases pass; independent failure-history probes expose missing coverage. |
| Compatibility | 3.5 | Earlier endpoint evidence is substantial and locally qualified; extended NumPy scalars still break shared serialization and hosted jobs cannot start. |
| Interaction/accessibility | 4 | Owned service survives GUI row composition and real font errors are associated correctly; user camera intent and stale displayed control values remain interaction defects. |

## Confirmed findings

### R26 — P2: SAVE loses a genuine drag during the command guard

Sources: `graphvisualization_gui.py:2380`, `:2507`, `:2517`, `:2716–2752`.

The accepted-state SAVE reader fixes the rejected-raw-event bug, but the
one-second foreign-camera guard rejects every different pose, including real
new user interaction. No command generation/user-interaction provenance is
carried through this acceptance decision. If a drag finishes during the guard,
its final release/settling events can all be discarded; there is no later replay.
SAVE then records the old command, although the display has the dragged pose.

Two real Chromium cases reproduce this starting in 2D (then switching to 3D)
and directly in 3D, using only the ordinary Camera r keyboard control, a real
pointer drag, and SAVE. No fabricated camera event is needed for this reproduction.
The saved eye was approximately `(1.575, .909327, 1.05)`; the displayed dragged
eye was `(2.05698, -.421737, -.0312608)`. At SAVE the guard had approximately
0.104 s and 0.666 s remaining in the two runs. Earlier seeded-transport probes
also reproduce it, but are not the basis for the real-interaction claim.

This is a user-visible regression of the new SAVE authority in `ffa20d5` over
an existing time heuristic: the prior raw cache could capture a genuine drag,
but also accepted rejected stale events. Returning to raw-cache precedence would
reopen R19. Distinguish stale command acknowledgements from newer interaction
intent, and make accepted settled state authoritative only after that distinction.
Add command -> immediate real drag -> SAVE -> RESTORE and subsequent style-edit
coverage, including callbacks arriving around command completion.

### R27 — P2: standalone parent composition breaks visible close cleanup

Sources: `camera_pane.py:107–119`, `:129–150`, `:176–188`.

`CameraPreservingPlotly._get_model` returns a Bokeh wrapper Column, while Panel's
`_models[root_id]` still identifies the inner Plotly model. Normal parent layout
reconciliation reuses that cached inner model instead of the returned wrapper.

A public workflow is enough:

```python
pane = renderer.view()
parent = pn.Column(pane)
# Mount parent, then later:
parent.append(pn.pane.Markdown('Application legend'))
renderer.close()
```

In both structural 2D/3D probes the parent initially contains the wrapper and
camera initializer; after append it contains the raw Plotly model and the
initializer is absent from `root.references()`. A real 3D Chromium close probe
passes without append and fails with append. After the composed close there is
still a visible **620 x 500** Plotly element with **eight modebar buttons**.
Its trace count and canvas count are both **zero**. Do not describe this result
as retained graph data, WebGL contexts, VRAM or a GPU-memory leak.

A separate drag/style browser probe after append passed; loss of the wrapper
does not establish a general camera reset in that scenario. The demonstrated
failure is ownership and visible teardown. This is inherited integration debt,
not a regression introduced by the new GUI accessibility child. Make the model
returned for the pane consistent with Panel's cached/reused model ownership,
and test mount -> parent append/replace/remove -> update -> close twice while
preserving the caller's legend/parent. The GUI row fix does not cover this
standalone adapter boundary.

### R28 — P2: closing a renderer aliases mutable class defaults

Source: `graphvisualization.py:1922–1947`.

The cleanup loop assigns `type(self).param[name].default` directly. Mutable
`node_textfont` and `arrow_params` dictionaries consequently become the actual
class-default objects instead of detached instance values.

A probe found neither dictionary shared with its class default before close,
and both shared afterward. Editing the closed renderer's font size to 77 and
arrow style to 5 then made a newly constructed unrelated renderer start with
those values. The probe restored the original defaults and verified restoration.
Merely calling close does not change the default contents; the later in-place
edit is the trigger.

This cleanup shortcut violates instance/host isolation and makes a closed object
an unexpected route to global configuration. It is inherited lifecycle code.
Use fresh owned mutable reset values or release references without exposing
class-default objects. Add post-close in-place mutation tests that construct
fresh renderers/GUI children afterward and check both defaults and actual traces.

### R29 — P2: public renderer edits publish correctly but leave controls stale

Sources: `graphvisualization_gui.py:1205`, `:1315`, `:2791`, `:2913`;
public update contract in `viewer-api.md`.

The documented `gui.vis` assignment + explicit `gui.update(...)` path updates
the figure but does not synchronize the manual style controls. The GUI has one
publication owner, but still has two inconsistent representations of settings.

```python
gui.vis.node_size = 24.
gui.vis.node_textfont = {'color': 'red', 'size': 24., 'family': 'Verdana'}
gui.update(nodes=True, edges=False, arrows=False, signal=False)
```

In Python and real Chromium in both dimensions, the actual markers have size 24,
but Node size displays **15**, Text size **14**, and Font family **Arial**.
The browser regression expecting 24 fails; the diagnostic captures all three
stale controls. Subsequent editing therefore starts from an obsolete value.
This is an inherited ownership gap in the supported public editing path, not a
failure of the new typed custom palette selector.

Synchronize representable scalar values from canonical renderer state through
the existing owner, suppressing only owned feedback rather than Panel model
updates. Define truthful mixed/vector/callable presentation where a scalar
control cannot represent the source. Avoid adding another broad render watcher.
Test Python/API -> displayed controls -> next keyboard edit, plus settings,
transactions, invalid-pending styles and exactly-once publication.

### R30 — P2: supported NumPy wider scalars recurse during settings conversion

Source: `viewer_settings.py:150–155`; export wrappers around `:226–245`.

`_json_value` assumes `.item()` always leaves the NumPy scalar family. For
`np.longdouble` it returns another `np.longdouble`; the recursive branch never
reaches the finite-real conversion. A valid setting such as:

```python
v.vis.node_clim = (np.longdouble('1.5'), np.longdouble('2.5'))
v.save_settings()
```

raises **RecursionError**, whereas float64/native float equivalents save as
`[1.5, 2.5]`. Arrays whose `.tolist()` contains wider scalars have the same
recursive conversion path. The minimal scalar failure was reproduced on Windows;
the issue is separate from the Linux-only additional exponent range.
The serializer's documented promise to convert NumPy scalars into finite native
JSON values is incomplete. This is inherited shared-converter behavior.

Handle supported numeric scalar types explicitly, check the representability of
the native result, and reject unsupported/unrepresentable values with a fielded
ValueError. Cover finite wide scalar/array values, oversized values, nonnumeric
NumPy scalars and dictionary/file/download routes; do not skip platforms where
longdouble has the same exponent range as float64.

### R31 — P2: arrow normalization and scaling still commit nonfinite sizes

Sources: `arrow_settings.py:23–43`; `graphvisualization.py:1119–1127`;
`graphvisualization_helpers.py:318–345`, `:415`.

The arrow resolver checks finiteness before `float(value)` but does not validate
the converted value. In current Linux, finite `np.longdouble('1e400')` head_size
becomes Inf. Both 2D/3D public renderer updates succeed; arrow annotation sizes
or cone sizeref export as JSON null.

The problem also exists without wider dtypes: finite Python `head_size=1e308`
and finite `arrow_scale_factor=200.` overflow derived sizing in both dimensions.
The 3D sizing diagnostic contains Inf and cone `sizeref` serializes as null;
2D annotation `arrowsize` values serialize as null. No exception preserves the
previous valid render because Plotly accepts these nonfinite numeric properties.
This is a remaining numeric/commit-boundary gap, not a failure of the now-correct
signal conversion in R23.

Validate both canonical float conversion and derived arrow sizes before committing
spec/figure state. Add cross-dtype and scaled-product overflow tests with retained
figure/derived-state assertions and normal recovery. An explicit supported upper
bound is acceptable if documented; silently converting to null is not.

### R32 — P3: camera radius conversion overflows/underflows for finite inputs

Sources: `graphvisualization_gui.py:2401–2406`, `:2639–2644`.

Both camera-to-radius paths use `sqrt(x**2 + y**2 + z**2)`. Finite public
`camera_r=1e200` can produce a finite eye, but public SAVE raises OverflowError
when converting that eye back to radius. At `1e-200`, the same norm reports zero.
A finite camera mapping with eye components around `1e308` also fails during
settings load. Camera radius has no finite hard upper bound; the API says finite
camera inputs are expected. These extremes are low priority for normal viewports.

Use a scaled norm such as `math.hypot` and validate genuinely unrepresentable or
nonfinite camera candidates before adoption. Retain the existing camera projection
policy; this is numeric validation, not a request for a projection redesign.
Test large/tiny finite values and save/load/recovery, including a true norm outside
the float64 range.

## Hack/workaround and regression audit

- **Demonstrably fragile:** the elapsed-time foreign-camera rejection heuristic.
  It conflates stale transport with newer user input; R26 is a real pointer case.
- **Demonstrably fragile:** returning a different wrapper from the model stored
  in Panel's reuse cache. R27 explains why ordinary parent edits bypass teardown.
- **Unsafe cleanup shortcut:** resetting mutable Params to class-default objects,
  exposed by R28. This is not an immutable cache optimization.
- **Improved boundary:** typed Select dictionaries plus a bounded current custom
  palette slot replace string representations/history. The load -> named -> custom
  path and actual canonical RGB rendering pass again. Callback suppression lets
  Panel synchronize its models rather than discarding every widget event.
- **Improved boundary:** the accessibility initializer is now an owned Panel child;
  its initial labels/field IDs are prepared before serialization and registry
  updates reconcile explicitly. GUI append/replace/remove and real error recovery
  pass. Live-root aggregation is bounded by active mounts; the raw-slider
  cross-document restriction remains documented.
- **Reasonable targeted adapter:** task generations cancel obsolete queued captures
  when layout intent changes, and per-view removal restores methods/listeners.
  The existing fixture proves that specific interleaving. GUI commands also use
  relayout transport; the fixture's layout-revision mutation is not proof of every
  asynchronous transport ordering. No additional unproved R20 regression is claimed.
- **Reasonable error design:** font provenance is typed at failed rendering, using
  Plotly validators rather than parsing exception wording. The successful path
  allocates no extra font object. Public/nested and real font-control recovery pass.
- **Private boundaries remain:** `_layout_data`, `_fullLayout.scene._scene`, Panel
  `_models` / existing Param `_widgets`, Param `_validate`, and temporarily suppressed
  Plotly message hooks / trusted trace validation. They are localized and tested,
  not removed by this queue. The synchronous validation/transport exclusions are
  explicitly documented; they should not be advertised as general transactions.
- **Maintenance debt:** the large GUI, broad legacy catch/fallback blocks, disabled
  camera-bridge helpers and process-wide registration of class-scoped settings CSS
  remain. The CSS is scoped to viewer classes; no unrelated-widget styling failure
  was established. Avoid turning that observation into another global-policy defect
  without an observed effect or a stronger contract.
- No new blanket warning filters, xfails, skips, CI allowed-failure rules or relaxed
  latency thresholds were found. Test-only seeded backend actions are explicit;
  they complement real pointer/keyboard/upload tests, but do not cover every history.

## Comparison with the remediation plan

| Follow-up step | Review conclusion |
| --- | --- |
| 1 — R18 typed/bounded palettes | Delivered for the declared palette contract. Curated names and typed current custom values work; repeated custom load history is bounded. Generic public-style synchronization is still R29. |
| 2 — R19 accepted camera SAVE | Raw rejected snapshots no longer bypass guards. R26 shows the acceptance policy itself can discard a real new drag; the ordinary interaction contract remains incomplete. |
| 3 — R20 capture generations | The reviewed layout-change/queued-callback interleaving is fixed and its tests pass. Do not generalize those fixtures to every relayout ordering or to R26's user-intent problem. |
| 4 — R21 public actions | Delivered: public Param Events and buttons share owned handlers, and post-close owned callbacks are inert. |
| 5 — R22 accessibility ownership | Delivered for GUI row mutations and field routing. R27 is a separate standalone pane wrapper/teardown boundary left by the broader rewrite. |
| 6 — R23 signal conversion | Delivered: fresh Linux wider-float signal regressions pass. R30/R31 expose separate persistence and arrow numeric boundaries. |
| 7 — R24 deferred font provenance | Delivered for the exercised public/nested font errors, including browser invalid state, descriptions and recovery. Public style/control coherence is R29. |
| 8 — R25 host notification policy | Delivered for notifications/throttling; actual disabled-notification validation works. R28 reveals a different global-state route through cleanup defaults. |

The older thirteen-step plan has substantial functional and verification coverage.
Its >=4/5 correctness, lifecycle, compatibility and maintainability targets are
not yet met by the histories above. Another wholesale rewrite is unnecessary;
fix canonical state/ownership and numeric boundaries, keeping the passing semantic
and browser tests. Local completion is still not hosted/release certification.

## Fresh verification and limits

- Windows full baseline: **1,403 passed**, 3,682 warnings, 231.83 s.
- Shipped camera/accessibility/benchmark JavaScript: **38 passed**, zero skipped.
- Current Linux real Chromium production workflows: **18 passed**, 61 deselected,
  one warning, 60.85 s. Includes custom palettes, first drag, Param actions,
  GUI composition, real deferred font errors and host-disabled notifications.
- Fresh Linux wider-float signal conversion: **four passed**, 441 deselected.
- Independent Chromium probes: public-style control synchronization failed in
  both dimensions; immediate real drag/SAVE failed in both starting dimensions;
  standalone close passed without composition and failed after parent append.
  A standalone drag/style probe after parent append passed. These failure probes
  are separate from the passing production baseline and did not alter its tests.
- Python/NumPy probes establish class-default aliasing, scalar serialization
  recursion, camera norm extremes and 2D/3D nonfinite arrow commitment. The
  closed-default probe restored the original class dictionaries explicitly.

The earlier full minimum/current runs, 31-notebook execution, 79 current browser
cases and 22 affected minimum cases were inspected as historical evidence, not
rerun wholesale in this review. No notebook execution, package rebuild or timing/
memory benchmark was rerun. No claim is made about a browser-native memory leak
from the retained standalone toolbar; the measured data/canvas counts were zero.

Hosted status was checked afresh for reviewed HEAD `615312b`:
[pipeline 3210568513](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210568513)
failed all five jobs before runner startup with `ci_quota_exceeded`. No hosted
artifacts establish success. Previously measured p95 values (152.97 ms 2D /
246.55 ms 3D for the documented workload) remain above the 100 ms target;
these are historical observations, not fresh review timings. Physical GPU/VRAM,
longer native-memory trends, other engines/platforms, real screen readers and
release/licensing decisions remain qualified gates.

## Suggested order

Fix R26's camera intent acceptance first. Address R27/R28's lifecycle/model/default
ownership next, then R29's canonical control synchronization. Harden shared scalar
serialization and arrow conversion/derived arithmetic (R30/R31), followed by
camera norm extremes (R32). Each needs a failure-history regression and targeted
notebook/browser evidence; retain the existing passing workflows and explicit
release exceptions throughout.
