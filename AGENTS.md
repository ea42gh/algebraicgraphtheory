# AGENTS.md

## Scope
This repository is in an active migration from `alg_graphs_orig` to `alg_graphs`.
Primary focus right now is **GraphVisualization GUI camera correctness** in notebooks.

## Current Objective
Stabilize camera behavior in `GraphVisualizationGUI` so the following are reliable:
1. Dragging camera sliders updates the plot every time.
2. `SAVE` stores the current live camera.
3. `RESTORE` always restores both the plot camera and slider values.
4. Plot interactions (rotate/pan/home) keep camera sliders in sync.

## Active Files
- `alg_graphs/alg_graphs/graphvisualization_gui.py`
- `alg_graphs/alg_graphs/graphvisualization.py`
- `alg_graphs/tests/test_graphvisualization_gui.py`
- Notebook used for manual validation: `GraphVisualization_GUI.ipynb`

## Known Repro (still failing)
- Some modebar interactions (`zoom`, `pan`, `turntable`) can still induce camera jumps after interaction sequences.

## What Has Been Tried
- Bokeh slider callbacks via `value_throttled` + manual suppression.
- Panel slider callbacks via `param.watch(..., 'value_throttled')`.
- `plotly_relayout` path with relayout payloads.
- Full pane `object` refresh and explicit trigger.
- Full `_render()` on camera change.
- Queued re-render when `_render` is busy.
- Debug traces to `/tmp`.
- Multiple relayout guards and fallback-read strategies.

## Important Context
- Old implementation in `alg_graphs_orig/alg_graphs/new_visualize_with_plotly.py` (`PlotlyDisplay`) had working camera behavior.
- Prefer behavior parity with `PlotlyDisplay` over incremental local hacks.
- Keep strict non-destructive git behavior. Do not revert unrelated user changes.

## Next-Thread Priority Plan
1. Replace mixed relayout inference with a deterministic camera channel (JS bridge).
2. Keep one authoritative Python camera state and one apply function.
3. Accept camera updates only from explicit camera payloads emitted by the bridge.
4. Keep modebar `dragmode` events out of camera state transitions.
5. Re-validate interactively in `GraphVisualization_GUI.ipynb`.

## Validation Checklist (must pass before closing)
- Slider drag updates plot on every drag release.
- `SAVE` does not unexpectedly move sliders.
- `RESTORE` always restores plot + sliders in one click.
- Clicking plotly home updates sliders.
- Repeated cycles of rotate -> save -> rotate -> restore remain stable.
- Modebar button clicks do not induce camera jumps.

## Session Handoff
Snapshot date: 2026-02-14

Git snapshot baseline commit (pre-JS-bridge):
- `cd3a9ee` (`snapshot: current camera event-flow debugging baseline`)

Current git status after recording this file:
- `?? AGENTS.md`
