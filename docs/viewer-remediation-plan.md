# Viewer review remediation plan (R14–R17)

Later findings R18–R25 and their verification are tracked in the
[follow-up remediation plan](viewer-followup-plan.md). The results below are historical.

Created 2026-12-16 after the [completed-rewrite review](viewer-completed-rewrite-review.md).
Work proceeds in the following order. Each implementation step gets failing
regressions first, targeted Python/JavaScript checks, an executed cleared-source
verification notebook, real Chromium interaction checks in 2D and 3D, a results
entry here, and a separate commit and push. Raw outputs stay under `build/`.
Public APIs, explicit ordering, exact rendering semantics and supported dependency
bounds remain unchanged. The review's historical evidence is not overwritten.

| Order | Scope and intended contract | Acceptance | Status |
| --- | --- | --- | --- |
| 1 | R14: `allow_signal` gates GUI-owned signal overrides and bars at preparation time. Disabled signals remain stored; renderer `set_signal()` retains its separately documented `show_signal` gate. | Constructor/show/rebuild/toggle/settings histories agree; node/edge payloads and 2D/3D controls restore base styles and reapply retained payloads. | Complete; results below |
| 2 | R15: normalize finite numeric colors without overflowing subtraction/span arithmetic; reject unrepresentable automatic domains before commitment. | Opposite finite extremes map to endpoints/midpoint; explicit limits clip correctly; centered/constant domains are finite or fail clearly; node/edge/signal/export agree and recovery works. | Complete; results below |
| 3 | R16: remove constructor mutation of Panel global throttling; select widget event semantics explicitly. | Both initial global settings survive multiple viewer lifetimes and failures; unrelated widgets remain usable; viewer controls still publish once and recover. | Complete; results below |
| 4 | R17: replace visible-label inference with explicit owned field-to-widget IDs; retain typed field provenance for color/scale errors. | Aliased labels and font subfields receive the correct error state/description; unrelated inputs do not; correction clears state; actual browser controls and notebook alerts verified. | Complete; results below |
| 5 | Release evidence: rerun supported endpoint checks, browser/notebook verification and available memory/performance probes; inspect hosted CI status. | Report exact workloads, environments and results; retain latency/GPU/platform exceptions. Quota/runner/billing changes require external action and are not represented as implemented fixes. | Complete investigation; external gates remain |
| 6 | Maintenance: centralize Panel widget label compatibility and repeated synchronization where justified; retain narrowly scoped private adapters and failure policies. | Minimum/current label compatibility, stable identity, ownership/publication and disposal regressions pass; warning reduction is measured without blanket suppression; notebook/browser controls remain functional. | Complete; results below |

Step 5 can complete its investigation and evidence deliverable while a hosted or
hardware gate remains blocked. Record that distinction explicitly before moving
to the independent maintenance step; do not claim the external gate passed.
No subscription/billing changes, new release, license selection or major-version
support expansion is part of this plan. No star increase is automatic: reassess
only after the new behavior and relevant release gates have evidence.

## Results

Planning baseline: code `7fb75fb`; review baseline 1,338 Python and 33 JavaScript
tests passed. New regressions must expose the reviewed defects before fixes.

### Step 1 — signal gate

Eight new node/edge, 2D/3D, constructor/runtime history regressions failed on
the baseline and pass after gating `_signal_presentation`. Disabled payloads
survive rebuilds, settings restoration and re-enablement; renderer endpoints
remain independent. Two real Chromium checkbox/dimension workflows pass.
`viewer_remediation.ipynb` executed in the running course container using the
project kernel (both dimensions). Source outputs remain cleared. The control
contract now explicitly says disabling retains runtime data and base styles.

### Step 2 — finite color arithmetic and native Plotly interpolation

Five of six new arithmetic cases failed before the fix (the narrow fixed-domain
control already passed). All 62 color-pipeline cases now pass, including finite
extremes, rejected unrepresentable domains, retained figure on failure and
recovery. Two real Chromium upload workflows pass in 2D/3D; the 2D check inspects
actual SVG fills. This exposed and fixed Plotly's own overflow: domains whose
span overflows use normalized marker coordinates, explicit raw-domain tick labels,
raw hover, preserved selection indices and exact `meta.raw_color_values` exports.
Ordinary domains retain their existing raw numeric marker path. The cumulative
notebook executes in the running course container. No numeric approximation,
new global cache or blanket warning suppression was added.

### Step 3 — local throttling and verified camera commits

The two false-host-policy regressions failed before the fix; all four initial
policy/failed-construction combinations now pass. Constructor global mutation
was removed. Existing Param controls retain their explicit throttled links;
camera sliders consume frontend release batches once and still support direct
Python value assignment. Unrelated widget processing retains the host policy.

Browser verification exposed a separate first-drag drift on the previous commit
as well: passive Python camera adoption was treated as an explicit command, and
SAVE could read a pre-settling snapshot. The GUI pane now uses explicit revisions
to distinguish commands from passive adoption; standalone panes retain their
existing camera/dictionary contract. A bounded interaction-only frame sequence
(maximum 60 frames, ending after three stable frames) captures and publishes the
settled camera once. Disposal cancels its pending frame. SAVE reads that settled
snapshot. No permanent task or global camera store was introduced.

Verification: 28 selected Python camera/global-policy/history cases, 21 shipped
camera JavaScript cases and 12 real Chromium numeric/Dense/camera/global-policy
cases pass. The notebook executes all three cumulative sections in the course
kernel. A broader run exposed four older rendering tests that implicitly relied
on the broken disabled gate; their fixtures now explicitly enable signals, with
all original rendered-output assertions retained, and those four cases pass.

### Step 4 — stable validation field identities

The three new palette/limit/center provenance tests and the JavaScript aliased-
label case failed on the baseline. Mounted Python coverage checks opacity,
outline, font and upload IDs and independence across viewers. Font failure and
recovery preserve the subfield. Typed color errors retain their source field;
the frontend uses explicit field-to-owned-model IDs instead of label text.

Six targeted Python cases, all 62 color cases, seven accessibility JavaScript
cases and 12 real Chromium alert/upload/color/aliased-control cases pass.
Eight alias cases seed backend alerts because native numeric controls clamp;
they exercise actual controls/DOM, while color and upload errors use real input
actions. Correction clears invalid state and description. The cumulative notebook
executes four sections in the course kernel and leaves an Opacity alert visible
for inspection. Source outputs remain cleared. Two previous error-message tests
now expect the actual limits field. Documentation is normalized to UTF-8.

### Step 5 — release evidence, native RSS and compatibility interaction

See [the measurements and gate status](viewer-remediation-results.md). Both pinned
stacks passed 1,364 Python tests and all 30 notebook executions. The current
stack passed all 57 browser cases and package/import checks. The first minimum
browser run passed 56/57: initial 3D turntable interaction did not respond.
Explicit initial orbit interaction fixes the affected first-drag workflow on
both stacks; the strict retention/SAVE/RESTORE assertions remain. Final full
browser reruns follow the maintenance step. Minimum package/import checks pass.

Three new native-memory regressions failed before implementation and pass, as
does an initial-orbit regression. Two additional scale-carrier cases caught a
remaining raw-coordinate assignment in extreme edge legends and now pass.
The 94-case color/benchmark suite passes. Native process enumeration is scoped
to the launched Chromium browser; exited/unreadable/missing observations stay
unknown. Renderer/GPU-process RSS is not GPU allocation or per-view leakage.
The cumulative five-section notebook executes in the running course container.

Hosted pipeline 3210134853 failed all five jobs before runner startup with
`ci_quota_exceeded`. No quota/billing/runner setting was changed. The investigation
and available measurements are complete; hosted CI, target-hardware latency,
GPU allocation and broader platform validation remain explicit external gates.

### Step 6 — shared widget compatibility and final verification

A small `widget_compat` module selects public label/name capabilities, sets
button labels and provides the existing displayed Param widgets through one
localized private boundary. GUI settings synchronization and accessibility share
that boundary; neither constructs replacement linked widgets. No version-string
switch, global setting, retry or warning suppression was added.

The two real mounted-widget regressions failed before extraction and now pass.
They cover label updates, dimension switches, settings restore and stable widget/
model identity. A representative GUI test decreased from 36 warnings to five;
the remaining messages concern Panel's separate button_type-to-color migration.
The large GUI and existing named private adapters/fallbacks remain maintenance
debt rather than being removed without compatibility evidence.

Final verification: 1,372 Python tests pass on Windows Python 3.14.2 and both
pinned Linux endpoints. Each Linux endpoint executes all 30 notebooks, passes
all 57 Chromium cases and fresh source/wheel/import/asset/model/cleanup checks.
All 36 shipped JavaScript tests pass. Current-stack warnings fell to 3,535
(minimum: 13); no warnings were blanket-filtered to obtain this reduction.

The six-section notebook also ran interactively in the running course kernel.
Live checks observed signal-off restoring three light-blue nodes and signal-on
restoring numeric colors/bars; both dimensions' checkboxes work. Extreme node
values paint black/gray/white. Opacity receives its field-specific invalid state
and description, which clear on correction. Camera keyboard radius changes from
2 to 2.1 and RESTORE returns to 2; SAVE updates its visible label. The notebook
copy is writable by the Jupyter user; host source outputs remain cleared.

All six ordered implementation/evidence steps are complete. Hosted quota,
physical-GPU allocation, target-hardware latency and broader platform/assistive-
technology coverage remain the explicit release gates in the results document.


## Pushed checkpoints

| Checkpoint | Commit |
| --- | --- |
| Review and ordered plan | `0365159` |
| 1 — signal gate | `897ff18` |
| 2 — finite colors | `cd3286c` |
| 3 — host policy and camera protocol | `905c6f8` |
| 4 — owned validation identities | `41f5a91` (verification notes: `327267b`) |
| 5 — release evidence and native RSS | `45099b8` |
| 6 — widget compatibility and final checks | `51e219a` |

The final code pipeline also remains quota-blocked; see the results document.
Documentation-only evidence commits do not replace the tested implementation
checkpoints or imply that unavailable external gates passed.
