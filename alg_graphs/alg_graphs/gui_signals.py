"""GUI signal bars and signed geometry, independent of widget/update ownership.

The GUI module re-exports these helpers for existing imports. Renderer endpoints
and stems remain a separate API owned by GraphTraceBuilder.
"""
import math
import numpy as np
try:
    import plotly.graph_objects as go
except ImportError:  # Required dependency; retain a clear call-time diagnostic.
    go = None


def _graph_signal(s, x, y, z=None, line_color='red', marker_color='red',
                  colorscale='Viridis', colorbar=dict(title='Signal'),
                  width=2, size=8, hover_text=None):
    if go is None:
        raise ImportError("Plotly is required for GraphVisualizationGUI signal bars.")

    literal = isinstance(marker_color, str) or (
        isinstance(marker_color, (list, tuple, np.ndarray)) and np.ndim(marker_color) == 1
        and all(isinstance(value, str) for value in marker_color))
    marker = dict(color=marker_color, size=size)
    if literal:
        marker["showscale"] = False
    else:
        # Preserve the helper's existing numeric marker customization path.
        marker.update(colorscale=colorscale, colorbar=colorbar)

    if z is None:
        return [
            go.Scatter(
                x=x, y=y, mode='lines+markers',
                line=dict(color=line_color, width=width),
                marker=marker, connectgaps=False,
                hoverinfo='text',
                text=hover_text if hover_text is not None else [f'{v:.3g}' for v in s],
                name='Signal Bars'
            )
        ]

    return [
        go.Scatter3d(
            x=x, y=y, z=z, mode='lines+markers',
            line=dict(color=line_color, width=width),
            marker=marker, connectgaps=False,
            hoverinfo='text',
            text=hover_text if hover_text is not None else [f'{v:.3g}' for v in s],
            name='Signal Bars'
        )
    ]


def _signal_geometry(nodes, pos, values, scale=1.0):
    """Return base/tip arrays for signed displacement in layout units."""
    if not math.isfinite(scale) or scale < 0:
        raise ValueError("node signal height scale must be finite and nonnegative")
    base = np.asarray([pos[node] for node in nodes], dtype=float)
    maximum = np.max(np.abs(values)) if len(values) else 0.0
    offsets = float(scale) * (values / (maximum or 1.0))
    tips = base.copy()
    with np.errstate(over="ignore", invalid="ignore"):
        tips[:, -1] += offsets
    if not np.isfinite(base).all() or not np.isfinite(tips).all():
        raise ValueError("node signal height requires finite positions and displacements")
    return base, tips


def _signal_bar_traces(nodes, base, tips, values, **style):
    """Build independent stems from already prepared node-ordered geometry."""
    dimension = base.shape[1]
    coordinates = [[] for _ in range(dimension)]
    hover_text = []
    for i, (node, value) in enumerate(zip(nodes, values)):
        for axis, points in enumerate(coordinates):
            points.extend((base[i, axis], tips[i, axis], None))
        text = f"Node: {node}<br>Signal: {value:.3g}"
        hover_text.extend((text, text, ""))
    return _graph_signal(
        values, coordinates[0], coordinates[1],
        z=coordinates[2] if dimension == 3 else None,
        hover_text=hover_text, **style,
    )


def graph_signal(G, pos, signal, line_color='darkred', marker_color='darkred',
                 colorscale='Viridis', colorbar=dict(title='Signal'),
                 width=2, size=8):
    """Draw independent unit-normalized signed stems in explicit graph order."""
    nodes = list(G.nodes())
    if not nodes:
        return []
    values = np.asarray([signal[node] for node in nodes], dtype=float)
    base, tips = _signal_geometry(nodes, pos, values)
    return _signal_bar_traces(nodes, base, tips, values, line_color=line_color,
                              marker_color=marker_color, colorscale=colorscale,
                              colorbar=colorbar, width=width, size=size)
