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
not a general rollback guarantee for every unrelated legacy style field.

Runtime signal data is still excluded and cleared on settings load. Saved camera
and dimension settings retain their existing policies. `close()` clears the
renderer-owned registries; no shared registry or per-update serialization cache
was added.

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
