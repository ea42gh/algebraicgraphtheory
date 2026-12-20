# Viewer maintainability and release audit

Latest status (2026-12-20): the [R115–R119 results and 4.3/5 engineering assessment](viewer-r115-r119-results.md)
record all five ordered fixes, cross-phase qualification and a complete green
seven-job [GitHub run at 22f0ef0](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/50631538336).
Both pinned stacks pass all Python/notebook/package checks and Chromium/WebKit
coverage. The original audit tables below are historical. Private adapter coupling,
allowed-version/platform qualification, spoken assistive technology, physical GPU
and representative latency/heap budgets and the author's license/release decisions
remain open. GitLab remains canonical; GitHub supplies the qualified hosted CI.

Earlier [R82-R85 fixes and validation](viewer-r82-r85-plan.md) cover complete acquisition rollback, partial pane ownership, multipage frontend errors and retirement of the superseded queue. Those results precede the hosted acceptance recorded above; deployed-platform qualification remains open.

Earlier R33–R38 fixes and verification are recorded in the [interaction plan](viewer-interaction-plan.md); the [quality assessment](viewer-interaction-quality.md) records remaining priorities. Earlier R26–R32 results are recorded in the [boundary plan](viewer-boundary-plan.md). Earlier R18–R25 fixes are recorded in the [follow-up plan](viewer-followup-plan.md). Earlier review fixes are recorded in the [remediation plan](viewer-remediation-plan.md) and [results](viewer-remediation-results.md). The thirteen-step evidence below is its dated snapshot.

Audit date: 2026-12-16. Baseline for this step: `1a90df8`. This closes the
thirteen-step implementation queue locally; it does **not** declare an
unqualified production release, tag a version, choose a license or publish a
package. The project remains version 0.1.0 with the author's release/licensing
decision outstanding. The [evidence log](viewer-review-followup-plan.md) preserves
the earlier review and all correction steps.

## Audit scope and changes

The active package, both viewer classes, the render/signal/settings/lifecycle
boundaries, declared Params, public methods/imports, exposed controls, installed
source/wheel imports, notebook execution and real browser workflows were reviewed.
The state machine and graph/color utility algorithms retain their public exports
and existing tests; this is not a new mathematical audit of every course lesson
or of the mixed-language legacy notebooks.

- Package `__all__` is explicit and unique and includes both viewer classes.
  Direct and wildcard imports resolve the same objects. The duplicate color
  export and redundant `globals().update(...eval...)` block are removed.
- `gui_signals.py` owns GUI signed geometry/bar construction. The old GUI-module
  imports remain aliases with the same signatures. Data/domain interpretation,
  literal-scale suppression, raw hover and 2D/3D order are preserved. GUI bars
  remain distinct from renderer endpoint/stem batches.
- Base node/edge assignments share `_set_renderer_control`: assign once under
  existing event suppression, report Param errors, then request the established
  GUI owner. The old broad retry/full-render fallback could hide a rejected
  value and publish old state. It is removed; unexpected failures propagate
  once. Existing numeric widget rounding/clamping and selected dirty routes stay.
- `_old_create_signal_traces` no longer maintains obsolete per-node sizing and
  normalization. Its method name delegates to the active owned/batched builder.
  `_rescale_signal_positions` uses atomic signal update instead of stale synthetic
  caches. No public method is removed; private representation differences are
  explicitly documented in the [migration matrix](viewer-api.md).
- The missing-Plotly fallback now preserves its original import exception rather
  than referencing Python's deleted exception target and raising `NameError`.
  Only `ImportError` is caught at that dependency boundary; unrelated import
  failures propagate. Plotly remains a required dependency, not an optional
  silently degraded display backend.
- Public entry-point, exposed-control and persistence inventories now cross-link
  and reflect steps 1–12 instead of leaving historical pending claims. A new
  drift regression requires every directly defined public viewer method/property
  to appear in the API matrix. Existing declared-Param classification remains
  authoritative for every persisted field or explicit exclusion.

See the complete [API/migration](viewer-api.md),
[control ownership](viewer-control-matrix.md) and
[settings/conversion](viewer-settings-inventory.md) matrices. No new serializer,
render watcher, persistent callable cache, graph archive or transport-only style
protocol is introduced. This refactor makes no new latency/memory improvement
claim; step 12 measurements remain dated observations, not current timing gates.

## Exception and compatibility fallback review

An AST inventory of exact `Exception`, `BaseException` and bare handlers across
the active Python package records **132 sites**, including **97 in the GUI**,
nine in the renderer, four in its builder and one in atomic commitment. The
remaining 21 belong to state-machine/color compatibility utilities. Typed
NetworkX or validation exceptions are excluded from this count. The raw
method/line inventory is `build/review/step13-fallbacks.json`; line numbers are
not a stable API. The large remaining count is maintenance debt, not a claim
that every broad catch is harmless or removed.

| Named boundary / fallback | Decision and observable policy | Verification / remaining risk |
| --- | --- | --- |
| `_set_renderer_control`, `_set_node_vis_attr`, `_set_edge_vis_attr` | Validation catches only TypeError/ValueError; one assignment, named alert, no retry/full render on failure. Unexpected errors rethrow. | New failed-before Param/RuntimeError regressions; valid controls and settings checked in browser. |
| Renderer/GUI Plotly imports, `gui_signals` | Only missing-dependency ImportError is handled. Renderer retains cause; call-time helper diagnostic remains. | Simulated missing import reproduces old NameError, now asserts original cause; core-only wheel smoke. |
| `atomic_render`, renderer/GUI `transaction` | Catch BaseException only to restore owned derived state/flags, then rethrow. | Existing nested failure, disposal and publication regressions; not a thread or external-side-effect transaction. |
| `_nx_planar_layout` | Catch typed NetworkXException and use random layout as existing compatibility policy. | Registered layout behavior retained. This fallback itself is not a seeded numerical experiment guarantee; course examples seed layouts explicitly. |
| `_prewarm_3d` | Optional resource warmup can fail without blocking the real viewer; actual figure construction remains authoritative. | Both-dimension notebook/browser and package checks. No warmup timing benefit is assumed. |
| `_push_camera_to_frontend` | Try relayout, then update, then relayout-data fallback; diagnostics record failures. | Existing explicit delivery failure tests plus first-drag/style/SAVE/RESTORE browser tests. Private Plotly hooks remain a dependency risk. |
| `_get_live_pane_camera`, `_extract_camera_from_relayout`, `_normalize_camera`, `_camera_close` | Normalize optional/incomplete frontend payloads, use last valid/default camera or reject malformed events. | Camera protocol/JS and GUI regressions. Generic catches remain; silent malformed-event rejection is intentionally distinct from accepting a bad model position. |
| `_set_widget_value_silent`, `_set_select_value_silent`, `_set_panel_slider_value`, symbol/display synchronization | Existing guarded framework feedback/read-only-throttle compatibility, no extra render owner. | Widget identity, one-publication, minimum/current, settings and browser checks. Panel private `_widgets`, `_models`, `_in_process__events` remain named boundaries. |
| `_on_settings_upload_change`, `_notify_help` | Upload failures become escaped persistent named alerts; notifications/logging are optional; direct load errors still raise. | Real malformed JSON/schema upload and recovery; persistent notebook alert verified. File settings preflight is not all-or-nothing public Param rollback on a later renderer error. |
| `_trace`, debug-log/snapshot helpers, camera SAVE feedback, slider styling | Best-effort diagnostics/cosmetic behavior; failures must not become render owners. | Functional checks do not certify every logger/filesystem/theme failure. Further narrowing and diagnostic observability remain debt. |
| `_get_attribute_value`, `_dimension_cache`, `normalize_values` equalizer | Preserve existing warning/default behavior for failing size/width callables or optional equalizers; direct color pipeline and finite dimension/position validation retain their explicit errors. | Existing compatibility tests and full suite. Warnings must be observed; callable external effects cannot be rolled back. This policy is not silently changed in a release cleanup. |
| Reciprocal/curve/arrow diagnostics and bounds probes | Retain fallback defaults/optional diagnostic fields where legacy callers expect them. | Directed/reciprocal/loop/arrow and both-dimension rendering tests; not every arbitrary user graph subclass or callback is certified. |
| Destroyed ReactiveHTML initializer data | Catch the specific Bokeh UnsetValueError during cleanup; release only owned registrations. | Existing destroyed-model, repeated close, independent viewers and wheel smoke tests. |

Private integration points and exact supported endpoints are listed in
[compatibility coverage](viewer-compatibility.md). No mass catch removal or
exception-policy rewrite is hidden in this step. Further narrowing should retain
named compatibility tests and make a deliberate migration decision where old
warning/default semantics are public behavior.

## Release evidence

The regression baseline records eleven failures for exports, validation/retry,
extracted-helper compatibility and the old signed-signal builder. A separate
probe reproduces the deleted import-cause NameError; two more cases reproduce
rescale bypass of the atomic owner. Supporting public-method documentation and
browser tests protect the final boundaries. Tests preserve public identity,
signed geometry/order, no failed-assignment publication, successful recovery,
linked atomic publication, settings files and actual displayed trace properties.

The [new notebook](../notebooks/viewer_review_step13_release_audit.ipynb) has
cleared outputs, stable cell IDs and Python metadata. It checks imports, signed
legacy routes, rejected style preservation/recovery, settings data exclusions and
both signal stores, with live 2D/3D production controls. The developer-only reject
buttons deliberately probe a private control boundary; new applications should
use the public API matrix. Browser workflows independently check actual node and
edge opacity after signal validation recovery and JSON download/upload.

Both pinned Linux ARM64 endpoints pass **1,338 Python tests**, execute all
**29 notebooks** and pass **43 browser cases**, including all requested axe scans
and the new recovery/file-round-trip cases. All **33 shipped JavaScript tests**
pass. Fresh source/wheel builds and isolated core-only wheel imports verify every
active module, every public export, all three JavaScript assets, 2D/3D model
creation, numeric data, settings and repeated cleanup. Source/wheel core dependency
versions agree. The full Windows ARM64 Python 3.14.2 run also passes all 1,338 cases; cleared-source
notebook validation and all seven course integration tests pass there. Both Linux
stacks use the pinned versions recorded in compatibility coverage.

Live project-kernel checks show the persistent named opacity rejection with the
graph preserved in 2D/3D, error clearing on recovery, settings/data-store checks,
keyboard node/edge opacity and tab navigation, first-drag 3D orientation retention
through those edits, and SAVE/radius/RESTORE. These are interaction observations,
not new latency samples. Raw logs/JUnit/axe/server/proof reports remain under
ignored `build/review/step13-*`. Existing dependency/kernel warnings remain
visible; no compatibility skip, allowed failure or time threshold was added.

## Readiness and remaining limitations

| Gate / limitation | Status and next action |
| --- | --- |
| Local functional/ownership verification | All corrective implementation steps are complete locally, with the totals above; no known failure is hidden with a skip. Coverage is representative by route, not every Param/value/data combination. |
| Hosted CI | Last observed pipelines fail before runner startup with `ci_quota_exceeded`. Restore quota or an eligible runner and execute all seven required jobs (including both browser engines per stack); local pinned-container results do not replace hosted evidence. |
| Supported platforms/dependencies | Two pinned Linux ARM64 stacks plus a complete Windows ARM64 Python 3.14.2 test run and project-kernel/manual browser evidence. Not the entire Python/dependency Cartesian product, intermediate versions, macOS, all architectures or hardware-driver variants. Expand target-platform CI before broad support claims. |
| End-to-end performance | 100 ms p95 remains unmet for the tested exact 1,000-node/2,000-edge workload; native 3D tail regressed in step 12 despite Python/median improvements. Keep this explicit latency exception and measure target teaching hardware. |
| Memory / GPU | Twenty Python lifecycle cycles and ten Chromium cycles per dimension show observed ownership bounds, not infinite-run proof. RSS grew; GPU allocation bytes/native renderer RSS are unavailable. Use a dedicated native/GPU profiler before claiming driver-memory release. |
| Accessibility | Zero requested axe-rule violations and tested keyboard/labels/focus/errors/camera/settings in desktop Chromium. Not full WCAG certification, arbitrary palette contrast, complete nonvisual graph interpretation, real screen-reader evaluation, mobile or every engine. |
| Maintainability | Large GUI, 97 broad GUI handlers, compatibility adapters and Panel `name` deprecations remain debt. Continue cohesive extractions and named failure-policy tests; do not broaden supported major versions without migration checks. |
| Data/API scope | Stable graph topology/order for a viewer lifetime; settings exclude graph/positions/runtime signals. Direct Plotly/private edits, preparation reentrancy, arbitrary callable side effects, transport faults and process-memory failure are outside synchronous rollback guarantees. |
| Distribution | Root package build/import paths are verified; nested historical packaging is not an installation route. Version/release publication and a project license remain the author's decision. No release tag/package publication is performed here. |

The rubric is the project's engineering assessment, not an ISO-assigned star
score. Local correctness/verification evidence has improved substantially, but
retain the **overall 3/5 release rating** until the hosted/target-platform and
interaction/performance release gates are reassessed. Completion of a numbered
implementation queue is not evidence that every quality target is met. There
are no further steps in that queue; the table above is the explicit release
backlog rather than an implicit claim of production readiness.


Implementation commit `5b14450` is pushed. GitLab accepted the configuration
(`yaml_errors=null`) and expanded both compatibility jobs, both browser jobs and
the JavaScript job in [pipeline 3209940013](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209940013).
All five failed before a runner started with `ci_quota_exceeded`; no hosted tests
or artifacts were produced. Local results remain the recorded evidence. Restore
quota or an eligible runner and retry the required jobs. No skips, allowed
failures or pipeline suppression were introduced to conceal this external gate.


R42 expands the required browser engine matrix and records actual platform
failures rather than claiming release acceptance. See the
[hosted/deployed-platform report](viewer-r42-platform-verification.md) for native
contrast correction, repeated GPU lifecycle accounting, unresolved native/WebKit
focus controls, hosted quota and unavailable spoken-output verification. Earlier
Chromium evidence does not establish a passing native or WebKit control inventory.


R43 addresses the recorded WebKit keyboard color and native focus failures; see
the [repair and verification report](viewer-r43-keyboard-focus.md). It preserves
native pointer picking and shared settings/update ownership, restores paired
accessibility attributes on disposal, and checks sidebar bounds. This targeted
repair does not remove hosted quota, actual spoken-accessibility or other R42
release limitations and does not increase the release rating by itself.


R44 addresses the observed Signal-tab overflow using a bounded native Panel
viewport and the existing shared size owner. See the [repair report](viewer-r44-signal-overflow.md)
for exact notebook/browser regression scope and endpoint results. It introduces
no DOM measurements or new update subscriptions in production; independent
hosted, speech, graphics and latency limits remain qualified.
