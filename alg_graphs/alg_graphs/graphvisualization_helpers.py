import numpy as np
import warnings
from collections import defaultdict
from .arrow_settings import validate_arrow_sizing
from .graph_positions import geometry_norm, validate_geometry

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

class _FontValidationError(ValueError):
    """Renderer provenance survives GUI batching and direct public assignments."""

    def __init__(self, field, message):
        self.field = field
        super().__init__(f"{field}: {message}")


def _raise_font_error(font_type, value, original):
    # Only inspect fonts on an existing render failure. The successful update
    # path pays no extra Plotly object construction or repeated validation.
    try:
        font_type(value)
    except (TypeError, ValueError) as error:
        for field, item in value.items():
            try:
                font_type(**{field: item})
            except (TypeError, ValueError):
                identity = f'node_textfont.{field}' if field in {'color', 'size', 'family'} else 'node_textfont'
                raise _FontValidationError(identity, str(error)) from original
        raise _FontValidationError('node_textfont', str(error)) from original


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
        marker.update(size=np.asarray(sizes), symbol=symbol, opacity=viz.node_opacity if viz.show_nodes else 0,
                      line=dict(width=viz.node_line_width if viz.show_nodes else 0, color="black"))
        marker.setdefault("colorbar", {}).update(title=dict(text=viz.node_colorbar_title), x=1.02)
        hovertext = [str(node) for node in viz.node_list]
        hovertemplate = "%{hovertext}<extra></extra>"
        if channel.values.kind == "numeric":
            hovertemplate = "%{hovertext}<br>Value: %{marker.color}<extra></extra>"
        elif channel.values.kind == "categorical":
            hovertext = [f"{node}<br>Category: {category}" for node, category in zip(viz.node_list, channel.values.values)]
        if channel.uses_normalized_markers:
            hovertext = [f"{node}<br>Value: {value}" for node, value in zip(viz.node_list, channel.values.values)]
            hovertemplate = "%{hovertext}<extra></extra>"
        args = dict(x=viz.node_x, y=viz.node_y, mode="markers+text" if show_labels else "markers",
                    marker=marker, text=labels if show_labels else None,
                    textposition=viz.node_textposition if show_labels else None,
                    textfont=viz.node_textfont if show_labels else None,
                    hovertext=np.asarray(hovertext), hovertemplate=hovertemplate,
                    customdata=np.arange(len(viz.node_list)), name="Nodes")
        if channel.uses_normalized_markers:
            args["meta"] = dict(raw_color_values=list(channel.values.values))
        try:
            if viz._is_3d:
                return [go.Scatter3d(z=viz.node_z, **args)]
            return [go.Scatter(**args)]
        except (TypeError, ValueError) as error:
            if show_labels:
                _raise_font_error(go.scatter3d.Textfont if viz._is_3d else go.scatter.Textfont,
                                  viz.node_textfont, error)
            raise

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
                # Float arrays avoid Plotly's recursive scalar/list validation and
                # let Panel send numeric buffers. NaN keeps each polyline gap.
                "x": np.asarray(batch["x"], dtype=np.float64),
                "y": np.asarray(batch["y"], dtype=np.float64),
                "mode": "lines",
                "line": dict(color=color, width=width),
                "opacity": viz.edge_opacity,
                "hoverinfo": "skip",
                "name": "Edges",
            }
            if viz._is_3d:
                trace_kwargs["z"] = np.asarray(batch["z"], dtype=np.float64)
                trace = go.Scatter3d(**trace_kwargs)
            else:
                trace = go.Scatter(**trace_kwargs)
            edge_traces.append(trace)

        channel = viz._color_channels.get("edge_color")
        if viz.edge_showscale and channel is not None and channel.values.kind == "numeric":
            marker = channel.marker(showscale=True, title=viz.edge_colorbar_title)
            marker["color"] = [marker["cmin"], marker["cmax"]]
            marker["size"] = 0
            marker["colorbar"]["x"] = 1.18
            args = dict(x=[None, None], y=[None, None], mode="markers", marker=marker,
                        hoverinfo="skip", showlegend=False, name="Edges color scale")
            edge_traces.append(go.Scatter3d(z=[None, None], **args) if viz._is_3d else go.Scatter(**args))
        return edge_traces

    def create_signal_traces(self):
        """Batch endpoints and exact matching stem styles in explicit node order."""
        viz = self.viz
        values = getattr(viz, "signal_values", None)
        if not viz.show_signal or values is None or not len(values):
            return []
        go = viz._plotly_go()
        scatter = go.Scatter3d if viz._is_3d else go.Scatter
        denominator = viz.signal_max_value or 1.
        heights = viz.signal_height_scalefactor * (values / denominator)
        magnitudes = np.abs(values / denominator)
        sizes = (np.full(len(values), viz.signal_node_scalefactor) if viz.fixed_signal_node_size
                 else viz.signal_node_scalefactor * magnitudes)
        widths = (np.full(len(values), viz.signal_edge_scalefactor) if viz.fixed_signal_edge_width
                  else viz.signal_edge_scalefactor * magnitudes)
        node_channel = viz._color_channels["signal_node_color"]
        edge_channel = viz._color_channels["signal_edge_color"]
        end_y = viz.node_y if viz._is_3d else viz.node_y + heights
        end_z = viz.node_z + heights if viz._is_3d else None
        endpoints = []
        if viz.signal_node_scalefactor > 0:
            marker = node_channel.marker(showscale=viz.signal_showscale,
                                         title=viz.signal_colorbar_title)
            marker.update(size=sizes, opacity=viz.node_opacity)
            if node_channel.values.kind == "numeric":
                marker["colorbar"]["x"] = 1.34
            args = dict(x=viz.node_x, y=end_y, mode="markers", marker=marker,
                        customdata=np.arange(len(values)), hoverinfo="text",
                        text=[f"Node: {node}<br>Signal: {value:.3g}"
                              for node, value in zip(viz.node_list, values)],
                        showlegend=False, name="Signal Node markers")
            if node_channel.uses_normalized_markers:
                args["meta"] = dict(raw_color_values=list(node_channel.values.values))
            if viz._is_3d:
                args["z"] = end_z
            endpoints.append(scatter(**args))

        batches = defaultdict(list)
        for i, (color, width) in enumerate(zip(edge_channel.colors, widths)):
            batches[(color, float(width))].append(i)
        stems = []
        for batch, ((color, width), indices) in enumerate(batches.items()):
            args = dict(x=[v for i in indices for v in (viz.node_x[i], viz.node_x[i], None)],
                        y=[v for i in indices for v in (viz.node_y[i], end_y[i], None)],
                        customdata=[v for i in indices for v in (i, i, None)],
                        mode="lines", line=dict(color=color, width=width),
                        hoverinfo="skip", showlegend=False, name=f"Signal Edge batch {batch}")
            if viz._is_3d:
                args["z"] = [v for i in indices for v in (viz.node_z[i], end_z[i], None)]
            stems.append(scatter(**args))

        # When endpoints are hidden, stems must still carry their numeric scale.
        shared_scale = (endpoints and node_channel.values.kind == "numeric"
                        and node_channel.limits == edge_channel.limits
                        and node_channel.palette == edge_channel.palette)
        if viz.signal_showscale and edge_channel.values.kind == "numeric" and not shared_scale:
            marker = edge_channel.marker(showscale=True, title=viz.signal_colorbar_title + " (stems)")
            marker.update(color=[marker["cmin"], marker["cmax"]], size=0)
            marker["colorbar"]["x"] = 1.5
            args = dict(x=[None, None], y=[None, None], mode="markers", marker=marker,
                        hoverinfo="skip", showlegend=False, name="Signal Edge color scale")
            if viz._is_3d:
                args["z"] = [None, None]
            stems.append(scatter(**args))
        return (viz._tag_traces("signal_edges", stems)
                + viz._tag_traces("signal_nodes", endpoints))

    def create_3d_arrows(self):
        viz = self.viz
        go = viz._plotly_go()
        if not viz.show_arrows:
            try:
                viz._last_3d_arrow_sizing = {"enabled": False, "reason": "show_arrows_false"}
            except Exception:
                pass
            return []
        validate_arrow_sizing(float(viz.arrow_scale_factor))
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
        cone_sizeref = 0.8 * base_len * effective_scale * (viz._arrow_spec["head_size"] / 1.5)
        validate_arrow_sizing(scale_factor, base_len, effective_scale, vector_scale, cone_sizeref)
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
                length = geometry_norm(dx,dy,dz)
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
            for point in zip(batch['x'],batch['y'],batch['z'],batch['u'],batch['v'],batch['w']):
                validate_geometry(*point)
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
