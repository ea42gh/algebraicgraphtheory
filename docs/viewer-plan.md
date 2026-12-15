# Graph viewer plan

See the [rewrite investigation and implementation plan](viewer-rewrite-plan.md)
for the current feature inventory, architecture, colormap/cache strategy,
performance measurements, and ordered implementation milestones. The original
first milestone and setup observations are retained below.

Extend the existing `GraphVisualization` class using NetworkX, Panel, Param,
and Plotly. The implementation is experimental; establish a tested baseline
before extending its public API.

First milestone:
- Deterministic 2D/3D display with labels, pan/zoom, and directed arrows.
- Explicit node ordering for signals, including string labels.
- Independent topology, signal magnitude, and labeled color scale.
- Signal updates that preserve positions and camera where possible.
- Input/output signal comparison using the same positions and scale.
- Useful validation for positions and signal lengths.

Completion requires numerical tests for ordering, isolates, empty graphs,
shape validation, and 2D/3D behavior, plus notebook interaction checks.

Initial gaps observed during setup: `view()` calls `_create_figure()` when no
figure exists, but the public method is `create_figure()`. Color cache creation
passes arrays to a converter expecting dictionaries, while size caches use
node keys and retrieval uses integer indices. These paths need regression tests
with string labels. `create_figure()` builds topology traces without signal
overlay traces. Starter lessons therefore use NetworkX/Matplotlib displays and
only check the viewer import; rendering integration is deferred to milestone 2.
Review `_update_signal_only()` on the hidden-signal path and triage the legacy
suite before claiming reactive signal controls work.
