# Historical viewer handoffs

Archived during R140 on 2026-12-21. Everything below describes dated snapshots;
test counts, CI blockers and migration queues here are not current instructions.
For active work use [current viewer status](../viewer-status.md) and root AGENTS.md.

## Historical handoff (2026-12-16)

The subsequent six-step review remediation is complete locally; start from
`docs/viewer-remediation-plan.md` and `docs/viewer-remediation-results.md` for
current corrective behavior and remaining external release gates. Final evidence:
1,372 Python tests on minimum/current Linux and Windows, 30 notebook executions
and 57 Chromium cases per Linux endpoint, 36 shipped JavaScript tests, and fresh
package/import smoke. Hosted CI quota, target-hardware latency and physical GPU
allocation remain open. The older thirteen-step audit below is historical scope.

The thirteen-step viewer review implementation queue is complete locally. Start
from `README.md`, `CONTRIBUTING.md`, and `docs/viewer-release-audit.md` for current
readiness, verification commands and remaining release gates. Public entry points,
control ownership and persistence are recorded in `docs/viewer-api.md`,
`docs/viewer-control-matrix.md`, and `docs/viewer-settings-inventory.md`.
Continue from the current checkout; do not restart from the historical migration
snapshots below. Preserve public APIs, the root dependency source of truth,
explicit graph ordering and cleared course notebook sources.

## Historical migration context (2026-02-14)

The following objective/status/next-step notes describe that older snapshot.
They are retained as context, not the current implementation queue.

## Scope
This repository is in an active migration from `alg_graphs_orig` to `alg_graphs`.
Primary focus right now is the development of the **GraphVisualization GUI** in notebooks.

## Historical objective
Go through each of the tabs of the GUI and implement the controls in that tab
1. The General Tab and the Camera Tab are functional.
2. We are now starting on the remaining tabs.

## Active Files
- `alg_graphs/alg_graphs/graphvisualization_gui.py`
- `alg_graphs/alg_graphs/graphvisualization.py`
- `alg_graphs/tests/test_graphvisualization_gui.py`
- Notebook used for manual validation: `GraphVisualization_GUI.ipynb`

## Important Context
- Old implementation in `alg_graphs_orig/alg_graphs/new_visualize_with_plotly.py` (`PlotlyDisplay`) had working camera behavior.
- Prefer behavior parity with `PlotlyDisplay` over incremental local hacks.
- Keep strict non-destructive git behavior. Do not revert unrelated user changes.

## Session Handoff
Snapshot date: 2026-02-14

Current git status after recording this file:
- `?? AGENTS.md`

## Historical migration next steps
0. Node symbol control filtering in 3D:
   - When in 3D mode, filter node symbol options to only symbols supported in 3D.
   - Prevent invalid symbol selections from being presented in the widget.
   - Ensure switching 2D/3D updates the symbol option list and selected value safely.
1. Stabilize controls tab-by-tab with strict behavior checks:
   - `General`, `Camera`, `Nodes`, `Edges`, `Signal`.
   - Ensure each widget change deterministically updates the displayed graph.
2. Harden settings save/load:
   - Save and restore all non-data GUI/vis settings.
   - On load: update widget values, apply to visualization, and render immediately.
   - Add/expand tests for settings round-trip (including 2D/3D and camera).
3. Finalize Signal tab implementation:
   - Keep node-signal and edge-signal control paths separate and fully wired.
   - Validate colorize/bars/height/width behaviors against intended semantics.
4. Camera stability cleanup:
   - Preserve current stable behavior during node/edge updates.
   - Remove redundant camera guards only after equivalent tests pass.
   - Add integration tests for “style change does not move camera”.
5. Close migration parity vs `PlotlyDisplay`:
   - Maintain a feature matrix: implemented / intentionally changed / deferred.
   - Document intentional deviations in `README` and docstrings.
6. Git checkpointing strategy:
   - Commit/push per completed migration block (not per micro-fix).
   - Create a stability tag after tab parity + settings round-trip are complete.


## Historical README review index (archived 2026-12-21)

These links and their status wording are preserved from the preceding README.
Resolve current readiness through the status page above.

The [R139–R140 plan](../viewer-r139-r140-plan.md) and [results](../viewer-r139-r140-results.md) track full native camera stability coverage and contributor status cleanup.

The [R136–R138 plan](../viewer-r136-r138-plan.md) and [results](../viewer-r136-r138-results.md) record camera-field receipt order, physical callback retry scopes, conformance coverage and the current engineering assessment. The [independent review](../viewer-r136-r138-review.md) records the 4.6/5 assessment, two non-blocking follow-ups and exact-source validation.

The [R132–R135 plan](../viewer-r132-r135-plan.md) and [results](../viewer-r132-r135-results.md) record the current callback, queue and GUI recovery corrections, extended regression coverage, hosted follow-up diagnosis and 4.5/5 engineering assessment.

The [R128–R131 plan](../viewer-r128-r131-plan.md) and [results](../viewer-r128-r131-results.md) record the completed ordered corrections, verification and 4.4/5 assessment. The [R124–R127 plan](../viewer-r124-r127-plan.md) and [results](../viewer-r124-r127-results.md) record the preceding verification. Earlier corrective work and remaining release gates are tracked in the [quality follow-through plan](../viewer-quality-execution.md) and [independent review with ordered fixes](../viewer-quality-followthrough-review.md).

The [independent R120–R123 review](../viewer-r120-r123-review.md) records the R124–R127 findings addressed by the current plan.

The [independent R124–R127 review](../viewer-r124-r127-review.md) records the 4.3/5 baseline and R128–R131 findings addressed by the current plan.

The [independent R128–R131 review](../viewer-r128-r131-review.md) records the 4.4/5 baseline and R132–R135 findings addressed by the current plan.

The [independent R132–R135 review](../viewer-r132-r135-review.md) records the 4.5/5 baseline and R136–R138 findings addressed by the current plan.

