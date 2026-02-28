# alg_graphs

## GraphVisualization
- Supports edges, nodes, and signals.

## GraphVisualizationGUI
Current GUI tab layout:
- `General`: layout/reset, size, display controls.
- `Signal`: signal display controls plus signal-visualization controls.
- `Camera`: camera controls (3D-focused).
- `Nodes`: node style/label controls.
- `Edges`: edge controls and arrow controls.
- `Dense`: dense-graph rendering controls.

Notes on current behavior:
- `Edge color` uses a color picker in the `Edges` tab.
- Arrows use a unified `Arrow scale` control intended to give comparable sizing in 2D and 3D.
- `Arrow opacity` is configurable.
- `select2d` Plotly modebar button is automatic:
  - enabled in 2D,
  - removed in 3D.
- For directed graphs with reciprocal edges, `General` includes `Separate reciprocal edges`:
  - enabled only when reciprocal edges exist,
  - curves reciprocal 2D edges apart,
  - places 2D reciprocal arrowheads at the curve midpoints when enabled.
- `Cache edge traces` and `Lock scene on update` include `?` help buttons in the GUI.

## ParamStateMachine
- Parameter-driven execution chains with async-safe scheduling.
- Works in notebooks and Panel apps.
- Debounced Action buttons to prevent double execution.

Documentation:
- `alg_graphs/STATE_MACHINE.md`
- `alg_graphs/ExStateMachine.ipynb`

## Tests

```bash
pytest tests/
```
