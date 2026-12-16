# Position validation and empty-graph dimensions

Positions are geometry, not settings data. The renderer and GUI share one
finite-real coordinate validator in `graph_positions.py`. It prepares an owned
mapping of float tuples and an XYZ array in explicit graph node order.

## Accepted coordinates

- A mapping must cover exactly all graph nodes, with no missing or extra keys.
- Every value is a one-dimensional tuple, list or NumPy array of length 2 or 3.
  All points have the same dimension. Mixed 2D/3D mappings are rejected.
- Coordinates are Python/NumPy real numeric scalars, finite after conversion to
  float64. Booleans, numeric strings, complex numbers (including zero imaginary
  parts), nested/nonscalar values, NaN and infinity are rejected.
- Accepted mappings/coordinate inputs are copied. Mutating a caller's dictionary
  or NumPy coordinate array later cannot desynchronize stored positions and
  cached arrays. Node ordering remains `list(G.nodes())`, including isolates and
  mixed/tuple labels; no label sorting occurs.

Invalid position candidates raise `ValueError` with position context. This
replaces the basic renderer's old warning/return behavior for malformed mappings;
NaN/Inf and some nonnumeric coordinates previously reached partially committed
geometry. The Boolean private `_validate_pos` probe remains available and delegates
to the same rules.

## Basic renderer commit boundary

`GraphVisualization.modify_pos(new_pos, *, dimension=None)` validates and
converts coordinates before changing active positions, arrays or cache state.
It prepares candidate edge indexing, edge arrays/lengths, bounds, scene span and
average edge length locally. Nonrepresentable derived geometry, such as a finite
coordinate pair whose displacement overflows float64, fails before commit.
Length/span calculations use stable hypot/scaled means to avoid unnecessary
squared-distance overflow. Graph edge separator NaNs are intentional and are
not coordinate samples.

Only after successful position/geometry preparation does the renderer install
its mapping, node/edge arrays, dimensional flag, bounds and edge-index cache,
then invalidate position/edge traces. Standalone edge color/width preparation
retains its existing behavior: `modify_pos` resolves each edge width once and
prepares edge colors in its atomic boundary, without resolving node sizes.
Renderer initialization and GUI full rebuilds use a private geometry-only helper;
the following presentation pass resolves node sizes and effective edge widths
once per entity. GUI signal-derived overrides participate in that same pass.
A later `create_figure` is a new presentation operation and resolves fresh styles;
no callable results are retained across operations.
The [render commit boundary](viewer-render-commit.md) now also protects derived
geometry/state when later style preparation or Plotly construction fails;
public Param/input assignments remain immediate.

Use `modify_pos` followed by `update()` or `create_figure()` for supported basic
renderer position changes. Editing the plain `renderer.pos` attribute directly
is not an automatically validated setter and can bypass array preparation.

## Explicit and empty dimensions

| Entry | Nonempty positions | Empty positions |
| --- | --- | --- |
| Renderer constructor, explicit `pos` | Infer uniform coordinate dimension | `pos={}` defaults to 2D |
| Renderer constructor, `pos=None` | Historical NetworkX 3D default layout | Retains 3D default-layout intent |
| Constructor `position_dimension=2` or `3` | Must match explicit coordinate vectors; sets dimension of a generated layout | Explicit initial dimension |
| `modify_pos(..., dimension=None)` | Infer uniform coordinate dimension | Retain current dimension; initial explicit empty input is 2D |
| `modify_pos(..., dimension=2/3)` | Must match vectors, without implicit padding/projection | Explicit dimensional transition |
| GUI `force_3d` | Authoritative GUI conversion policy | Authoritative dimension, independent of absent coordinates |

Explicit dimension metadata must be an integer 2 or 3. No new renderer Param or
render watcher is introduced: `position_dimension` is a constructor keyword,
`dimension` is a geometry-operation keyword, and `_is_3d` is derived runtime
state. GUI `force_3d` already persists the intended dimension in settings;
position dictionaries and renderer geometry remain excluded.

Empty graphs contain zero node/edge arrays and graph traces, finite zero bounds,
and no fabricated nodes. Both modes hide fallback Cartesian axes. A selected
3D empty view retains scene/camera intent, although Plotly has no graph geometry
from which to realize an interactive WebGL scene. A blank empty view does not
promise camera dragging. Its camera controls, dimension buttons, box-selection
configuration and node-symbol choices nevertheless agree with the selected
mode. A 2D empty view exposes box-selection configuration and the full 2D symbol
set; neither operation selects nonexistent nodes.

## GUI preparation and recovery

Constructors, layout/reset and dimension conversion validate complete coordinate
inputs before accepting them. Valid 2D inputs lift to z=0 when 3D is requested;
valid 3D inputs project to x,y when 2D is selected. Validation happens before
projection, so an invalid z is never silently discarded. Original/custom reset
mappings are owned copies. A rejected layout leaves active GUI/renderer positions
and the figure unchanged. A rejected dimension candidate restores the previous
`force_3d` selection; the prior renderer geometry remains usable.

Legacy direct assignment to `gui.pos` stays ordinary Python assignment. Full
refresh checks its completeness, finite coordinates and match to the selected
GUI dimension before changing renderer state. Invalid direct data stays assigned
until corrected; restore a valid same-dimension mapping or use Reset layout to
recover. Unlike constructor/dimension actions, a direct refresh does not silently
project mismatched coordinate vectors. The render commit policy protects the last complete display and derived state;
it deliberately does not undo public Param/style input assignments.

GUI rebuilds pass explicit dimension metadata into renderer geometry preparation,
so empty graphs cannot infer contradictory modes from `all([])` versus `any([])`.
No extra subscription is added. Validation/copying and candidate array work is
linear in nodes/edges and occurs during geometry preparation; this step makes no
measured speed or memory claim. Later performance gates must account for both
base-coordinate preflight and derived/signal geometry preparation.

See the [verification notebook](../notebooks/viewer_review_step6_positions.ipynb),
[GUI update contract](viewer-gui-updates.md) and [review plan](viewer-review-followup-plan.md).
