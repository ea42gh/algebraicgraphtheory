import networkx as nx
import numpy as np
import plotly.graph_objects as go
import warnings
import types
import panel as pn
import param
import matplotlib.pyplot as plt
from collections import defaultdict

import colorcet as cc
import colorsys
from matplotlib.colors import CSS4_COLORS

from .color_conversions import convert_to_rgb_batch
from .assign_colors_and_sizes import assign_colors


class GraphVisualization(pn.viewable.Viewer):
    """
    Visualizes a graph in 2D or 3D with nodes, edges, and optional arrows.
    """
    # Node properties ================================================================================
    show_nodes        = param.Boolean(default=True,                 doc="Toggle node visibility")
    show_node_labels  = param.Boolean(default=True, doc="Show node labels.")
    node_size         = param.ClassSelector(class_=(int, float, dict, types.FunctionType, np.ndarray),
                                     default=15, doc="Node size mapping.")
    node_color        = param.ClassSelector(class_=(str, dict, types.FunctionType, np.ndarray),
                                     default="rgb(173,216,230)",    doc="Node color mapping.")
    node_cmap         = param.String(default="Plasma", doc="Colormap for node colors (if numeric).")
    node_opacity      = param.Number(default=1.0, bounds=(0, 1),    doc="Node transparency")
    node_line_width   = param.Number(default=1.0, bounds=(0, None), doc="Outline thickness")
    node_symbol       = param.String(default="circle",              doc="Node shape (e.g., 'circle', 'square')")
    node_textposition = param.String(default="middle center",       doc="Label position")
    node_textfont     = param.Dict(default={"color": "black", "size": 14, "family": "Arial"}, doc="Label font settings")

    node_text         = param.Parameter(default=None, doc="Node labels: str, dict, or function.")

    # Edge properties ================================================================================

    edge_width        = param.ClassSelector(class_=(int, float, dict, types.FunctionType, np.ndarray),
                                          default=2.0, doc="Edge width mapping.")
    edge_color        = param.ClassSelector(class_=(str, dict, types.FunctionType, np.ndarray),
                                          default="rgb(169,169,169)", doc="Edge color mapping.")
    edge_cmap         = param.String(default="Viridis", doc="Colormap for edge colors (if numeric).")

    edge_opacity      = param.Number(default=0.8, bounds=(0, 1), doc="Edge opacity.")
    show_edges        = param.Boolean(default=True, doc="Show edges.")
    show_arrows       = param.Boolean(default=False, doc="Show arrows for directed edges.")
    auto_scale_arrows = param.Boolean(default=True, doc="Automatically scale edge arrows")

    # Colorbar options ==============================================================================
    #colorbar_source  = param.ObjectSelector(default=None, objects=[None, "node", "edge", "signal"],
    #                                       doc="Determines which colorbar to display.")
    # Signal scaling ================================================================================
    signal_node_size          = param.ClassSelector(class_=(int, float, dict, types.FunctionType, np.ndarray),
                                             default=15, doc="Signal node size mapping.")
    signal_node_color         = param.ClassSelector(class_=(str, dict, types.FunctionType, np.ndarray),
                                             default="rgb(173,216,230)",    doc="Signal node color mapping.")
    signal_edge_width         = param.ClassSelector(class_=(int, float, dict, types.FunctionType, np.ndarray),
                                             default=2.0, doc="Signal edge width mapping.")
    signal_edge_color         = param.ClassSelector(class_=(str, dict, types.FunctionType, np.ndarray),
                                             default="rgb(169,169,169)", doc="Signal edge color mapping.")
    signal_cmap               = param.String(default="Plasma", doc="Colormap for signal node colors.")

    signal_node_scalefactor   = param.Number(default=1.0, bounds=(0, None), doc="Scale for normalized signal values.")
    signal_height_scalefactor = param.Number(default=1.0, bounds=(0, None), doc="Scale for normalized signal values.")

    signal_showscale          = param.Boolean(default=False, doc="Show colorbar for signals.")
    show_signal               = param.Boolean(default=True,  doc="Show signal.")

    # Arrow parameters ================================================================================
    arrow_params     = param.Dict(default={}, doc="Arrow parameters (modifies arrow_spec).")

    # Camera settings (for 3D mode)
    camera_view      = param.Dict(default={
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": 0, "y": 0, "z": 0},
        "eye": {"x": 1.0, "y": 1.0, "z": 0.8},
        "projection": { "type": "orthographic" }
    }, doc="Camera settings for 3D mode.")

    # ======================================================================
    def __init__(self, G, pos=None, fig_size=(400,400), **params):
        """
        Initializes the GraphVisualization class.

        Args:
            G (nx.Graph): The input graph.
            pos (dict, optional): Node positions as {node: (x, y) or (x, y, z)}.
            **params: Additional visualization parameters.
        """
        with param.parameterized.discard_events(self):
            super().__init__(**params)

            self.fig_size=fig_size

            self._arrow_spec = {
                "offset_fraction": 0.52,  # Fractional Position along edge (0=start, 1=end)
                "style": 3,               # Arrowhead style
                "head_size": 1.5,         # Arrowhead scale
                "shaft_length": 0.06,     # Shaft extension beyond arrowhead (2D only)
                "arrow_width":  1.0       # shaft and arrow thickness
            }
            self._process_arrow_spec()

            # Store the graph
            self._G = G
            self.node_list = list(self._G.nodes())  # Ensure stable node order
            self.edge_list = list(self._G.edges())  # Ensure stable edge order
            self.node_index = {node: i for i, node in enumerate(self.node_list)}
            self.edge_index = {edge: i for i, edge in enumerate(self.edge_list)}

            if pos is None:
                pos = nx.spring_layout(G, dim=3)  # Default to 3D layout
            self.modify_pos(pos)

            #self.edge_width_cmap   = plt.cm.Blues  # Default to identity mapping
            self._set_node_color()
            self._set_node_size()
            self._set_edge_color()
            self._set_edge_width()

            self.signal_values = None
    # ----------------------------------------------------------------------
    @property
    def graph(self):
        """Returns the internal graph object."""
        return self._G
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
        if not self._validate_pos(new_pos):
            warnings.warn("Invalid pos dictionary. Must be {node_id: position} for all nodes.")
            return

        # Store new positions
        self.pos       = new_pos

        # Detect 2D vs. 3D layout
        self._is_3d = any(len(pos) == 3 for pos in new_pos.values())

        # Precompute node positions
        pos_array = np.array([new_pos[node] + (0,) if len(new_pos[node]) == 2 else new_pos[node]
                              for node in self.node_list]).astype(np.float64)
        self.node_x, self.node_y, self.node_z = pos_array[:, 0], pos_array[:, 1], pos_array[:, 2]

        # Precompute edge positions
        edge_x, edge_y, edge_z = [], [], []
        for source, target in self.edge_list:
            x0, y0, *z0 = new_pos[source]
            x1, y1, *z1 = new_pos[target]

            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
            edge_z.extend([z0[0] if z0 else 0, z1[0] if z1 else 0, None])

        self.edge_x = np.array(edge_x).astype(np.float64)
        self.edge_y = np.array(edge_y).astype(np.float64)
        self.edge_z = np.array(edge_z).astype(np.float64)

        self.graph_bbox = {
            "min_x": np.min(self.node_x), "max_x": np.max(self.node_x),
            "min_y": np.min(self.node_y), "max_y": np.max(self.node_y),
            "min_z": np.min(self.node_z) if self._is_3d else 0,
            "max_z": np.max(self.node_z) if self._is_3d else 0
        }
       # **Cache the average edge length**
        edge_lengths = [
            np.linalg.norm([
                self.edge_x[i] - self.edge_x[i + 1],
                self.edge_y[i] - self.edge_y[i + 1],
                self.edge_z[i] - self.edge_z[i + 1]
            ])
            for i in range(0, len(self.edge_x) - 2, 3)  # Step by 3 to get valid edges
        ]
        self.avg_edge_length = np.mean(edge_lengths) if edge_lengths else np.linalg.norm([
            self.graph_bbox["max_x"] - self.graph_bbox["min_x"],
            self.graph_bbox["max_y"] - self.graph_bbox["min_y"],
            self.graph_bbox["max_z"] - self.graph_bbox["min_z"]
        ]) * 0.1  # Fallback to 10% of graph extent

        self._set_edge_color()  # Precompute edge colors (OGV method)
        self._set_edge_width()  # Precompute edge widths (missing in last version, restoring it)
        #self._process_arrow_spec()  # Ensure arrows update correctly

        if hasattr(self, "fig") and self.fig is not None and self._is_3d:
            if "scene" not in self.fig.layout:
                self.fig.layout["scene"] = {}
            self.fig.layout["scene"]["camera"] = self.camera_view
    # ----------------------------------------------------------------------
    def set_signal(self, signal):
        """
        Sets the signal values for nodes and updates visual properties.

        This function ensures:
        - `self.signal_values` is always set.
        - Signal properties (color, size, edge width) are updated.
        - Visualization updates after modifications.

        Args:
            signal (dict or list): A mapping of {node: signal_value} or list indexed by `self.node_list`.
        """
        if isinstance(signal, (list, np.ndarray)):
            # Store directly as a NumPy array (ordering remains as given)
            if len(signal) != len(self.node_list):
                warnings.warn(f"⚠️ Signal length {len(signal)} does not match node count {len(self.node_list)}. Signal not updated.")
                return

            self.signal_values = np.array(signal, dtype=float)

        elif isinstance(signal, dict):
            missing_nodes = [node for node in self.node_list if node not in signal]
            if missing_nodes:
                warnings.warn(f"⚠️ Signal dictionary missing values for nodes: {missing_nodes}. Signal not updated.")
                return

            # Map dictionary values to node_list order, setting missing values to 0.0
            self.signal_values = np.array(
                [signal.get(node, 0.0) for node in self.node_list], dtype=float
            )
        else:
            warnings.warn(f"⚠️ Invalid signal format: {type(signal)}. Expected list, NumPy array, or dictionary. Signal not updated.")
            return

        # Set visual properties for signal nodes and edges
        self._set_signal_node_color()
        self._set_signal_node_size()
        self._set_signal_edge_color()
        self._set_signal_edge_width()

        # Ensure visualization updates
        self._update_signal_only()

    # ----------------------------------------------------------------------
    @property
    def arrow_spec(self):
        """Read-only access to the internal `_arrow_spec` dictionary."""
        return self._arrow_spec.copy()
    # ----------------------------------------------------------------------
    @pn.depends("arrow_params")
    def _process_arrow_spec(self):
        """
        Ensures `_arrow_spec` is updated based on `arrow_params`,
        while preserving valid keys and preventing invalid modifications.
        """
        if not isinstance(self.arrow_params, dict):
            warnings.warn("Invalid arrow_params format. Expected a dictionary.")
            return

        valid_keys = {"offset_fraction", "style", "head_size", "shaft_length", "arrow_width"}
        invalid_keys = set(self.arrow_params.keys()) - valid_keys

        if invalid_keys:
            warnings.warn(f"Ignoring invalid arrow parameters: {invalid_keys}")

        # Update `_arrow_spec` without overwriting missing values
        for key in valid_keys:
            if key in self.arrow_params:
                self._arrow_spec[key] = self.arrow_params[key]
    # ----------------------------------------------------------------------
    def _validate_pos(self, pos):
        """
        Validates the pos dictionary.

        Args:
            pos (dict): Node positions dictionary.

        Returns:
            bool: True if pos is valid, False otherwise.
        """
        if not isinstance(pos, dict):
            return False

        if set(pos.keys()) != set(self.node_list):
            return False

        if not all(isinstance(p, (tuple, list, np.ndarray)) and len(p) in (2, 3) for p in pos.values()):
            return False

        return True
    # ----------------------------------------------------------------------
    def _cache_array_attribute(self, attribute_name):
        """
        Cache color attributes if they are NumPy arrays.
        Stores them in _{attribute_name}_array, indexed by self.node_list or self.edge_list.
        """
        attribute_value = getattr(self, attribute_name)

        if isinstance(attribute_value, np.ndarray):
            entity_list = self.node_list if "node" in attribute_name else self.edge_list
            if len(attribute_value) != len(entity_list):
                warnings.warn(f"Array length for `{attribute_name}` does not match number of entities.")
                return
            setattr(self, f"_{attribute_name}_array", attribute_value)
    # ----------------------------------------------------------------------
    def _set_attribute_cache(self, attribute_name, default_value, cmap=None):
        """Efficiently set attribute cache for nodes or edges."""

        # Retrieve the actual attribute value from self
        attribute_value = getattr(self, attribute_name)

        # Determine if we are dealing with nodes or edges
        entity_list = self.node_list if "node" in attribute_name else self.edge_list

        # If attribute is a dictionary, extract values in bulk
        if isinstance(attribute_value, dict):
            cache = {entity: attribute_value.get(entity, default_value) for entity in entity_list}

        # If attribute is a function, apply function to all entities in bulk
        elif callable(attribute_value):
            cache = {entity: attribute_value(entity) for entity in entity_list}

        # Otherwise, apply default to all
        else:
            cache = {entity: self._get_attribute_value(attribute_name, entity, default_value, cmap=cmap)
                     for entity in entity_list}

        # Store the computed cache
        setattr(self, f"_{attribute_name}_cache", cache)

    # ----------------------------------------------------------------------
    def _get_cached_attribute(self, attribute, entity, default_value):
        """
        Retrieves cached attribute values, ensuring efficiency.
        """
        cache_name = f"_{attribute}_cache"
        if not hasattr(self, cache_name):
            self._set_attribute_cache(attribute, default_value)  # Regenerate cache if missing
        cache = getattr(self, cache_name)
        return cache.get(entity, default_value) if cache is not None else default_value
    # ----------------------------------------------------------------------
    def _get_attribute_value(self, attribute, entity, default, cmap=None):
        """
        Generalized function to retrieve attribute values for nodes and edges.

        Supports:
        - Fixed values (int, float, str)
        - Dictionary lookups (handles undirected edges)
        - NumPy arrays (by index in node/edge list)
        - Callables (dynamically computed values)
        - Colormap-mapped numeric dictionaries (cached once)

        Args:
            attribute (str): Name of the attribute ('node_size', 'node_color', etc.).
            entity: The node or edge being queried.
            default: Default value if no specific value is found.
            cmap (str, optional): Colormap to use if attribute is numeric dictionary.

        Returns:
            The computed value for the node or edge.
        """
        param_value = getattr(self, attribute, default)

        if param_value is None:
            return default

        # ✅ Fixed scalar value
        if isinstance(param_value, (int, float, str)):
            return param_value

        # ✅ numpy array
        if isinstance(param_value, np.ndarray):
            try:
                if attribute.startswith("signal_"):
                    index = self.node_index[entity]  # all signal_* parameters are node-based
                elif "node" in attribute:
                    index = self.node_index[entity]
                else:
                    index = self.edge_index[entity]

                value = param_value[index]
                return value
            except Exception as e:
                warnings.warn(f"⚠️ `{attribute}` is a NumPy array, but index failed for {entity}: {e}")
                return default

        # ✅ Dictionary value
        if isinstance(param_value, dict):
            is_numeric = all(isinstance(v, (int, float)) for v in param_value.values())

            # Determine if entity is an undirected edge and attempt reverse key
            value = param_value.get(entity, param_value.get((entity[1], entity[0]), default) if isinstance(entity, tuple) else default)

            # ✅ Handle colormap mapping for numeric dict
            if cmap and is_numeric:
                cache_key = f"_{attribute}_map"
                if not hasattr(self, cache_key):
                    setattr(self, cache_key, assign_colors(param_value, cmap=cmap))
                colormap_dict = getattr(self, cache_key)
                mapped_value = colormap_dict.get(entity, default)
                return mapped_value

            return value

        # ✅ Function/lambda
        if callable(param_value):
            try:
                computed_value = param_value(entity)
                return computed_value
            except Exception as e:
                warnings.warn(f"Function `{attribute}` failed for {entity}: {e}. Using default.")
                return default

        # ✅ NumPy array (lookup by position)
        if isinstance(param_value, np.ndarray):
            try:
                # Always assume numpy arrays are in node_list order: ONLY TRUE FOR SIGNALS!!
                index = self.node_list.index(entity)
                value = param_value[index]
                return value
            except Exception as e:
                warnings.warn(f"`{attribute}` is a NumPy array, but index failed for {entity}: {e}")
                return default

        # ❌ Unknown type
        warnings.warn(f"Invalid format for `{attribute}` ({type(param_value)}). Using default.")
        return default

    def _old_get_attribute_value(self, attribute, entity, default, cmap=None):
        """
        Generalized function to retrieve attribute values for nodes and edges.

        Supports:
        - Fixed values (int, float, str)
        - Dictionary lookups (handles undirected edges)
        - Callables (dynamically computed values)
        - Numerical values mapped via colormap (if applicable)

        Args:
            attribute (str): Name of the attribute ('node_size', 'node_color', etc.).
            entity: The node or edge being queried.
            default: Default value if no specific value is found.
            cmap (str, optional): If the attribute contains numerical values, apply this colormap.

        Returns:
            The computed value for the node or edge.
        """
        param_value = getattr(self, attribute, default)

        if param_value is None:
            return default

        #  Fixed values: Return directly
        if isinstance(param_value, (int, float, str)):
            return param_value

        #  Dictionary lookup (supports undirected edges)
        if isinstance(param_value, dict):
            value = param_value.get(entity, param_value.get((entity[1], entity[0]), default) if isinstance(entity, tuple) else default)
            #  Apply colormap if numerical
            if cmap and isinstance(value, (int, float)):
                if not hasattr(self, f"_{attribute}_map"):
                    setattr(self, f"_{attribute}_map", assign_colors(param_value, cmap=cmap))

                return getattr(self, f"_{attribute}_map").get(entity, default)

            return value

        #  Function evaluation
        if isinstance(param_value, types.FunctionType):
            try:
                return param_value(entity)  # Execute function
            except Exception as e:
                warnings.warn(f"Function `{attribute}` failed for {entity}: {e}. Using default.")
                return default

        warnings.warn(f"Invalid format for `{attribute}` ({type(param_value)}). Using default.")
        return default
    # ----------------------------------------------------------------------
    def _get_node_color(self, node):
        return self._get_cached_attribute("node_color", node, "rgb(173,216,230)")
    # ----------------------------------------------------------------------
    def _get_node_size(self, node):
        return self._get_cached_attribute("node_size", node, 15)
    # ----------------------------------------------------------------------
    def _get_edge_color(self, edge):
        return self._get_cached_attribute("edge_color", edge, "rgb(10,10,10)")
    # ----------------------------------------------------------------------
    def _get_edge_width(self, edge):
        return self._get_cached_attribute("edge_width", edge, 2.0)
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
    @pn.depends("signal_node_color")
    def _set_signal_node_color(self):
        """
        Updates cached node colors based on `node_color` parameter.
        """
        if not hasattr(self, "signal_values") or self.signal_values.size == 0:
            warnings.warn("Signal array not set or is empty; skipping signal node color update.")
            return
        if hasattr(self, "_signal_node_color_cache"):
            delattr(self, "_signal_node_color_cache")

        colors = {
            node: self._get_attribute_value("signal_node_color", node, "rgb(173,216,230)", cmap=self.signal_cmap)
            for node in self.node_list
        }

        self._signal_node_color_cache = convert_to_rgb_batch(colors)

    # ----------------------------------------------------------------------
    @pn.depends("signal_node_size")
    def _set_signal_node_size(self):
        """
        Updates cached node sizes based on `node_size` parameter.
        """
        if not hasattr(self, "signal_values") or self.signal_values.size == 0:
            return
        if hasattr(self, "_signal_node_size_cache"):
            delattr(self, "_signal_node_size_cache")
        sizes = { node: self._get_attribute_value("signal_node_size", node, 5)
                  for node in self.node_list}
        self._signal_node_size_cache = sizes
    # ----------------------------------------------------------------------
    @pn.depends("signal_edge_color")
    def _set_signal_edge_color(self):
        """
        Updates cached edge colors based on `edge_color` parameter.
        """
        if not hasattr(self, "signal_values") or self.signal_values.size == 0:
            return
        if hasattr(self, "_signal_edge_color_cache"):
            delattr(self, "_signal_edge_color_cache")
        colors = {node: self._get_attribute_value("signal_edge_color", node, "rgb(10,10,10)", cmap=self.signal_cmap)
                  for node in self.node_list}
        self._signal_edge_color_cache = convert_to_rgb_batch(colors)
    # ----------------------------------------------------------------------
    @pn.depends("signal_edge_width")
    def _set_signal_edge_width(self):
        """
        Updates cached edge widths based on `edge_width` parameter.
        """
        if not hasattr(self, "signal_values") or self.signal_values.size == 0:
            return
        if hasattr(self, "_signal_edge_width_cache"):
            delattr(self, "_signal_edge_width_cache")
        sizes = {node: self._get_attribute_value("signal_edge_width", node, 2.0)
                 for node in self.node_list}
        self._signal_edge_width_cache = sizes
    # ----------------------------------------------------------------------
    def _get_signal_node_color(self, node):
        return self._get_cached_attribute("signal_node_color", node, "rgb(173,216,230)")
    # ----------------------------------------------------------------------
    def _get_signal_node_size(self, node):
        return self._get_cached_attribute("signal_node_size", node, 15)
    # ----------------------------------------------------------------------
    def _get_signal_edge_color(self, edge):
        return self._get_cached_attribute("signal_edge_color", edge, "rgb(10,10,10)")
    # ----------------------------------------------------------------------
    def _get_signal_edge_width(self, edge):
        return self._get_cached_attribute("signal_edge_width", edge, 2.0)
    # ----------------------------------------------------------------------
    @pn.depends("node_color")
    def _set_node_color(self):
        """
        Updates cached node colors based on `node_color` parameter.
        """
        if hasattr(self, "_node_color_map"):
            delattr(self, "_node_color_map")

        colors = {node: self._get_attribute_value("node_color", node, "rgb(173,216,230)", cmap=self.node_cmap)
                  for node in self.node_list}
        self._node_color_cache = convert_to_rgb_batch(colors)
    # ----------------------------------------------------------------------
    @pn.depends("node_size")
    def _set_node_size(self):
        """
        Updates cached node sizes based on `node_size` parameter.
        """
        if hasattr(self, "_node_size_map"):
            delattr(self, "_node_size_map")
        sizes = {node: self._get_attribute_value("node_size", node, 15) for node in self.node_list}
        self._node_size_cache = sizes
    # ----------------------------------------------------------------------
    @pn.depends("edge_color")
    def _set_edge_color(self):
        """
        Updates cached edge colors based on `edge_color` parameter.
        """
        if hasattr(self, "_edge_color_map"):
            delattr(self, "_edge_color_map")
        colors = {edge: self._get_attribute_value("edge_color", edge, "rgb(10,10,10)", cmap=self.edge_cmap)
                  for edge in self.edge_list}
        self._edge_color_cache = convert_to_rgb_batch(colors)
    # ----------------------------------------------------------------------
    @pn.depends("edge_width")
    def _set_edge_width(self):
        """
        Updates cached edge widths based on `edge_width` parameter.
        """
        if hasattr(self, "_edge_width_map"):
            delattr(self, "_edge_width_map")
        sizes = {edge: self._get_attribute_value("edge_width", edge, 2.0) for edge in self.edge_list}
        self._edge_width_cache = sizes
    # ----------------------------------------------------------------------
    def _batch_elements_by_color(self, elements, attribute, default_value, cmap=None):
        """
        Batches nodes or edges by color.

        Args:
            elements (list): List of nodes or edges.
            attribute (str): Attribute to fetch (e.g., "node_color", "edge_color").
            default_value: Default value if the attribute is missing.
            cmap (str, optional): Colormap for attribute mapping.

        Returns:
            dict: {color: {"x": [], "y": [], "z": [], "size" or "width": []}}
        """
        # Fetch attribute values
        values = {
            elem: self._get_attribute_value(attribute, elem, default_value, cmap=cmap)
            for elem in elements
        }

        # Batch elements by color
        color_batches = {}
        for elem in elements:
            color = values[elem]
            if color not in color_batches:
                color_batches[color] = {"x": [], "y": [], "z": []}
                for attr in attributes.keys():
                    color_batches[color][attr] = []

            # Append coordinates (handling 2D and 3D)
            color_batches[color]["x"].append(self.signal_node_x[elem] if "node" in attribute else self.signal_edge_x[elem, 1])
            color_batches[color]["y"].append(self.signal_node_y[elem] if "node" in attribute else self.signal_edge_y[elem, 1])
            if self._is_3d:
                color_batches[color]["z"].append(self.signal_node_z[elem] if "node" in attribute else self.signal_edge_z[elem, 1])

            # Append size or width
            color_batches[color]["size" if "size" in attribute else "width"].append(values[elem])

        return color_batches

    # ----------------------------------------------------------------------
    def _create_batched_trace(self, color_batches, trace_type="nodes"):
        """
        Creates Plotly traces for batched nodes or edges.

        Args:
            color_batches (dict): Dictionary from `_batch_elements_by_attribute()`.
            trace_type (str): "nodes" or "edges".

        Returns:
            list: Plotly traces.
        """
        traces = []
        for attr_values, data in color_batches.items():
            if trace_type == "edges":
                color, width = attr_values  # ✅ Extract both color and width
            else:
                color = attr_values
                width = None

            trace_args = {
                "x": data["x"],
                "y": data["y"],
                "mode": "lines" if trace_type == "edges" else "markers+text" if self.show_node_labels else "markers",
                "name": f"{'Nodes' if trace_type == 'nodes' else 'Edges'}"
            }

            if trace_type == "nodes":
                trace_args["marker"] = dict(
                    color=color,
                    size=data["size"],
                    colorscale=getattr(self, "signal_node_cmap", "Viridis")
                )
            elif trace_type == "edges":
                trace_args["line"] = dict(
                    color=color,  # ✅ Ensures edges use color
                    width=width
                )
                trace_args["hoverinfo"] = "skip"  # ✅ No hover info on edges

            if self._is_3d:
                trace_args["z"] = data["z"]
                trace = go.Scatter3d(**trace_args)
            else:
                trace = go.Scatter(**trace_args)

            traces.append(trace)

        return traces

    # ----------------------------------------------------------------------
    def _batch_elements_by_attribute(self, elements, attributes, is_edge=False):
        """
        Batches elements (nodes, edges, or signals) by specified attributes.

        Args:
            elements (list): List of elements (nodes, edges, or signals).
            attributes (dict): Dictionary of attribute names to their default values.
                               Example: {"color": "rgb(255,255,255)", "size": 8, "width": 2.0}
            is_edge (bool): If True, batch edges by (color, width) instead of just color.

        Returns:
            dict: {attribute_values: {"x": [], "y": [], "z": [], additional attributes}}
        """
        # Fetch attribute values for elements
        values = {attr: {elem: self._get_attribute_value(attr, elem, default) for elem in elements}
                  for attr, default in attributes.items()}

        # ✅ Ensure "color" and "width" exist for all edges using `_get` methods
        if is_edge:
            if "color" not in values:
                values["color"] = {}
            if "width" not in values:
                values["width"] = {}

            for elem in elements:
                if elem not in values["color"]:
                    values["color"][elem] = self._get_edge_color(elem)  # ✅ Use `_get_edge_color()`
                if elem not in values["width"]:
                    values["width"][elem] = self._get_edge_width(elem)  # ✅ Use `_get_edge_width()`

        # Batch elements by unique attribute combinations
        batches = defaultdict(lambda: {"x": [], "y": [], "z": [], "size": [], "width": [], "texts": []})

        for elem in elements:
            attr_values = tuple(values[attr][elem] for attr in attributes.keys())

            # ✅ Ensure edges are grouped by (color, width)
            if is_edge:
                color = values["color"].get(elem, self._get_edge_color(elem))  # ✅ Use `_get_edge_color()`
                width = values["width"].get(elem, self._get_edge_width(elem))  # ✅ Use `_get_edge_width()`
                attr_values = (color, width)

            # Initialize batch if needed
            if attr_values not in batches:
                batches[attr_values] = {"x": [], "y": [], "z": [], "size": [], "width": [], "texts": []}

            if elem in self.node_list:
                batches[attr_values]["x"].append(self.node_x[elem])
                batches[attr_values]["y"].append(self.node_y[elem])
                if self._is_3d:
                    batches[attr_values]["z"].append(self.node_z[elem])

            elif elem in self.edge_list:
                edge_index = self.edge_list.index(elem) * 3
                batches[attr_values]["x"].extend([self.edge_x[edge_index], self.edge_x[edge_index + 1], None])
                batches[attr_values]["y"].extend([self.edge_y[edge_index], self.edge_y[edge_index + 1], None])
                if self._is_3d:
                    batches[attr_values]["z"].extend([self.edge_z[edge_index], self.edge_z[edge_index + 1], None])

            # ✅ Append additional attributes, ensuring they use `_get` methods
            for attr in attributes.keys():
                batches[attr_values][attr].append(values[attr].get(elem, self._get_attribute_value(attr, elem, attributes[attr])))

        return batches

    # ----------------------------------------------------------------------
    def _new_create_node_traces(self):
        """
        Creates batched node traces for visualization.

        Returns:
            list: A list of Plotly scatter traces for node visualization.
        """
        if not self.show_nodes and not self.show_node_labels:
            return []

        # Fetch visualization parameters
        node_symbol  = self.node_symbol if self.show_nodes else None
        node_opacity = self.node_opacity if self.show_nodes else 0
        line_width   = self.node_line_width if self.show_nodes else 0
        textposition = self.node_textposition if self.show_node_labels else None
        textfont     = self.node_textfont if self.show_node_labels else None

        # Batch nodes by color and size
        node_batches = self._batch_elements_by_attribute(
            elements=self.node_list,
            attributes={"color": "rgb(255,255,255)", "size": 8}
        )

        traces = []
        for color, data in node_batches.items():
            marker_dict = {
                "size": data["size"],
                "symbol": node_symbol,
                "opacity": node_opacity,
                "color": color,
                "line": dict(width=line_width, color="black") if self.show_nodes else None,
            }

            text_params = {
                "text": data["texts"] if self.show_node_labels else None,
                "textposition": textposition,
                "textfont": textfont,
            }

            trace_args = {
                "x": data["x"],
                "y": data["y"],
                "mode": "markers+text" if self.show_node_labels else "markers",
                "marker": marker_dict,
                "hoverinfo": "text",
                "name": "Nodes",
                **text_params,
            }

            if self._is_3d:
                trace_args["z"] = data["z"]
                traces.append(go.Scatter3d(**trace_args))
            else:
                traces.append(go.Scatter(**trace_args))

        return traces

    def _create_node_traces(self):
        """
        Creates batched node traces for visualization.

        Features:
        - Uses cached node colors and sizes (_get_node_color, _get_node_size).
        - Batches nodes by color to minimize Plotly traces.

        Returns:
            list: A list of Plotly scatter traces for node visualization.
        """
        # If neither nodes nor labels should be displayed, return an empty list
        if not self.show_nodes and not self.show_node_labels:
            return []

        # Fetch PyViz-controlled parameters
        node_symbol  = self.node_symbol       if self.show_nodes       else None
        node_opacity = self.node_opacity      if self.show_nodes       else 0
        line_width   = self.node_line_width   if self.show_nodes       else 0
        textposition = self.node_textposition if self.show_node_labels else None
        textfont     = self.node_textfont     if self.show_node_labels else None

        # Only compute positions if needed
        node_x = node_y = node_z = None
        if self.show_nodes or self.show_node_labels:
            node_x = np.array(self.node_x)
            node_y = np.array(self.node_y)
            node_z = np.array(self.node_z) if self._is_3d else None

        # Get node list from the graph if needed
        node_list = self.node_list if self.show_nodes or self.show_node_labels else []

        # Dictionary to batch nodes by color
        node_batches = defaultdict(lambda: {"x": [], "y": [], "z": [], "nodes": [], "sizes": [], "texts": []})

        # Process each node only if necessary
        if self.show_nodes or self.show_node_labels:
            for i, node in enumerate(node_list):
                x, y = node_x[i], node_y[i]
                z = node_z[i] if self._is_3d else None

                node_color = self._get_node_color(node) if self.show_nodes else None
                node_size  = self._get_node_size(node)  if self.show_nodes else 0

                # Determine text labels only if labels are enabled
                text_label = None
                if self.show_node_labels:
                    if self.node_text is None:
                        text_label = str(node)  # ✅ Default to an empty label instead of triggering a warning
                    elif isinstance(self.node_text, dict) and node in self.node_text:
                        text_label = self.node_text[node]  # ✅ Dict case
                    elif callable(self.node_text):
                        try:
                            text_label = self.node_text(node)  # ✅ Function case
                        except Exception:
                            text_label = str(node)
                    elif isinstance(self.node_text, str):
                        text_label = self.node_text  # ✅ Use the string as a fixed label
                    else:
                        warnings.warn(f"Invalid format for `node_text` ({type(self.node_text)}). Using default.", UserWarning)
                        text_label = str(node)  # Default to node index only if the type is invalid

                # Add node to its color batch
                node_batches[node_color]["x"    ].append(x)
                node_batches[node_color]["y"    ].append(y)
                node_batches[node_color]["sizes"].append(node_size)
                node_batches[node_color]["texts"].append(text_label)
                if self._is_3d:
                    node_batches[node_color]["z"].append(z)
                node_batches[node_color]["nodes"].append(node)

        # Convert batches into Plotly scatter traces
        node_traces = []
        for color, batch in node_batches.items():
            marker_dict = {
                "size"    : batch["sizes"] if self.show_nodes else [0] * len(batch["sizes"]),
                "symbol"  : node_symbol,
                "opacity" : node_opacity,
                "color"   : color if self.show_nodes else "rgba(0,0,0,0)",  # Transparent if hidden
                "line"    : dict(width=line_width, color="black") if self.show_nodes else None,
            }

            text_params = {
                "text"         : batch["texts"] if self.show_node_labels else None,
                "textposition" : textposition,
                "textfont"     : textfont,
            }

            trace_args = {
                "x"         : batch["x"],
                "y"         : batch["y"],
                "mode"      : "markers+text" if self.show_node_labels else "markers",
                "marker"    : marker_dict,
                "hoverinfo" : "text",
                "name"      : "Nodes",
                **text_params,
            }

            if self._is_3d:
                trace_args["z"] = batch["z"]
                node_traces.append(go.Scatter3d(**trace_args))
            else:
                node_traces.append(go.Scatter(**trace_args))

        return node_traces

    # ----------------------------------------------------------------------
    def _new_create_edge_traces(self):
        """
        Generates batched edge traces and arrows for visualization.

        - Uses cached `self.edge_x`, `self.edge_y`, `self.edge_z` for efficiency.
        - Ensures edge colors and widths match precomputed values in caches.
        - Batches edges by `(color, width)` for optimized rendering.
        - Also creates arrows if they are enabled.

        Returns:
            list: A list of Plotly `go.Scatter` (2D) or `go.Scatter3d` (3D) traces.
        """
        if not self.show_edges:
            return []

        # Ensure edge coordinate caches exist
        if not hasattr(self, "edge_x") or not hasattr(self, "edge_y"):
            warnings.warn("Edge coordinate cache not initialized. Call `modify_pos()` first.")
            return []

        # Batch edges by (color, width)
        edge_batches = self._batch_elements_by_attribute(
            elements=self.edge_list,
            attributes={"color": "rgb(100,100,100)", "width": 2.0},
            is_edge=True
        )

        # Generate traces for each batch
        edge_traces = self._create_batched_trace(edge_batches, "edges")

        # Create arrows if enabled
        if self.show_arrows:
            if self._is_3d:
                arrow_traces = self._create_3d_arrows()
                self.fig.add_traces(arrow_traces)
            else:
                self.fig.update_layout(annotations=self._create_2d_arrows())

        return edge_traces

    def _create_edge_traces(self):
        """
        Generates edge traces and arrows for visualization.

        - Uses cached `self.edge_x`, `self.edge_y`, `self.edge_z` for efficiency.
        - Ensures edge colors and widths match precomputed values in caches.
        - Groups edges by `(color, width)` to optimize rendering.
        - Also creates arrows if they are enabled.

        Returns:
            list: A list of Plotly `go.Scatter` (2D) or `go.Scatter3d` (3D) traces.
        """
        if not self.show_edges:
            return []

        # Ensure edge coordinate caches exist
        if not hasattr(self, "edge_x") or not hasattr(self, "edge_y"):
            warnings.warn("Edge coordinate cache not initialized. Call `modify_pos()` first.")
            return []

        # Ensure widths are precomputed
        if not hasattr(self, "_edge_width_cache"):
            self._set_edge_width()

        # Dictionary to batch edges by (color, width)
        edge_groups = defaultdict(lambda: {"x": [], "y": [], "z": [] if self._is_3d else None})
        edge_colors = {edge: self._get_edge_color(edge) for edge in self.edge_list}
        edge_widths = {edge: self._get_edge_width(edge) for edge in self.edge_list}

        # Batch edges by (color, width)
        edge_index = 0
        for edge in self.edge_list:
            color     = edge_colors[edge]     # self._get_edge_color(edge)  # Uses cached colors
            width     = edge_widths[edge]     # self._get_edge_width(edge)  # Uses cached widths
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
                "x"       : batch["x"],
                "y"       : batch["y"],
                "mode"    : "lines",
                "line"    : dict(color=color, width=width),
                "opacity" : self.edge_opacity,
                "hoverinfo": "skip",
                "name"    : "Edges",
            }

            if self._is_3d:
                trace_kwargs["z"] = batch["z"]
                trace = go.Scatter3d(**trace_kwargs)
            else:
                trace = go.Scatter(**trace_kwargs)

            edge_traces.append(trace)

        # Create arrows if enabled
        if self.show_arrows:
            if self._is_3d:
                arrow_traces = self._create_3d_arrows()
                self.fig.add_traces(arrow_traces)
            else:
                self.fig.update_layout(annotations=self._create_2d_arrows())

        return edge_traces

    # ----------------------------------------------------------------------
    def _create_signal_traces(self):
        """Creates signal node and signal edge traces using cached signal attributes."""
        if not self.show_signal or not hasattr(self, "signal_values"):
            return []

        is_3d = self._is_3d
        signal_values_array = self.signal_values
        max_signal_value = np.max(signal_values_array) if np.max(signal_values_array) > 0 else 1
        signal_heights = (self.signal_height_scalefactor * signal_values_array) / max_signal_value

        # ✅ Ensure all caches are populated
        if not hasattr(self, "_signal_node_size_cache"):
            self._set_signal_node_size()
        if not hasattr(self, "_signal_node_color_cache"):
            self._set_signal_node_color()
        if not hasattr(self, "_signal_edge_width_cache"):
            self._set_signal_edge_width()
        if not hasattr(self, "_signal_edge_color_cache"):
            self._set_signal_edge_color()

        signal_node_sizes = np.array([
            self._signal_node_size_cache[node] for node in self.node_list
        ], dtype=np.float64)

        signal_node_colors = [
            self._signal_node_color_cache[node] for node in self.node_list
        ]

        signal_edge_widths = np.array([
            self._signal_edge_width_cache[node] for node in self.node_list
        ], dtype=np.float64)

        signal_edge_colors = [
            self._signal_edge_color_cache[node] for node in self.node_list
        ]

        signal_node_x = self.node_x.copy()
        signal_node_y = self.node_y.copy()
        signal_node_z = self.node_z.copy() if is_3d else None

        if is_3d:
            signal_node_z += signal_heights
        else:
            signal_node_y += signal_heights

        signal_node_traces = []
        if self.signal_node_scalefactor > 0.:
            for i, node in enumerate(self.node_list):
                signal_value = self.signal_values[i]
                formatted_signal = f"{signal_value:.3g}"
                hover_text = f"Node: {node}<br>Signal: {formatted_signal}"

                trace = go.Scatter3d(
                    x=[self.node_x[i]],
                    y=[self.node_y[i]],
                    z=[signal_node_z[i]] if is_3d else None,
                    mode="markers",
                    marker=dict(
                        size=signal_node_sizes[i],
                        color=signal_node_colors[i],
                        opacity=self.node_opacity
                    ),
                    hoverinfo="text",
                    text=hover_text,
                    name=f"Signal Node {node}"
                ) if is_3d else go.Scatter(
                    x=[self.node_x[i]],
                    y=[signal_node_y[i]],
                    mode="markers",
                    marker=dict(
                        size=signal_node_sizes[i],
                        color=signal_node_colors[i],
                        opacity=self.node_opacity
                    ),
                    hoverinfo="text",
                    text=hover_text,
                    name=f"Signal Node {node}"
                )
                signal_node_traces.append(trace)

        signal_edge_traces = []
        for i, node in enumerate(self.node_list):
            trace = go.Scatter3d(
                x=[self.node_x[i], signal_node_x[i], None],
                y=[self.node_y[i], signal_node_y[i], None],
                z=[self.node_z[i], signal_node_z[i], None] if is_3d else None,
                mode="lines",
                line=dict(
                    width=signal_edge_widths[i],
                    color=signal_edge_colors[i]
                ),
                hoverinfo="skip",
                name=f"Signal Edge {node}"
            ) if is_3d else go.Scatter(
                x=[self.node_x[i], signal_node_x[i], None],
                y=[self.node_y[i], signal_node_y[i], None],
                mode="lines",
                line=dict(
                    width=signal_edge_widths[i],
                    color=signal_edge_colors[i]
                ),
                hoverinfo="skip",
                name=f"Signal Edge {node}"
            )
            signal_edge_traces.append(trace)

        return signal_edge_traces + signal_node_traces

    def _old_create_signal_traces(self):
        """
        Creates signal node and signal edge traces for visualization.
        - Ensures edges are drawn correctly.
        - Uses `_get_signal_x` functions for sizes, colors, and widths.
        - Keeps hover text for edges.

        Returns:
            list: A list of Plotly traces for signal nodes and signal edges.
        """
        if not self.show_signal or not hasattr(self, "signal_values"):
            return []  # No signal data to display

        is_3d = self._is_3d

        # Compute signal heights
        signal_values_array = self.signal_values

        # Avoid division by zero
        max_signal_value = np.max(signal_values_array) if np.max(signal_values_array) > 0 else 1

        # Normalize signal heights so the maximum value is `self.signal_height_scalefactor`
        signal_heights = (self.signal_height_scalefactor * signal_values_array) / max_signal_value

        # Compute scaled signal node sizes
        signal_node_sizes = np.array([
            self.signal_node_scalefactor * self._get_signal_node_size(node) for node in self.node_list  # ✅ Use _get_signal_size
        ], dtype=np.float64)

        # Compute signal node colors
        signal_node_colors = [
            self._get_signal_node_color(node) for node in self.node_list  # ✅ Use _get_signal_color
        ]

        # Compute signal edge widths
        signal_edge_widths = np.array([
            self._get_signal_edge_width(node) for node in self.node_list  # ✅ Use _get_signal_width
        ], dtype=np.float64)

        # Compute signal edge colors
        signal_edge_colors = [
            self._get_signal_edge_color(node) for node in self.node_list  # ✅ Use _get_signal_color
        ]

        # Compute signal node positions
        signal_node_x = self.node_x.copy()
        signal_node_y = self.node_y.copy()
        signal_node_z = self.node_z.copy() if is_3d else None

        if is_3d:
            signal_node_z += signal_heights
        else:
            signal_node_y += signal_heights  # In 2D, extend along Y-axis

        # === Create Signal Node Traces ===
        signal_node_traces = []
        if self.signal_node_scalefactor > 0.:
            for i, node in enumerate(self.node_list):
                signal_value = self.signal_values[i]
                formatted_signal = f"{signal_value:.3g}"  # ✅ Format as "g" with 3 significant digits
                hover_text = f"Node: {node}<br>Signal: {formatted_signal}"

                trace = go.Scatter3d(
                    x=[self.node_x[i]],
                    y=[self.node_y[i]],
                    z=[signal_node_z[i]] if is_3d else None,
                    mode="markers",
                    marker=dict(
                        size    = signal_node_sizes[i],  # ✅ Scaled signal node size
                        color   = signal_node_colors[i],  # ✅ Use computed color
                        opacity = self.node_opacity
                    ),
                    hoverinfo = "text",
                    text      = hover_text,
                    name      = f"Signal Node {node}"
                ) if is_3d else go.Scatter(
                    x=[self.node_x[i]],
                    y=[signal_node_y[i]],
                    mode="markers",
                    marker=dict(
                        size    = signal_node_sizes[i],  # ✅ Scaled signal node size
                        color   = signal_node_colors[i],  # ✅ Use computed color
                        opacity = self.node_opacity
                    ),
                    hoverinfo = "text",
                    text      = hover_text,
                    name      = f"Signal Node {node}"
                )
                signal_node_traces.append(trace)

        # === Create Signal Edge Traces ===
        signal_edge_traces = []
        for i, node in enumerate(self.node_list):
            #signal_value     = signal_values_array[i]
            #formatted_signal = f"{signal_value:.3g}"  # ✅ Format as "g" with 3 significant digits
            #hover_text       = f"Node: {node}<br>Signal: {formatted_signal}"

            trace = go.Scatter3d(
                x=[self.node_x[i], signal_node_x[i], None],  # ✅ Connect original to signal position
                y=[self.node_y[i], signal_node_y[i], None],  # ✅ Connect original to signal position
                z=[self.node_z[i], signal_node_z[i], None] if is_3d else None,  # ✅ 3D or 2D
                mode="lines",
                line=dict(
                    width=signal_edge_widths[i],  # ✅ Use _get_signal_width
                    color=signal_edge_colors[i]  # ✅ Use _get_signal_color
                ),
                hoverinfo="skip",
                #hoverinfo="text",
                #text=hover_text,
                name=f"Signal Edge {node}"
            ) if is_3d else go.Scatter(
                x=[self.node_x[i], signal_node_x[i], None],  # ✅ Correctly connects start → signal position
                y=[self.node_y[i], signal_node_y[i], None],  # ✅ Correctly connects start → signal position
                mode="lines",
                line=dict(
                    width=signal_edge_widths[i],  # ✅ Use _get_signal_width
                    color=signal_edge_colors[i]  # ✅ Use _get_signal_color
                ),
                hoverinfo = "text",
                text      = hover_text,
                name      = f"Signal Edge {node}"
            )
            signal_edge_traces.append(trace)

        return signal_edge_traces+signal_node_traces
    # ----------------------------------------------------------------------
    @pn.depends("signal_height_scalefactor")
    def _rescale_signal_positions(self):
        """
        Updates only the final positions of signal nodes and edges when `signal_height_scalefactor` changes.
        Avoids unnecessary recomputation of edges or traces.

        Args:
            new_scale (float): The new scaling factor for signal heights.
        """
        if not hasattr(self, "signal_values"):
            return  # No signal set

        if not hasattr(self, "signal_node_x"):
            return  # Signal nodes have not been initialized

        is_3d = self._is_3d

        # Scale Signal Heights
        signal_heights = self.signal_height_scalefactor * np.array([self.signal_values.get(node, 0)
                                                       for node in self.node_list])

        # **Update Only Final Positions**
        if is_3d:
            self.signal_node_z[:]    = self.node_z + signal_heights
            self.signal_edge_z[:, 1] = self.signal_node_z  # Update edge end points
        else:
            self.signal_node_y[:]    = self.node_y + signal_heights
            self.signal_edge_y[:, 1] = self.signal_node_y  # Update edge end points

        # Refresh only signal traces
        self._update_signal_only()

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
    def _get_arrow_position(self, source, target, offset=0.52, shaft_length=0.02):
        """
        Computes the arrowhead and shaft positions for an edge.

        Args:
            source (tuple): (x, y, z) coordinates of the source node.
            target (tuple): (x, y, z) coordinates of the target node.
            offset (float): Fractional distance along the edge where the arrow is placed.
            shaft_length (float): Extra shaft length extending behind the arrowhead.

        Returns:
            tuple: (head_x, head_y, head_z, tail_x, tail_y, tail_z)
        """
        start_x, start_y, start_z = source
        end_x, end_y, end_z = target

        # Compute direction vector
        dx, dy, dz = end_x - start_x, end_y - start_y, end_z - start_z
        d = np.linalg.norm([dx, dy, dz])

        if d == 0:
            return None  # Avoid division by zero

        # Normalize direction
        norm_dx, norm_dy, norm_dz = dx / d, dy / d, dz / d

        # Compute arrowhead position
        head_x = start_x + offset * dx
        head_y = start_y + offset * dy
        head_z = start_z + offset * dz

        # Compute shaft position
        tail_x = head_x - shaft_length * norm_dx
        tail_y = head_y - shaft_length * norm_dy
        tail_z = head_z - shaft_length * norm_dz

        return head_x, head_y, head_z, tail_x, tail_y, tail_z, norm_dx, norm_dy, norm_dz

    # ----------------------------------------------------------------------
    def _create_2d_arrows(self):
        """
        Creates 2D arrow annotations using `_arrow_spec`.

        Uses:
        - `enabled`: Toggles arrows on/off.
        - `offset_fraction`: Determines arrow placement along the edge.
        - `style`: Controls arrowhead style (Plotly enum).
        - `head_size`: Sets the arrowhead size.
        - `shaft_length`: Controls how far the shaft extends beyond the arrowhead.

        Returns:
            list: A list of Plotly annotations for 2D arrows.
        """
        if not self.show_arrows:
            return []

        #  Fetch `_arrow_spec` values
        offset       = self._arrow_spec.get("offset_fraction", 0.525)
        style        = self._arrow_spec.get("style", 3)
        head_size    = self._arrow_spec.get("head_size", 1.5)
        shaft_length = self._arrow_spec.get("shaft_length", 0.02)
        arrow_width  = self._arrow_spec.get("arrow_width", 1.)

        #  Batch fetch all edge colors (arrowhead matches edge color)
        edge_colors = {edge: self._get_edge_color(edge) for edge in self.edge_list}

        #  Convert cached edge positions to NumPy arrays
        edge_x = np.array(self.edge_x).reshape(-1, 3)
        edge_y = np.array(self.edge_y).reshape(-1, 3)

        #  Dictionary to batch arrows by color
        arrow_batches = defaultdict(list)

        #  Process each edge
        for i, (source, target) in enumerate(self.edge_list):
            start_x, start_y = edge_x[i, 0], edge_y[i, 0]
            end_x, end_y     = edge_x[i, 1], edge_y[i, 1]

            arrow_position = self._get_arrow_position( (start_x, start_y, 0),
                                                       (end_x, end_y, 0),
                                                       offset=offset,
                                                       shaft_length=shaft_length
                                                     )
            if not arrow_position:
                continue

            head_x, head_y, _, tail_x, tail_y, _, _, _, _ = arrow_position

            #  Retrieve edge color (arrowhead matches edge)
            arrow_color = edge_colors[(source, target)]

            #  Add to color batch
            arrow_batches[arrow_color].append(
                dict(
                    name="2D Arrow",
                    x=head_x, y=head_y,
                    ax=tail_x, ay=tail_y,
                    xref="x", yref="y",
                    axref="x", ayref="y",
                    showarrow  = True,
                    arrowhead  = style,
                    arrowsize  = head_size,
                    arrowwidth = arrow_width,
                    arrowcolor = arrow_color
                )
            )

        # Convert batches into a single list of annotations
        return sum(arrow_batches.values(), [])
    # ----------------------------------------------------------------------
    def _create_3d_arrows(self ):
        """
        Creates 3D arrow traces using `_arrow_spec`, batching by color.

        Uses:
        - `enabled`: Toggles arrows on/off.
        - `offset_fraction`: Determines arrow placement along the edge.
        - `head_size`: Controls arrowhead (cone) size.
        - `arrow_width`: Controls arrow shaft thickness.

        Returns:
            list: A list of Plotly cone traces for 3D arrows.
        """
        if not self.show_arrows:
            return []

        # Fetch `_arrow_spec` values
        offset      = self._arrow_spec.get("offset_fraction", 0.525)
        head_size   = self._arrow_spec.get("head_size", 1.5)  # Fixed size by default
        arrow_width = self._arrow_spec.get("arrow_width", 1.0)  # Controls shaft thickness

        # **Scale arrows dynamically if auto_scale_arrows=True**
        if self.auto_scale_arrows:
            graph_extent = np.linalg.norm([
                self.graph_bbox["max_x"] - self.graph_bbox["min_x"],
                self.graph_bbox["max_y"] - self.graph_bbox["min_y"],
                self.graph_bbox["max_z"] - self.graph_bbox["min_z"]
            ])

            scale_factor = max(graph_extent * 0.045, self.avg_edge_length * 0.195)
            head_size   *= scale_factor
            arrow_width *= scale_factor

        # Batch fetch all edge colors (arrowhead matches edge color)
        edge_colors = {edge: self._get_edge_color(edge) for edge in self.edge_list}

        # Convert cached edge positions to NumPy arrays
        edge_x = np.array(self.edge_x).reshape(-1, 3)
        edge_y = np.array(self.edge_y).reshape(-1, 3)
        edge_z = np.array(self.edge_z).reshape(-1, 3)

        # Dictionary to batch arrows by color
        arrow_batches = defaultdict(lambda: {"x": [], "y": [], "z": [], "u": [], "v": [], "w": []})

        # Process each edge
        for i, (source, target) in enumerate(self.edge_list):
            start_x, start_y, start_z = edge_x[i, 0], edge_y[i, 0], edge_z[i, 0]
            end_x, end_y, end_z = edge_x[i, 1], edge_y[i, 1], edge_z[i, 1]

            arrow_position = self._get_arrow_position( (start_x, start_y, start_z),
                                                       (end_x, end_y, end_z),
                                                       offset=offset
                                                     )
            if not arrow_position:
                continue

            head_x, head_y, head_z, _, _, _, norm_dx, norm_dy, norm_dz = arrow_position

            # Retrieve edge color (arrowhead matches edge)
            arrow_color = edge_colors[(source, target)]

            # Add arrow data to batch
            arrow_batches[arrow_color]["x"].append(head_x)
            arrow_batches[arrow_color]["y"].append(head_y)
            arrow_batches[arrow_color]["z"].append(head_z)
            arrow_batches[arrow_color]["u"].append(norm_dx)
            arrow_batches[arrow_color]["v"].append(norm_dy)
            arrow_batches[arrow_color]["w"].append(norm_dz)

        # Convert batches into a single list of cone traces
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
    # ----------------------------------------------------------------------
    def create_figure(self, fig_size=None, **params):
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
        with param.parameterized.discard_events(self):
            for key, value in params.items():
                if hasattr(self, key):
                    object.__setattr__(self, key, value)

        if fig_size is not None:
            self.fig_size=fig_size

        self.fig = go.Figure()

        edges = self._create_edge_traces()
        if edges:
            self.fig.add_traces( edges )
        nodes = self._create_node_traces()
        if nodes:
            self.fig.add_traces( nodes )

        if self.show_arrows:
            if self._is_3d:
                arrows = self._create_3d_arrows()
                if arrows:
                    self.fig.add_traces(arrows)
            else:
                arrows = self._create_2d_arrows()
                if arrows:
                    self.fig.update_layout(annotations=arrows)

        layout_settings = dict(
            showlegend    = False,
            hovermode     = "closest",
            margin        = dict(l = 0, r = 0, t = 0, b = 0),
            plot_bgcolor  = "rgba(0,0,0,0)",
            paper_bgcolor = "rgba(0,0,0,0)",
            height        = self.fig_size[0],
            width         = self.fig_size[1],
        )

        if self._is_3d:
            layout_settings["scene"] = dict(
                xaxis=dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False),
                yaxis=dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False),
                zaxis=dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False),
                bgcolor="rgba(0,0,0,0)",
                camera=self.camera_view if hasattr(self, "camera_view") else default_camera  #  Apply camera settings
            )
        else:
            layout_settings["xaxis"] = dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False)
            layout_settings["yaxis"] = dict(visible=False, showgrid=False, zeroline=False, showline=False, showticklabels=False)

        self.fig.update_layout(**layout_settings)
        return self.fig
    # ----------------------------------------------------------------------
    @pn.depends(
        "node_size", "node_color", "node_text", "show_nodes", "arrow_params",
        "show_node_labels", "node_opacity", "node_symbol"
    )
    def _update_nodes_only(self):
        """
        Efficiently update only the node traces without re-rendering the entire figure.

        Triggers update when any relevant node attribute changes:
        - `node_size`, `node_color`, `node_text`: Visual appearance
        - `pos`: Node positions
        - `show_nodes`, `show_node_labels`: Visibility settings
        - `node_opacity`, `node_symbol`: Style adjustments

        Ensures:
        - Old node traces are removed before adding updated ones.
        - Figure (`self.fig`) is modified in-place to avoid unnecessary re-creation.
        """
        print("DBG _update nodes fired")
        if not hasattr(self, "fig") or self.fig is None:
            return  # No figure to update

        #  Generate new node traces
        node_traces = self._create_node_traces()

        #  Remove old node traces and add the new traces
        self.fig.data = [trace for trace in self.fig.data if trace.name != "Nodes"]
        if node_traces:
            self.fig.add_traces(node_traces)
    # ----------------------------------------------------------------------
    @pn.depends("edge_color", "edge_width", "show_edges", "show_arrows")
    def _update_edges_only(self):
        """
        Efficiently updates edge traces without re-rendering the entire figure.

        Triggers update when:
        - `edge_color` changes (updates edge colors).
        - `edge_width` changes (updates edge thickness).
        - `show_edges` changes (toggles edge & arrow visibility).

        Ensures:
        - Old edge and arrow traces are removed before adding updated ones.
        - If `show_edges` is False, edges AND arrows are fully hidden.
        - Figure (`self.fig`) is modified in-place to avoid unnecessary re-creation.
        """
        print("DBG _update_edges_only fired")

        if not hasattr(self, "fig") or self.fig is None:
            return  # No figure to update

        # Generate new edge traces
        if self.show_edges:
            edge_traces = self._create_edge_traces()

        # Remove arrows
        if not self._is_3d:
            if hasattr(self.fig.layout, "annotations") and self.fig.layout.annotations:
                # Remove only annotations that represent arrows (safely checking `None`)
                self.fig.layout.annotations = [
                    annotation for annotation in self.fig.layout.annotations
                    if not (hasattr(annotation, "name") and isinstance(annotation.name, str) and annotation.name.startswith("2D Arrow"))
                ]

                # If annotations list is now empty, remove it
                if len(self.fig.layout.annotations) == 0:
                    self.fig.layout.annotations = None

        else:
            # Remove 3D cones (arrows)
            self.fig.data = [trace for trace in self.fig.data if trace.name != "3D Arrow"]

        # Remove old edge traces
        self.fig.data = [trace for trace in self.fig.data if not trace.name.startswith("Edges")]

        # If edges are disabled, return early (prevents re-adding edges)
        if not self.show_edges:
            return

        # Add updated edge traces to the figure
        if edge_traces:
            self.fig.add_traces(edge_traces)

    # ----------------------------------------------------------------------
    @pn.depends("arrow_params", "show_arrows", "edge_color")
    def _update_arrows_only(self):
        """
        Ensures that arrows are updated correctly without duplicates.

        Triggers update when:
        - `arrow_spec` changes (modifies arrow appearance).
        - `edge_color` changes (arrows inherit edge colors).
        - `arrow_params` changes (e.g., toggles arrows on/off).

        Ensures:
        - Old arrow traces are removed before adding updated ones.
        - Properly handles both 2D and 3D arrow updates.
        """
        print("DBG _update arrows fired")

        if not hasattr(self, "fig") or self.fig is None:
            return  # No figure to update

        #  Generate arrows based on current settings
        if self.show_edges and self.show_arrows:
            if self._is_3d:
                arrow_traces      = self._create_3d_arrows()
            else:
                arrow_annotations = self._create_2d_arrows()
        else:
            arrow_traces      = None
            arrow_annotations = None

        self.fig.data = [trace for trace in self.fig.data if trace.name != "3D Arrow"]

        if hasattr(self.fig.layout, "annotations") and self.fig.layout.annotations:
            self.fig.layout.annotations = [
                annotation for annotation in self.fig.layout.annotations
                if not (hasattr(annotation, "name") and annotation.name == "2D Arrow")  # Correct check
            ]
            if not self.fig.layout.annotations:
                self.fig.layout.annotations = None  # Remove annotations if empty

        #  If arrows are disabled, return early
        if not self.show_arrows:
            return

        if self._is_3d:
            if arrow_traces:
                self.fig.add_traces(arrow_traces)
        else:
            if arrow_annotations:
                self.fig.update_layout(annotations=arrow_annotations)
    # ----------------------------------------------------------------------
    def _update_signal_only(self):
        """
        Efficiently updates only the signal traces (nodes & edges) in the figure.

        - Removes old signal traces (`Signal Nodes`, `Signal Edges`).
        - Recomputes and inserts updated signal traces.
        - Uses cached `self.signal_node_*` and `self.signal_edge_*` for fast updates.
        """
        if not hasattr(self, "fig") or self.fig is None:
            return  # No figure exists

        # Generate new signal traces using `_create_signal_traces()`
        if self.show_signal:
            signal_traces = self._create_signal_traces()

        # Remove old signal traces
        self.fig.data = [
            trace for trace in self.fig.data
            if not (trace.name.startswith("Signal Node ") or trace.name.startswith("Signal Edge "))
        ]

        # Add updated signal traces to the figure
        if signal_traces and self.show_signal:
            self.fig.add_traces(signal_traces)

    # ----------------------------------------------------------------------
    def _update_figure(self):
        """
        Updates the entire figure by calling all `_update_*` functions.

        Ensures:
        - Nodes, edges, and arrows are updated in the correct order.
        - The entire figure is refreshed exactly **once** per change.
        """
        print("DBG _update all fired")

        if not hasattr(self, "fig") or self.fig is None:
            return
        self._update_edges_only()
        self._update_nodes_only()
        self._update_arrows_only()
        self._update_signal_only()
        self.view()
    # ----------------------------------------------------------------------
    @pn.depends(
        "node_size", "node_color", "edge_width", "edge_color",
        "arrow_params" #, "colorbar_source"
    )
    def view(self):
        """
        Ensures `update_figure()` is executed before rendering the figure.

        - No longer directly depends on `node_size`, `node_color`, etc.
        - Instead, it waits for `update_figure()` to complete.
        - This guarantees a fully updated figure before display.
        """
        if not hasattr(self, "fig") or self.fig is None:
            self._create_figure()
        print("DBG view fired")
        return pn.pane.Plotly(self.fig)  # Use `self.fig`, already updated
    # ----------------------------------------------------------------------
    def __panel__(self):
        return self.view
    # ----------------------------------------------------------------------
    def debug(self):
        print( "LAYOUT ==============================================================")
        print( self.fig.layout)
        print( "DATA =================================================================")
        print( self.fig.data)


