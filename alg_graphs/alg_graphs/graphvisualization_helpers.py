import numpy as np
import warnings
from collections import defaultdict

class _CacheState:
    def __init__(self):
        self.position_token = 0
        self.node_trace_cache_key = None
        self.node_trace_cache_token = 0
        self.edge_trace_cache_key = None
        self.edge_trace_cache_token = 0
        self.signal_trace_cache_key = None
        self.signal_trace_cache_token = 0

    def invalidate_positions(self):
        self.position_token += 1

    def invalidate_nodes(self):
        self.node_trace_cache_token += 1
        self.node_trace_cache_key = None

    def invalidate_edges(self):
        self.edge_trace_cache_token += 1
        self.edge_trace_cache_key = None

    def invalidate_signals(self):
        self.signal_trace_cache_token += 1
        self.signal_trace_cache_key = None

class _PlotlyBuilder:
    def __init__(self, viz):
        self.viz = viz

    def create_node_traces(self):
        viz = self.viz
        go = viz._plotly_go()
        if not viz.show_nodes and not viz.show_node_labels:
            return []

        show_labels = viz.show_node_labels
        if viz.dense_graph_mode and viz.dense_graph_hide_node_labels:
            show_labels = False

        node_symbol  = viz.node_symbol       if viz.show_nodes       else None
        if viz._is_3d and node_symbol is not None:
            allowed_3d_symbols = {
                "circle", "circle-open", "cross", "diamond",
                "diamond-open", "square", "square-open", "x"
            }
            if node_symbol not in allowed_3d_symbols:
                node_symbol = "circle"
        node_opacity = viz.node_opacity      if viz.show_nodes       else 0
        line_width   = viz.node_line_width   if viz.show_nodes       else 0
        textposition = viz.node_textposition if show_labels else None
        textfont     = viz.node_textfont     if show_labels else None

        node_batches = defaultdict(lambda: {"x": [], "y": [], "z": [], "sizes": [], "texts": [], "nodes": []})
        node_x, node_y, node_z = viz.node_x, viz.node_y, viz.node_z

        for i, node in enumerate(viz.node_list):
            x, y = node_x[i], node_y[i]
            z = node_z[i] if viz._is_3d else None

            node_color = viz._get_node_color(node) if viz.show_nodes else None
            if viz.show_nodes:
                if viz.dense_graph_mode and viz.dense_graph_reduce_node_size:
                    node_size = float(viz.dense_graph_node_size)
                else:
                    node_size = viz._get_node_size(node)
            else:
                node_size = 0

            text_label = None
            if show_labels:
                if viz.node_text is None:
                    text_label = str(node)
                elif isinstance(viz.node_text, dict) and node in viz.node_text:
                    text_label = viz.node_text[node]
                elif callable(viz.node_text):
                    try:
                        text_label = viz.node_text(node)
                    except Exception:
                        text_label = str(node)
                elif isinstance(viz.node_text, str):
                    text_label = viz.node_text
                else:
                    warnings.warn(f"Invalid format for `node_text` ({type(viz.node_text)}). Using default.", UserWarning)
                    text_label = str(node)

            node_batches[node_color]["x"].append(x)
            node_batches[node_color]["y"].append(y)
            node_batches[node_color]["sizes"].append(node_size)
            node_batches[node_color]["texts"].append(text_label)
            if viz._is_3d:
                node_batches[node_color]["z"].append(z)
            node_batches[node_color]["nodes"].append(node)

        node_traces = []
        for color, batch in node_batches.items():
            marker_dict = {
                "size": batch["sizes"] if viz.show_nodes else [0] * len(batch["sizes"]),
                "symbol": node_symbol,
                "opacity": node_opacity,
                "color": color if viz.show_nodes else "rgba(0,0,0,0)",
                "line": dict(width=line_width, color="black") if viz.show_nodes else None,
            }

            text_params = {
                "text": batch["texts"] if show_labels else None,
                "textposition": textposition,
                "textfont": textfont,
            }

            trace_args = {
                "x": batch["x"],
                "y": batch["y"],
                "mode": "markers+text" if show_labels else "markers",
                "marker": marker_dict,
                "hoverinfo": "text",
                "name": "Nodes",
                **text_params,
            }

            if viz._is_3d:
                trace_args["z"] = batch["z"]
                node_traces.append(go.Scatter3d(**trace_args))
            else:
                node_traces.append(go.Scatter(**trace_args))

        return node_traces

    def create_edge_traces(self):
        viz = self.viz
        go = viz._plotly_go()
        if not viz.show_edges:
            return []

        if not hasattr(viz, "edge_x") or not hasattr(viz, "edge_y"):
            warnings.warn("Edge coordinate cache not initialized. Call `modify_pos()` first.")
            return []

        if not hasattr(viz, "_edge_width_cache"):
            viz._set_edge_width()

        edge_groups = defaultdict(lambda: {"x": [], "y": [], "z": [] if viz._is_3d else None})
        edge_indices = viz._render_edge_indices()
        edge_list = viz.edge_list
        edge_colors = {edge: viz._get_edge_color(edge) for edge in edge_list}
        edge_widths = {edge: viz._get_edge_width(edge) for edge in edge_list}

        for idx in edge_indices:
            edge = edge_list[idx]
            color     = edge_colors[edge]
            width     = edge_widths[edge]
            group_key = (color, width)
            batch     = edge_groups[group_key]
            edge_index = idx * 3
            batch["x"].extend([viz.edge_x[edge_index], viz.edge_x[edge_index + 1], None])
            batch["y"].extend([viz.edge_y[edge_index], viz.edge_y[edge_index + 1], None])
            if viz._is_3d:
                batch["z"].extend([viz.edge_z[edge_index], viz.edge_z[edge_index + 1], None])

        edge_traces = []
        for (color, width), batch in edge_groups.items():
            trace_kwargs = {
                "x": batch["x"],
                "y": batch["y"],
                "mode": "lines",
                "line": dict(color=color, width=width),
                "opacity": viz.edge_opacity,
                "hoverinfo": "skip",
                "name": "Edges",
            }
            if viz._is_3d:
                trace_kwargs["z"] = batch["z"]
                trace = go.Scatter3d(**trace_kwargs)
            else:
                trace = go.Scatter(**trace_kwargs)
            edge_traces.append(trace)

        return edge_traces

    def create_signal_traces(self):
        viz = self.viz
        go = viz._plotly_go()
        if not viz.show_signal or not hasattr(viz, "signal_values"):
            return []

        is_3d = viz._is_3d
        signal_values_array = viz.signal_values
        signal_height_scalefactor = viz.signal_height_scalefactor / (viz.signal_max_value + 1e-12)
        signal_nodesize_scalefactor = viz.signal_node_scalefactor / (viz.signal_max_value + 1e-12)
        signal_edgewidth_scalefactor = viz.signal_edge_scalefactor / (viz.signal_max_value + 1e-12)

        if not hasattr(viz, "_signal_node_color_cache"):
            viz._set_signal_node_color()
        if not hasattr(viz, "_signal_edge_color_cache"):
            viz._set_signal_edge_color()

        if viz.fixed_signal_node_size:
            signal_node_sizes = [viz.signal_node_scalefactor] * len(viz.signal_values)
        else:
            signal_node_sizes = signal_nodesize_scalefactor * signal_values_array

        if viz.fixed_signal_edge_width:
            signal_edge_widths = [viz.signal_edge_scalefactor] * len(viz.signal_values)
        else:
            signal_edge_widths = signal_edgewidth_scalefactor * signal_values_array

        signal_heights = signal_height_scalefactor * signal_values_array

        signal_node_colors = [
            viz._signal_node_color_cache[node] for node in viz.node_list
        ]
        signal_edge_colors = [
            viz._signal_edge_color_cache[node] for node in viz.node_list
        ]

        signal_node_x = viz.node_x.copy()
        signal_node_y = viz.node_y.copy()
        signal_node_z = viz.node_z.copy() if is_3d else None

        if is_3d:
            signal_node_z += signal_heights
        else:
            signal_node_y += signal_heights

        signal_node_traces = []
        if viz.signal_node_scalefactor > 0.:
            for i, node in enumerate(viz.node_list):
                signal_value = viz.signal_values[i]
                formatted_signal = f"{signal_value:.3g}"
                hover_text = f"Node: {node}<br>Signal: {formatted_signal}"

                trace = go.Scatter3d(
                    x=[viz.node_x[i]],
                    y=[viz.node_y[i]],
                    z=[signal_node_z[i]] if is_3d else None,
                    mode="markers",
                    marker=dict(
                        size=signal_node_sizes[i],
                        color=signal_node_colors[i],
                        opacity=viz.node_opacity
                    ),
                    hoverinfo="text",
                    text=hover_text,
                    name=f"Signal Node {node}"
                ) if is_3d else go.Scatter(
                    x=[viz.node_x[i]],
                    y=[signal_node_y[i]],
                    mode="markers",
                    marker=dict(
                        size=signal_node_sizes[i],
                        color=signal_node_colors[i],
                        opacity=viz.node_opacity
                    ),
                    hoverinfo="text",
                    text=hover_text,
                    name=f"Signal Node {node}"
                )
                signal_node_traces.append(trace)

        signal_edge_traces = []
        for i, node in enumerate(viz.node_list):
            trace = go.Scatter3d(
                x=[viz.node_x[i], signal_node_x[i], None],
                y=[viz.node_y[i], signal_node_y[i], None],
                z=[viz.node_z[i], signal_node_z[i], None] if is_3d else None,
                mode="lines",
                line=dict(width=signal_edge_widths[i], color=signal_edge_colors[i]),
                hoverinfo="skip",
                name=f"Signal Edge {node}"
            ) if is_3d else go.Scatter(
                x=[viz.node_x[i], signal_node_x[i], None],
                y=[viz.node_y[i], signal_node_y[i], None],
                mode="lines",
                line=dict(width=signal_edge_widths[i], color=signal_edge_colors[i]),
                hoverinfo="skip",
                name=f"Signal Edge {node}"
            )
            signal_edge_traces.append(trace)

        return signal_edge_traces + signal_node_traces

    def create_3d_arrows(self):
        viz = self.viz
        go = viz._plotly_go()
        if not viz.show_arrows:
            return []

        offset = viz._arrow_spec.get("offset_fraction", 0.525)
        head_size = viz._arrow_spec.get("head_size", 1.5)
        arrow_width = viz._arrow_spec.get("arrow_width", 1.0)

        if viz.auto_scale_arrows:
            graph_extent = np.linalg.norm([
                viz.graph_bbox["max_x"] - viz.graph_bbox["min_x"],
                viz.graph_bbox["max_y"] - viz.graph_bbox["min_y"],
                viz.graph_bbox["max_z"] - viz.graph_bbox["min_z"]
            ])

            scale_factor = max(graph_extent * 0.045, viz.avg_edge_length * 0.195)
            head_size   *= scale_factor
            arrow_width *= scale_factor

        arrow_batches = defaultdict(lambda: {"x": [], "y": [], "z": [], "u": [], "v": [], "w": []})

        edge_list = viz.edge_list
        edge_indices = viz._render_edge_indices()

        for idx in edge_indices:
            source, target = edge_list[idx]
            x0, y0, z0 = viz.pos[source] + (0,) if len(viz.pos[source]) == 2 else viz.pos[source]
            x1, y1, z1 = viz.pos[target] + (0,) if len(viz.pos[target]) == 2 else viz.pos[target]

            dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
            length = np.linalg.norm([dx, dy, dz])
            if length == 0:
                continue

            norm_dx, norm_dy, norm_dz = dx / length, dy / length, dz / length

            head_x = x0 + offset * dx
            head_y = y0 + offset * dy
            head_z = z0 + offset * dz

            arrow_color = viz._get_edge_color((source, target))
            arrow_batches[arrow_color]["x"].append(head_x)
            arrow_batches[arrow_color]["y"].append(head_y)
            arrow_batches[arrow_color]["z"].append(head_z)
            arrow_batches[arrow_color]["u"].append(norm_dx)
            arrow_batches[arrow_color]["v"].append(norm_dy)
            arrow_batches[arrow_color]["w"].append(norm_dz)

        arrow_traces = []
        for color, batch in arrow_batches.items():
            arrow_traces.append(
                go.Cone(
                    x=batch["x"],
                    y=batch["y"],
                    z=batch["z"],
                    u=batch["u"],
                    v=batch["v"],
                    w=batch["w"],
                    sizemode="absolute",
                    sizeref=head_size * arrow_width,
                    anchor="tail",
                    colorscale=[[0, color], [1, color]],
                    showscale=False,
                    hoverinfo="skip",
                    name="3D Arrow"
                )
            )
        return arrow_traces
