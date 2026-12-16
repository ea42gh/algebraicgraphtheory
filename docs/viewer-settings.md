# Viewer settings and category identities

`GraphVisualizationGUI.save_settings()` returns schema 2; passing a path writes
JSON. `load_settings()` accepts a dictionary or path. The General-tab download
and upload controls use the same schema and preparation. The existing public
method signatures are unchanged. See the [complete field inventory and shared
conversion contract](viewer-settings-inventory.md) for Dense, signal-style,
interaction, layout-choice, derived-state and exclusion policies.

## Schema 2

The top-level fields are `schema_version` (integer 2), `gui`, `vis` and
`category_history`. GUI and renderer style fields retain their existing names.
`category_history` maps known channels to entries with exactly two fields:

- `categories`: an ordered JSON list. List position is the category's palette
  slot, starting at zero. Removed categories remain in this history so later
  additions cannot reuse their colors accidentally.
- `palette`: a SHA-256 fingerprint of the canonical palette stops. This is a
  compatibility check, not an authentication mechanism. Equivalent provider/name
  aliases and equivalent custom stop lists have the same fingerprint.

Channels are `node_color`, `edge_color`, `signal_node_color` and
`signal_edge_color`. Signal endpoints and stems are both indexed in node order;
only graph `edge_color` uses edge order. Each registry is independent. Channels
without history may be omitted from the mapping; `category_history` itself is
required in schema 2. An explicitly empty mapping requests fresh registries.

Category scalars are finite numbers or strings. NumPy scalars become native JSON
numbers; number 12 and string "12" keep different identities. Python's numeric
equality still applies: 1, 1.0 and True identify the same registry key. A saved
history with duplicate/equal keys is rejected. Histories are bounded by palette
capacity (at most 4096 stops). Unknown channels, unknown entry fields, malformed
lists/scalars, incompatible fingerprints and insufficient palette capacity fail
before applying settings or clearing runtime signals.

Categorical inputs are saved as ordered value snapshots in the corresponding
`vis` fields. This makes NumPy arrays, mappings with tuple/non-string entity keys
and categorical callable results portable. The function itself is not serialized.
Snapshots are for the same graph and explicit node/edge order; settings do not
serialize a graph, its labels or its positions. The registered GUI layout choice
is saved separately without recomputing positions on load. Noncategorical arrays
and custom palette stops are portable JSON lists. Noncategorical callables and
non-string mapping keys fail clearly on save; legacy in-memory color mapping
loads retain graph-key identities. GUI numeric signal overrides do
not overwrite the categorical base-style snapshot.

Load validates history against the candidate palette and categorical inputs,
then installs replacement per-viewer registries and invalidates resolved color
snapshots before the existing GUI update owner publishes once. Subsequent new
categories append to that history. Saving constructs a private copy and never
mutates the renderer's history. `refresh_color_values(..., reset_categories=True)`
remains the explicit runtime operation for intentionally assigning fresh slots.

## Migration and editing

Schema 1 and files without a version are accepted as legacy settings. They have
no historical assignments to recover. Loading them starts fresh in current
entity order, independent of the receiving viewer's previous categories. Saving
the migrated view writes schema 2. Other versions, including future versions and
noninteger version values, fail clearly before application.

To intentionally change a palette, load the valid settings, change the palette
through the viewer and save again. Editing only the palette in a schema-2 JSON
file causes a fingerprint mismatch. Removing the relevant history entry permits
a fresh assignment for that channel; this intentionally forfeits its old color
identities. Invalid metadata checks are performed before state changes; this is
not a general input-undo guarantee. Rendering now protects the last complete
figure and derived state even when a nested Plotly style fails; input assignments
remain immediate. See the [render commit policy](viewer-render-commit.md).

Runtime signal data is still excluded and cleared on settings load. Saved camera
and dimension settings retain their existing policies. `close()` clears the
renderer-owned registries; no shared registry or per-update serialization cache
was added.

## Signal domain selection

`gui.signal_target` now accepts `auto` (the new default), `node` or `edge`.
Previously the field was ignored. Existing stored `node`/`edge` values now mean
explicit domains; select `auto` to request complete-payload inference. Runtime
signal data remains excluded and cleared on load. See the
[domain and key contract](viewer-signal-domains.md), including sharing settings
with older software that does not recognize `auto`.

## Cumulative arrow settings

Schema 2 now writes all six effective arrow fields into `vis.arrow_params`,
rather than only the latest public patch. No new schema version is necessary:
older readers already accept a dictionary containing all six known keys. Runtime
`vis.arrow_params = {...}` remains a cumulative patch API; neither export nor
validation mutates that public patch or the accumulated specification.

| Field | Default | Applies to |
| --- | ---: | --- |
| `offset_fraction` | 0.52 | 2D placement and 3D cone placement |
| `style` | 3 | 2D Plotly arrowhead style, integer 0–8 |
| `head_size` | 1.5 | 2D arrowhead size and 3D cone sizing |
| `shaft_length` | 0.06 | 2D annotation shaft length |
| `arrow_width` | 1.0 | 2D annotation width |
| `arrow_opacity` | 1.0 | 2D annotations and 3D cones |

For example, applying `{"head_size": 2.4, "offset_fraction": 0.73}` and then
`{"arrow_opacity": 0.35}` saves all three choices plus the remaining defaults.
Loading overwrites all six effective fields, giving the same appearance in a
fresh receiver or one with an unrelated patch history. `arrow_scale_factor`,
automatic sizing and 3D screen normalization remain separate persisted fields.
The six-field specification preserves 2D-only choices while viewing in 3D.

Migration applies equally to versionless, schema-1 and schema-2 files. If
`arrow_params` is present, a partial dictionary fills omitted fields from the
listed defaults, never from receiver history. An explicitly empty dictionary
therefore resets arrows to defaults on load. If the field is absent, cumulative
receiver settings are retained. Historical files containing only the last patch
cannot recover earlier choices that were never saved; migration is deterministic
rather than an attempted reconstruction. The next save writes a complete spec.

Export includes accumulated accepted state plus the current public patch, so a
valid patch assigned under deferred rendering is included too. A malformed
recognized field fails before export writes a file or load clears runtime data
or changes active settings. Runtime and settings share one pure normalizer and
bounds policy. Unknown keys retain the existing warning/ignore behavior and are
excluded from the normalized save. General opacity feedback uses the effective
spec when an imported partial settings file omits arrows entirely. Derived-state/figure commitment follows the
[atomic rendering policy](viewer-render-commit.md); public inputs remain immediate.

See the [arrow-settings notebook](../notebooks/viewer_review_step4_arrow_settings.ipynb)
for rendered 2D geometry/style and 3D placement/cone-size verification.

## Performance and verification

Serialization, ordered categorical snapshots and fingerprints run only during
explicit save/load. Work is linear in current categorical samples and retained
history, with bounded palette tables. Normal updates retain the existing shared
immutable palette cache; no fingerprinting or JSON work is added to that path.
This change makes no measured latency claim.

See the [verification notebook](../notebooks/viewer_correctness_category_settings.ipynb)
and [correctness step 9](viewer-correctness-plan.md#step-9--completed-2026-12-15)
for exact-color, migration, validation and live interaction evidence. Broader
compatibility, accessibility and performance release gates remain open.
