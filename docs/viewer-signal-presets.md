# Node signal compatibility presets

The historical GUI `signal_display_option` and `signal_cmap` Params remain
supported with their existing names, defaults and accepted values. Their widget
labels now state their scope: **Node signal display preset** and **Node signal
palette preset**. No public Param is removed or deprecated in this step.

## Intent and scope

| Preset | Normalized specific intent |
| --- | --- |
| `signal_display_option="colorize_node"` | `node_signal_colorize=True`, `node_signal_vertical_bars=False` |
| `signal_display_option="show_vertical_bars"` | `node_signal_colorize=False`, `node_signal_vertical_bars=True` |
| `signal_cmap=<name>` | `node_signal_cmap=<name>` |

This retains the historical node-only scope of the generic mode names. It does
not change edge signal enables, palettes or width settings, renderer endpoint/
stem settings, node elevation, or a disabled/global-hidden signal. The existing
node-specific controls remain the rendering inputs and can combine colorization
and bars independently.

A preset records the last requested generic choice, rather than continuously
mirroring a custom combination. Specific edits do not rewrite generic choices.
To reapply a preset programmatically, assign its value again; the normalizer
observes unchanged assignments. In the dropdown, choose the other preset and
back when reapplying a previously selected value after customization. Palette
presets affect colorized graph nodes; GUI bars retain their literal dark-red
styling. Literal bars now explicitly suppress continuous-scale metadata; see the
[legend contract](viewer-bar-legends.md).

## Precedence

- Within one Param notification batch, explicitly supplied specific fields win,
  even when they equal their old values. Keyword order does not change this.
- Sequential edits, including edits inside `gui.transaction()`, apply in order.
  The outer transaction publishes the final state once.
- Constructors apply explicitly supplied generic presets, then respect explicitly
  supplied specific fields. Defaults do not implicitly apply a preset and erase
  an explicitly requested specific combination.
- Settings use the same policy: present specific fields override present generic
  fields. Existing schema-1/versionless files containing only generic fields now
  normalize them. Schema-2 files preserve saved custom combinations; loading
  still clears runtime signal data. No schema bump is needed because field names
  and types remain unchanged. The wider persistence inventory remains step 3.

```python
# A single batch explicitly requests both representations.
gui.param.update(signal_display_option="show_vertical_bars",
                 node_signal_colorize=True)

# An unchanged specific palette still wins this batch.
gui.param.update(signal_cmap="hot", node_signal_cmap="viridis")

# Sequential intent: the final specific edit wins, with one publication.
with gui.transaction():
    gui.signal_cmap = "hot"
    gui.node_signal_cmap = "earth"
```

## Ownership and performance

One GUI signal-control watcher observes assignments with `onlychanged=False`,
which is required to distinguish an explicit unchanged specific value from an
omitted field. It computes normalized changes once. A guard prevents recursive
requests from normalization/widget feedback; the existing GUI transaction and
flush/publish owner delivers one effective update. Other owned subscriptions
retain their default changed-only behavior. Loaded preset/specific widgets are
synchronized without reapplying generic intent.

When effective specific settings remain unchanged, generic edits do not rebuild,
publish or resolve palettes. Real changes retain the existing full GUI signal
preparation and bounded immutable palette cache. This is not a new measured
latency claim. Visibility still follows the global/Dense gates introduced in
step 1, and close disconnects the owned watcher. Signal domain ambiguity remains
step 5; these presets do not repurpose `signal_target`.

See the [verification notebook](../notebooks/viewer_review_step2_signal_presets.ipynb),
[control matrix](viewer-control-matrix.md) and
[follow-up plan](viewer-review-followup-plan.md) for acceptance evidence.
