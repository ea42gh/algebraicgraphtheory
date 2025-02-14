import param
import networkx as nx
import numpy as np
import plotly.graph_objects as go
import warnings
import types
import panel as pn
import matplotlib.pyplot as plt
from collections import defaultdict


class GraphVisualization(pn.viewable.Viewer):
    """
    Visualizes a graph in 2D or 3D with nodes, edges, and optional arrows.
    Optimized to precompute positions for efficiency.
    """

    # Node properties
    node_text = param.Parameter(default=None, doc="Node labels: str, dict, or function.")
    node_size = param.ClassSelector(class_=(int, float, dict, types.FunctionType),
                                    default=15, doc="Node size mapping.")
    node_color = param.ClassSelector(class_=(str, dict, types.FunctionType),
                                     default="rgb(173,216,230)", doc="Node color mapping.")

    # Edge properties

    edge_width = param.ClassSelector(class_=(int, float, dict, types.FunctionType),
                                     default=2.0, doc="Edge width mapping.")
    edge_color = param.ClassSelector(class_=(str, dict, types.FunctionType),
                                     default="rgb(169,169,169)", doc="Edge color mapping.")

    edge_opacity = param.Number(default=0.8, bounds=(0, 1), doc="Edge opacity.")
    show_edges = param.Boolean(default=True, doc="Show edges.")

    # Colormaps
    node_cmap = param.String(default="CET_L17", doc="Colormap for node colors (if numeric).")
    edge_cmap = param.String(default="Viridis", doc="Colormap for edge colors (if numeric).")

    # Colorbar options
    colorbar_source = param.ObjectSelector(default=None, objects=[None, "node", "edge", "signal"],
                                           doc="Determines which colorbar to display.")
    node_showscale   = param.Boolean(default=False, doc="Show colorbar for nodes.")
    edge_showscale   = param.Boolean(default=False, doc="Show colorbar for edges.")
    signal_showscale = param.Boolean(default=False, doc="Show colorbar for signals.")

    # Signal scaling
    signal_scale = param.Number(default=1.0, bounds=(0, None), doc="Scale for normalized signal values.")

    # Visibility options
    show_node_labels = param.Boolean(default=True, doc="Show node labels.")
    show_nodes = param.Boolean(default=True, doc="Show nodes.")

    # Arrow parameters
    arrow_params = param.Dict(default={}, doc="Arrow parameters (modifies arrow_spec).")

    # Camera settings (for 3D mode)
    camera_view = param.Dict(default={
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": 0, "y": 0, "z": 0},
        "eye": {"x": 1.0, "y": 1.0, "z": 0.8}
    }, doc="Camera settings for 3D mode.")
    # ======================================================================
    def __init__(self, G, pos=None, **params):
        """
        Initializes the GraphVisualization class.

        Args:
            G (nx.Graph): The input graph.
            pos (dict, optional): Node positions as {node: (x, y) or (x, y, z)}.
            **params: Additional visualization parameters.
        """
        self._initializing = True  # Flag to indicate initialization phase
        super().__init__(**params)

        self.edge_width_cmap   = plt.cm.Blues  # Default to identity mapping
        self._edge_width_cache = {}

        # Arrow specifications
        self._arrow_spec = {
            "enabled": False,
            "offset": 0.5,
            "tip_scale": 0.1,
            "tip_scale_2d": 1.0,
            "sizeref": 0.5
        }
        self._process_arrow_spec()
        self.signal_values = None

        # Store the graph
        self._G = G

        if pos is None:
            pos = nx.spring_layout(G, dim=3)  # Default to 3D layout
        self.modify_pos(pos)

        self._initializing = False  # End initialization phase
    # ----------------------------------------------------------------------
    def modify_pos(self, new_pos):
        """
        Updates node positions and precomputes coordinate arrays for efficient rendering.

        - Validates input to ensure all nodes have positions.
        - Detects whether the graph is 2D or 3D.
        - Caches node and edge positions (`self.node_x`, `self.edge_x`, etc.).
        - Precomputes edge colors (`_set_edge_color()`) and edge widths (`_set_edge_width()`).
        - Updates arrow specifications (`_process_arrow_spec()`).

        Args:
            new_pos (dict): Node positions as `{node: (x, y)}` for 2D or `{node: (x, y, z)}` for 3D.

        Raises:
            Warning: If `new_pos` is invalid or missing nodes.
        """
        if not self._validate_pos(new_pos, self._G):
            warnings.warn("Invalid pos dictionary. Must be {node_id: position} for all nodes.")
            return

        # Store new positions
        self.pos = new_pos
        self.edge_list = list(self._G.edges())  # Ensure stable edge order

        # Detect 2D vs. 3D layout
        self._is_3d = any(len(pos) == 3 for pos in new_pos.values())

        # Precompute node positions
        node_x, node_y, node_z = [], [], []
        for node in self._G.nodes():
            x, y, *z = new_pos[node]  # Handles (x, y) or (x, y, z)
            node_x.append(x)
            node_y.append(y)
            node_z.append(z[0] if z else 0)  # Default z = 0 if 2D

        self.node_x = np.array(node_x)
        self.node_y = np.array(node_y)
        self.node_z = np.array(node_z)

        # Precompute edge positions
        edge_x, edge_y, edge_z = [], [], []
        for source, target in self.edge_list:
            x0, y0, *z0 = new_pos[source]
            x1, y1, *z1 = new_pos[target]

            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
            edge_z.extend([z0[0] if z0 else 0, z1[0] if z1 else 0, None])

        self.edge_x = np.array(edge_x)
        self.edge_y = np.array(edge_y)
        self.edge_z = np.array(edge_z)

        # ✅ Restore all functionality:
        self._set_edge_color()  # Precompute edge colors (OGV method)
        self._set_edge_width()  # Precompute edge widths (missing in last version, restoring it)
        self._process_arrow_spec()  # Ensure arrows update correctly

        # ✅ If using 3D, update default camera view
        if hasattr(self, "fig") and self.fig is not None and self._is_3d:
            if "scene" not in self.fig.layout:
                self.fig.layout["scene"] = {}
            self.fig.layout["scene"]["camera"] = self.camera_view
    # ----------------------------------------------------------------------
    @property
    def arrow_spec(self):
        """Read-only access to the internal `_arrow_spec` dictionary."""
        return self._arrow_spec.copy()
    # ----------------------------------------------------------------------
    @param.depends("arrow_params", watch=True)
    def _process_arrow_spec(self):
        """
        Ensures `_arrow_spec` is updated based on `arrow_params`,
        while preserving valid keys and preventing invalid modifications.
        """
        if not isinstance(self.arrow_params, dict):
            warnings.warn("Invalid arrow_params format. Expected a dictionary.")
            return

        valid_keys = {"enabled", "offset", "tip_scale", "tip_scale_2d", "sizeref"}
        invalid_keys = set(self.arrow_params.keys()) - valid_keys

        if invalid_keys:
            warnings.warn(f"Ignoring invalid arrow parameters: {invalid_keys}")

        # Update `_arrow_spec` without overwriting missing values
        for key in valid_keys:
            if key in self.arrow_params:
                self._arrow_spec[key] = self.arrow_params[key]
    # ----------------------------------------------------------------------
    # Placeholder for _validate_pos()
    def _validate_pos(self, pos, G):
        """Checks if a position dictionary is valid."""
        return True  # Placeholder return
    # ----------------------------------------------------------------------
    def _get_edge_width(self, edge):
        """
        Retrieves the width of a given edge from the precomputed width cache.

        - Ensures bidirectional edges in undirected graphs have the same width.
        - Falls back to a default width if not found.

        Args:
            edge (tuple): The edge (source, target).

        Returns:
            float: The width of the edge.
        """
        return self._edge_width_cache.get(edge, self._edge_width_cache.get((edge[1], edge[0]), 1.0))
    # ----------------------------------------------------------------------
    @pn.depends("edge_width")
    def _set_edge_width(self):
        """
        Computes and caches edge widths based on the `edge_width` parameter.

        - Uses `_get_attribute_value()` to retrieve or compute widths.
        - Supports dictionaries, functions, and numeric colormap mappings.
        - Uses `self.edge_list` for efficiency.
        - Stores the result in `self._edge_width_cache` for fast access.
        """
        if not hasattr(self, "edge_list"):
            self.edge_list = list(self._G.edges())  # Ensure stable edge order

        self._edge_width_cache = {
            edge: self._get_attribute_value("edge_width", edge, 1.0, cmap=self.edge_width_cmap)
            for edge in self.edge_list  # ✅ Now using cached edge info
        }
    # ----------------------------------------------------------------------
    def _set_edge_color(self):
        """
        Computes and caches edge colors based on the `edge_color` parameter.

        - If `edge_color` is a string, applies it to all edges.
        - If `edge_color` is a dictionary, uses edge-specific colors.
        - If `edge_color` is a function, calls it with each edge.
        - If `edge_color` contains numeric values, applies `edge_cmap`.
        - Stores the result in `self._edge_color_cache` for fast access.
        """
        self._edge_color_cache = {
            edge: self._get_attribute_value("edge_color", edge, "rgb(10,10,10)", cmap=self.edge_cmap)
            for edge in self._G.edges()
        }
    # ----------------------------------------------------------------------
    def _get_attribute_value(self, attr_name, key, default=None, cmap=None, normalization=None):
        """
        Retrieves an attribute value for a given key (e.g., edge or node).

        - If `attr_name` is a single value, return it for all keys.
        - If `attr_name` is a dictionary, look up the key.
        - If `attr_name` is a function, call it with the key.
        - If `attr_name` contains numeric values, apply `cmap` for color mapping.
        - If `normalization` is provided, normalize the value before applying `cmap`.

        Args:
            attr_name (str): The attribute name (e.g., "edge_color").
            key (tuple or any): The key (e.g., an edge or node).
            default (any, optional): Default value if attribute is not found.
            cmap (callable, optional): A colormap function for numeric values.
            normalization (tuple, optional): (min, max) range for normalizing numeric values.

        Returns:
            The computed or retrieved attribute value.
        """
        # Retrieve attribute value
        attr_value = getattr(self, attr_name, default)

        # Case 1: If `attr_value` is a single value, apply it to all keys
        if isinstance(attr_value, str) or isinstance(attr_value, (int, float)):
            return attr_value

        # Case 2: If `attr_value` is a dictionary, look up key-specific value
        if isinstance(attr_value, dict):
            val = attr_value.get(key, attr_value.get((key[1], key[0]), default))  # Support bidirectional lookup for edges

        # Case 3: If `attr_value` is a function, compute value dynamically
        elif callable(attr_value):
            try:
                val = attr_value(key)
            except Exception as e:
                warnings.warn(f"Failed to compute {attr_name} for {key}: {e}")
                return default
        else:
            return default  # Fallback if none of the above cases apply

        # Case 4: If value is numeric and `cmap` is provided, apply colormap
        if cmap and isinstance(val, (int, float)):
            if normalization:
                min_val, max_val = normalization
                val = (val - min_val) / (max_val - min_val) if max_val != min_val else 0.5  # Normalize
            return cmap(val)

        return val
    # ----------------------------------------------------------------------
    # Placeholder for _create_node_trace()
    def _create_node_traces(self):
        """Generates node scatter plot traces (to be optimized later)."""
        if not self.show_nodes:
            return []
        pass
    # ----------------------------------------------------------------------
    def _create_edge_traces(self):
        """
        Generates edge traces for visualization using cached edge coordinates.

        Uses precomputed `self.edge_x`, `self.edge_y`, `self.edge_z` for efficiency.
        Ensures edge colors and widths match precomputed values in caches.
        Groups edges by `(color, width)` to optimize rendering.

        Returns:
            list: A list of Plotly `go.Scatter` (2D) or `go.Scatter3d` (3D) traces.
        """
        if not self.show_edges:
            return []

        if not hasattr(self, "edge_x") or not hasattr(self, "edge_y"):
            warnings.warn("Edge coordinate cache not initialized. Call `modify_pos()` first.")
            return []

        # Ensure widths are precomputed
        if not hasattr(self, "_edge_width_cache"):
            self._set_edge_width()

        # Dictionary to batch edges by (color, width)
        edge_groups = defaultdict(lambda: {"x": [], "y": [], "z": [] if self._is_3d else None})

        # Batch edges by (color, width)
        edge_index = 0
        for edge in self.edge_list:
            color     = self._get_edge_color(edge)  #  Uses cached colors
            width     = self._get_edge_width(edge)  #  Uses cached widths
            group_key = (color, width)
            batch     = edge_groups[group_key]

            # Append precomputed edge positions
            batch["x"].extend([self.edge_x[edge_index], self.edge_x[edge_index + 1], None])
            batch["y"].extend([self.edge_y[edge_index], self.edge_y[edge_index + 1], None])
            if self._is_3d:
                batch["z"].extend([self.edge_z[edge_index], self.edge_z[edge_index + 1], None])

            edge_index += 3  # Move to the next edge triplet

        # Generate traces for each batch
        edge_traces = []
        for (color, width), batch in edge_groups.items():
            trace_kwargs = {
                "x": batch["x"],
                "y": batch["y"],
                "mode": "lines",
                "line": dict(color=color, width=width),  # ✅ Uses cached width
                "opacity": self.edge_opacity,
                "name": "Edges",
            }

            if self._is_3d:
                trace_kwargs["z"] = batch["z"]
                trace = go.Scatter3d(**trace_kwargs)
            else:
                trace = go.Scatter(**trace_kwargs)

            edge_traces.append(trace)

        return edge_traces
    # ----------------------------------------------------------------------
    def _get_arrow_size(self, edge, default_size):
        """
        Returns the arrow size for a given edge.
        Supports fixed values, dictionaries, or functions.

        Args:
            edge (tuple): Edge (source, target)
            default_size (float): Default tip scale

        Returns:
            float: Computed arrow size
        """
        arrow_size = self._arrow_spec.get("arrow_size_per_edge", default_size)

        if isinstance(arrow_size, dict):
            return arrow_size.get(edge, arrow_size.get((edge[1], edge[0]), default_size))

        if callable(arrow_size):
            try:
                return arrow_size(edge)
            except Exception as e:
                warnings.warn(f"Arrow size function failed for {edge}: {e}")
                return default_size

        return arrow_size  # Single numeric value
    # ----------------------------------------------------------------------
    def _get_edge_style(self, edge):
        """
        Returns the edge style (solid or dashed).

        Args:
            edge (tuple): Edge (source, target)

        Returns:
            str: 'solid' or 'dash'
        """
        edge_style = self._arrow_spec.get("arrow_style", "solid")

        if isinstance(edge_style, dict):
            return edge_style.get(edge, edge_style.get((edge[1], edge[0]), "solid"))

        return edge_style
    # ----------------------------------------------------------------------
    def _create_2d_arrows(self):
        """
        Generates 2D arrow annotations for directed edges.

        Uses precomputed edge coordinates (`self.edge_x`, `self.edge_y`) and edge colors
        (`self.precomputed_colors`) for efficiency.

        - **Directed graphs (`self._G.is_directed() is True`)**:
          - Arrows are added for directed edges.
          - If both `(source, target)` and `(target, source)` exist, two arrows are drawn.
        - **Undirected graphs (`self._G.is_directed() is False`)**:
          - Each edge gets a single arrow.

        Returns:
            list: A list of Plotly annotation dictionaries for arrows.
        """
        if not self._arrow_spec.get("enabled", False):
            return []  # Arrows are disabled

        if not hasattr(self, "edge_x") or not hasattr(self, "edge_y") or not hasattr(self, "precomputed_colors"):
            warnings.warn("Edge coordinate cache not initialized. Call `modify_pos()` first.")
            return []

        # Retrieve arrow parameters
        offset = self._arrow_spec.get("offset", 0.5)
        tip_scale = self._arrow_spec.get("tip_scale_2d", 1.0)
        directed_graph = self._G.is_directed()

        arrow_annotations = []
        edge_index = 0

        for source, target in self.edge_list:
            x0, x1 = self.edge_x[edge_index], self.edge_x[edge_index + 1]
            y0, y1 = self.edge_y[edge_index], self.edge_y[edge_index + 1]
            edge_index += 3

            # Compute direction vector
            dx, dy = x1 - x0, y1 - y0
            d = np.hypot(dx, dy)
            if d == 0:
                continue  # Skip zero-length arrows

            # Compute arrowhead position (offset from source)
            head_x = x0 + offset * dx
            head_y = y0 + offset * dy
            tail_x = head_x - (0.075 * dx / d)
            tail_y = head_y - (0.075 * dy / d)

            # Get precomputed edge color
            edge_color = self.precomputed_colors[(source, target)]

            # Add forward arrow
            arrow_annotations.append(
                dict(
                    x=head_x, y=head_y,
                    ax=tail_x, ay=tail_y,
                    xref="x", yref="y",
                    axref="x", ayref="y",
                    showarrow=True,
                    arrowhead=3,
                    arrowsize=tip_scale,
                    arrowwidth=1.0,
                    arrowcolor=edge_color,
                )
            )

            # **Handle bidirectional arrows (only for directed graphs)**
            if directed_graph and (target, source) in self.edge_list:
                head_x_rev = x1 - offset * dx
                head_y_rev = y1 - offset * dy
                tail_x_rev = head_x_rev + (0.075 * dx / d)
                tail_y_rev = head_y_rev + (0.075 * dy / d)

                arrow_annotations.append(
                    dict(
                        x=head_x_rev, y=head_y_rev,
                        ax=tail_x_rev, ay=tail_y_rev,
                        xref="x", yref="y",
                        axref="x", ayref="y",
                        showarrow=True,
                        arrowhead=3,
                        arrowsize=tip_scale,
                        arrowwidth=1.0,
                        arrowcolor=self.precomputed_colors[(target, source)],
                    )
                )

        return arrow_annotations
    # ----------------------------------------------------------------------
    def _create_3d_arrows(self):
        """
        Generates 3D arrow traces for directed edges using Plotly's `go.Cone()`.

        Uses precomputed edge coordinates (`self.edge_x`, `self.edge_y`, `self.edge_z`)
        and edge colors (`self.precomputed_colors`) for efficiency.

        - **Directed graphs (`self._G.is_directed() is True`)**:
          - Arrows are added for directed edges.
          - If both `(source, target)` and `(target, source)` exist, two arrows are drawn.
        - **Undirected graphs (`self._G.is_directed() is False`)**:
          - Each edge gets a single arrow.

        Returns:
            list: A list of `go.Cone()` traces for 3D arrows.
        """
        if not self._arrow_spec.get("enabled", False):
            return []

        if not hasattr(self, "edge_x") or not hasattr(self, "edge_y") or not hasattr(self, "edge_z") or not hasattr(self, "precomputed_colors"):
            warnings.warn("Edge coordinate cache not initialized. Call `modify_pos()` first.")
            return []

        # Retrieve arrow parameters
        offset = self._arrow_spec.get("offset", 0.5)
        sizeref = self._arrow_spec.get("sizeref", 0.5)
        directed_graph = self._G.is_directed()

        arrow_x, arrow_y, arrow_z = [], [], []
        u, v, w = [], [], []
        colors = []

        edge_index = 0
        for source, target in self.edge_list:
            x0, x1 = self.edge_x[edge_index], self.edge_x[edge_index + 1]
            y0, y1 = self.edge_y[edge_index], self.edge_y[edge_index + 1]
            z0, z1 = self.edge_z[edge_index], self.edge_z[edge_index + 1]
            edge_index += 3

            # Compute direction vector
            dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
            d = np.linalg.norm([dx, dy, dz])
            if d == 0:
                continue  # Skip zero-length arrows

            # Compute arrowhead position (offset from target)
            arrow_x.append(x1 - offset * dx)
            arrow_y.append(y1 - offset * dy)
            arrow_z.append(z1 - offset * dz)

            u.append(dx / d)
            v.append(dy / d)
            w.append(dz / d)

            # Match arrow color to precomputed edge color
            colors.append(self.precomputed_colors[(source, target)])

            # **Handle bidirectional arrows (only for directed graphs)**
            if directed_graph and (target, source) in self.edge_list:
                arrow_x.append(x0 + offset * dx)
                arrow_y.append(y0 + offset * dy)
                arrow_z.append(z0 + offset * dz)

                u.append(-dx / d)
                v.append(-dy / d)
                w.append(-dz / d)

                colors.append(self.precomputed_colors[(target, source)])

        # Return a Plotly `go.Cone` trace for 3D arrows
        return go.Cone(
            x=arrow_x, y=arrow_y, z=arrow_z,
            u=u, v=v, w=w,
            sizemode="absolute",
            sizeref=sizeref,
            anchor="tip",
            colorscale=[[0, color] for color in colors],  # Match arrows to edge colors
            hoverinfo = None,
            showscale=False
        )
    # ----------------------------------------------------------------------
    def create_figure(self, **params):
        """
        Creates a Plotly figure with nodes, edges, and arrows.
        - integrates param settings
        - Uses precomputed edge and node coordinates for efficiency.
        - Skips traces if they are disabled (e.g., hiding nodes, edges or arrows).
        - Allows users to customize layout and 3D camera settings.

        Args:
            layout_options (dict, optional): Custom layout settings for the figure.
            camera_options (dict, optional): Custom camera settings for 3D visualization.

        Returns:
            go.Figure: A Plotly figure containing the graph visualization.
        """
        for key, value in params.items():
            if hasattr(self, key):
                object.__setattr__(self, key, value)

        self.fig = go.Figure()

        edges = self._create_edge_traces()
        if edges:
            self.fig.add_traces( edges )
        nodes = self._create_node_traces()
        if nodes:
            self.fig.add_traces( nodes )

        if self._arrow_spec["enabled"]:
            if self._is_3d:
                arrows = self._create_3d_arrows()
                if arrows:
                    self.fig.add_traces(arrows)
            else:
                arrows = self._create_2d_arrows()
                if arrows:
                    self.fig.update_layout(annotations=arrows)

        layout_settings = dict(
            showlegend=False,
            hovermode="closest",
            margin=dict(l=0, r=0, t=0, b=0),
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
        )

        if self._is_3d:
            layout_settings["scene"] = dict(
                xaxis=dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False),
                yaxis=dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False),
                zaxis=dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False),
                bgcolor="rgba(0,0,0,0)",
                camera=self.camera_view if hasattr(self, "camera_view") else default_camera  # ✅ Apply camera settings
            )
        else:
            layout_settings["xaxis"] = dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False)
            layout_settings["yaxis"] = dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False)

        self.fig.update_layout(**layout_settings)
        return self.fig
    # ----------------------------------------------------------------------
    def _get_edge_color(self, edge):
        """
        Retrieves the color of a given edge from the precomputed color cache.

        - Ensures bidirectional edges in undirected graphs have the same color.
        - Falls back to `default_edge_color` if color is not found.

        Args:
            edge (tuple): The edge (source, target).

        Returns:
            str: The color of the edge.
        """
        if not hasattr(self, "_edge_color_cache"):
            self._set_edge_color()  # Ensure cache is initialized

        # Try to get the edge color directly
        color = self._edge_color_cache.get(edge)

        # If missing, check the reverse edge for undirected graphs
        if color is None and not self._G.is_directed():
            color = self._edge_color_cache.get((edge[1], edge[0]))

        # Use the default color if still missing
        return color if color else self.default_edge_color
    # ----------------------------------------------------------------------
    # Placeholder for _update_nodes_only()
    def _update_nodes_only(self):
        """Efficiently updates only node traces."""
        pass
    # ----------------------------------------------------------------------
    # Placeholder for _update_edges_only()
    def _update_edges_only(self):
        """Efficiently updates only edge traces."""
        pass
    # ----------------------------------------------------------------------
    # Placeholder for debug()
    def debug(self):
        """Prints debugging information about the visualization."""
        pass

