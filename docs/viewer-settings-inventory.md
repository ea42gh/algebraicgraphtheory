# Settings persistence inventory

Review step 3, 2026-12-16. The authoritative field/conversion registries live in
`alg_graphs/alg_graphs/viewer_settings.py`. Both export and import use those
registries, including dictionary, filesystem, General download and upload routes.
A regression audit requires every directly declared project Param to have a field
or a documented exclusion. Inherited Panel framework machinery is outside this
project inventory.

## Shared conversion contract

- Save emits finite JSON-native copies. NumPy scalars become native values;
  arrays and tuples become lists. Nested dictionaries/lists are copied.
- Load applies the same portable conversion and validates recognized Params
  against their type, bounds and selector metadata before clearing runtime data.
  Booleans require booleans; integer fields require integers; numeric fields
  require finite numbers. NumericTuple fields restore tuples; array node sizes
  and edge widths restore NumPy arrays. Errors identify `settings.gui.<field>`
  or `settings.vis.<field>`. Unsupported values fail before opening a save file.
- Registered layout functions save by selector name. Load resolves that name
  only from the registered selector; it never imports, evaluates or invokes a
  layout. It restores the choice without changing existing positions. A later
  manual choice/reset retains the ordinary recomputation behavior.
- Noncategorical callables and mappings with non-string entity keys are not
  portable JSON settings and fail clearly on save. Categorical inputs retain
  their existing ordered snapshot/history conversion. For compatibility,
  in-memory dictionary loads accept entity-keyed color mappings, copying values
  and preserving numeric/tuple graph identities; this does not make those keys
  JSON-portable. Runtime label callables are excluded and never evaluated by save.
- Optional legacy renderer border aliases save as null when unset. Explicit
  null on load removes the receiver override and restores GUI-owned fallbacks.
- Missing fields retain receiver values (apart from existing camera/dimension,
  reciprocal-edge fallback and signal-preset normalization policies). Unknown or
  excluded fields are ignored. Versionless/schema-1 files still migrate; schema
  2 retains its category-history validation and stable category identities.
- Both runtime signal stores are cleared on load. Re-supplying data uses the
  restored styles and visibility gates. GUI updates publish once on load.
  Displayed Param widgets synchronize using existing instances; no replacement
  linked widgets or subscriptions are created.

Param type/bounds preflight uses the localized private `Parameter._validate`
boundary. Displayed widget synchronization uses Panel's private `Param._widgets`
mapping: `Param.widget()` constructs a fresh linked widget, so it cannot be used
as a getter. Regression tests cover identity, callback counts and visible values;
minimum/current local and required CI contracts are recorded in [compatibility coverage](viewer-compatibility.md); hosted execution remains quota-blocked. Nested Plotly errors now
retain the last complete figure and derived state
through the [render commit boundary](viewer-render-commit.md); Param/input
assignments themselves remain immediate.

## Complete persisted fields

Each row lists the exact key and its conversion. `parameter` uses the common
JSON/Param policy above; `color` additionally preserves legacy Python mapping
loads. `dimension`, `pixels`, `layout`, `mapping`, `arrows` and nullable legacy
aliases use the special rules above. GUI camera persistence continues the existing
up/center/eye normalization; no new projection policy is introduced.

### GUI (`gui`)

| Field | Conversion |
| --- | --- |
| `height` | `pixels` |
| `width` | `pixels` |
| `force_3d` | `parameter` |
| `allow_signal` | `parameter` |
| `signal_target` | `parameter` |
| `node_signal_enable` | `parameter` |
| `node_signal_colorize` | `parameter` |
| `node_signal_vertical_bars` | `parameter` |
| `node_signal_height` | `parameter` |
| `edge_signal_enable` | `parameter` |
| `edge_signal_colorize` | `parameter` |
| `edge_signal_width` | `parameter` |
| `edge_signal_width_scale` | `parameter` |
| `node_signal_cmap` | `parameter` |
| `edge_signal_cmap` | `parameter` |
| `node_signal_height_scale` | `parameter` |
| `signal_display_option` | `parameter` |
| `signal_cmap` | `parameter` |
| `signal_marker_size` | `parameter` |
| `signal_bar_width` | `parameter` |
| `camera_r` | `parameter` |
| `camera_azimuth` | `parameter` |
| `camera_elevation` | `parameter` |
| `display_border` | `parameter` |
| `display_border_color` | `parameter` |
| `display_border_width` | `parameter` |
| `hide_problematic_camera_modebar_buttons` | `parameter` |
| `layout` | `layout` |
| `camera_params` | `mapping` |

### Renderer (`vis`)

| Field | Conversion |
| --- | --- |
| `show_nodes` | `parameter` |
| `show_node_labels` | `parameter` |
| `node_size` | `dimension` |
| `node_color` | `color` |
| `node_cmap` | `parameter` |
| `node_clim` | `parameter` |
| `node_color_center` | `parameter` |
| `node_color_mode` | `parameter` |
| `node_showscale` | `parameter` |
| `node_colorbar_title` | `parameter` |
| `node_opacity` | `parameter` |
| `node_line_width` | `parameter` |
| `node_symbol` | `parameter` |
| `node_textposition` | `parameter` |
| `node_textfont` | `parameter` |
| `edge_width` | `dimension` |
| `edge_color` | `color` |
| `edge_cmap` | `parameter` |
| `edge_clim` | `parameter` |
| `edge_color_center` | `parameter` |
| `edge_color_mode` | `parameter` |
| `edge_showscale` | `parameter` |
| `edge_colorbar_title` | `parameter` |
| `edge_opacity` | `parameter` |
| `show_edges` | `parameter` |
| `show_arrows` | `parameter` |
| `auto_scale_arrows` | `parameter` |
| `separate_reciprocal_edges` | `parameter` |
| `reciprocal_edge_curve_strength` | `parameter` |
| `self_loop_scale` | `parameter` |
| `arrow_scale_factor` | `parameter` |
| `normalize_3d_arrow_screen_size` | `parameter` |
| `cache_edge_traces` | `parameter` |
| `dense_graph_mode` | `parameter` |
| `dense_graph_edge_stride` | `parameter` |
| `dense_graph_hide_node_labels` | `parameter` |
| `dense_graph_hide_arrows` | `parameter` |
| `dense_graph_hide_signal` | `parameter` |
| `dense_graph_reduce_node_size` | `parameter` |
| `dense_graph_node_size` | `parameter` |
| `lock_scene_on_update` | `parameter` |
| `enable_lasso_select` | `parameter` |
| `plotly_config` | `parameter` |
| `fixed_signal_node_size` | `parameter` |
| `signal_node_color` | `color` |
| `fixed_signal_edge_width` | `parameter` |
| `signal_edge_color` | `color` |
| `signal_cmap` | `parameter` |
| `signal_clim` | `parameter` |
| `signal_color_center` | `parameter` |
| `signal_color_mode` | `parameter` |
| `signal_colorbar_title` | `parameter` |
| `signal_node_scalefactor` | `parameter` |
| `signal_height_scalefactor` | `parameter` |
| `signal_edge_scalefactor` | `parameter` |
| `signal_showscale` | `parameter` |
| `show_signal` | `parameter` |
| `arrow_params` | `arrows` |
| `display_border` | `optional_bool` |
| `display_border_color` | `optional_str` |
| `display_border_width` | `optional_number` |

`arrows` saves a complete effective six-field specification using the shared
runtime normalizer. Import fills omitted legacy arrow fields from defaults,
independently of receiver history. An absent arrow field retains receiver state;
an explicit empty dictionary resets to defaults on load. Runtime patches remain
cumulative. See the [arrow contract](viewer-settings.md#cumulative-arrow-settings).

`signal_target` now includes the `auto` selector value and defaults to it.
Existing `node` and `edge` values are honored explicitly; see the
[domain compatibility policy](viewer-signal-domains.md#compatibility-and-persistence).

## Explicit exclusions

| Owner | Field | Reason |
| --- | --- | --- |
| GUI | `name` | Per-instance framework identity, not view configuration. |
| GUI | `reset_layout` | Transient action, not persistent state. |
| GUI | `SAVE` | Transient camera action; active camera is stored separately. |
| GUI | `RESTORE` | Transient camera action, not a stored command. |
| GUI | `trigger_update` | Internal invalidation counter. |
| Renderer | `name` | Per-instance framework identity, not view configuration. |
| Renderer | `node_text` | Runtime label data or a callable; graph/label identities are not settings. |
| Renderer | `camera_view` | GUI-owned camera orientation is persisted in gui.camera_params. |
| Renderer | `enable_box_select` | Derived from the GUI dimension, never restored independently. |

Graph/model objects, positions, graph labels/order, GUI/renderer signal payloads,
computed signal bounds, layer handles, caches, palette objects, subscriptions,
lifecycle flags and telemetry remain runtime state. The non-Param renderer
`fig_size` is derived from GUI width/height. Renderer constructor
`position_dimension` and geometry-operation `dimension` are coordinate metadata,
not persistent Params; GUI `force_3d` stores dimension intent even for an empty
graph. See the [position policy](viewer-positions.md). `enable_box_select` is derived from
dimension; lasso/config policy is persisted separately. Transient selection and
camera action events are not replayed. A settings file is not a graph archive.

See the [settings contract](viewer-settings.md),
[verification notebook](../notebooks/viewer_review_step3_settings.ipynb) and
[follow-up plan](viewer-review-followup-plan.md) for compatibility and evidence.


Release step 13 cross-checks this registry against the complete
[public API/migration matrix](viewer-api.md) and
[tab/control inventory](viewer-control-matrix.md). The declared-Param regression
continues to require either a conversion or a named exclusion. Settings field
names/schema and the runtime-versus-persistence boundary are unchanged.
