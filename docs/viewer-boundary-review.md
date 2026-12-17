# Review after the R26–R32 boundary remediation

Date: 2026-12-16 (America/New_York). Reviewed HEAD:
`ebc0764aa70c18182afca4183150d2fecfd4084f`; final implementation `d145f62`.
Compared the complete seven-step [boundary plan](viewer-boundary-plan.md), its
commits against `615312b`, earlier remediation contracts, current implementation,
regressions, notebook cells, browser fixtures, packaging and CI configuration.
Production code and tracked tests were not changed during this review. Independent
probe source/logs remain ignored under `build/review4/`.

## Assessment

**Overall: 3.5/5 stars.** The remediation makes real improvements: consistent pane
wrapper ownership, detached cleanup defaults, explicit NumPy conversion, finite
arrow sizing and scaled camera norms. The positive regression queue passes.
However, new camera provenance fails after a normal dynamic-tab remount, and the
new uniform edge-color action fails for the data modes it is meant to replace.
Projection-wide callback suppression and incomplete scalar-color representation
also leave the central control synchronization goal unfinished.

This is an engineering assessment using common software-quality attributes,
not a formal certification or a formula prescribed by a standard. The unchanged
overall rating reflects the remaining observable defects, not a claim that the
implementation made no progress. No critical security vulnerability or catastrophic
data loss was demonstrated. Release readiness remains conditional.

| Criterion | Stars / 5 | Reason |
| --- | ---: | --- |
| Functional correctness | 3.5 | Broad feature parity and atomic validation; uniform edge actions and scalar color controls still disagree with intended behavior. |
| Reliability and lifecycle | 3.5 | Wrapper reuse and cleanup isolation are improved; view lifetime and camera sequence lifetime still disagree. |
| Maintainability | 3.5 | Cohesive helpers and explicit ledgers help; global projection suppression, duplicated load-time projection and broad compatibility fallbacks remain fragile. |
| Performance efficiency | 3.5 | Bounded immutable palette caches and buffer reuse remain intact; no fresh speed improvement is established and recorded p95 exceeds the goal. |
| Verification | 4 | Large Python/JavaScript/browser coverage and executed notebooks; missing remount, edge-action, observer and wider numeric histories are now reproduced. |
| Compatibility | 4 | Supported endpoint package/model evidence is substantial and accurately qualified; several private Panel/Bokeh/Plotly boundaries still need hosted verification. |
| Interaction and accessibility | 3.5 | Ordinary keyboard/labels/focus coverage is strong; camera SAVE authority and enabled/uniform color controls have concrete defects. |

## Findings, ordered by severity

### R33 — P2: uniform edge-color replacement retains the old color mode

Sources: `alg_graphs/alg_graphs/graphvisualization_gui.py:767–771` and
`:1607–1612`; `gui_styles.py:52–61`.

The new **Use uniform edge color** button calls `_on_edge_color_change`, which
assigns the picker string but leaves `edge_color_mode` unchanged. The equivalent
node-color handler explicitly switches its mode to `auto`; the edge handler does
not.

Reproduction: set `edge_color_mode='numeric'`, provide the two ordered values
`[0., 1.]`, and call `gui.update()`. Clicking **Use uniform edge color** then
raises/reports `edge_color: Numeric colors require real values for every entity`.
The picker remains disabled and the renderer retains an invalid pending string
in numeric mode. Real Chromium controls reproduce this in both 2D and 3D.
With categorical values `['A', 'B']`, the button succeeds superficially but treats
`#a9a9a9` as another category and renders a palette color (`rgb(68,3,87)` in the
probe), rather than the chosen uniform gray.

Impact: a new ordinary GUI recovery action cannot perform its advertised job.
This is an introduced action-path defect in step 4, not a failure of the renderer's
numeric validation. The new mixed-style browser test exercises node/text actions,
but does not exercise the edge action in numeric/categorical modes.

Correction: change color mode and source together through the existing GUI commit
owner. Add both-mode, both-dimension actual-button regressions, checking rendered
edge/arrow colors, enabled picker, cleared error, one publication and following
picker edits. Preserve the existing categorical history policy explicitly.

### R34 — P2: camera interaction sequence resets on view recreation

Sources: `alg_graphs/alg_graphs/camera_pane.js:37–41` and
`alg_graphs/alg_graphs/graphvisualization_gui.py:2757–2767`.

JavaScript initializes `sequence=0` for each Plotly view, but Python keys its
accepted sequence ledger by the persistent Bokeh model ID. Panel dynamic tabs
remove/recreate the browser view while retaining that same Bokeh model. The next
view therefore starts below or equal to the old accepted sequence and is rejected
as a replay.

Confirmed browser history: embed `gui.view()` in `pn.Tabs(..., dynamic=True)`;
perform a real drag (accepted sequence 2); select another host tab and return;
issue a normal camera-radius command; drag again. The settled event actually
arrives in Python with the same model ID, the current `gui-camera-1` revision and
sequence 2. Its camera matches the live display, but accepted `camera_params`
remains at the command orientation. The reproduction waits for that exact payload
to reach Python before asserting, so this is not a transport timing assumption.
SAVE uses the unchanged accepted state and consequently saves the wrong camera.
More interactions before removal increase the number of rejected new drags.

Impact: introduced step-1 regression under supported Panel composition. The
ordinary first-drag test and separate-root tests do not cover a new view for an
existing model. The step-2 wrapper identity repair itself remains valid.

Correction: make sequence allocation live as long as its identity (for example,
owned model-lifetime sequencing shared by recreated views), or implement an
explicit view-generation ownership protocol. Do not clear the replay ledger or
relax revision guards merely to accept the next event. Test repeated dynamic-tab
remounts, genuine first drag, SAVE/RESTORE/style edits, stale replay and multiple
views, alongside disposal of old listeners/frames.

### R35 — P2: projection suppression drops automatic non-widget updates

Sources: `alg_graphs/alg_graphs/gui_styles.py:37–45`, `:85–87` and
`alg_graphs/alg_graphs/subscriptions.py:82–95`.

`_Subscriptions._guard` returns early for *every* owned callback while
`_syncing_style_controls` is true. That includes renderer controls, GUI Params and
pane events, not just callbacks caused by writes to manual widgets. External
widget observers remain active, as the plan requires, but changes they make can
silently lose the normal owned update route.

Reproduction: enable dense mode, attach an ordinary Param observer to the node-size
widget, and have it assign `gui.vis.dense_graph_node_size=4`. Assign
`gui.vis.node_size=21` and call `gui.update()`. The projection invokes the observer;
the renderer Param becomes 4 but the rendered markers remain 6, with no pending
request. A second probe uses that observer to assign `gui.force_3d=True`: the Param
becomes true while positions and the node trace remain 2D. Both are normally
automatic public control routes. This is post-commit control observation, not an
unsupported mutation from a rendering/preparation callable.

Impact: step 4's source synchronization introduces a broader event-loss boundary
than its widget-loop prevention requires. Linked applications can leave Params,
controls and figure in contradictory states.

Correction: suppress only owned feedback from the widgets being projected;
retain/queue semantic renderer and GUI updates through the existing owner. Add
observer-linked automatic renderer/GUI cases with final figure/control agreement,
bounded publication counts, nested transactions and close-during-observer coverage.
Do not disable external watchers or add an independent render owner.

### R36 — P2: scalar CSS colors can still project a false picker value

Sources: `alg_graphs/alg_graphs/gui_styles.py:52–61` and
`alg_graphs/alg_graphs/graphvisualization_gui.py:1131–1145`.

Projection equates any string with a directly representable picker color. Its
converter recognizes integer `rgb(...)` and Matplotlib color strings, then silently
falls back to `#add8e6`. The renderer's shared parser supports more syntax.

Confirmed examples after `gui.vis.node_color=...; gui.update()`:

| Accepted source | Rendered color | Picker |
| --- | --- | --- |
| `hsl(120,100%,50%)` | `rgb(0,255,0)` | enabled `#add8e6` |
| `rgb(100%,0%,0%)` | `rgb(255,0,0)` | enabled `#add8e6` |
| `rgba(255,0,0,0.5)` | half-transparent red | enabled `#add8e6` |
| `transparent` | transparent black | enabled `#add8e6` |

The uniform-replacement button is hidden for all four. String categorical sources
also need classification by mode rather than Python type. The converter predates
this queue, but step 4's scalar synchronization and truthful nonrepresentable-input
presentation still do not close this case.

Correction: share canonical literal parsing and distinguish picker-representable
opaque colors from alpha/data sources. Preserve alpha/source semantics until an
explicit replacement is requested. Add node/edge/text cases for HSL, percentages,
RGBA/transparency and scalar categories, without resolving user callables again.

### R37 — P3: finite extreme edge signals overflow width normalization

Sources: `alg_graphs/alg_graphs/assign_colors_and_sizes.py:91` and
`alg_graphs/alg_graphs/graphvisualization_gui.py:2918–2921`.

The color domain path was made numerically stable in an earlier queue, but the
shared width/size normalization helper still subtracts raw extrema directly.
With edge width mapping enabled, a complete finite signal `[-1e308, 1e308]`
passes signal-domain validation. `v_max-v_min` and one numerator overflow;
normalization produces NaN and rendering rejects with
`edge_width: expected finite nonnegative real values` in both 2D and 3D. The
intended bounded widths `[0.5, 6.]` are representable.

This is a pre-existing numeric limitation, not a new scalar-serialization defect.
Failure retains the committed display; no silent invalid width commitment was
observed. It remains relevant to the advertised finite signal support.

Correction: use scaled bounded normalization and validate the resulting dimensions.
Test opposite extremes, equal values, empty inputs and ordinary signed signals;
retain normal width/node-size semantics and numerical tolerances.

### R38 — P3: 3D arrow direction norms still overflow for finite geometry

Source: `alg_graphs/alg_graphs/graphvisualization_helpers.py:383–392`; related
squared-norm geometry paths remain in `graphvisualization.py`.

For one directed edge from `(0,0,0)` to `(1e160,0,0)`, the positions and true edge
length are finite. `np.linalg.norm([dx,dy,dz])` overflows while squaring. Dividing by
infinity commits a cone with `u=v=w=0`, despite positive finite `sizeref`, so the
arrow loses its direction. The new sizing checks pass because all sizes and zero
vectors are finite. A direct numeric probe confirms this independently of browser
GPU limits. Very small nonzero lengths can underflow to zero and be skipped too;
this review's failing assertion targets the large case without changing the
existing small-edge tolerance policy.

This predates step 6 and is outside its narrow scalar/size acceptance criteria.
It is nevertheless an unchecked finite-geometry limit in the completed rewrite.

Correction: use scaled direction/tangent norms and validate generated geometry
before commitment. If some geometry remains outside the supported numeric range,
reject it explicitly while retaining the last figure. Add direction and recovery
assertions, not only finite `sizeref`/cone-existence checks. Do not claim that
backend arithmetic validation proves WebGL rendering at arbitrary magnitudes.

## Comparison with the remediation plan

| Step | Review conclusion |
| --- | --- |
| 1 / R26 camera intent | Normal command/drag workflows pass; incomplete across view recreation (R34). |
| 2 / R27 pane ownership | Wrapper/inner-model cache now matches Panel reuse; composition/close fixes remain valid in reviewed paths. |
| 3 / R28 cleanup defaults | Detached defaults close the demonstrated aliasing histories; no recurrence found. |
| 4 / R29 canonical controls | Shared projection is useful, but edge mode, callback ownership and valid scalar color cases remain incomplete (R33/R35/R36). |
| 5 / R30 NumPy settings scalars | Explicit family conversion removes recursive scalar peeling; supported/rejected-family policies are clear and covered. |
| 6 / R31 finite arrow sizes | Canonical float and derived size checks close the reviewed size-overflow defect. R38 is an additional direction-geometry boundary, not evidence that these size checks failed. |
| 7 / R32 camera norms | `math.hypot`, candidate validation and bounded asin close the reviewed radius cases. No recurrence found. |

The commit ordering and per-step regression/notebook/browser results match the
recorded plan. Its final claim that all findings are closed should be qualified
for the broader step-1/step-4 acceptance contracts above. Earlier staged rendering,
signal-domain ordering, finite position validation, category persistence and
lifecycle isolation remain valuable; this review did not reproduce a regression
in those positive paths.

## Workarounds, hacks and maintainability

No new source-path injection, downloads in the course execution path, generated
outputs, process-wide Plotly monkey patch, dependency change, license choice or
hidden performance decimation was found in the boundary diff. Palette compilation
remains immutable and bounded (`lru_cache(maxsize=64)`); no graph, frame or callable
is retained in that shared cache. Source snapshots and explicit refresh remain
per viewer. The nullable FloatInput adapter targets a supported Bokeh null value;
it is not a DOM substitution that hides NaN from users.

There are still deliberate private compatibility patches: the view-owned
`_layout_data`/`remove` wrappers, Panel inner-model/dispatch maps and temporary
Plotly figure message hooks. They are localized, restored by identity and backed
by tests; that makes them justified compatibility adapters, with ongoing upgrade
cost. R34 demonstrates why their lifetime invariants need browser remount tests.

The older GUI still duplicates load-time widget synchronization before the shared
publication projection, includes disabled camera-bridge stubs, and has broad
`except Exception`/retry branches in camera transport and best-effort diagnostics.
These are maintenance risks rather than independently proven new defects here.
Remove redundant synchronization/stubs only with failure-history coverage;
separate diagnostic best effort from state-changing failure handling. The
projection-wide guard in R35 is a concrete overbroad workaround that should be
replaced, not expanded.

## Verification and release limits

Fresh checks on the reviewed implementation:

| Check | Result |
| --- | --- |
| Complete Windows Python 3.14.2 production suite (`tests alg_graphs/tests`) | 1,431 passed; 3,824 warnings; 235.78 s |
| Shipped camera, accessibility and benchmark JavaScript suites | 39 passed; zero skipped |
| Current Linux ARM64 / Python 3.15.3 Chromium production suite | 95 passed; 1 warning; 313.56 s |
| Current cumulative `viewer_boundaries.ipynb` | All seven sections executed |
| Source notebook checker | All 32 notebook sources and the template validate with cleared outputs |
| Independent Python defect probes | 11 failed as expected against the desired behavior; 55 warnings |
| Independent real Chromium defect probes | 3 failed as expected: numeric uniform-edge action in 2D/3D and 3D dynamic remount |

Windows uses Panel 1.11.2 / Param 2.5 / Plotly 6.9; the current Linux container
uses Panel 1.11.2 / Param 2.5 / Plotly 7.2. Browser rendering is software Chromium /
WebGL. These are correctness checks, not matched performance samples. No production
assertions, dependency ranges or skip policies were changed. The full Python suite
was not rerun on minimum/current Linux during this review; fresh package builds
and the full 32-notebook execution queue also were not repeated. The preceding
implementation's endpoint/build/full-notebook evidence remains historical evidence
and is not relabeled as fresh work.

The raw Python/JavaScript/browser logs, independent probe sources, notebook log
and hosted CI response are retained locally under `build/review4/`. The isolated
browser fixture adds diagnostic state and wraps the existing GUI in ordinary
dynamic Panel tabs; it does not change library behavior or invoke private camera
adoption to manufacture a drag. The actual control interaction is delivered by
Playwright. Temporary probe tests were removed from the container's production
test tree after execution, and the compatibility container was restored to its
initial stopped state.
The independent probes intentionally assert the desired behavior and fail on the
reviewed implementation; they are separate from the existing production suites.
Their Python cases number eleven: R33 (2), R35 (2), R36 (4), R37 (2), R38 (1).
The browser probes add R33 in both dimensions and R34's real dynamic-tab history.

The latest hosted pipeline for reviewed HEAD,
[pipeline 3210742489](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210742489),
was checked during this review. All five jobs failed before execution with
`ci_quota_exceeded`. Local checks are not a hosted green pipeline. No billing,
runner or CI bypass changes were made.

Existing matched p95 observations remain 152.97 ms in 2D and 246.55 ms in 3D,
above the 100 ms goal. No fresh matched latency or memory benchmark was run in
this review; correctness runs must not be presented as a speed comparison.
Physical GPU/VRAM, other browser engines, full screen-reader behavior,
platform coverage and licensing/release decisions remain qualified as in the
release audit. The original workspace and running course container are preserved.


## Recommended priority

Resolve R33–R36 before treating the control/camera remediation as complete. Add
the missing lifecycle and cross-mode regression histories, rather than broadening
time guards or disabling observers. Address R37/R38 with scaled numerical
operations or an explicit validated geometry envelope. Then repeat endpoint,
notebook/browser, package and available release checks. Keep the existing latency,
hardware and hosted CI gates explicit; no rating increase is automatic.
