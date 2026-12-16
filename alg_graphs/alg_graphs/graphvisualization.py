import networkx as nx
import numpy as np
try:
    import plotly.graph_objects as go
    _plotly_import_error = None
except Exception as _plotly_import_error:  # pragma: no cover - environment specific
    go = None
from uuid import uuid4
import warnings
import types
from contextlib import contextmanager
from collections.abc import Callable, Mapping
from numbers import Real
import panel as pn
import param
import matplotlib.pyplot as plt
from collections import defaultdict

import colorcet as cc
import colorsys
from matplotlib.colors import CSS4_COLORS

from .lifecycle import _Mounts
from .camera_pane import CameraPreservingPlotly
from .color_conversions import convert_to_rgb_batch
from .assign_colors_and_sizes import assign_colors
from .color_scales import ColorMapping, ColorScale, resolve_channel, resolve_values
from .graphvisualization_helpers import _CacheState, _PlotlyBuilder



class _GraphDataCache:
    def __init__(self, node_list, edge_list, node_index):
        self.node_list = node_list
        self.edge_list = edge_list
        self.node_index = node_index
        self._edge_indices = None

    def update_graph(self, node_list, edge_list, node_index):
        self.node_list = node_list
        self.edge_list = edge_list
        self.node_index = node_index
        self._edge_indices = None

    def edge_indices_array(self):
        if self._edge_indices is None:
            self._edge_indices = np.array(
                [(self.node_index[s], self.node_index[t]) for s, t in self.edge_list],
                dtype=np.int64,
            )
        return self._edge_indices

    def node_position_arrays(self, new_pos):
        def _to_xyz(p):
            arr = np.asarray(p).tolist()
            if len(arr) == 2:
                return (arr[0], arr[1], 0.0)
            return (arr[0], arr[1], arr[2])

        pos_array = np.array([_to_xyz(new_pos[node]) for node in self.node_list], dtype=np.float64).reshape(-1, 3)
        return pos_array[:, 0], pos_array[:, 1], pos_array[:, 2]

    def edge_position_arrays(self, node_x, node_y, node_z, is_3d):
        if not self.edge_list:
            return (
                np.array([], dtype=np.float64),
                np.array([], dtype=np.float64),
                np.array([], dtype=np.float64),
                None,
            )

        edge_indices = self.edge_indices_array()
        sources = edge_indices[:, 0]
        targets = edge_indices[:, 1]

        xs = node_x[sources]
        ys = node_y[sources]
        zs = node_z[sources]

        xt = node_x[targets]
        yt = node_y[targets]
        zt = node_z[targets]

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

    def compute_bbox(self, node_x, node_y, node_z, is_3d):
        if not len(node_x):
            return dict(min_x=0., max_x=0., min_y=0., max_y=0., min_z=0., max_z=0.)
        return {
            "min_x": np.min(node_x), "max_x": np.max(node_x),
            "min_y": np.min(node_y), "max_y": np.max(node_y),
            "min_z": np.min(node_z) if is_3d else 0,
            "max_z": np.max(node_z) if is_3d else 0
        }


class GraphVisualization(pn.viewable.Viewer):
    """
    Visualizes a graph in 2D or 3D with nodes, edges, and optional arrows.
    """
    # Node properties ================================================================================
    show_nodes        = param.Boolean(default=True,                 doc="Toggle node visibility")
    show_node_labels  = param.Boolean(default=True, doc="Show node labels.")
    node_size         = param.ClassSelector(class_=(int, float, dict, types.FunctionType, np.ndarray),
                                     default=15, doc="Node size mapping.")
    node_color        = param.ClassSelector(class_=(str, Real, Mapping, Callable, np.ndarray, list, tuple),
                                     default="rgb(173,216,230)",    doc="Node color mapping.")
    node_cmap         = param.ClassSelector(class_=(str, list, tuple), default="Plasma", doc="Named or custom node palette.")
    node_clim = param.NumericTuple(default=None, length=2, allow_None=True, doc="Fixed numeric color limits; None autoscales.")
    node_color_center = param.Number(default=None, allow_None=True, doc="Symmetric autoscale center; fixed limits take precedence.")
    node_color_mode = param.Selector(default="auto", objects=["auto", "numeric", "literal", "categorical"])
    node_showscale = param.Boolean(default=False, doc="Show the numeric node colorbar.")
    node_colorbar_title = param.String(default="Node value")
    node_opacity      = param.Number(default=1.0, bounds=(0, 1),    doc="Node transparency")
    node_line_width   = param.Number(default=1.0, bounds=(0, None), doc="Outline thickness")
    node_symbol       = param.String(default="circle",              doc="Node shape (e.g., 'circle', 'square')")
    node_textposition = param.String(default="middle center",       doc="Label position")
    node_textfont     = param.Dict(default={"color": "black", "size": 14, "family": "Arial"}, doc="Label font settings")

    node_text         = param.Parameter(default=None, doc="Node labels: str, dict, or function.")

    # Edge properties ================================================================================

    edge_width        = param.ClassSelector(class_=(int, float, dict, types.FunctionType, np.ndarray),
                                          default=2.0, doc="Edge width mapping.")
    edge_color        = param.ClassSelector(class_=(str, Real, Mapping, Callable, np.ndarray, list, tuple),
                                          default="rgb(169,169,169)", doc="Edge color mapping.")
    edge_cmap         = param.ClassSelector(class_=(str, list, tuple), default="Viridis", doc="Named or custom edge palette.")
    edge_clim = param.NumericTuple(default=None, length=2, allow_None=True)
    edge_color_center = param.Number(default=None, allow_None=True)
    edge_color_mode = param.Selector(default="auto", objects=["auto", "numeric", "literal", "categorical"])
    edge_showscale = param.Boolean(default=False, doc="Show a scale matching the sampled line colors.")
    edge_colorbar_title = param.String(default="Edge value")

    edge_opacity      = param.Number(default=0.8, bounds=(0, 1), doc="Edge opacity.")
    show_edges        = param.Boolean(default=True, doc="Show edges.")
    show_arrows       = param.Boolean(default=False, doc="Show arrows for directed edges.")
    auto_scale_arrows = param.Boolean(default=False, doc="Automatically scale edge arrows")
    separate_reciprocal_edges = param.Boolean(default=False, doc="Curve reciprocal directed edges apart in 2D.")
    reciprocal_edge_curve_strength = param.Number(default=0.12, bounds=(0, None), doc="Relative bend strength for reciprocal 2D edges.")
    self_loop_scale = param.Number(default=1.5, bounds=(0, None), doc="Scale factor for self-loop size in 2D/3D.")
    arrow_scale_factor = param.Number(default=1.0, bounds=(0, None), doc="Arrow size scale factor applied in both 2D and 3D.")
    normalize_3d_arrow_screen_size = param.Boolean(
        default=True,
        doc="Compensate 3D arrow data-unit size against scene range changes to keep apparent size stable."
    )
    cache_edge_traces = param.Boolean(default=True, doc="Reuse cached edge traces when inputs are unchanged.")
    dense_graph_mode  = param.Boolean(default=False, doc="Enable dense graph rendering optimizations.")
    dense_graph_edge_stride = param.Integer(default=1, bounds=(1, None), doc="Render every Nth edge when dense_graph_mode is enabled.")
    dense_graph_hide_node_labels = param.Boolean(default=True, doc="Hide node labels when dense_graph_mode is enabled.")
    dense_graph_hide_arrows = param.Boolean(default=True, doc="Hide arrows when dense_graph_mode is enabled.")
    dense_graph_hide_signal = param.Boolean(default=True, doc="Hide signal traces when dense_graph_mode is enabled.")
    dense_graph_reduce_node_size = param.Boolean(default=True, doc="Render nodes with a fixed small size when dense_graph_mode is enabled.")
    dense_graph_node_size = param.Number(default=6, bounds=(1, None), doc="Fixed node size used in dense_graph_mode when dense_graph_reduce_node_size is enabled.")
    lock_scene_on_update = param.Boolean(default=True, doc="Lock 3D scene ranges to avoid camera shifts during updates.")
    enable_lasso_select = param.Boolean(default=False, doc="Enable lasso selection in Plotly UI.")
    enable_box_select = param.Boolean(default=False, doc="Enable box selection in Plotly UI.")
    plotly_config     = param.Dict(default=None, doc="Extra Plotly pane config overrides.")

    # Colorbar options ==============================================================================
    #colorbar_source  = param.ObjectSelector(default=None, objects=[None, "node", "edge", "signal"],
    #                                       doc="Determines which colorbar to display.")
    # Signal scaling ================================================================================
    fixed_signal_node_size    = param.Boolean( default=True, doc="If true, the signal node size is signal_node_scalefactor * 1")
    signal_node_color         = param.ClassSelector(class_=(str, Real, Mapping, Callable, np.ndarray, list, tuple),
                                             default="rgb(173,216,230)",    doc="Signal node color mapping.")
    fixed_signal_edge_width   = param.Boolean( default=True, doc="If true, the signal edge width is signal_edge_scalefactor * 1")
    signal_edge_color         = param.ClassSelector(class_=(str, Real, Mapping, Callable, np.ndarray, list, tuple),
                                             default="rgb(169,169,169)", doc="Signal edge color mapping.")
    signal_cmap               = param.ClassSelector(class_=(str, list, tuple), default="Plasma", doc="Named or custom signal palette.")
    signal_clim = param.NumericTuple(default=None, length=2, allow_None=True)
    signal_color_center = param.Number(default=None, allow_None=True)
    signal_color_mode = param.Selector(default="auto", objects=["auto", "numeric", "literal", "categorical"])
    signal_colorbar_title = param.String(default="Signal value")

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
        self._closed = False
        super().__init__(**params)
        with param.parameterized.discard_events(self):
            self.fig_size=fig_size

            self._arrow_spec = {
                "offset_fraction": 0.52,  # Fractional Position along edge (0=start, 1=end)
                "style": 3,               # Arrowhead style
                "head_size": 1.5,         # Arrowhead scale
                "shaft_length": 0.06,     # Shaft extension beyond arrowhead (2D only)
                "arrow_width":  1.0,      # shaft and arrow thickness
                "arrow_opacity": 1.0      # arrow opacity for 2D/3D arrows
            }
            # Internal normalization so a single arrow_scale_factor has similar visual effect in 2D and 3D.
            self._arrow_scale_norm_2d = 1.0
            self._arrow_scale_norm_3d = 1.0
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
            self._data_cache = _GraphDataCache(self.node_list, self.edge_list, self.node_index)
            self._cache_state = _CacheState()
            self._layer_owner = uuid4().hex
            self._builder = _PlotlyBuilder(self)
            self._presentation_overrides = {}
            self._color_inputs = {}
            self._color_channels = {}
            self._color_scales = {}
            self._category_indices = {}
            self._update_depth = 0
            self._pending_update = None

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
        - Arrow specifications are resolved by explicit figure construction/update.

        Args:
            new_pos (dict): Node positions as `{node: (x, y)}` for 2D or `{node: (x, y, z)}` for 3D.

        Raises:
            Warning: If `new_pos` is invalid or missing nodes.
        """
        self._require_open()
        if not self._validate_pos(new_pos):
            warnings.warn("Invalid pos dictionary. Must be {node_id: position} for all nodes.")
            return

        # Store new positions
        self.pos       = new_pos
        self._invalidate_edge_trace_cache()
        self._cache_state.invalidate_positions()

        # Detect 2D vs. 3D layout
        self._is_3d = any(len(pos) == 3 for pos in new_pos.values())

        # Precompute node positions
        self.node_x, self.node_y, self.node_z = self._data_cache.node_position_arrays(new_pos)

        # Precompute edge positions
        self.edge_x, self.edge_y, self.edge_z, edge_lengths = self._data_cache.edge_position_arrays(
            self.node_x, self.node_y, self.node_z, self._is_3d
        )

        self.graph_bbox = self._data_cache.compute_bbox(self.node_x, self.node_y, self.node_z, self._is_3d)
        self._arrow_scene_base_span = max(
            1e-9,
            float(np.linalg.norm([
                self.graph_bbox["max_x"] - self.graph_bbox["min_x"],
                self.graph_bbox["max_y"] - self.graph_bbox["min_y"],
                self.graph_bbox["max_z"] - self.graph_bbox["min_z"],
            ]))
        )
        # Cache average non-zero edge length (self-loops are zero-length in pos-space).
        if edge_lengths is not None and len(edge_lengths):
            nonzero = edge_lengths[edge_lengths > 1e-12]
            if len(nonzero):
                self.avg_edge_length = float(np.mean(nonzero))
            else:
                extent = np.linalg.norm([
                    self.graph_bbox["max_x"] - self.graph_bbox["min_x"],
                    self.graph_bbox["max_y"] - self.graph_bbox["min_y"],
                    self.graph_bbox["max_z"] - self.graph_bbox["min_z"]
                ])
                self.avg_edge_length = max(float(extent) * 0.1, 1.0)
        else:
            extent = np.linalg.norm([
                self.graph_bbox["max_x"] - self.graph_bbox["min_x"],
                self.graph_bbox["max_y"] - self.graph_bbox["min_y"],
                self.graph_bbox["max_z"] - self.graph_bbox["min_z"]
            ])
            self.avg_edge_length = max(float(extent) * 0.1, 1.0)

        self._set_edge_color()  # Precompute edge colors (OGV method)
        self._set_edge_width()  # Precompute edge widths (missing in last version, restoring it)

        if hasattr(self, "fig") and self.fig is not None and self._is_3d:
            if "scene" not in self.fig.layout:
                self.fig.layout["scene"] = {}
            self.fig.layout["scene"]["camera"] = self.camera_view
    # ----------------------------------------------------------------------
    def _node_position_arrays(self, new_pos):
        return self._data_cache.node_position_arrays(new_pos)
    # ----------------------------------------------------------------------
    def _edge_position_arrays(self):
        return self._data_cache.edge_position_arrays(self.node_x, self.node_y, self.node_z, self._is_3d)
    # ----------------------------------------------------------------------
    def _edge_indices_array(self):
        return self._data_cache.edge_indices_array()
    # ----------------------------------------------------------------------
    def _compute_graph_bbox(self):
        return self._data_cache.compute_bbox(self.node_x, self.node_y, self.node_z, self._is_3d)
    # ----------------------------------------------------------------------
    def _render_edge_indices(self):
        if not self.edge_list:
            return []
        if not self.dense_graph_mode:
            return list(range(len(self.edge_list)))
        stride = int(self.dense_graph_edge_stride) if self.dense_graph_edge_stride else 1
        if stride <= 1:
            return list(range(len(self.edge_list)))
        return list(range(0, len(self.edge_list), stride))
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
        self._require_open()
        if isinstance(signal, (list, np.ndarray)):
            # Store directly as a NumPy array (ordering remains as given)
            if len(signal) != len(self.node_list):
                warnings.warn(f"⚠️ Signal length {len(signal)} does not match node count {len(self.node_list)}. Signal not updated.")
                return

            candidate = np.asarray(signal)

        elif isinstance(signal, dict):
            missing_nodes = [node for node in self.node_list if node not in signal]
            if missing_nodes:
                warnings.warn(f"⚠️ Signal dictionary missing values for nodes: {missing_nodes}. Signal not updated.")
                return

            # Map validated dictionary entries to explicit node order.
            candidate = np.asarray([signal[node] for node in self.node_list])
        else:
            warnings.warn(f"⚠️ Invalid signal format: {type(signal)}. Expected list, NumPy array, or dictionary. Signal not updated.")
            return

        if candidate.ndim != 1 or candidate.dtype.kind not in "iuf" or not np.isfinite(candidate).all():
            raise ValueError("Signal values must be a finite real vector in node order")
        self.signal_values = np.array(candidate, dtype=float, copy=True)
        self.signal_max_value = float(np.max(np.abs(self.signal_values), initial=0)) or 1.0

        # Set visual properties for signal nodes and edges
        self._set_signal_node_color()
        self._set_signal_edge_color()

        # Ensure visualization updates
        self._cache_state.invalidate_signals()
        if self._update_depth or getattr(self, "fig", None) is not None:
            self.update(nodes=False, edges=False, arrows=False, signal=True)

    # ----------------------------------------------------------------------
    @property
    def arrow_spec(self):
        """Read-only access to the internal `_arrow_spec` dictionary."""
        return self._arrow_spec.copy()
    # ----------------------------------------------------------------------
    def _process_arrow_spec(self):
        """Validate a patch atomically; the explicit update owner calls this."""
        limits = {"offset_fraction": (0.0, 1.0), "head_size": (0.3, None),
                  "shaft_length": (0.0, None), "arrow_width": (0.1, None),
                  "arrow_opacity": (0.0, 1.0)}
        candidate = dict(self._arrow_spec)
        for key, value in self.arrow_params.items():
            if key == "style":
                if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or not 0 <= value <= 8:
                    raise ValueError("arrow_params style must be an integer from 0 to 8")
                candidate[key] = int(value)
            elif key in limits:
                lower, upper = limits[key]
                if (isinstance(value, (bool, np.bool_)) or not isinstance(value, Real)
                        or not np.isfinite(value) or value < lower or (upper is not None and value > upper)):
                    domain = f"[{lower}, {upper}]" if upper is not None else f">= {lower}"
                    raise ValueError(f"arrow_params {key} must be a finite number in {domain}")
                candidate[key] = float(value)
        invalid_keys = set(self.arrow_params) - (set(limits) | {"style"})
        if invalid_keys:
            warnings.warn(f"Ignoring invalid arrow parameters: {invalid_keys}")
        self._arrow_spec = candidate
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
        param_value = self._presentation_value(attribute, default)
    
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
    def _set_signal_node_color(self):
        if getattr(self, "signal_values", None) is None:
            return
        self._resolve_color_channel("signal_node_color", "rgb(173,216,230)", "signal")
        self._cache_state.invalidate_signals()

    # ----------------------------------------------------------------------
    def _set_signal_edge_color(self):
        if getattr(self, "signal_values", None) is None:
            return
        self._resolve_color_channel("signal_edge_color", "rgb(10,10,10)", "signal")
        self._cache_state.invalidate_signals()
    # ----------------------------------------------------------------------
    @pn.depends("signal_node_color")
    def _get_signal_node_color(self, node):
        return self._get_cached_attribute("signal_node_color", node, "rgb(173,216,230)")
    # ----------------------------------------------------------------------
    @pn.depends("signal_edge_color")
    def _get_signal_edge_color(self, node):
        return self._get_cached_attribute("signal_edge_color", node, "rgb(10,10,10)")
    # ----------------------------------------------------------------------
    def _presentation_value(self, attribute, default=None):
        """Resolve GUI-owned derived styles without changing public base inputs."""
        if attribute in self._presentation_overrides:
            return self._presentation_overrides[attribute]
        return getattr(self, attribute, default)

    def _resolve_color_channel(self, attribute, default, prefix):
        source = self._presentation_value(attribute)
        mode = self._presentation_value(f"{prefix}_color_mode")
        is_edge = attribute == "edge_color"
        entities = self.edge_list if is_edge else self.node_list
        old_input = self._color_inputs.get(attribute)
        try:
            if old_input is not None and old_input[0] is source and old_input[1] == mode:
                values = old_input[2]
            else:
                values = resolve_values(source, entities, default=default,
                                        domain="edge" if is_edge else "node",
                                        directed=self.graph.is_directed(), mode=mode)
            scale = ColorScale(self._presentation_value(f"{prefix}_cmap"),
                               self._presentation_value(f"{prefix}_clim"),
                               self._presentation_value(f"{prefix}_color_center"))
            channel = resolve_channel(values, scale,
                                      categories=self._category_indices.setdefault(attribute, {}),
                                      previous=self._color_channels.get(attribute),
                                      previous_scale=self._color_scales.get(attribute))
        except (TypeError, ValueError) as error:
            raise ValueError(f"{attribute}: {error}") from error
        # Commit only a fully validated channel; no stale input survives a failure.
        self._color_inputs[attribute] = (source, mode, values)
        self._color_channels[attribute] = channel
        self._color_scales[attribute] = scale
        indices = self.edge_index if is_edge else self.node_index
        setattr(self, f"_{attribute}_cache", ColorMapping(channel, indices))
        return channel

    def refresh_color_values(self, *attributes, reset_categories=False):
        """Explicitly reread mutated arrays/mappings or changed callable closures.

        Palette/limit edits otherwise reuse the owned input snapshot. New source
        assignments resolve automatically on the next update. Category identities
        persist until explicitly reset or the viewer is discarded.
        """
        allowed = ("node_color", "edge_color", "signal_node_color", "signal_edge_color")
        selected = attributes or allowed
        for attribute in selected:
            if attribute not in allowed:
                raise ValueError(f"Unknown color channel {attribute!r}")
        for attribute in selected:
            self._color_inputs.pop(attribute, None)
            if reset_categories:
                self._category_indices.pop(attribute, None)
            getattr(self, "_set_" + attribute)()

    def _set_node_color(self):
        self._resolve_color_channel("node_color", "rgb(173,216,230)", "node")
        self._cache_state.invalidate_nodes()
    # ----------------------------------------------------------------------
    def _dimension_cache(self, attribute, entities, default):
        """Resolve validated dimensions in the explicit node/edge order."""
        source = self._presentation_value(attribute)
        message = f"{attribute}: expected finite nonnegative real values"
        if isinstance(source, Real):
            if not np.isfinite(source) or source < 0:
                raise ValueError(message)
            return dict.fromkeys(entities, source)
        if isinstance(source, np.ndarray):
            if source.shape != (len(entities),):
                raise ValueError(f"{attribute}: expected a one-dimensional array of length {len(entities)}")
            values = source
        elif isinstance(source, dict):
            if attribute == "edge_width" and not self.graph.is_directed():
                values = [source.get(edge, source.get((edge[1], edge[0]), default)) for edge in entities]
            else:
                values = [source.get(entity, default) for entity in entities]
        else:
            # Preserve the existing callable exception warning/default behavior.
            values = [self._get_attribute_value(attribute, entity, default) for entity in entities]
        if any(not isinstance(value, Real) for value in values):
            raise ValueError(message)
        numeric = np.asarray(values, dtype=float)
        if not np.isfinite(numeric).all() or (numeric < 0).any():
            raise ValueError(message)
        return dict(zip(entities, values))

    @pn.depends("node_size")
    def _set_node_size(self):
        sizes = self._dimension_cache("node_size", self.node_list, 15)
        if hasattr(self, "_node_size_map"):
            delattr(self, "_node_size_map")
        self._node_size_cache = sizes
        self._cache_state.invalidate_nodes()
    # ----------------------------------------------------------------------
    def _set_edge_color(self):
        self._resolve_color_channel("edge_color", "rgb(10,10,10)", "edge")
        self._invalidate_edge_trace_cache()
    # ----------------------------------------------------------------------
    @pn.depends("edge_width")
    def _set_edge_width(self):
        widths = self._dimension_cache("edge_width", self.edge_list, 2.0)
        if hasattr(self, "_edge_width_map"):
            delattr(self, "_edge_width_map")
        self._edge_width_cache = widths
        self._invalidate_edge_trace_cache()

    def _prepare_presentation(self, *, nodes=True, edges=True, arrows=True):
        """Resolve selected presentation inputs before mutating figure layers."""
        if arrows:
            self._process_arrow_spec()
        if edges:
            self._set_edge_color()
            self._set_edge_width()
        if nodes:
            self._set_node_color()
            self._set_node_size()
    # ----------------------------------------------------------------------
    def _invalidate_edge_trace_cache(self):
        self._edge_traces_cache = None
        self._edge_traces_cache_key = None
        self._cache_state.invalidate_edges()
    # ----------------------------------------------------------------------
    def _create_node_traces(self):
        return self._tag_traces("nodes", self._builder.create_node_traces())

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
        if self.cache_edge_traces:
            cache_key = (
                self._cache_state.edge_trace_cache_token,
                self._is_3d,
                self.edge_opacity,
                self.dense_graph_mode,
                self.dense_graph_edge_stride,
                bool(self.separate_reciprocal_edges),
                round(float(self.reciprocal_edge_curve_strength), 6),
                round(float(self.self_loop_scale), 6),
            )
            if cache_key == self._edge_traces_cache_key and self._edge_traces_cache is not None:
                return self._edge_traces_cache

        edge_traces = self._tag_traces("edges", self._builder.create_edge_traces())

        if self.cache_edge_traces:
            self._edge_traces_cache = edge_traces
            self._edge_traces_cache_key = (
                self._cache_state.edge_trace_cache_token,
                self._is_3d,
                self.edge_opacity,
                self.dense_graph_mode,
                self.dense_graph_edge_stride,
                bool(self.separate_reciprocal_edges),
                round(float(self.reciprocal_edge_curve_strength), 6),
                round(float(self.self_loop_scale), 6),
            )

        return edge_traces

    # ----------------------------------------------------------------------
    def _create_signal_traces(self):
        """Creates signal node and signal edge traces using cached signal attributes."""
        return self._builder.create_signal_traces()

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

    def _has_reciprocal_edge(self, source, target):
        if source == target:
            return False
        try:
            return (target, source) in set(self.edge_list)
        except Exception:
            return False

    def _curve_control_point_2d(self, source, target):
        x0, y0 = self.pos[source][0], self.pos[source][1]
        x1, y1 = self.pos[target][0], self.pos[target][1]
        dx, dy = x1 - x0, y1 - y0
        length = np.hypot(dx, dy)
        if length == 0:
            return ((x0 + x1) * 0.5, (y0 + y1) * 0.5)
        perp_x, perp_y = -dy / length, dx / length
        bend = float(self.reciprocal_edge_curve_strength) * length
        mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
        return (mx + bend * perp_x, my + bend * perp_y)

    def _reciprocal_sign(self, source, target):
        # Deterministic opposite signs for (u, v) and (v, u).
        try:
            return 1.0 if (source, target) <= (target, source) else -1.0
        except Exception:
            return 1.0 if str(source) <= str(target) else -1.0

    def _curve_control_point_3d(self, source, target):
        x0, y0, z0 = self.pos[source] + (0.0,) if len(self.pos[source]) == 2 else self.pos[source]
        x1, y1, z1 = self.pos[target] + (0.0,) if len(self.pos[target]) == 2 else self.pos[target]
        mx, my, mz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5

        if not bool(getattr(self, "separate_reciprocal_edges", False)):
            return float(mx), float(my), float(mz)
        if not self._has_reciprocal_edge(source, target):
            return float(mx), float(my), float(mz)

        # Use canonical orientation so both reciprocal directions share one plane.
        try:
            a, b = (source, target) if (source, target) <= (target, source) else (target, source)
        except Exception:
            a, b = (source, target) if str(source) <= str(target) else (target, source)

        ax, ay, az = self.pos[a] + (0.0,) if len(self.pos[a]) == 2 else self.pos[a]
        bx, by, bz = self.pos[b] + (0.0,) if len(self.pos[b]) == 2 else self.pos[b]
        dx, dy, dz = float(bx - ax), float(by - ay), float(bz - az)
        length = float(np.linalg.norm([dx, dy, dz]))
        if length == 0.0:
            return float(mx), float(my), float(mz)
        direction = np.array([dx, dy, dz], dtype=np.float64) / length

        ref = np.array([0.0, 0.0, 1.0], dtype=np.float64)
        if abs(float(np.dot(direction, ref))) > 0.9:
            ref = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        perp = np.cross(direction, ref)
        perp_norm = float(np.linalg.norm(perp))
        if perp_norm == 0.0:
            return float(mx), float(my), float(mz)
        perp = perp / perp_norm

        sep = max(0.0, float(self.reciprocal_edge_curve_strength)) * float(
            np.linalg.norm([float(x1 - x0), float(y1 - y0), float(z1 - z0)])
        )
        if sep == 0.0:
            return float(mx), float(my), float(mz)
        sign = self._reciprocal_sign(source, target)
        ox, oy, oz = (perp * (sep * sign)).tolist()
        return float(mx + ox), float(my + oy), float(mz + oz)

    def _quadratic_point_and_tangent_2d(self, source, target, t):
        x0, y0 = self.pos[source][0], self.pos[source][1]
        x1, y1 = self.pos[target][0], self.pos[target][1]
        cx, cy = self._curve_control_point_2d(source, target)
        omt = 1.0 - float(t)
        bx = (omt * omt * x0) + (2.0 * omt * t * cx) + (t * t * x1)
        by = (omt * omt * y0) + (2.0 * omt * t * cy) + (t * t * y1)
        tx = 2.0 * omt * (cx - x0) + 2.0 * t * (x1 - cx)
        ty = 2.0 * omt * (cy - y0) + 2.0 * t * (y1 - cy)
        n = np.hypot(tx, ty)
        if n == 0:
            tx, ty = (x1 - x0), (y1 - y0)
            n = np.hypot(tx, ty)
        if n == 0:
            return bx, by, 1.0, 0.0
        return bx, by, tx / n, ty / n

    def _quadratic_point_and_tangent_3d(self, source, target, t):
        x0, y0, z0 = self.pos[source] + (0.0,) if len(self.pos[source]) == 2 else self.pos[source]
        x1, y1, z1 = self.pos[target] + (0.0,) if len(self.pos[target]) == 2 else self.pos[target]
        cx, cy, cz = self._curve_control_point_3d(source, target)
        omt = 1.0 - float(t)
        bx = (omt * omt * x0) + (2.0 * omt * t * cx) + (t * t * x1)
        by = (omt * omt * y0) + (2.0 * omt * t * cy) + (t * t * y1)
        bz = (omt * omt * z0) + (2.0 * omt * t * cz) + (t * t * z1)
        tx = 2.0 * omt * (cx - x0) + 2.0 * t * (x1 - cx)
        ty = 2.0 * omt * (cy - y0) + 2.0 * t * (y1 - cy)
        tz = 2.0 * omt * (cz - z0) + 2.0 * t * (z1 - cz)
        n = float(np.linalg.norm([tx, ty, tz]))
        if n == 0.0:
            tx, ty, tz = float(x1 - x0), float(y1 - y0), float(z1 - z0)
            n = float(np.linalg.norm([tx, ty, tz]))
        if n == 0.0:
            return float(bx), float(by), float(bz), 1.0, 0.0, 0.0
        return float(bx), float(by), float(bz), float(tx / n), float(ty / n), float(tz / n)

    def _self_loop_control_points_2d(self, node):
        x0, y0 = self.pos[node][0], self.pos[node][1]
        avg_sep = float(getattr(self, "avg_edge_length", 1.0))
        bbox = getattr(self, "graph_bbox", {}) or {}
        dx = float(bbox.get("max_x", x0) - bbox.get("min_x", x0))
        dy = float(bbox.get("max_y", y0) - bbox.get("min_y", y0))
        extent2d = float(np.hypot(dx, dy))
        # Loop diameter should follow local spacing, but remain visible at large scales.
        d = max(0.08, 0.25 * avg_sep, 0.06 * extent2d)
        d *= max(0.0, float(getattr(self, "self_loop_scale", 1.0)))
        ex, ey = self._self_loop_escape_direction_2d(node)
        # Choose perpendicular orientation that keeps loop midpoint farther
        # from nearby connected nodes.
        px1, py1 = -ey, ex
        px2, py2 = ey, -ex
        score1 = self._self_loop_direction_score_2d(node, ex + px1, ey + py1)
        score2 = self._self_loop_direction_score_2d(node, ex + px2, ey + py2)
        if score2 < score1:
            px1, py1 = px2, py2

        p0 = (float(x0), float(y0))
        p1 = (float(x0 + d * ex), float(y0 + d * ey))
        p2 = (float(x0 + d * px1), float(y0 + d * py1))
        p3 = (float(x0), float(y0))
        return p0, p1, p2, p3

    def _incident_neighbor_vectors_2d(self, node):
        x0, y0 = float(self.pos[node][0]), float(self.pos[node][1])
        vectors = []
        for s, t in self.edge_list:
            if s == node and t != node:
                x1, y1 = float(self.pos[t][0]), float(self.pos[t][1])
                dx, dy = x1 - x0, y1 - y0
                n = float(np.hypot(dx, dy))
                if n > 1e-12:
                    vectors.append((dx / n, dy / n))
            elif t == node and s != node:
                x1, y1 = float(self.pos[s][0]), float(self.pos[s][1])
                dx, dy = x1 - x0, y1 - y0
                n = float(np.hypot(dx, dy))
                if n > 1e-12:
                    vectors.append((dx / n, dy / n))
        return vectors

    def _self_loop_direction_score_2d(self, node, dx, dy):
        neighbors = self._incident_neighbor_vectors_2d(node)
        n = float(np.hypot(dx, dy))
        if n <= 1e-12 or not neighbors:
            return -1.0
        ux, uy = dx / n, dy / n
        # Lower score is better: minimize worst alignment with any neighbor.
        return max((ux * nx + uy * ny) for nx, ny in neighbors)

    def _self_loop_escape_direction_2d(self, node):
        neighbors = self._incident_neighbor_vectors_2d(node)
        if not neighbors:
            inv = float(np.sqrt(0.5))
            return inv, inv
        best_angle = 0.0
        best_score = float("inf")
        # Brute-force angular search is robust and cheap for GUI-sized graphs.
        for k in range(72):
            a = (2.0 * np.pi * float(k)) / 72.0
            ux, uy = float(np.cos(a)), float(np.sin(a))
            score = max((ux * nx + uy * ny) for nx, ny in neighbors)
            if score < best_score:
                best_score = score
                best_angle = a
        return float(np.cos(best_angle)), float(np.sin(best_angle))

    def _self_loop_point_and_tangent_2d(self, node, t):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = self._self_loop_control_points_2d(node)
        omt = 1.0 - float(t)
        bx = (omt ** 3) * x0 + 3.0 * (omt ** 2) * float(t) * x1 + 3.0 * omt * (float(t) ** 2) * x2 + (float(t) ** 3) * x3
        by = (omt ** 3) * y0 + 3.0 * (omt ** 2) * float(t) * y1 + 3.0 * omt * (float(t) ** 2) * y2 + (float(t) ** 3) * y3
        tx = 3.0 * (omt ** 2) * (x1 - x0) + 6.0 * omt * float(t) * (x2 - x1) + 3.0 * (float(t) ** 2) * (x3 - x2)
        ty = 3.0 * (omt ** 2) * (y1 - y0) + 6.0 * omt * float(t) * (y2 - y1) + 3.0 * (float(t) ** 2) * (y3 - y2)
        n = float(np.hypot(tx, ty))
        if n == 0.0:
            return float(bx), float(by), 1.0, 0.0
        return float(bx), float(by), float(tx / n), float(ty / n)

    def _self_loop_control_points_3d(self, node):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = self._self_loop_control_points_2d(node)
        z0 = self.pos[node][2] if len(self.pos[node]) == 3 else 0.0
        z = float(z0)
        p0 = np.array([float(x0), float(y0), z], dtype=np.float64)
        p1 = np.array([float(x1), float(y1), z], dtype=np.float64)
        p2 = np.array([float(x2), float(y2), z], dtype=np.float64)
        p3 = np.array([float(x3), float(y3), z], dtype=np.float64)
        return p0, p1, p2, p3

    def _self_loop_point_and_tangent_3d(self, node, t):
        p0, p1, p2, p3 = self._self_loop_control_points_3d(node)
        t = float(t)
        omt = 1.0 - t
        b = (omt ** 3) * p0 + 3.0 * (omt ** 2) * t * p1 + 3.0 * omt * (t ** 2) * p2 + (t ** 3) * p3
        d = 3.0 * (omt ** 2) * (p1 - p0) + 6.0 * omt * t * (p2 - p1) + 3.0 * (t ** 2) * (p3 - p2)
        n = float(np.linalg.norm(d))
        if n < 1e-12:
            return float(b[0]), float(b[1]), float(b[2]), 1.0, 0.0, 0.0
        d = d / n
        return float(b[0]), float(b[1]), float(b[2]), float(d[0]), float(d[1]), float(d[2])

    # ----------------------------------------------------------------------
    def _create_2d_arrows(self):
        """
        Creates 2D arrow annotations using `_arrow_spec`.

        Uses:
        - `show_arrows`: Toggles arrows on/off.
        - `offset_fraction`: Determines arrow placement along the edge.
        - `style`: Controls arrowhead style (Plotly enum).
        - `head_size`: Sets the arrowhead size.
        - `shaft_length`: Controls how far the shaft extends beyond the arrowhead.

        Returns:
            list: A list of Plotly annotations for 2D arrows.
        """
        if not self.show_arrows:
            return []
        if float(self.arrow_scale_factor) <= 0.0:
            return []

        #  Fetch `_arrow_spec` values
        offset       = self._arrow_spec.get("offset_fraction", 0.525)
        style        = self._arrow_spec.get("style", 3)
        head_size    = self._arrow_spec.get("head_size", 1.5)
        shaft_length = self._arrow_spec.get("shaft_length", 0.02)
        arrow_width  = self._arrow_spec.get("arrow_width", 1.)
        arrow_opacity = self._arrow_spec.get("arrow_opacity", 1.0)
        # Compress sub-1 scaling so arrows do not vanish too quickly in 2D.
        raw_scale = max(0.0, float(self.arrow_scale_factor))
        effective_scale = 0.5 + 0.5 * raw_scale
        scale_factor = effective_scale * float(getattr(self, "_arrow_scale_norm_2d", 1.0))
        head_size = max(0.3, head_size * scale_factor)
        shaft_length *= scale_factor
        arrow_width = max(0.1, arrow_width * scale_factor)

        #  Batch fetch all edge colors (arrowhead matches edge color)
        edge_colors = {edge: self._get_edge_color(edge) for edge in self.edge_list}

        #  Convert cached edge positions to NumPy arrays
        edge_x = np.array(self.edge_x).reshape(-1, 3)
        edge_y = np.array(self.edge_y).reshape(-1, 3)

        #  Dictionary to batch arrows by color
        arrow_batches = defaultdict(list)
        edge_set = set(self.edge_list)
        reciprocal_delta = max(0.02, abs(float(offset) - 0.5))

        use_curved_reciprocal = bool(self.separate_reciprocal_edges)
        # Apply the same edge selection as line traces and 3D arrows.
        for i in self._render_edge_indices():
            source, target = self.edge_list[i]
            if source == target:
                # Self-loop arrow in 2D: place on the loop and point tangentially.
                head_x, head_y, tx, ty = self._self_loop_point_and_tangent_2d(source, t=0.42)
                tail_x = float(head_x - shaft_length * tx)
                tail_y = float(head_y - shaft_length * ty)
                arrow_color = edge_colors[(source, target)]
                arrow_batches[arrow_color].append(
                    dict(
                        name="2D Arrow",
                        x=head_x, y=head_y,
                        ax=tail_x, ay=tail_y,
                        xref="x", yref="y",
                        axref="x", ayref="y",
                        showarrow=True,
                        arrowhead=style,
                        arrowsize=head_size,
                        arrowwidth=arrow_width,
                        arrowcolor=arrow_color,
                        opacity=arrow_opacity,
                    )
                )
                continue
            start_x, start_y = edge_x[i, 0], edge_y[i, 0]
            end_x, end_y     = edge_x[i, 1], edge_y[i, 1]

            has_recip = self._has_reciprocal_edge(source, target)
            if use_curved_reciprocal and has_recip and float(self.reciprocal_edge_curve_strength) > 0.0:
                # On separated reciprocal curves, place each arrow at its own
                # curve midpoint.
                head_x, head_y, tx, ty = self._quadratic_point_and_tangent_2d(source, target, t=0.5)
                tail_x = head_x - shaft_length * tx
                tail_y = head_y - shaft_length * ty
            else:
                offset_use = float(offset)
                if has_recip:
                    # Without explicit reciprocal curve separation, keep
                    # reciprocal arrowheads on-edge and split slightly around
                    # the midpoint so they do not overlap. Pull each arrow
                    # back toward its own start node.
                    dir_dx = float(end_x - start_x)
                    dir_dy = float(end_y - start_y)
                    d = float(np.hypot(dir_dx, dir_dy))
                    if d > 1e-12:
                        min_head_gap = max(2.0 * float(shaft_length), 0.02 * d)
                        pull_frac = max(float(reciprocal_delta), 0.5 * (min_head_gap / d))
                    else:
                        pull_frac = float(reciprocal_delta)
                    offset_use = 0.5 - min(0.48, max(0.02, pull_frac))
                    offset_use = min(0.98, max(0.02, offset_use))
                arrow_position = self._get_arrow_position( (start_x, start_y, 0),
                                                           (end_x, end_y, 0),
                                                           offset=offset_use,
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
                    arrowcolor = arrow_color,
                    opacity    = arrow_opacity,
                )
            )

        # Convert batches into a single list of annotations
        annotations = sum(arrow_batches.values(), [])
        for slot, annotation in enumerate(annotations):
            annotation.update(templateitemname=f"alg_graphs:{self._layer_owner}:arrows_2d:{slot}", visible=True)
        return annotations
    # ----------------------------------------------------------------------
    def _create_3d_arrows(self ):
        """
        Creates 3D arrow traces using `_arrow_spec`, batching by color.

        Uses:
        - `show_arrows`: Toggles arrows on/off.
        - `offset_fraction`: Determines arrow placement along the edge.
        - `head_size`: Controls arrowhead (cone) size.
        - `arrow_opacity`: Controls cone opacity.
        Style, shaft length and arrow width apply only to 2D annotations.

        Returns:
            list: A list of Plotly cone traces for 3D arrows.
        """
        return self._tag_traces("arrows_3d", self._builder.create_3d_arrows())

    def _arrow_scene_normalization_factor_3d(self):
        if not bool(getattr(self, "normalize_3d_arrow_screen_size", True)):
            return 1.0
        if not bool(getattr(self, "_is_3d", False)):
            return 1.0

        base = float(getattr(self, "_arrow_scene_base_span", 0.0))
        if base <= 1e-12:
            bbox = getattr(self, "graph_bbox", {}) or {}
            base = float(np.linalg.norm([
                float(bbox.get("max_x", 0.0)) - float(bbox.get("min_x", 0.0)),
                float(bbox.get("max_y", 0.0)) - float(bbox.get("min_y", 0.0)),
                float(bbox.get("max_z", 0.0)) - float(bbox.get("min_z", 0.0)),
            ]))
            base = max(1e-9, base)

        current = float(self._arrow_scene_span_geometry_3d())

        ratio = max(1e-9, float(current) / float(base))
        # Use a damped response and a higher floor so modest geometry changes
        # (e.g., reciprocal separation) do not collapse arrow visibility.
        ratio = float(np.sqrt(ratio))
        return min(2.0, max(0.75, ratio))

    def _arrow_scene_span_geometry_3d(self):
        """Return deterministic 3D geometry span used for arrow normalization.

        Uses node bbox plus self-loop control points.
        Reciprocal-edge separation is intentionally excluded so arrow size
        remains invariant as reciprocal separation changes.
        """
        bbox = getattr(self, "graph_bbox", {}) or {}
        min_x = float(bbox.get("min_x", 0.0))
        max_x = float(bbox.get("max_x", 0.0))
        min_y = float(bbox.get("min_y", 0.0))
        max_y = float(bbox.get("max_y", 0.0))
        min_z = float(bbox.get("min_z", 0.0))
        max_z = float(bbox.get("max_z", 0.0))

        def _include_point(px, py, pz):
            nonlocal min_x, max_x, min_y, max_y, min_z, max_z
            min_x = min(min_x, float(px))
            max_x = max(max_x, float(px))
            min_y = min(min_y, float(py))
            max_y = max(max_y, float(py))
            min_z = min(min_z, float(pz))
            max_z = max(max_z, float(pz))

        for source, target in self.edge_list:
            if source == target:
                p0, p1, p2, p3 = self._self_loop_control_points_3d(source)
                _include_point(*p0)
                _include_point(*p1)
                _include_point(*p2)
                _include_point(*p3)

        return max(
            1e-9,
            float(np.linalg.norm([
                max_x - min_x,
                max_y - min_y,
                max_z - min_z,
            ])),
        )
    # ----------------------------------------------------------------------
    def create_figure(self, fig_size=None, **params):
        """
        Creates a Plotly figure with nodes, edges, and arrows.
        - integrates param settings
        - Uses precomputed edge and node coordinates for efficiency.
        - Skips traces if they are disabled (e.g., hiding nodes, edges or arrows).
        - Allows users to customize layout and 3D camera settings.

        Colors, sizes, widths and arrow options are prepared before replacing the
        figure. Invalid dimensions preserve the last valid figure; assignments
        themselves remain immediate. Existing panes require refresh_display().

        Args:
            fig_size (tuple, optional): Figure height and width in pixels.
            **params: Recognized renderer attributes applied before preparation.

        Returns:
            go.Figure: A Plotly figure containing the graph visualization.
        """
        self._require_open()
        go = self._plotly_go()
        with param.parameterized.discard_events(self):
            for key, value in params.items():
                if hasattr(self, key):
                    object.__setattr__(self, key, value)

        if fig_size is not None:
            self.fig_size=fig_size

        self._prepare_presentation()
        self.fig = go.Figure()

        edges = self._create_edge_traces()
        if edges:
            self.fig.add_traces( edges )
        nodes = self._create_node_traces()
        if nodes:
            self.fig.add_traces( nodes )

        if self.show_arrows and not (self.dense_graph_mode and self.dense_graph_hide_arrows):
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
        self._lock_3d_scene()
        config = self._plotly_config()
        if hasattr(self, "_plotly_pane") and self._plotly_pane is not None and config:
            self._plotly_pane.config.update(config)
        self._rebuild_trace_registry()
        return self.fig
    # ----------------------------------------------------------------------
    def _tag_traces(self, layer, traces):
        """Assign stable layer-slot IDs without consuming per-point customdata."""
        for slot, trace in enumerate(traces or []):
            trace.meta = {**(trace.meta or {}), "alg_graphs": {
                "owner": self._layer_owner, "layer": layer, "slot": slot}}
            trace.uid = f"alg_graphs-{self._layer_owner}-{layer}-{trace.type}-{slot}"
        return traces

    def _owns_trace(self, trace, layer):
        meta = trace.meta if isinstance(trace.meta, dict) else {}
        identity = meta.get("alg_graphs", {})
        return (isinstance(identity, dict) and identity.get("owner") == self._layer_owner
                and identity.get("layer") == layer)

    def _owns_arrow_annotation(self, annotation):
        return (annotation.templateitemname or "").startswith(
            f"alg_graphs:{self._layer_owner}:arrows_2d:")

    def _rebuild_trace_registry(self):
        self._trace_registry = {
            key: [i for i, trace in enumerate(self.fig.data) if self._owns_trace(trace, key)]
            for key in ("nodes", "edges", "signal_nodes", "signal_edges", "arrows_3d", "gui_signal")
        } if getattr(self, "fig", None) is not None else {}

    def _replace_traces_by_key(self, key, new_traces):
        if getattr(self, "fig", None) is None:
            return
        # Inspect current metadata: callers can reorder traces between updates.
        self.fig.data = [t for t in self.fig.data if not self._owns_trace(t, key)]
        if new_traces:
            self.fig.add_traces(new_traces)

    def _update_node_palette(self):
        """Patch only a verified native numeric marker palette; otherwise rebuild.

        This GUI-only route does not change the generic update contract. Resolve
        inputs first and reject pending style/geometry edits before mutating a trace.
        """
        self._require_open()
        if (self.fig is None or not self.show_nodes or self.show_node_labels
                or self.dense_graph_mode or self.node_text is not None
                or not isinstance(self.node_size, (int, float))):
            return False
        self._set_node_color()
        channel = self._color_channels["node_color"]
        traces = [t for t in self.fig.data if self._owns_trace(t, "nodes")]
        if channel.values.kind != "numeric" or len(traces) != 1:
            return False
        trace = traces[0]
        marker = trace.marker
        if (trace.type != ("scatter3d" if self._is_3d else "scatter") or trace.mode != "markers"
                or marker.symbol != self.node_symbol or marker.opacity != self.node_opacity
                or marker.line.width != self.node_line_width or marker.line.color != "black"
                or marker.showscale != self.node_showscale or marker.cauto is not False
                or (marker.cmin, marker.cmax) != channel.limits
                or marker.colorbar.title.text != self.node_colorbar_title
                or marker.colorbar.x != 1.02
                or trace.hovertemplate != "%{hovertext}<br>Value: %{marker.color}<extra></extra>"):
            return False
        expected = [(marker.color, channel.values.numeric),
                    (marker.size, np.full(len(self.node_list), self.node_size)),
                    (trace.customdata, np.arange(len(self.node_list))),
                    (trace.hovertext, [str(node) for node in self.node_list])]
        expected.extend((getattr(trace, axis), getattr(self, f"node_{axis}"))
                        for axis in ("xyz" if self._is_3d else "xy"))
        if not all(np.array_equal(a, b) for a, b in expected):
            return False
        marker.colorscale = channel.palette.stops
        return True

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

        textfont_key = None
        if isinstance(self.node_textfont, dict):
            textfont_key = tuple(sorted(self.node_textfont.items()))
        else:
            textfont_key = self.node_textfont

        cache_key = (
            self._cache_state.node_trace_cache_token,
            self._cache_state.position_token,
            self.show_nodes,
            self.show_node_labels,
            self.node_symbol,
            self.node_opacity,
            self.node_line_width,
            self.node_showscale,
            self.node_colorbar_title,
            self.node_textposition,
            textfont_key,
            id(self.node_text),
        )
        if cache_key == self._cache_state.node_trace_cache_key:
            return

        #  Generate new node traces
        node_traces = self._create_node_traces()

        #  Replace old node traces in-place when possible
        self._replace_traces_by_key("nodes", node_traces)
        self._cache_state.node_trace_cache_key = cache_key
        self._rebuild_trace_registry()
    # ----------------------------------------------------------------------
    @pn.depends(
        "edge_color", "edge_width", "show_edges", "show_arrows",
        "dense_graph_mode", "dense_graph_edge_stride", "dense_graph_hide_arrows",
        "separate_reciprocal_edges", "reciprocal_edge_curve_strength", "self_loop_scale"
    )
    def _update_edges_only(self):
        """
        Efficiently updates edge traces without re-rendering the entire figure.

        Triggers update when:
        - `edge_color` changes (updates edge colors).
        - `edge_width` changes (updates edge thickness).
        - `show_edges` changes (toggles edge visibility).

        Ensures:
        - Only owned edge traces are replaced; arrows are untouched.
        - If `show_edges` is False, owned edges are removed.
        - Callers select arrows explicitly when their visibility/style must follow.
        - Figure (`self.fig`) is modified in-place to avoid unnecessary re-creation.
        """
        if not hasattr(self, "fig") or self.fig is None:
            return  # No figure to update

        if self.show_edges and self.cache_edge_traces:
            cache_key = (
                self._cache_state.edge_trace_cache_token,
                self.edge_opacity,
                self._is_3d,
                self.dense_graph_mode,
                self.dense_graph_edge_stride,
                bool(self.separate_reciprocal_edges),
                round(float(self.reciprocal_edge_curve_strength), 6),
                round(float(self.self_loop_scale), 6),
            )
            if cache_key == self._edge_traces_cache_key and any(
                self._owns_trace(t, "edges") for t in self.fig.data
            ):
                return

        # Generate new edge traces
        if self.show_edges:
            edge_traces = self._create_edge_traces()
            if self.cache_edge_traces:
                self._edge_traces_cache_key = (
                    self._cache_state.edge_trace_cache_token,
                    self.edge_opacity,
                    self._is_3d,
                    self.dense_graph_mode,
                    self.dense_graph_edge_stride,
                    bool(self.separate_reciprocal_edges),
                    round(float(self.reciprocal_edge_curve_strength), 6),
                    round(float(self.self_loop_scale), 6),
                )

        # Remove old edge traces
        self._replace_traces_by_key("edges", [])

        # If edges are disabled, return early (prevents re-adding edges)
        if not self.show_edges:
            self._rebuild_trace_registry()
            return

        # Add updated edge traces to the figure
        if edge_traces:
            self.fig.add_traces(edge_traces)
        self._rebuild_trace_registry()

    # ----------------------------------------------------------------------
    @pn.depends(
        "arrow_params", "show_arrows", "edge_color", "arrow_scale_factor",
        "separate_reciprocal_edges", "reciprocal_edge_curve_strength", "self_loop_scale"
    )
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
        if self.dense_graph_mode and self.dense_graph_hide_arrows:
            arrow_traces = None
            arrow_annotations = None
        elif self.show_edges and self.show_arrows:
            if self._is_3d:
                arrow_traces      = self._create_3d_arrows()
            else:
                arrow_annotations = self._create_2d_arrows()
        else:
            arrow_traces      = None
            arrow_annotations = None

        self.fig.data = [trace for trace in self.fig.data if not self._owns_trace(trace, "arrows_3d")]

        if hasattr(self.fig.layout, "annotations") and self.fig.layout.annotations:
            self.fig.layout.annotations = [
                annotation for annotation in self.fig.layout.annotations
                if not self._owns_arrow_annotation(annotation)
            ]
            if not self.fig.layout.annotations:
                self.fig.layout.annotations = None  # Remove annotations if empty

        #  If arrows are disabled, return early
        if not self.show_arrows:
            self._rebuild_trace_registry()
            return

        if self._is_3d:
            if arrow_traces:
                self.fig.add_traces(arrow_traces)
        else:
            if arrow_annotations:
                self.fig.layout.annotations = list(self.fig.layout.annotations or []) + arrow_annotations
        self._lock_3d_scene()
        self._rebuild_trace_registry()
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
        if self.dense_graph_mode and self.dense_graph_hide_signal:
            self._cache_state.signal_trace_cache_key = None
            # Remove any existing signal traces and exit
            self._replace_traces_by_key(
                "signal_nodes",
                []
            )
            self._replace_traces_by_key(
                "signal_edges",
                []
            )
            self._rebuild_trace_registry()
            return

        cache_key = (
            self._cache_state.signal_trace_cache_token,
            self._cache_state.position_token,
            self.show_signal,
            self.fixed_signal_node_size,
            self.fixed_signal_edge_width,
            self.signal_node_scalefactor,
            self.signal_edge_scalefactor,
            self.signal_height_scalefactor,
            self.signal_max_value,
            self.node_opacity,
            self.signal_showscale,
            self.signal_colorbar_title,
            id(self.signal_values),
        )
        if cache_key == self._cache_state.signal_trace_cache_key:
            return

        # Hidden signals remove their old layers without referencing stale data.
        signal_traces = []
        if self.show_signal:
            signal_traces = self._create_signal_traces()

        # Remove old signal traces
        self._replace_traces_by_key(
            "signal_nodes",
            []
        )
        self._replace_traces_by_key(
            "signal_edges",
            []
        )

        # Add updated signal traces to the figure
        if signal_traces and self.show_signal:
            self.fig.add_traces(signal_traces)
        self._cache_state.signal_trace_cache_key = cache_key
        self._rebuild_trace_registry()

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
    @contextmanager
    def transaction(self, *, refresh=False):
        """Coalesce explicit update requests and refresh once at the outer exit.

        Parameter assignments still take effect immediately; call ``update`` to
        mark affected layers. An exception discards requests from that context,
        but does not roll back parameter assignments. This is a synchronous,
        per-instance batching boundary, not a cross-thread transaction.
        """
        self._require_open()
        previous = None if self._pending_update is None else dict(self._pending_update)
        self._update_depth += 1
        try:
            yield self
        except BaseException:
            if not self.closed:
                self._pending_update = previous
            raise
        else:
            if refresh and self._pending_update is not None:
                self._pending_update["refresh"] = True
        finally:
            self._update_depth -= 1
        if not self.closed and self._update_depth == 0 and self._pending_update is not None:
            pending, self._pending_update = self._pending_update, None
            self._apply_update(**pending)

    def update(self, nodes=True, edges=True, arrows=True, signal=True, refresh=False):
        """Update selected layers now, or merge their flags inside a transaction.

        Within a transaction the return value is the current figure (possibly
        None before first construction); changes appear at the outer exit.
        ``refresh=True`` explicitly refreshes the cached pane once after updates.
        """
        self._require_open()
        requested = dict(nodes=bool(nodes), edges=bool(edges), arrows=bool(arrows),
                         signal=bool(signal), refresh=bool(refresh))
        if self._update_depth:
            if self._pending_update is None:
                self._pending_update = requested
            else:
                for key, value in requested.items():
                    self._pending_update[key] |= value
            return getattr(self, "fig", None)
        return self._apply_update(**requested)

    def _apply_update(self, nodes=True, edges=True, arrows=True, signal=True, refresh=False):
        if signal and self.signal_values is not None:
            self._set_signal_node_color()
            self._set_signal_edge_color()
        if not hasattr(self, "fig") or self.fig is None:
            # Construction prepares every base layer once; avoid duplicate callable work.
            self.create_figure()
        else:
            self._prepare_presentation(nodes=nodes, edges=edges, arrows=arrows)
        if edges:
            self._update_edges_only()
        if nodes:
            self._update_nodes_only()
        if arrows:
            self._update_arrows_only()
        if signal:
            self._update_signal_only()
        self._lock_3d_scene()
        if refresh:
            self.refresh_display()
        return self.fig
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
        self._require_open()
        if not hasattr(self, "fig") or self.fig is None:
            self.create_figure()

        config = self._plotly_config()

        if not hasattr(self, "_plotly_pane") or self._plotly_pane is None:
            self._plotly_pane = CameraPreservingPlotly(self.fig, config=config)
            self._plotly_pane._mounts = _Mounts(self)
        else:
            if self._plotly_pane.object is self.fig:
                self._plotly_pane.param.trigger("object")
            else:
                self._plotly_pane.object = self.fig
            if self.closed:
                return None
            if config:
                self._plotly_pane.config.update(config)
        return self._plotly_pane if return_pane else None
    # ----------------------------------------------------------------------
    def _plotly_config(self):
        config = {}
        buttons_to_remove = []
        if not self.enable_lasso_select:
            buttons_to_remove.append("lasso2d")
        if not self.enable_box_select:
            buttons_to_remove.append("select2d")
        if buttons_to_remove:
            config["modeBarButtonsToRemove"] = buttons_to_remove
            if "dragmode" not in self.fig.layout:
                self.fig.update_layout(dragmode="pan")
        else:
            config["modeBarButtonsToRemove"] = []
        if isinstance(self.plotly_config, dict):
            config.update(self.plotly_config)
        return config
    # ----------------------------------------------------------------------
    def _lock_3d_scene(self):
        if not self._is_3d or not hasattr(self, "fig") or self.fig is None:
            return
        if not self.lock_scene_on_update:
            return
        bbox = dict(self.graph_bbox)
        xs = [float(bbox["min_x"]), float(bbox["max_x"])]
        ys = [float(bbox["min_y"]), float(bbox["max_y"])]
        zs = [float(bbox["min_z"]), float(bbox["max_z"])]
        # GUI signal bars cache their base/tip bounds during geometry preparation.
        signal_bounds = self._presentation_overrides.get("_signal_bounds", {})
        for axis, coordinates in zip("xyz", (xs, ys, zs)):
            coordinates.extend(signal_bounds.get(axis, ()))
        if (self.show_signal and self.signal_values is not None
                and not (self.dense_graph_mode and self.dense_graph_hide_signal)):
            heights = self.signal_height_scalefactor * (self.signal_values / self.signal_max_value)
            zs.extend((self.node_z + heights).tolist())
        # Expand locked ranges to include self-loop geometry.
        try:
            loop_nodes = [u for (u, v) in self.edge_list if u == v]
        except Exception:
            loop_nodes = []
        if loop_nodes:
            for node in set(loop_nodes):
                try:
                    for p in self._self_loop_control_points_3d(node):
                        xs.append(float(p[0]))
                        ys.append(float(p[1]))
                        zs.append(float(p[2]))
                except Exception:
                    pass
        bbox["min_x"], bbox["max_x"] = min(xs), max(xs)
        bbox["min_y"], bbox["max_y"] = min(ys), max(ys)
        bbox["min_z"], bbox["max_z"] = min(zs), max(zs)

        # Ensure non-degenerate ranges and add small padding to avoid clipping.
        def _pad_range(lo, hi):
            lo = float(lo); hi = float(hi)
            span = hi - lo
            if span <= 1e-9:
                pad = 0.5 if abs(lo) < 1e-9 else 0.05 * abs(lo)
                return [lo - pad, hi + pad]
            pad = 0.04 * span
            return [lo - pad, hi + pad]

        self.fig.update_layout(
            uirevision="lock",
            scene=dict(
                xaxis=dict(range=_pad_range(bbox["min_x"], bbox["max_x"])),
                yaxis=dict(range=_pad_range(bbox["min_y"], bbox["max_y"])),
                zaxis=dict(range=_pad_range(bbox["min_z"], bbox["max_z"])),
                aspectmode="data",
            ),
        )
    # ----------------------------------------------------------------------
    def __panel__(self):
        return self.view()
    # ----------------------------------------------------------------------
    def debug(self):
        print( "LAYOUT ==============================================================")
        print( self.fig.layout)
        print( "DATA =================================================================")
        print( self.fig.data)

    @property
    def closed(self):
        """Whether this renderer has been permanently disposed."""
        return self._closed

    def _require_open(self):
        if self.closed:
            raise RuntimeError("GraphVisualization is closed")

    def close(self):
        """Dispose owned panes/buffers without mutating caller data. Idempotent."""
        if self.closed:
            return
        self._closed = True
        self._pending_update = None
        pane = getattr(self, "_plotly_pane", None)
        if pane is not None:
            pane.close()
        self._plotly_pane = None
        self.fig = None
        if self._builder is not None:
            self._builder.viz = None
        for name in ("_builder", "_data_cache", "_cache_state", "_G", "pos", "signal_values"):
            setattr(self, name, None)
        for name in ("_presentation_overrides", "_color_inputs", "_color_channels", "_color_scales", "_category_indices",
                     "_trace_registry", "node_index", "edge_index", "graph_bbox"):
            setattr(self, name, {})
        self.node_list, self.edge_list = [], []
        for name, value in list(vars(self).items()):
            if isinstance(value, np.ndarray) or name.endswith(("_cache", "_cache_key", "_array")):
                setattr(self, name, None)
        with param.parameterized.discard_events(self):
            for name in ("node_color", "edge_color", "node_size", "edge_width", "node_text",
                         "node_textfont", "signal_node_color", "signal_edge_color", "arrow_params", "plotly_config"):
                setattr(self, name, type(self).param[name].default)
