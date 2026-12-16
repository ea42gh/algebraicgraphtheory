# Milestone 2: color pipeline and graph marker batching

Implemented on top of remote `current` at `47a006f`, preserving its GUI, camera,
dense-mode, reciprocal/self-loop geometry and state-machine implementation. The
[quality roadmap](viewer-quality-roadmap.md) tracks the later lifecycle,
performance-budget, API and accessibility work requested in the design review.

## Architecture and ownership

`color_scales.py` separates four stages:

1. `resolve_values` resolves a source once into owned ordered values. Explicit
   node/edge domains disambiguate tuple node labels and directed edge identities.
2. `ColorScale` computes numeric bounds independently of palette choice.
3. `get_palette` resolves immutable color stops through a shared 64-entry LRU.
4. `ResolvedChannel` supplies numeric Plotly marker data or literal/categorical
   colors. Its optional CSS vector is sampled lazily for line styles and legacy
   entity lookups. Graph marker rendering never requires that CSS expansion.

The renderer retains only its current input/channel per attribute. Palette-only
edits reuse both the owned value vector and normalized buffer. The process-level
cache contains palettes, never graphs, callables, figures, frames or sessions.
Named tables use 256 samples by default (2–4096 allowed); custom tables retain
their supplied stops, capped at 4096. Returned tables are immutable tuples.

All graph nodes are represented by one `Scatter`/`Scatter3d` marker/text trace.
Numeric marker colors remain raw numbers with fixed `cmin`/`cmax`; values are also
available in hover. Literal RGBA colors retain alpha. Marker `customdata` contains
ordered integer identities, avoiding serialization of arbitrary Python labels.
Line colors remain exact sampled CSS colors and are grouped by their styles.

The existing dictionary helper `assign_colors` uses the same palette cache and
returns the established dictionary format. Its optional equalizer executes once
per affected value. Private cache lookups remain mapping-compatible through a
lazy adapter so callers/tests do not need to rely on new array internals.

## Public color options

The existing `node_color`, `edge_color`, `signal_node_color`, `signal_edge_color`
and `*_cmap` inputs remain available. Color sources accept scalars, mappings,
general callables, 1D arrays/lists, or explicit `(n,3)`/`(n,4)` RGB(A) arrays.
Numeric inputs must be finite real values and match the relevant entity count.
Floating RGB channels use 0–1; integer RGB channels use 0–255. Alpha uses 0–1.

For `prefix` in `node`, `edge`, and `signal`:

| Parameter | Meaning |
| --- | --- |
| `<prefix>_cmap` | Palette name, provider-qualified name, or custom `[[position,color], ...]` stops |
| `<prefix>_clim` | Two finite increasing numeric bounds; `None` autoscales |
| `<prefix>_color_center` | Symmetric autoscale center; explicit limits take precedence |
| `<prefix>_color_mode` | `auto`, `numeric`, `literal`, or explicitly `categorical` |
| `<prefix>_showscale` | Display a numeric colorbar (the existing `signal_showscale` is retained) |
| `<prefix>_colorbar_title` | Quantity and units to show on the colorbar |

`auto` classifies real vectors as numeric and CSS/RGB(A) inputs as literal. Category
strings require `categorical` mode, so a category named `red` is never guessed.
Category colors retain their assigned identities across updates and reordering.
Use a qualitative palette such as `plotly:Safe`; registry size is limited by the
palette's number of stops and can be reset explicitly. Categorical/literal fields
do not display a misleading continuous colorbar.

Existing unqualified names prefer Colorcet, then Matplotlib, then Plotly.
`colorcet:fire`, `matplotlib:Blues_r`, and `plotly:Viridis` make the provider explicit;
case variants resolve to the same cache entry. Reversed names and the palette
helper's `reverse=True` option are supported.

Fixed limits permit comparisons and animation on a common scale. Constant fields
map to the midpoint with deterministic expanded bounds; empty numeric vectors
have a default domain of `(0,1)`. Raw values are retained when colors are clipped.
Signal endpoints/stems use their own color channels and the signal scale options.
Distinct signal domains receive distinct scale carriers when needed. Endpoint
trace batching and complete signal lifecycle work remain in milestone 3.

## Updating and invalidation

```python
viewer.node_color = measurements
viewer.node_clim = (-2, 2)
viewer.node_colorbar_title = "Voltage (V)"
viewer.node_showscale = True
viewer.update(nodes=True, edges=False, arrows=False, signal=False)

# Palette/scale edits reuse the existing input snapshot.
viewer.node_cmap = "colorcet:fire"
viewer.update(nodes=True, edges=False, arrows=False, signal=False)

# Explicitly reread an array/dictionary mutated in place or a changed closure.
viewer.refresh_color_values("node_color")
viewer.update(nodes=True, edges=False, arrows=False, signal=False)
```

Assigning a new source resolves it at the next update. Changing the original array
in place does not silently alter the owned snapshot. `refresh_color_values` can
refresh selected channels or all channels; `reset_categories=True` also resets
their category registries. A failed scale/value validation leaves the current
figure intact and identifies the offending channel.

The existing GUI's palette selectors use the partial-update path. Numeric marker
validation compares raw arrays, bounds and palette stops instead of comparing a
number against an RGB string, avoiding spurious full renders. New scale options
round-trip through the GUI settings dictionary. [Schema 2 settings](viewer-settings.md)
now preserve category history and snapshot categorical mappings, arrays and
callable results in explicit entity order. Noncategorical arbitrary callables and
non-JSON dictionary keys retain their previous serialization limitations.

## Verification

The newer implementation passed all **448** pre-change library/course tests.
The added color suite covers palette providers/reversal/alpha, immutable and bounded
caches, custom-input ownership, scalar domains, clipping, categorical stability,
raw/normalized buffer reuse, one ordered node trace, explicit refresh, independent
scales, hidden signals, tuple labels, invalid values, GUI partial updates/camera,
and settings round trips. Existing node-color assertions now check each ordered
value instead of requiring a scalar color per trace. The legacy 2D/3D fixtures use
real position dimensions and the annotation helper reads Plotly objects.

The [verification notebook](../notebooks/viewer_step2_colors.ipynb) contains
derivation, executable checks, numeric and categorical displays, two independent
colorbars, and the current 3D GUI. Source outputs are cleared; execution copies
and reports live under ignored `build/`.

Final validation on Windows ARM64 and in the running Linux container: **499 tests
passed** on each platform, including 51 new color cases. All three course notebooks
and the template passed structural checks; all three course notebooks executed
successfully on each platform. Existing Panel deprecation warnings remain.

The live Jupyter check used the isolated container directory
`/home/jovyan/GSP_course/build/viewer-colors` and the `Python (GSP colors)` kernel.
It verified rendered Voltage (V) and Conductance (mS) bars with independent bounds,
categorical rendering, and GUI palette changes after a 3D camera drag. The visible
graph orientation remained stable across changes. The GUI requires
`force_3d=True` to retain supplied 3D positions; the notebook requests it explicitly.
Automated GUI assertions additionally verify pane identity and camera state.
This is a manual browser smoke check, not an automated browser or latency suite.

## Measured Python construction tradeoffs

Run `python scripts/benchmark_colors.py --nodes 1000 10000 --output build/colors-benchmark.json`.
The benchmark fixes positions and compares current graph marker construction with
a grouped-color reference. Mapping for that reference is prepared outside the
timer. The current trace additionally includes hover and identity information.
There are five repetitions after warmup; JSON serialization is measured once.

Windows ARM64, Python 3.14.2, NumPy 2.5.5, Plotly 6.9.0, Panel 1.11.2, Param 2.5.0:

| Nodes | Representation | Traces | Median build ms | JSON ms | JSON bytes |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1,000 | Grouped-color reference | 397 | 150.576 | 46.739 | 86,191 |
| 1,000 | Numeric marker array | 1 | 31.414 | 3.889 | 64,021 |
| 10,000 | Grouped-color reference | 408 | 153.418 | 62.602 | 282,484 |
| 10,000 | Numeric marker array | 1 | 116.075 | 16.977 | 494,731 |

One trace improves construction here, but the 10,000-node payload is larger.
These are representation probes, not a benchmark of the entire previous renderer,
Panel transport, camera interaction or browser frame rate. A <100 ms end-to-end
p95 remains a measured-release target, not an achieved or portable guarantee.
