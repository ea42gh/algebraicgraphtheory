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
        if (not viz.show_nodes and not viz.show_node_labels) or not viz.node_list:
            return []
        show_labels = viz.show_node_labels and not (viz.dense_graph_mode and viz.dense_graph_hide_node_labels)
        symbol = viz.node_symbol
        if viz._is_3d and symbol not in {"circle", "circle-open", "cross", "diamond", "diamond-open", "square", "square-open", "x"}:
            symbol = "circle"
        channel = viz._color_channels["node_color"]
        marker = channel.marker(showscale=viz.node_showscale and viz.show_nodes,
                                title=viz.node_colorbar_title)
        sizes, labels = [], []
        for node in viz.node_list:
            size = viz.dense_graph_node_size if viz.dense_graph_mode and viz.dense_graph_reduce_node_size else viz._get_node_size(node)
            sizes.append(size if viz.show_nodes else 0)
            if viz.node_text is None:
                label = str(node)
            elif isinstance(viz.node_text, dict):
                label = viz.node_text.get(node, str(node))
            elif callable(viz.node_text):
                try:
                    label = viz.node_text(node)
                except Exception:
                    label = str(node)
            else:
                label = str(viz.node_text)
            labels.append(label)
        marker.update(size=sizes, symbol=symbol, opacity=viz.node_opacity if viz.show_nodes else 0,
                      line=dict(width=viz.node_line_width if viz.show_nodes else 0, color="black"))
        marker["colorbar"] = dict(title=dict(text=viz.node_colorbar_title), x=1.02)
        hovertext = [str(node) for node in viz.node_list]
        hovertemplate = "%{hovertext}<extra></extra>"
        if channel.values.kind == "numeric":
            hovertemplate = "%{hovertext}<br>Value: %{marker.color}<extra></extra>"
        elif channel.values.kind == "categorical":
            hovertext = [f"{node}<br>Category: {category}" for node, category in zip(viz.node_list, channel.values.values)]
        args = dict(x=viz.node_x, y=viz.node_y, mode="markers+text" if show_labels else "markers",
                    marker=marker, text=labels if show_labels else None,
                    textposition=viz.node_textposition if show_labels else None,
                    textfont=viz.node_textfont if show_labels else None,
                    hovertext=hovertext, hovertemplate=hovertemplate,
                    customdata=np.arange(len(viz.node_list)), name="Nodes")
        if viz._is_3d:
            return [go.Scatter3d(z=viz.node_z, **args)]
        return [go.Scatter(**args)]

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
        use_reciprocal_sep = bool(getattr(viz, "separate_reciprocal_edges", False))
        edge_set = set(edge_list) if use_reciprocal_sep else set()

        for idx in edge_indices:
            edge = edge_list[idx]
            color     = edge_colors[edge]
            width     = edge_widths[edge]
            group_key = (color, width)
            batch     = edge_groups[group_key]
            if viz._is_3d and edge[0] == edge[1]:
                ts = np.linspace(0.0, 1.0, 40)
                for t in ts:
                    bx, by, bz, _, _, _ = viz._self_loop_point_and_tangent_3d(edge[0], float(t))
                    batch["x"].append(float(bx))
                    batch["y"].append(float(by))
                    batch["z"].append(float(bz))
                batch["x"].append(None)
                batch["y"].append(None)
                batch["z"].append(None)
                continue
            if (not viz._is_3d) and edge[0] == edge[1]:
                # Render 2D self-loop as a node-anchored loop:
                # starts and ends at the node, loop body offset from node center.
                ts = np.linspace(0.0, 1.0, 40)
                for t in ts:
                    bx, by, _, _ = viz._self_loop_point_and_tangent_2d(edge[0], float(t))
                    batch["x"].append(float(bx))
                    batch["y"].append(float(by))
                batch["x"].append(None)
                batch["y"].append(None)
                continue
            is_recip = use_reciprocal_sep and edge[0] != edge[1] and (edge[1], edge[0]) in edge_set
            if is_recip and viz._is_3d:
                x0, y0, z0 = viz.pos[edge[0]] + (0.0,) if len(viz.pos[edge[0]]) == 2 else viz.pos[edge[0]]
                x1, y1, z1 = viz.pos[edge[1]] + (0.0,) if len(viz.pos[edge[1]]) == 2 else viz.pos[edge[1]]
                cx, cy, cz = viz._curve_control_point_3d(edge[0], edge[1])
                ts = np.linspace(0.0, 1.0, 17)
                for t in ts:
                    omt = 1.0 - float(t)
                    bx = (omt * omt * x0) + (2.0 * omt * t * cx) + (t * t * x1)
                    by = (omt * omt * y0) + (2.0 * omt * t * cy) + (t * t * y1)
                    bz = (omt * omt * z0) + (2.0 * omt * t * cz) + (t * t * z1)
                    batch["x"].append(float(bx))
                    batch["y"].append(float(by))
                    batch["z"].append(float(bz))
                batch["x"].append(None)
                batch["y"].append(None)
                batch["z"].append(None)
            elif is_recip:
                # Draw reciprocal directed edges as slight quadratic curves on opposite sides.
                x0, y0 = viz.pos[edge[0]][0], viz.pos[edge[0]][1]
                x1, y1 = viz.pos[edge[1]][0], viz.pos[edge[1]][1]
                cx, cy = viz._curve_control_point_2d(edge[0], edge[1])
                ts = np.linspace(0.0, 1.0, 17)
                for t in ts:
                    omt = 1.0 - float(t)
                    bx = (omt * omt * x0) + (2.0 * omt * t * cx) + (t * t * x1)
                    by = (omt * omt * y0) + (2.0 * omt * t * cy) + (t * t * y1)
                    batch["x"].append(float(bx))
                    batch["y"].append(float(by))
                batch["x"].append(None)
                batch["y"].append(None)
            else:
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

        channel = viz._color_channels.get("edge_color")
        if viz.edge_showscale and channel is not None and channel.values.kind == "numeric":
            marker = channel.marker(showscale=True, title=viz.edge_colorbar_title)
            marker["color"] = list(channel.limits)
            marker["size"] = 0
            marker["colorbar"]["x"] = 1.18
            args = dict(x=[None, None], y=[None, None], mode="markers", marker=marker,
                        hoverinfo="skip", showlegend=False, name="Edges color scale")
            edge_traces.append(go.Scatter3d(z=[None, None], **args) if viz._is_3d else go.Scatter(**args))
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

        node_channel = viz._color_channels.get("signal_node_color")
        signal_node_colors = ([None] * len(viz.node_list) if node_channel is not None and node_channel.values.kind == "numeric"
                              else [viz._signal_node_color_cache[node] for node in viz.node_list])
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
                if node_channel is not None and node_channel.values.kind == "numeric":
                    marker = node_channel.marker(showscale=viz.signal_showscale and i == 0,
                                                 title=viz.signal_colorbar_title)
                    marker["color"] = [node_channel.values.numeric[i]]
                    marker["colorbar"]["x"] = 1.34
                    trace.marker.update(marker)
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

        edge_channel = viz._color_channels.get("signal_edge_color")
        if (viz.signal_showscale and edge_channel is not None and edge_channel.values.kind == "numeric"
                and (node_channel is None or node_channel.values.kind != "numeric" or node_channel.limits != edge_channel.limits)):
            marker = edge_channel.marker(showscale=True, title=viz.signal_colorbar_title + " (stems)")
            marker.update(color=list(edge_channel.limits), size=0)
            marker["colorbar"]["x"] = 1.5
            args = dict(x=[None, None], y=[None, None], mode="markers", marker=marker,
                        hoverinfo="skip", showlegend=False, name="Signal Edge color scale")
            signal_edge_traces.append(go.Scatter3d(z=[None, None], **args) if is_3d else go.Scatter(**args))
        return signal_edge_traces + signal_node_traces

    def create_3d_arrows(self):
        viz = self.viz
        go = viz._plotly_go()
        if not viz.show_arrows:
            try:
                viz._last_3d_arrow_sizing = {"enabled": False, "reason": "show_arrows_false"}
            except Exception:
                pass
            return []
        if float(getattr(viz, "arrow_scale_factor", 1.0)) <= 0.0:
            try:
                viz._last_3d_arrow_sizing = {"enabled": False, "reason": "scale_le_zero"}
            except Exception:
                pass
            return []

        offset = viz._arrow_spec.get("offset_fraction", 0.525)
        arrow_opacity = viz._arrow_spec.get("arrow_opacity", 1.0)
        scale_factor = max(0.0, float(getattr(viz, "arrow_scale_factor", 1.0))) * float(
            getattr(viz, "_arrow_scale_norm_3d", 1.0)
        )
        # Simple sizing model:
        #  - base on average edge length
        #  - arrow_scale_factor scales arrow size directly
        #  - reciprocal separation does not enter size math
        base_len = max(1e-9, float(getattr(viz, "avg_edge_length", 1.0)))
        if getattr(viz, "auto_scale_arrows", False):
            # Keep autoscale simple and bounded.
            base_len *= 1.25
        # Direct, simple scaling: size tracks avg edge length and arrow scale.
        # Remap user scale so 1.0 corresponds to the previous visually-good
        # baseline around 0.03.
        effective_scale = 0.03 * max(0.0, float(scale_factor))
        vector_scale = 0.03 * base_len
        cone_sizeref = 0.8 * base_len * effective_scale
        try:
            viz._last_3d_arrow_sizing = {
                "enabled": True,
                "arrow_scale_factor": float(getattr(viz, "arrow_scale_factor", 1.0)),
                "arrow_scale_norm_3d": float(getattr(viz, "_arrow_scale_norm_3d", 1.0)),
                "scale_factor": float(scale_factor),
                "effective_scale": float(effective_scale),
                "auto_scale_arrows": bool(getattr(viz, "auto_scale_arrows", False)),
                "base_len": float(base_len),
                "vector_scale": float(vector_scale),
                "cone_sizeref": float(cone_sizeref),
                "avg_edge_length": float(getattr(viz, "avg_edge_length", 1.0)),
                "edge_count": int(len(getattr(viz, "edge_list", []) or [])),
                "separate_reciprocal_edges": bool(getattr(viz, "separate_reciprocal_edges", False)),
                "reciprocal_edge_curve_strength": float(getattr(viz, "reciprocal_edge_curve_strength", 0.0)),
            }
        except Exception:
            pass

        arrow_batches = defaultdict(lambda: {"x": [], "y": [], "z": [], "u": [], "v": [], "w": []})

        edge_list = viz.edge_list
        edge_indices = viz._render_edge_indices()
        use_reciprocal_sep = bool(getattr(viz, "separate_reciprocal_edges", False))
        edge_set = set(edge_list) if use_reciprocal_sep else set()

        for idx in edge_indices:
            source, target = edge_list[idx]
            if source == target:
                head_x, head_y, head_z, norm_dx, norm_dy, norm_dz = viz._self_loop_point_and_tangent_3d(
                    source, t=0.42
                )
                arrow_color = viz._get_edge_color((source, target))
                arrow_batches[arrow_color]["x"].append(head_x)
                arrow_batches[arrow_color]["y"].append(head_y)
                arrow_batches[arrow_color]["z"].append(head_z)
                arrow_batches[arrow_color]["u"].append(norm_dx * vector_scale)
                arrow_batches[arrow_color]["v"].append(norm_dy * vector_scale)
                arrow_batches[arrow_color]["w"].append(norm_dz * vector_scale)
                continue
            is_recip = use_reciprocal_sep and source != target and (target, source) in edge_set
            if is_recip:
                head_x, head_y, head_z, norm_dx, norm_dy, norm_dz = viz._quadratic_point_and_tangent_3d(
                    source, target, t=0.5
                )
            else:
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

            if is_recip:
                # keep arrow position centered on curve for reciprocal 3D edges
                pass

            arrow_color = viz._get_edge_color((source, target))
            arrow_batches[arrow_color]["x"].append(head_x)
            arrow_batches[arrow_color]["y"].append(head_y)
            arrow_batches[arrow_color]["z"].append(head_z)
            arrow_batches[arrow_color]["u"].append(norm_dx * vector_scale)
            arrow_batches[arrow_color]["v"].append(norm_dy * vector_scale)
            arrow_batches[arrow_color]["w"].append(norm_dz * vector_scale)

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
                    sizeref=cone_sizeref,
                    anchor="tail",
                    colorscale=[[0, color], [1, color]],
                    showscale=False,
                    opacity=arrow_opacity,
                    hoverinfo="skip",
                    name="3D Arrow"
                )
            )
        return arrow_traces
