# GUI signal domains and undirected keys

`GraphVisualizationGUI.signal_target` is the authoritative domain selector,
exposed as **Signal domain** in the Signal tab. `show_signal(mapping)` uses its
current value. The accepted values are `auto`, `node` and `edge`; the new default
is `auto` to retain ordinary historical inference. No method is removed.

## Domain and ordering contract

| Selection | Accepted keys and meaning |
| --- | --- |
| `node` | Exactly all graph nodes; a tuple key may be an ordinary node label. |
| `edge` | Exactly all graph edges after undirected canonicalization. |
| `auto` | A complete node mapping first, otherwise a complete edge mapping. |

A mapping must cover the selected domain exactly. Missing samples, extra keys,
non-mapping containers, complex or nonscalar samples, booleans, numeric strings,
NaN and infinity fail clearly. Python/NumPy real numeric scalars are accepted
when finite after float conversion. This avoids silently coercing text or
boolean data into a real engineering signal. Empty mappings are valid for an
empty selected domain. In auto mode an edgeless graph with isolates therefore
accepts an empty edge signal; an empty graph matches the node domain first.
`show_signal(None)` clears GUI data.

Node samples align to `list(G.nodes())` and edge samples to `list(G.edges())`,
matching the renderer's explicit entity order. Keys are never classified solely
by tuple shape. For nodes `0`, `1`, `(0, 1)` and the edge from `0` to `1`,
`signal_target="edge"` accepts `{(0, 1): 3.}` as a complete edge signal;
`signal_target="node"` rejects it as incomplete. A full node mapping may use the
same `(0, 1)` key for its tuple-labelled node. Auto selects the complete matching
domain, retaining node-first precedence if both complete domains match.

For undirected graphs `(v, u)` aliases the stored edge `(u, v)`. Normalization
uses graph identity/orientation, not sorting labels, so mixed string, numeric
and tuple node labels work. Loops map to themselves. Both orientations of one
undirected edge in the same payload are rejected as duplicates, even if sample
values agree; remove the redundant alias explicitly. For directed graphs both
orientations are independent when present, and a reverse key cannot substitute
for a missing directed edge.

## Validation and controls

One pure resolver prepares ordered finite samples and canonical keys for
presentation. Constructor data, `show_signal` acceptance and legacy direct
`gui.signal` refresh use it. `show_signal` validates before assigning its candidate,
so rejected input retains the prior runtime mapping and usable figure. The
original accepted mapping and graph are not rewritten; canonicalization supplies
private presentation overrides. Direct assignment is still ordinary Python
assignment: invalid `gui.signal` data stays assigned until corrected, but refresh
rejects it before replacing the figure.

Validation runs before node/edge enables, presentation-style flags, global
visibility and Dense hiding. Hidden data must still be valid. Node and edge
channels keep independent enable/color/style controls; domain selection does not
enable either channel, change a preset, or modify the separate renderer signal
store. All edits use the existing GUI transaction/update owner; no new render
watcher or per-view subscription is added. Explicit edge resolution avoids a
node scan. Resolution is linear in samples and the selected graph domain; auto
may inspect both domains. No timing improvement is claimed.

To switch payload/domain together, group the changes:

```python
with gui.transaction():
    gui.show_signal(None)
    gui.signal_target = "edge"
    gui.show_signal({(v, u): value for (u, v), value in edge_values.items()})
```

A direct incompatible selector edit raises validation and keeps the last usable
figure; the selected Param remains changed. Clear the payload or supply complete
data for that selected domain to recover. General construction/Param rollback
is not promised: rendering retains the last complete figure and derived state,
while inputs remain assigned. See the [commit policy](viewer-render-commit.md).
The verification notebook supplies fixtures atomically
and also exercises the displayed selector and independent enable controls.

## Compatibility and persistence

Previously `signal_target` displayed/stored `node` by default but was ignored.
New viewers default to `auto`; explicit `node` and `edge` values are honored.
Existing files containing either value now request that explicit domain, since
the file cannot distinguish an old default from deliberate user intent. Choose
`auto` if inference is intended. Files missing the field retain the receiver's
selection. Schema 2 persists the selector through the shared field inventory,
and loading continues clearing runtime signal data. Older software does not
accept the new `auto` selector value; choose an explicit compatible domain when
sharing settings with older installations.

`GraphVisualization.set_signal()` remains a separate node-indexed endpoint/stem
API. Its signal edge traces are stems attached to nodes, not graph edge-domain
samples. This change does not add an edge domain to that API or support
parallel-edge identifiers. Default course/viewer fixtures use simple graphs.

See the [verification notebook](../notebooks/viewer_review_step5_signal_domains.ipynb),
[control matrix](viewer-control-matrix.md) and [review plan](viewer-review-followup-plan.md).
