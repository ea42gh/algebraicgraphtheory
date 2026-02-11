import networkx as nx
import numpy as np
try:
    import plotly.graph_objects as go
    _plotly_import_error = None
except Exception as _plotly_import_error:  # pragma: no cover - environment specific
    go = None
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
    cache_edge_traces = param.Boolean(default=True, doc="Reuse cached edge traces when inputs are unchanged.")
    enable_lasso_select = param.Boolean(default=False, doc="Enable lasso/box select in Plotly UI.")
    plotly_config     = param.Dict(default=None, doc="Extra Plotly pane config overrides.")

    # Colorbar options ==============================================================================
    #colorbar_source  = param.ObjectSelector(default=None, objects=[None, "node", "edge", "signal"],
    #                                       doc="Determines which colorbar to display.")
    # Signal scaling ================================================================================
    fixed_signal_node_size    = param.Boolean( default=True, doc="If true, the signal node size is signal_node_scalefactor * 1")
    signal_node_color         = param.ClassSelector(class_=(str, dict, types.FunctionType, np.ndarray),
                                             default="rgb(173,216,230)",    doc="Signal node color mapping.")
    fixed_signal_edge_width   = param.Boolean( default=True, doc="If true, the signal edge width is signal_edge_scalefactor * 1")
    signal_edge_color         = param.ClassSelector(class_=(str, dict, types.FunctionType, np.ndarray),
                                             default="rgb(169,169,169)", doc="Signal edge color mapping.")
    signal_cmap               = param.String(default="Plasma", doc="Colormap for signal node colors.")

    signal_node_scalefactor   = param.Number(default=1.0, bounds=(0, None), doc="Scale for normalized signal values.")
    signal_height_scalefactor = param.Number(default=1.0, bounds=(0, None), doc="Scale for normalized signal values.")
    signal_edge_scalefactor   = param.Number(default=1.0, bounds=(0, None), doc="Scale for normalized signal values.")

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
            self._edge_indices = None
            self._edge_traces_cache = None
            self._edge_traces_cache_key = None
            self._edge_trace_cache_token = 0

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
        self._invalidate_edge_trace_cache()

        # Detect 2D vs. 3D layout
        self._is_3d = any(len(pos) == 3 for pos in new_pos.values())

        # Precompute node positions
        self.node_x, self.node_y, self.node_z = self._node_position_arrays(new_pos)

        # Precompute edge positions
        self.edge_x, self.edge_y, self.edge_z, edge_lengths = self._edge_position_arrays()

        self.graph_bbox = self._compute_graph_bbox()
        # **Cache the average edge length**
        if edge_lengths is not None and len(edge_lengths):
            self.avg_edge_length = float(np.mean(edge_lengths))
        else:
            self.avg_edge_length = np.linalg.norm([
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
    def _node_position_arrays(self, new_pos):
        pos_array = np.array(
            [
                new_pos[node] + (0,) if len(new_pos[node]) == 2 else new_pos[node]
                for node in self.node_list
            ],
            dtype=np.float64,
        )
        return pos_array[:, 0], pos_array[:, 1], pos_array[:, 2]
    # ----------------------------------------------------------------------
    def _edge_position_arrays(self):
        if not self.edge_list:
            return (
                np.array([], dtype=np.float64),
                np.array([], dtype=np.float64),
                np.array([], dtype=np.float64),
                None,
            )

        edge_indices = self._edge_indices_array()
        sources = edge_indices[:, 0]
        targets = edge_indices[:, 1]

        xs = self.node_x[sources]
        ys = self.node_y[sources]
        zs = self.node_z[sources]

        xt = self.node_x[targets]
        yt = self.node_y[targets]
        zt = self.node_z[targets]

        nan_col = np.full(len(self.edge_list), np.nan, dtype=np.float64)

        edge_x = np.column_stack([xs, xt, nan_col]).astype(np.float64).ravel()
        edge_y = np.column_stack([ys, yt, nan_col]).astype(np.float64).ravel()
        edge_z = np.column_stack([zs, zt, nan_col]).astype(np.float64).ravel()

        edge_lengths = np.sqrt(
            (xs - xt) ** 2 +
            (ys - yt) ** 2 +
            (zs - zt) ** 2
        )
        return edge_x, edge_y, edge_z, edge_lengths
    # ----------------------------------------------------------------------
    def _edge_indices_array(self):
        if self._edge_indices is None:
            self._edge_indices = np.array(
                [(self.node_index[s], self.node_index[t]) for s, t in self.edge_list],
                dtype=np.int64,
            )
        return self._edge_indices
    # ----------------------------------------------------------------------
    def _compute_graph_bbox(self):
        return {
            "min_x": np.min(self.node_x), "max_x": np.max(self.node_x),
            "min_y": np.min(self.node_y), "max_y": np.max(self.node_y),
            "min_z": np.min(self.node_z) if self._is_3d else 0,
            "max_z": np.max(self.node_z) if self._is_3d else 0
        }
    # ----------------------------------------------------------------------
    def _plotly_go(self):
        if go is None:
            raise ImportError(
                "Plotly is required for GraphVisualization. "
                "Install with `pip install plotly`."
            ) from _plotly_import_error
        return go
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

            self.signal_values    = np.array(signal, dtype=float)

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

        self.signal_max_value = np.max(np.abs(self.signal_values)) or 1.0  # prevent divide by 0

        # Set visual properties for signal nodes and edges
        self._set_signal_node_color()
        self._set_signal_edge_color()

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
        - Scalars (int, float, str)
        - Dictionaries with optional colormap mapping
        - Numpy arrays (1D values or Nx3 colors)
        - Callables (dynamic values)
        - Automatic handling of node vs edge indexing
    
        Args:
            attribute (str): Name of the attribute ('node_size', 'edge_color', etc.).
            entity: The node or edge being queried.
            default: Default value if lookup fails.
            cmap (str, optional): Colormap to apply for numeric dicts.
    
        Returns:
            Any: Computed value for the entity.
        """
        param_value = getattr(self, attribute, default)
    
        if param_value is None:
            return default
    
        # ✅ Scalar (int, float, str)
        if isinstance(param_value, (int, float, str)):
            return param_value
    
        # ✅ Numpy array: use correct index
        if isinstance(param_value, np.ndarray):
            try:
                index = self.node_index[entity] if "signal" in attribute or "node" in attribute else self.edge_index[entity]
                return param_value[index]
            except Exception as e:
                warnings.warn(f"⚠️ `{attribute}` is a NumPy array, but index failed for {entity}: {e}")
                return default
    
        # ✅ Dictionary
        if isinstance(param_value, dict):
            is_numeric = all(isinstance(v, (int, float)) for v in param_value.values())
            if isinstance(entity, tuple):
                # Attempt both (u,v) and (v,u) for undirected edge lookup
                value = param_value.get(entity, param_value.get((entity[1], entity[0]), default))
            else:
                value = param_value.get(entity, default)
    
            # Apply colormap if numeric dict + cmap
            if cmap and is_numeric:
                cache_key = f"_{attribute}_map"
                if not hasattr(self, cache_key):
                    setattr(self, cache_key, assign_colors(param_value, cmap=cmap))
                colormap_dict = getattr(self, cache_key)
                return colormap_dict.get(entity, default)
    
            return value
    
        # ✅ Function or lambda
        if callable(param_value):
            try:
                return param_value(entity)
            except Exception as e:
                warnings.warn(f"Function `{attribute}` failed for {entity}: {e}. Using default.")
                return default
    
        # ❌ Unknown
        warnings.warn(f"Invalid format for `{attribute}` ({type(param_value)}). Using default.")
        return default

    # ----------------------------------------------------------------------
    def _get_entity_index(self, entity, attribute_name):
        """
        Retrieve the index of a node or edge based on the attribute name.
        For signal-related attributes, always use node_index.
        """
        if attribute_name.startswith("signal_"):
            index_map = getattr(self, "node_index", {})
            index_type = "node (signal)"
        elif "node" in attribute_name:
            index_map = getattr(self, "node_index", {})
            index_type = "node"
        elif "edge" in attribute_name:
            index_map = getattr(self, "edge_index", {})
            index_type = "edge"
        else:
            warnings.warn(f"🧩 Could not determine entity type from attribute `{attribute_name}`.")
            return None

        index = index_map.get(entity)
        if index is None:
            warnings.warn(f"⚠️ `{attribute_name}`: {index_type} index not found for entity {entity}")
        return index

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

        self._signal_node_color_cache = convert_to_rgb_batch(colors)  # FIX: np.array?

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
    @pn.depends("signal_node_color")
    def _get_signal_node_color(self, node):
        return self._get_cached_attribute("signal_node_color", node, "rgb(173,216,230)")
    # ----------------------------------------------------------------------
    @pn.depends("signal_edge_color")
    def _get_signal_edge_color(self, node):
        return self._get_cached_attribute("signal_edge_color", node, "rgb(10,10,10)")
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
        self._invalidate_edge_trace_cache()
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
        self._invalidate_edge_trace_cache()
    # ----------------------------------------------------------------------
    def _invalidate_edge_trace_cache(self):
        self._edge_traces_cache = None
        self._edge_traces_cache_key = None
        self._edge_trace_cache_token += 1
    # ----------------------------------------------------------------------
    def _create_node_traces(self):
        """
        Creates batched node traces for visualization.

        Features:
        - Uses cached node colors and sizes (_get_node_color, _get_node_size).
        - Batches nodes by color to minimize Plotly traces.

        Returns:
            list: A list of Plotly scatter traces for node visualization.
        """
        go = self._plotly_go()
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
        go = self._plotly_go()
        if not self.show_edges:
            return []

        # Ensure edge coordinate caches exist
        if not hasattr(self, "edge_x") or not hasattr(self, "edge_y"):
            warnings.warn("Edge coordinate cache not initialized. Call `modify_pos()` first.")
            return []

        # Ensure widths are precomputed
        if not hasattr(self, "_edge_width_cache"):
            self._set_edge_width()

        cache_key = None
        if self.cache_edge_traces:
            cache_key = (
                self._edge_trace_cache_token,
                self._is_3d,
                self.edge_opacity,
            )
            if cache_key == self._edge_traces_cache_key and self._edge_traces_cache is not None:
                return self._edge_traces_cache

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

        if self.cache_edge_traces:
            self._edge_traces_cache = edge_traces
            self._edge_traces_cache_key = cache_key

        return edge_traces

    # ----------------------------------------------------------------------
    def _create_signal_traces(self):
        """Creates signal node and signal edge traces using cached signal attributes."""
        go = self._plotly_go()
        if not self.show_signal or not hasattr(self, "signal_values"):
            return []

        is_3d                        = self._is_3d
        signal_values_array          = self.signal_values
        signal_height_scalefactor    = self.signal_height_scalefactor / (self.signal_max_value + 1e-12)
        signal_nodesize_scalefactor  = self.signal_node_scalefactor   / (self.signal_max_value + 1e-12)
        signal_edgewidth_scalefactor = self.signal_edge_scalefactor   / (self.signal_max_value + 1e-12)

        # ✅ Ensure all caches are populated
        if not hasattr(self, "_signal_node_color_cache"):
            self._set_signal_node_color()
        if not hasattr(self, "_signal_edge_color_cache"):
            self._set_signal_edge_color()

        if self.fixed_signal_node_size:   
            signal_node_sizes  = [self.signal_node_scalefactor ] * len(self.signal_values)
        else:
            signal_node_sizes  = signal_nodesize_scalefactor * signal_values_array

        if self.fixed_signal_edge_width:   
            signal_edge_widths = [self.signal_edge_scalefactor ] * len(self.signal_values)
        else:
            signal_edge_widths = signal_edgewidth_scalefactor * signal_values_array

        signal_heights     = signal_height_scalefactor    * signal_values_array

        signal_node_colors = [
            self._signal_node_color_cache[node] for node in self.node_list
        ]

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
                signal_value     = self.signal_values[i] #         hover text should show the actual value
                formatted_signal = f"{signal_value:.3g}"
                hover_text       = f"Node: {node}<br>Signal: {formatted_signal}"

                trace = go.Scatter3d(
                    x      = [self.node_x[i]],
                    y      = [self.node_y[i]],
                    z      = [signal_node_z[i]] if is_3d else None,
                    mode   = "markers",
                    marker = dict(
                        size    = signal_node_sizes[i],
                        color   = signal_node_colors[i],
                        opacity = self.node_opacity
                    ),
                    hoverinfo="text",
                    text=hover_text,
                    name=f"Signal Node {node}"
                ) if is_3d else go.Scatter(
                    x      = [self.node_x[i]],
                    y      = [signal_node_y[i]],
                    mode   = "markers",
                    marker = dict(
                        size    = signal_node_sizes[i],
                        color   = signal_node_colors[i],
                        opacity = self.node_opacity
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
        go = self._plotly_go()
        if not self.show_signal or not hasattr(self, "signal_values"):
            return []  # No signal data to display

        is_3d = self._is_3d

        # Compute signal heights
        signal_values_array = self.signal_values

        # Avoid division by zero
        max_signal_value = np.max(signal_values_array) if np.max(signal_values_array) > 0 else 1

        # Normalize signal heights so the maximum value is `self.signal_height_scalefactor`
        signal_heights = signal_values_array / max_signal_value

        # Compute scaled signal node sizes
        signal_node_sizes = np.array([
            self._get_signal_node_size(node) for node in self.node_list  # ✅ Use _get_signal_size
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
                        size    = signal_values_array[i],  # ✅ Scaled signal node size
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
                        size    = signal_values_array[i],  # ✅ Scaled signal node size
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
        if not hasattr(self, "signal_values") or self.signal_values is None:
            return  # No signal set

        is_3d = self._is_3d

        # Scale Signal Heights
        signal_values_array = np.array(self.signal_values, dtype=float)
        signal_heights = (self.signal_height_scalefactor / (self.signal_max_value + 1e-12)) * signal_values_array

        # Update cached positions if they exist; otherwise, just refresh signal traces
        if hasattr(self, "signal_node_x"):
            if is_3d:
                self.signal_node_z[:] = self.node_z + signal_heights
                if hasattr(self, "signal_edge_z"):
                    self.signal_edge_z[:, 1] = self.signal_node_z
            else:
                self.signal_node_y[:] = self.node_y + signal_heights
                if hasattr(self, "signal_edge_y"):
                    self.signal_edge_y[:, 1] = self.signal_node_y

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
        go = self._plotly_go()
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
        go = self._plotly_go()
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

        if not hasattr(self, "signal_values") or self.signal_values is None:
            return  # No signal data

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
        if not hasattr(self, "fig") or self.fig is None:
            return
        self._update_edges_only()
        self._update_nodes_only()
        self._update_arrows_only()
        self._update_signal_only()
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
        return self.refresh_display(return_pane=True)
    # ----------------------------------------------------------------------
    def refresh_display(self, return_pane=False):
        """
        Efficiently refresh the displayed Plotly pane after updates.

        - Reuses a cached pane when available.
        - Updates the pane's .object to the latest figure.
        - Creates a figure if missing.
        """
        if not hasattr(self, "fig") or self.fig is None:
            self.create_figure()

        config = {}
        if not self.enable_lasso_select:
            config["modeBarButtonsToRemove"] = ["lasso2d", "select2d"]
            if "dragmode" not in self.fig.layout:
                self.fig.update_layout(dragmode="pan")
        if isinstance(self.plotly_config, dict):
            config.update(self.plotly_config)

        if not hasattr(self, "_plotly_pane") or self._plotly_pane is None:
            self._plotly_pane = pn.pane.Plotly(self.fig, config=config)
        else:
            self._plotly_pane.object = self.fig
            if config:
                self._plotly_pane.config.update(config)
        return self._plotly_pane if return_pane else None
    # ----------------------------------------------------------------------
    def __panel__(self):
        return self.view
    # ----------------------------------------------------------------------
    def debug(self):
        print( "LAYOUT ==============================================================")
        print( self.fig.layout)
        print( "DATA =================================================================")
        print( self.fig.data)
