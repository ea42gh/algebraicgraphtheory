# Truthful GUI signal-bar legends

GUI signal bars retain their literal dark-red stems and endpoints. Literal
colors do not encode a continuous numeric domain, so those markers now set
`showscale=False` and omit both `colorscale` and `colorbar` metadata. The
standalone `graph_signal` helper follows the same policy for literal marker
colors, including arrays of literal color names. Existing palette/colorbar
arguments remain accepted; they do not imply a numeric mapping for literal
colors. The helper's existing numeric marker customization path is retained.
This correction does not introduce a numeric GUI-bar color API.

Palette presets and node palettes still color numeric graph nodes when node
signal colorization is enabled. A valid graph-node colorbar remains independent
of the literal bar trace. Disabling the bar scale therefore does not remove a
meaningful node/edge/renderer-signal scale from another channel. GUI bar color,
size/width, signed displacement, independent stems and raw-value hover remain
unchanged. Explicit `connectgaps=False` documents the separators between stems.

Negative, zero and constant samples use the existing maximum-absolute-magnitude
normalization for geometry. Their hover text describes the original sample,
not normalized displacement. GUI signal-domain/finite-value validation continues
to reject incomplete or invalid data before replacement, and visibility/settings
operations keep the same literal-scale policy after data resupply.

The [verification notebook](../notebooks/viewer_review_step8_bar_legends.ipynb)
contrasts bars-only mode with an independently labelled numeric node scale and
explicit raw limits. Changing that palette cannot create a legend for the
constant-color bars. See the [review plan](viewer-review-followup-plan.md).
