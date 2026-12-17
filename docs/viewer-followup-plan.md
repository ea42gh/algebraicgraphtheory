# Viewer follow-up remediation (R18–R25)

Subsequent findings R26–R32 and their results are tracked in the
[boundary remediation plan](viewer-boundary-plan.md). The evidence below is historical.

Created 2026-12-16 against `5fb0068`, following [the review](viewer-remediation-review.md).
Implement in order; each step includes defect regressions, executed notebook cells,
real Chromium checks in 2D and 3D where applicable, a results entry, and its own
commit and push. Keep generated outputs under ignored `build/`; commit cleared
notebook sources. Preserve public APIs and host application policy.

| Step | Finding | Implementation and acceptance |
| --- | --- | --- |
| 1 | R18: typed, bounded palettes | Map display labels to typed palette values. Retain at most the current custom palette per control; load, choose named, reselect custom must work for nodes and edges. Repeated distinct loads must not grow options. |
| 2 | R19: accepted camera SAVE | SAVE uses accepted camera state, never a raw event rejected by command guards. Test prior snapshots, rejected late events, command/SAVE/RESTORE and subsequent accepted drags. |
| 3 | R20: camera capture generations | Cancel/invalidate pending settling on explicit revisions. Stale callbacks cannot publish or restore old poses; preserve first drag, bounded settling and disposal. |
| 4 | R21: public camera actions | Public SAVE/RESTORE Events and buttons share one owned action path. Test trigger/button parity, single execution and disposal. |
| 5 | R22: accessibility ownership | Make initializer an owned Panel child synchronized through layout mutations. Test append/remove/replace, independent viewers, keyboard/error routing and disposal. |
| 6 | R23: signal conversion | Validate an owned float64 candidate before committing state. Reject overflow without warnings or mutation; cover platform-dependent wider floats and valid recovery in both dimensions. |
| 7 | R24: deferred validation provenance | Preserve structured font group/subfield provenance at validation time, including public assignments and nested transactions. Real invalid font edits must associate errors and clear them on recovery. |
| 8 | R25: host notification policy | Stop enabling global notifications in constructors. Both initial policies, overlapping viewers, construction failure and close retain host policy; persistent inline errors still work. |

Use the existing test modules and browser fixture; add one cumulative verification
notebook. Run relevant checks per step and the complete Python/JavaScript suite
at the end. Hosted CI quota, physical GPU memory, browser latency targets and
other previously documented release gates remain explicit limitations; this
queue does not change billing, dependencies, licenses or release status.

## Results

Implementation results are recorded per step below; final cross-stack checks follow step 8.

### Step 1 — R18 complete

Four new node/edge × 2D/3D regressions failed before the fix. Nine selected
palette Python tests now pass. Typed Select dictionaries retain one custom slot;
font-family extras also replace their current slot. Callback suppression leaves
Panel model synchronization active (discarding all Param events did not).
Four real Chromium upload/named/custom/rendered-color cases pass. The cumulative
`viewer_followup.ipynb` executes in the current Linux container, with source
outputs cleared. Browser checks use canonical RGB output, not original CSS names.

### Step 2 — R19 complete

Both prior-snapshot/rejected-event regressions failed before the fix. SAVE now
reads normalized accepted `camera_params`, shared by explicit commands and
accepted relayouts, before figure fallbacks. Raw pane events cannot bypass guards.
All 34 selected camera/SAVE/relayout Python cases pass, including subsequent
accepted-drag recovery. Two real Chromium cases seed a late transport event then
exercise actual SAVE/slider/RESTORE controls and inspect native radius 4.
The cumulative notebook executes successfully in the current Linux container.

### Step 3 — R20 complete

Two new shipped-JavaScript interleavings failed before the fix. Capture tasks now
carry an intent generation; command revision changes cancel the pending frame
and invalidate callbacks already dequeued. Disposal uses the same cancellation.
All 23 camera JavaScript tests pass, retaining first drag, bounded settling,
independence and cleanup. Four real Chromium cases pass: first pointer drag /
SAVE / RESTORE and rapid explicit controls followed by style publication, starting
from both dimensions. The cumulative notebook executes successfully. Deterministic
obsolete-callback timing is established by the protocol fixture, not browser luck.

### Step 4 — R21 complete

The new public-action regression failed before subscriptions were added. Public
Param events now invoke the existing camera handlers through the owned registry;
buttons retain that same handler path. Twenty-nine selected action/lifecycle cases
pass, including one feedback per action and no callbacks after close. RESTORE
intentionally marks the saved-state feedback too. Two Chromium application-triggered
Param SAVE/slider/RESTORE cases inspect the actual native camera, and the cumulative
notebook executes successfully in the current container.

### Step 5 — R22 complete

Both owned-child regressions failed before the fix. The accessibility service is
now a synchronized Panel child, with live-root ID aggregation and cleanup that
preserves another mounted view. Initial field registration happens before model
serialization; later registry changes explicitly reconcile frontend semantics.
Six targeted Python cases and seven JavaScript cases pass. Four Chromium cases
verify ordinary tab navigation and real validation, including append/replace/remove
in both dimensions; two additional ordinary keyboard cases passed during this step.
Composition actions use keyboard activation because the fixture's added horizontal
content can overlap lower test buttons. The cumulative notebook executes successfully.

### Step 6 — R23 complete

The Linux longdouble cases failed before the fix (both dimensions). Conversion
now prepares an owned float64 candidate with overflow raised as a clear ValueError,
then checks finiteness before assignment. No cast warning or invalid state escapes.
Six selected Windows signal cases and all four Linux representability cases pass;
no platform skips were added. Two Chromium backend-wide-input cases retain actual
traces/publication counts on failure and recover through a real node-size edit.
The cumulative notebook executes successfully in the current Linux container.

### Step 7 — R24 complete

The new public/deferred font cases reproduced missing provenance before the fix.
The builder now attaches typed font subfield errors on failed trace construction,
using Plotly validators rather than parsing exception text. Successful rendering
performs no extra font validation/construction. Native helper normalization is
preserved; nested invalid-size coverage uses direct public assignments.
Fifteen selected Python cases pass, covering color/size/family, public/nested
transactions, scoped helpers, multiple invalid properties and recovery. Six real
Chromium cases invoke actual batched Plotly validation, verify the input's invalid
state/description and recover using the corresponding control. These are not
seeded alert messages. The cumulative notebook executes successfully.

### Step 8 — R25 complete

Both disabled-policy regressions failed before the fix. The constructor no longer
calls `pn.extension`; the host selects optional notification support. Eight selected
Windows host-policy cases pass, including both initial policies, failed construction,
overlapping viewers and host changes before close. Two Chromium disabled-host-policy
cases verify real inline errors, accessible association and correction. The cumulative
notebook executes all eight sections successfully in the current Linux container.
README and API references point to this queue and clarify the ownership contracts.

## Final verification

All eight steps are implemented, tested and verified in order. The planning
commit is `87d1f4a`; steps 1–7 are `0f19fab`, `ffa20d5`, `253a4a1`, `3be8e3f`,
`5ce1a57`, `c19a136`, `e4c76e5`. Step 8 is `3d08549`; subsequent documentation records the hosted status.
The review baseline was 1,372 Python / 36 JavaScript / 57 browser cases; this
queue adds 31 Python, two JavaScript and 22 browser regressions.

| Environment/check | Final result |
| --- | --- |
| Windows Python 3.14.2, Panel 1.11.2, Param 2.5, Plotly 6.9, NumPy 2.5.5 | 1,403 passed; 3,682 warnings; 180.34 s |
| Minimum Linux ARM64 Python 3.11.18, Panel 1.7.5, Param 2.1, Plotly 5.24, NumPy 1.26 | 1,403 passed; 13 warnings; 216.17 s |
| Current Linux ARM64 Python 3.15.3, Panel 1.11.2, Param 2.5, Plotly 7.2, NumPy 2.5.5 | 1,403 passed; 3,680 warnings; 133.05 s |
| Shipped camera/accessibility/benchmark JavaScript | 38 passed, zero skipped |
| Current Chromium full interaction/accessibility suite | 79 passed; one warning; 250.23 s |
| Minimum Chromium affected R18–R25 interactions | 22 passed; 57 deselected; one warning; 73.20 s |
| Current course notebook queue | All 31 executed; source/template validation passed |
| Minimum cumulative follow-up notebook | Executed successfully |

Raw logs stay in ignored `build/followup/`. Notebook outputs remain cleared in
Git. Tests used installed imports and seeded/generated graphs, with no downloads
in the notebook path. Per-step notebook and browser checks preceded each commit.
The final full suite retains the original rendering, settings, camera, disposal
and semantic assertions. Warning counts remain visible; no blanket warning
filter, test skip or latency-threshold relaxation was added.

The full minimum browser suite and full minimum notebook queue were not rerun
in this follow-up; the affected browser cases and new cumulative notebook were.
Previously recorded package/import smoke evidence remains historical. This queue
does not claim fresh performance timings, physical GPU/VRAM data, other browser
engines, screen-reader results, or a release certification. Hosted CI for implementation commit `3d08549` was checked after push:
[pipeline 3210566641](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210566641)
failed all five jobs before runner startup with `ci_quota_exceeded`. No hosted
artifacts establish success; the passing results above are local evidence.
The documented latency, licensing and release/hardware gates remain open.
