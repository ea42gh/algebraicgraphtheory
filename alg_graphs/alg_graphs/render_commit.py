"""Synchronous render preparation and validated figure edit commitment."""

from contextlib import contextmanager
from copy import copy
from numbers import Real


# Derived state only. Public Params and accepted runtime input assignments remain
# immediate; restoring them would hide the invalid input a caller must correct.
_RENDER_FIELDS = """
fig fig_size pos _is_3d node_x node_y node_z edge_x edge_y edge_z graph_bbox
_arrow_scene_base_span avg_edge_length _data_cache _cache_state _arrow_spec
_last_3d_arrow_sizing _presentation_overrides _color_inputs _color_channels
_color_scales _category_indices _node_color_cache _edge_color_cache
_signal_node_color_cache _signal_edge_color_cache _node_size_cache
_edge_width_cache _node_size_map _edge_width_map _edge_traces_cache
_edge_traces_cache_key _trace_registry
""".split()
_MISSING = object()


def _same_layout_value(current, value):
    # Plotly stores sequence-valued properties as tuples; camera normalization
    # also turns integer coordinates into floats. A matching patch is still
    # validated before it can bypass full-layout reconstruction.
    if isinstance(current, (list, tuple)) and isinstance(value, (list, tuple)):
        return len(current) == len(value) and all(
            _same_layout_value(a, b) for a, b in zip(current, value))
    if (isinstance(current, Real) and not isinstance(current, bool)
            and isinstance(value, Real) and not isinstance(value, bool)):
        return current == value
    return type(current) is type(value) and isinstance(
        current, (str, int, float, bool, type(None))) and current == value


def _stored_layout_patch_matches(current, patch):
    """Read the stored tree without traversing Plotly parent property objects."""
    if not isinstance(current, dict):
        return False
    for key, value in patch.items():
        if key not in current:
            return False
        present = current[key]
        if isinstance(value, dict) and isinstance(present, dict):
            if not _stored_layout_patch_matches(present, value):
                return False
        elif not _same_layout_value(present, value):
            return False
    return True


def _layout_patch_matches(current, patch):
    from plotly.basedatatypes import BasePlotlyType

    # Read-only compatibility boundary: the warm path reads one stored tree.
    # Missing/default properties retain the original public-property comparison.
    # Both paths still require public Plotly validation before a commit is elided.
    if _stored_layout_patch_matches(current._props, patch):
        return True
    for key, value in patch.items():
        if key not in current:
            return False
        present = current[key]
        if isinstance(value, dict) and isinstance(present, BasePlotlyType):
            if not _layout_patch_matches(present, value):
                return False
        elif not _same_layout_value(present, value):
            return False
    return True


class FigureEdits:
    """Prepare selected changes without copying unaffected trace arrays."""

    def __init__(self, viewer):
        self.viewer = viewer
        self.figure = viewer.fig
        self.layers = {}
        self.annotations = None
        self.layout = []
        self.palettes = []

    def commit(self):
        from plotly.basedatatypes import BaseTraceType

        go = self.viewer._plotly_go()
        new = []
        for traces in self.layers.values():
            for trace in traces:
                if not isinstance(trace, BaseTraceType) or not trace._validate:
                    trace = go.Figure(data=[trace.to_plotly_json() if isinstance(trace, BaseTraceType) else trace]).data[0]
                new.append(trace)
        # Validate layout/annotations before any live trace or layout mutation.
        layout = None
        for patch in self.layout:
            if layout is None:
                if _layout_patch_matches(self.figure.layout, patch):
                    # Validate only the supplied branch, never the full existing
                    # template. Equality alone cannot validate int/float coercion.
                    go.Layout(patch)
                    continue
                layout = go.Layout(self.figure.layout.to_plotly_json())
            # Once changed, preserve all subsequent patches in their order,
            # including a later patch that restores the original value.
            layout.update(patch)
        if self.annotations is not None:
            if layout is None:
                layout = go.Layout(self.figure.layout.to_plotly_json())
            layout.annotations = self.annotations
        from .color_scales import Palette
        palettes = []
        for trace, palette in self.palettes:
            if isinstance(palette, Palette):
                stops = palette.validated_stops
            else:
                # Preserve validation for explicit internal edit construction.
                stops = go.scatter.Marker(colorscale=palette).colorscale
            palettes.append((trace, stops))
        retained = [trace for trace in self.figure.data
                    if not any(self.viewer._owns_trace(trace, layer) for layer in self.layers)]
        # Panel links Plotly message hooks. Suppress intermediate add/delete/
        # relayout notifications, restore exactly, and notify the owned pane once.
        names = ("_send_addTraces_msg", "_send_deleteTraces_msg", "_send_moveTraces_msg",
                 "_send_relayout_msg", "_send_restyle_msg", "_send_update_msg")
        hooks = {name: vars(self.figure).get(name, _MISSING) for name in names}
        try:
            for name in hooks:
                setattr(self.figure, name, lambda *args, **kwargs: None)
            if self.layers:
                # Add first: Plotly validates all incoming traces before removing any
                # old layer. Retained objects keep their existing identity.
                old_count = len(self.figure.data)
                if new:
                    self.figure.add_traces(new)
                self.figure.data = retained + list(self.figure.data[old_count:])
            if layout is not None:
                self.figure.layout = layout
            for trace, stops in palettes:
                trace.marker.colorscale = stops
        finally:
            for name, hook in hooks.items():
                if hook is _MISSING:
                    delattr(self.figure, name)
                else:
                    setattr(self.figure, name, hook)



@contextmanager
def atomic_render(viewer, *, suppress_linked_refresh=False):
    """Keep derived state and display on failure; nested preparations commit once.

    This is synchronous validation atomicity, not a thread/transport transaction.
    Arrays and immutable color snapshots are referenced, never deep-copied.
    """
    depth = getattr(viewer, "_render_depth", 0)
    if depth:
        viewer._render_no_notify |= suppress_linked_refresh
        viewer._render_depth += 1
        try:
            yield
        finally:
            viewer._render_depth -= 1
        return
    before = {name: getattr(viewer, name, _MISSING) for name in _RENDER_FIELDS}
    viewer._render_depth, viewer._render_edits = 1, None
    viewer._render_no_notify = suppress_linked_refresh
    notify = None
    for name in ("_cache_state", "_data_cache"):
        if before[name] is not _MISSING:
            setattr(viewer, name, copy(before[name]))
    for name in ("_color_inputs", "_color_channels", "_color_scales"):
        if before[name] is not _MISSING:
            setattr(viewer, name, dict(before[name]))
    viewer._category_indices = {key: dict(value) for key, value in viewer._category_indices.items()}
    try:
        yield
        if viewer.closed:
            return
        if viewer._render_edits is not None:
            viewer._render_edits.commit()
            pane = getattr(viewer, "_plotly_pane", None)
            if pane is not None and pane.object is viewer.fig and pane.link_figure and not viewer._render_no_notify:
                notify = pane
        viewer._render_depth = 0
        viewer._rebuild_trace_registry()
    except BaseException:
        if not viewer.closed:
            for name, value in before.items():
                if value is _MISSING:
                    if name in vars(viewer):
                        delattr(viewer, name)
                else:
                    setattr(viewer, name, value)
        raise
    finally:
        viewer._render_depth, viewer._render_edits = 0, None
        viewer._render_no_notify = False
    if notify is not None:
        # Transport/callback failures after a validated commit are not rollback.
        notify.param.trigger("object")
