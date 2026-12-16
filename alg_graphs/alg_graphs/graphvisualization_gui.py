from contextlib import contextmanager
import math
import time
import json
import os
import io
import numpy as np
import networkx as nx
import panel as pn
import param
from bokeh.model import Model as BkModel
from bokeh.models import Slider as BkSlider, TextInput as BkTextInput
from matplotlib.colors import to_hex
try:
    import plotly.graph_objects as go
except Exception:  # pragma: no cover
    go = None

from .lifecycle import _LifecycleRow, cleanup_components, detach_param_pane, parameter_watchers, unwatch_all
from .subscriptions import _OwnedBokeh, _Subscriptions
from .camera_pane import CameraPreservingPlotly
from .viewer_settings import export_color_settings, validate_color_settings
from .graphvisualization import GraphVisualization
from .assign_colors_and_sizes import compute_edge_width


def _nx_planar_layout(G):
    try:
        return nx.planar_layout(G)
    except nx.NetworkXException:
        return nx.random_layout(G)


def _graph_signal(s, x, y, z=None, line_color='red', marker_color='red',
                  colorscale='Viridis', colorbar=dict(title='Signal'),
                  width=2, size=8, hover_text=None):
    if go is None:
        raise ImportError("Plotly is required for GraphVisualizationGUI signal bars.")

    if z is None:
        return [
            go.Scatter(
                x=x, y=y, mode='lines+markers',
                line=dict(color=line_color, width=width),
                marker=dict(color=marker_color, size=size, colorscale=colorscale, colorbar=colorbar),
                hoverinfo='text',
                text=hover_text if hover_text is not None else [f'{v:.3g}' for v in s],
                name='Signal Bars'
            )
        ]

    return [
        go.Scatter3d(
            x=x, y=y, z=z, mode='lines+markers',
            line=dict(color=line_color, width=width),
            marker=dict(color=marker_color, size=size, colorscale=colorscale, colorbar=colorbar),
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


def _canonical_cmap_name(name):
    text = str(name)
    aliases = {
        "blues_r": "Blues_r",
        "greens_r": "Greens_r",
        "reds_r": "Reds_r",
        "greys_r": "Greys_r",
    }
    return aliases.get(text.lower(), text)


class GraphVisualizationGUI(pn.viewable.Viewer):
    _slider_bar_color = "#7CB342"
    _settings_css_installed = False

    # Exposed renderer controls declare dependencies; the existing GUI owner publishes.
    _RENDERER_CONTROL_LAYERS = {
        "dense_graph_mode": ("full",),
        "dense_graph_edge_stride": ("edges", "arrows"),
        "dense_graph_hide_node_labels": ("nodes",),
        "dense_graph_hide_arrows": ("arrows",),
        "dense_graph_hide_signal": ("full",),
        "dense_graph_reduce_node_size": ("nodes",),
        "dense_graph_node_size": ("nodes",),
        "show_signal": ("full",),
        "fixed_signal_node_size": ("signal",),
        "fixed_signal_edge_width": ("signal",),
        "signal_node_color": ("signal",),
        "signal_edge_color": ("signal",),
        "signal_node_scalefactor": ("signal",),
        "signal_edge_scalefactor": ("signal",),
        "signal_height_scalefactor": ("signal",),
    }

    reset_layout = param.Event(False, doc='Reset layout to the initial or custom layout.')

    layout = param.Selector(objects=[
        nx.spring_layout, nx.spectral_layout, _nx_planar_layout,
        nx.circular_layout, nx.kamada_kawai_layout, nx.random_layout,
        nx.shell_layout, nx.fruchterman_reingold_layout, nx.spiral_layout, nx.arf_layout
    ], default=nx.spring_layout, doc='NetworkX layout function used to compute positions.')

    height = param.Number(600, bounds=(100, None), softbounds=(100, 2000),
                          doc='Plot display height in pixels.')
    width = param.Number(400, bounds=(100, None), softbounds=(100, 2000),
                         doc='Plot display width in pixels.')
    force_3d = param.Boolean(default=False,
                             doc='Force 3D view by adding z=0 to node positions; disable for true 2D.')

    allow_signal = param.Boolean(False, doc='Enable signal visualization controls.')
    signal_target = param.Selector(objects=['node', 'edge'], default='node',
                                   doc='Attach signal values to nodes or edges.')
    node_signal_enable = param.Boolean(True, doc='Enable node-signal rendering.')
    node_signal_colorize = param.Boolean(True, doc='Colorize nodes by node signal.')
    node_signal_vertical_bars = param.Boolean(False, doc='Show vertical bars for node signals.')
    node_signal_height = param.Boolean(False, doc='Offset nodes by normalized signal along y (2D) or z (3D).')
    edge_signal_enable = param.Boolean(False, doc='Enable edge-signal rendering.')
    edge_signal_colorize = param.Boolean(True, doc='Colorize edges by edge signal.')
    edge_signal_width = param.Boolean(False, doc='Set edge width proportional to edge signal.')
    edge_signal_width_scale = param.Number(1.0, bounds=(0, None), softbounds=(0, 20),
                                           doc='Scale factor for edge-signal width mapping.')
    node_signal_cmap = param.Selector(objects=['viridis', 'hot', 'peach', 'reds_r', 'greys_r', 'blues_r',
                                               'greens_r', 'earth'], default='viridis',
                                      doc='Colormap for node-signal visualization.')
    edge_signal_cmap = param.Selector(objects=['viridis', 'hot', 'peach', 'reds_r', 'greys_r', 'blues_r',
                                               'greens_r', 'earth'], default='viridis',
                                      doc='Colormap for edge-signal visualization.')
    node_signal_height_scale = param.Number(1.0, bounds=(0, None), softbounds=(0, 20),
                                            doc='Maximum absolute node-signal displacement in layout units.')
    signal_display_option = param.Selector(objects=['colorize_node', 'show_vertical_bars'],
                                           default='colorize_node',
                                           label='Node signal display preset',
                                           doc='Node preset: colorization or bars; specific controls can combine them.')
    signal_cmap = param.Selector(objects=['viridis', 'hot', 'peach', 'reds_r', 'greys_r', 'blues_r',
                                           'greens_r', 'earth'], default='viridis',
                                 label='Node signal palette preset',
                                 doc='Apply this palette to node signals; edge palettes stay independent.')
    signal_marker_size = param.Number(3.5, bounds=(0, None), softbounds=(0, 30),
                                      doc='Marker size for signal visualization.')
    signal_bar_width = param.Number(2, bounds=(0, None), softbounds=(0, 20),
                                    doc='Bar/line width for signal visualization.')

    SAVE = param.Event(False, doc='Save the current camera view (from Plotly).')
    RESTORE = param.Event(False, doc='Restore the saved camera view (to Plotly).')
    camera_r = param.Number(2, bounds=(0, None), softbounds=(0, 20),
                            doc='Camera radius for 3D view.')
    camera_azimuth = param.Number(30.0, bounds=(-360, 360),
                                  doc='Camera azimuth angle (degrees).')
    camera_elevation = param.Number(30.0, bounds=(-90, 90),
                                    doc='Camera elevation angle (degrees).')
    # Debug params intentionally removed from UI for normal use.
    # To re-enable quickly, restore these as param fields and add them back to the Camera tab.
    # camera_debug = param.String(default="", doc='Camera debug info (saved values).')
    # relayout_debug = param.String(default="", doc='Relayout debug info.')
    # trace_debug = param.String(default="", doc='Detailed trace log (last N events).')
    # debug_log_path = param.String(default="", doc='Path to camera debug log file in /tmp.')
    # debug_log_enabled = param.Boolean(default=True, doc='Write camera debug traces to debug_log_path.')
    trigger_update = param.Integer(default=0, precedence=-1,
                                   doc='Internal trigger for re-rendering.')
    display_border = param.Boolean(default=True, doc='Draw a border around the plot display.')
    display_border_color = param.String(default='#777777', doc='Border color for the plot display.')
    display_border_width = param.Number(default=1, bounds=(0, None), doc='Border width in pixels.')
    hide_problematic_camera_modebar_buttons = param.Boolean(
        default=True,
        doc='Hide Plotly zoom/pan/rotation modebar buttons that desync GUI camera sliders.'
    )

    def __init__(self, G, pos=None, signal=None, signal_bounds=None, **params):
        self._closed = False
        super().__init__(**params)
        self._dependency_watchers = parameter_watchers(self)
        try:
            pn.extension(notifications=True)
        except Exception:
            pass
        pn.config.throttled = True
        self.G = G
        self.pos = self._coerce_pos_dimension(pos)
        self.custom_pos = self._coerce_pos_dimension(pos) if pos is not None else None
        self._initial_pos = self._coerce_pos_dimension(pos) if pos is not None else None
        if pos is None:
            self._change_layout()
        self.signal = signal
        self.signal_bounds = signal_bounds
        self._pane = None
        self._gui_update_depth = 0
        self._gui_pending = set()
        self._gui_updating = False
        self._gui_camera_revision = 0
        self._view_layout = None
        self._rendering = False
        self._ignore_relayout = False
        self._ignore_relayout_until = 0.0
        self._ignore_foreign_camera_relayout_until = 0.0
        self._suppress_camera_slider_events = False
        self._pending_render = False
        self._trace_lines = []
        self._trace_max_lines = 40
        self._last_render_trigger = None
        self._camera_bridge_cb = None
        self._vis_watchers = []
        self._subscriptions = _Subscriptions(self)
        self._pane_subscriptions = _Subscriptions(self)
        self._watchers_installed = False
        self._help_message_pane = None
        self._syncing_show_arrows_widgets = False
        self._syncing_node_symbol_widget = False
        self._loading_settings = False
        self._inhibit_render = False
        self._suppress_widget_callbacks = False
        self._normalizing_signal_controls = False
        self._arrow_scale_default_2d = 1.0
        self._arrow_scale_default_3d = 1.0
        self.camera_debug = ""
        self.relayout_debug = ""
        self.trace_debug = ""
        self.debug_log_path = "/tmp/gv_gui_debug.jsonl"
        self.debug_log_enabled = False
        # Trace logging is intentionally disabled in normal operation.
        # To re-enable for debugging, set `debug_log_enabled = True`
        # and call `_init_debug_log()`.

        self._rendering = False
        self._init_visualization()
        self._normalize_signal_controls(set(params))
        self._build_gui()
        self._install_watchers()
        self._last_size = (int(self.height), int(self.width))
        self._render()

    def _init_visualization(self):
        self._apply_camera_params()
        if not hasattr(self, '_saved_camera_params'):
            self._saved_camera_params = dict(self.camera_params)
        self.vis = GraphVisualization(
            self.G,
            pos=self.pos,
            fig_size=(self.height, self.width),
        )
        self._prewarm_3d()

    def _prewarm_3d(self):
        try:
            if go is None:
                return
            fig = go.Figure()
            fig.add_trace(go.Scatter3d(
                x=[0.0], y=[0.0], z=[0.0],
                mode="markers",
                marker=dict(size=1, opacity=0.0),
                showlegend=False,
                hoverinfo="skip",
                name="__prewarm__"
            ))
            fig.update_layout(
                scene=dict(
                    xaxis=dict(visible=False),
                    yaxis=dict(visible=False),
                    zaxis=dict(visible=False)
                ),
                margin=dict(l=0, r=0, t=0, b=0),
                height=10,
                width=10,
            )
            self._prewarm_pane = pn.pane.Plotly(fig, height=1, width=1, sizing_mode="fixed", visible=False, link_figure=False)
        except Exception:
            self._prewarm_pane = None

    def _build_gui(self):
        if not GraphVisualizationGUI._settings_css_installed:
            try:
                pn.config.raw_css.append("""
                .gv-settings-load,
                .gv-settings-load *,
                .gv-settings-save,
                .gv-settings-save * {
                  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif !important;
                  font-size: 13px !important;
                  font-weight: 400 !important;
                  line-height: 1.2 !important;
                }
                .gv-settings-load input[type="file"]::file-selector-button {
                  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif !important;
                  font-size: 13px !important;
                  background: #f0f0f0;
                  border: 1px solid #c0c0c0;
                  border-radius: 4px;
                  padding: 4px 10px;
                }
                /* WebKit fallback: replace native Choose File caption with custom text */
                .gv-settings-load input[type="file"]::-webkit-file-upload-button {
                  visibility: hidden;
                }
                .gv-settings-load input[type="file"]::before {
                  content: "Load setting";
                  display: inline-block;
                  background: #f0f0f0;
                  color: #222222;
                  border: 1px solid #c0c0c0;
                  border-radius: 4px;
                  padding: 4px 10px;
                  font-size: 13px !important;
                  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif !important;
                  font-weight: 400 !important;
                  line-height: 1.2;
                  white-space: nowrap;
                  vertical-align: middle;
                  cursor: pointer;
                }
                .gv-settings-load input[type="file"] {
                  font-size: 13px !important;
                  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif !important;
                  font-weight: 400 !important;
                }
                .gv-settings-save.bk-btn {
                  background: #f0f0f0;
                  color: #222222;
                  border: 1px solid #000000 !important;
                  border-radius: 0 !important;
                  padding: 4px 10px;
                  font-size: 13px !important;
                  font-family: "Helvetica Neue", Helvetica, Arial, sans-serif !important;
                  font-weight: 400 !important;
                }
                """)
            except Exception:
                pass
            GraphVisualizationGUI._settings_css_installed = True

        slider_widgets = {
            'signal_marker_size': {'throttled': True, 'bar_color': self._slider_bar_color},
            'signal_bar_width': {'throttled': True, 'bar_color': self._slider_bar_color},
        }

        self._height_widget = BkSlider(title='Height', start=100, end=2000, value=int(self.height), step=1, bar_color=self._slider_bar_color)
        self._width_widget = BkSlider(title='Width', start=100, end=2000, value=int(self.width), step=1, bar_color=self._slider_bar_color)
        self._camera_r_widget = pn.widgets.FloatSlider(name='Camera r', start=0, end=20, value=float(self.camera_r), step=0.1, bar_color=self._slider_bar_color)
        self._camera_az_widget = pn.widgets.FloatSlider(name='Camera azimuth', start=-360, end=360, value=float(self.camera_azimuth), step=1.0, bar_color=self._slider_bar_color)
        self._camera_el_widget = pn.widgets.FloatSlider(name='Camera elevation', start=-90, end=90, value=float(self.camera_elevation), step=1.0, bar_color=self._slider_bar_color)
        self._camera_bridge = pn.widgets.TextInput(name="camera_bridge", value="", visible=False)
        self._height_pane = _OwnedBokeh(self._height_widget)
        self._width_pane = _OwnedBokeh(self._width_widget)
        self._camera_r_pane = self._camera_r_widget
        self._camera_az_pane = self._camera_az_widget
        self._camera_el_pane = self._camera_el_widget
        self._force3d_button = pn.widgets.Button(name="Switch to 3D", button_type="primary")
        self._camera_force3d_button = pn.widgets.Button(name="Switch to 3D", button_type="primary")
        self._settings_load_widget = pn.widgets.FileInput(
            name="",
            accept=".json",
            width=120,
            height=30,
            css_classes=["gv-settings-load"],
        )
        self._settings_download_widget = pn.widgets.FileDownload(
            callback=self._settings_download_callback,
            filename="graphvisualization_gui_settings.json",
            label="Save Setting",
            button_type="default",
            auto=True,
            embed=False,
            width=120,
            css_classes=["gv-settings-save"],
        )
        self._camera_note = pn.pane.Markdown("**Camera controls are available in 3D mode only.**")
        self._tab_general = pn.Column(
            pn.Param(self, parameters=['reset_layout', 'layout'], show_name=False),
            self._force3d_button,
            pn.Row(self._settings_load_widget, self._settings_download_widget),
            self._height_pane,
            self._width_pane
        )
        self._help_message_pane = pn.pane.Markdown(
            "",
            visible=False,
            styles={
                "border": "1px solid #C7C7C7",
                "background": "#F8F8F8",
                "padding": "6px 8px",
                "border-radius": "4px",
            },
            margin=(4, 8, 0, 8),
        )
        self._tab_signal = pn.Column(
            pn.Param(self, parameters=['allow_signal', 'signal_display_option', 'signal_cmap',
                                  'signal_marker_size', 'signal_bar_width'],
                    show_name=False, widgets=slider_widgets)
        )
        self._tab_signal_node = pn.Param(
            self,
            parameters=[
                'node_signal_enable', 'node_signal_colorize', 'node_signal_vertical_bars',
                'node_signal_height', 'node_signal_height_scale', 'node_signal_cmap',
                'signal_marker_size', 'signal_bar_width'
            ],
            show_name=False,
            widgets=slider_widgets,
        )
        self._tab_signal_edge = pn.Param(
            self,
            parameters=[
                'edge_signal_enable', 'edge_signal_colorize', 'edge_signal_width',
                'edge_signal_width_scale', 'edge_signal_cmap'
            ],
            show_name=False,
            widgets=slider_widgets,
        )
        self._tab_signal.append(pn.Spacer(height=8))
        self._tab_signal.append(self._tab_signal_node)
        self._tab_signal.append(pn.Spacer(height=8))
        self._tab_signal.append(self._tab_signal_edge)
        self._save_btn = pn.widgets.Button(name="SAVE", button_type="primary")
        self._save_btn_default_name = self._save_btn.name
        self._save_btn_default_type = self._save_btn.button_type
        self._restore_btn = pn.widgets.Button(name="RESTORE", button_type="default")
        self._tab_camera = pn.Column(
            self._camera_note,
            pn.Row(
                self._camera_force3d_button,
                pn.Spacer(width=24),
                pn.Row(self._save_btn, self._restore_btn, margin=0, styles={"gap": "2px"}),
            ),
            self._camera_r_pane,
            self._camera_az_pane,
            self._camera_el_pane,
            self._camera_bridge,
        )

        # GraphVisualization parameter tabs (full parity)
        gv = None
        try:
            gv = self.vis
        except Exception:
            gv = None

        self.tab_styling = None
        self.tab_nodes = None
        self.tab_edges = None
        self.tab_arrows = None
        self.tab_signal_vis = None
        self.tab_dense = None
        self.tab_display = None

        if gv is not None:
            gv_widgets = {
                'edge_width': {'throttled': True},
                'signal_node_scalefactor': {'throttled': True},
                'signal_edge_scalefactor': {'throttled': True},
                'signal_height_scalefactor': {'throttled': True},
                'dense_graph_edge_stride': {'throttled': True},
                'dense_graph_node_size': {'throttled': True},
            }

            has_reciprocal = self._has_reciprocal_edges_in_graph()
            show_arrows_default = bool(getattr(gv, "show_arrows", False))
            self._reciprocal_edge_curve_strength_widget = pn.widgets.FloatInput(
                name="Reciprocal separation",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "reciprocal_edge_curve_strength", 0.12), 0.12)), 2),
                format="0.00",
                width=105,
                disabled=(not has_reciprocal),
            )
            self._self_loop_scale_widget = pn.widgets.FloatInput(
                name="Loop scale",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "self_loop_scale", 1.0), 1.0)), 2),
                format="0.00",
                width=90,
            )
            try:
                gv.separate_reciprocal_edges = bool(
                    has_reciprocal and float(self._as_float(getattr(gv, "reciprocal_edge_curve_strength", 0.0), 0.0)) > 0.0
                )
            except Exception:
                pass

            node_color_default = self._node_color_to_hex(getattr(gv, "node_color", "rgb(173,216,230)"))
            node_cmap_default = str(getattr(gv, "node_cmap", "Plasma"))
            self._node_cmap_options = [
                "viridis", "hot", "peach", "reds_r", "greys_r", "blues_r",
                "greens_r", "earth"
            ]
            if node_cmap_default not in self._node_cmap_options:
                self._node_cmap_options.append(node_cmap_default)
            self._node_cmap_options = sorted(set(self._node_cmap_options), key=str.lower)
            self._node_color_widget = pn.widgets.ColorPicker(name="Node color", value=node_color_default, width=80)
            self._node_cmap_widget = pn.widgets.Select(
                name="Node cmap",
                options=self._node_cmap_options,
                value=node_cmap_default,
                width=110,
            )
            self._node_show_widget = pn.widgets.Checkbox(name="Show nodes", value=bool(getattr(gv, "show_nodes", True)))
            self._node_show_labels_widget = pn.widgets.Checkbox(name="Show labels", value=bool(getattr(gv, "show_node_labels", True)))
            self._node_size_widget = pn.widgets.FloatInput(
                name="Node size",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "node_size", 15.0), 15.0)), 2),
                format="0.00",
                width=78,
            )
            self._node_opacity_widget = pn.widgets.FloatInput(
                name="Opacity",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "node_opacity", 1.0), 1.0)), 2),
                format="0.00",
                width=78,
            )
            self._node_line_width_widget = pn.widgets.FloatInput(
                name="Outline width",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "node_line_width", 1.0), 1.0)), 2),
                format="0.00",
                width=78,
            )
            node_symbol_default = str(getattr(gv, "node_symbol", "circle"))
            self._node_symbol_options_2d = [
                "circle", "circle-open", "square", "square-open", "diamond", "diamond-open",
                "cross", "x", "triangle-up", "triangle-down", "triangle-left", "triangle-right",
                "star", "hexagon", "hexagon2",
            ]
            self._node_symbol_options_3d = [
                "circle", "circle-open", "square", "square-open", "diamond", "diamond-open",
                "cross", "x",
            ]
            if node_symbol_default not in self._node_symbol_options_2d:
                self._node_symbol_options_2d.append(node_symbol_default)
            self._node_symbol_options_2d = sorted(set(self._node_symbol_options_2d), key=str.lower)
            self._node_symbol_options_3d = sorted(set(self._node_symbol_options_3d), key=str.lower)
            symbol_options = self._node_symbol_options_3d if self._is_3d_pos(self.pos) else self._node_symbol_options_2d
            if node_symbol_default not in symbol_options:
                node_symbol_default = "circle"
            self._node_symbol_widget = pn.widgets.Select(
                name="Node symbol",
                options=symbol_options,
                value=node_symbol_default,
                width=140,
            )
            self._node_visibility_row = pn.Row(
                self._node_show_widget,
                self._node_show_labels_widget,
                pn.Spacer(sizing_mode="stretch_width"),
                sizing_mode="stretch_width",
            )
            self._node_size_style_row = pn.Row(
                self._node_size_widget,
                self._node_line_width_widget,
                self._node_opacity_widget,
                sizing_mode="stretch_width",
            )
            node_textposition_default = str(getattr(gv, "node_textposition", "middle center"))
            self._node_textposition_options = [
                "top left", "top center", "top right",
                "middle left", "middle center", "middle right",
                "bottom left", "bottom center", "bottom right",
            ]
            if node_textposition_default not in self._node_textposition_options:
                self._node_textposition_options.append(node_textposition_default)
            self._node_textposition_options = sorted(set(self._node_textposition_options), key=str.lower)
            self._node_textposition_widget = pn.widgets.Select(
                name="Node text position",
                options=self._node_textposition_options,
                value=node_textposition_default,
                width=140,
            )
            self._node_symbol_textposition_row = pn.Row(
                self._node_symbol_widget,
                self._node_textposition_widget,
                sizing_mode="stretch_width",
            )
            textfont_default = getattr(gv, "node_textfont", {})
            if not isinstance(textfont_default, dict):
                textfont_default = {}
            self._node_textfont_color_widget = pn.widgets.ColorPicker(
                name="Text color",
                value=self._node_color_to_hex(textfont_default.get("color", "black")),
                width=80,
            )
            self._node_color_row = pn.Row(
                self._node_color_widget,
                self._node_textfont_color_widget,
                self._node_cmap_widget,
                margin=(0, 0, 0, 0),
            )
            self._node_textfont_size_widget = pn.widgets.FloatInput(
                name="Text size",
                step=0.01,
                value=max(1.0, round(float(self._as_float(textfont_default.get("size", 14.0), 14.0)), 2)),
                format="0.00",
                width=95,
            )
            self._node_textfont_family_options = [
                "Arial",
                "Helvetica",
                "Times New Roman",
                "Calibri",
                "Verdana",
                # Broad symbol coverage on common desktop systems.
                "Segoe UI Symbol",
            ]
            family_default = str(textfont_default.get("family", "Helvetica"))
            if family_default not in self._node_textfont_family_options:
                self._node_textfont_family_options = sorted(
                    set(self._node_textfont_family_options + [family_default]), key=str.lower
                )
            self._node_textfont_family_select_widget = pn.widgets.Select(
                name="Font family",
                options=self._node_textfont_family_options,
                value=family_default if family_default in self._node_textfont_family_options else self._node_textfont_family_options[0],
                width=165,
            )
            self._node_textfont_row = pn.Row(
                self._node_textfont_size_widget,
                self._node_textfont_family_select_widget,
                sizing_mode="stretch_width",
            )

            self.tab_nodes = pn.Column(
                self._node_visibility_row,
                self._node_color_row,
                self._node_symbol_textposition_row,
                self._node_size_style_row,
                self._node_textfont_row,
            )
            self._sync_node_symbol_ui_state()

            edge_color_default = self._node_color_to_hex(getattr(gv, "edge_color", "rgb(169,169,169)"))
            edge_cmap_default = str(getattr(gv, "edge_cmap", "Viridis"))
            self._edge_cmap_options = [
                "viridis", "hot", "peach", "reds_r", "greys_r", "blues_r",
                "greens_r", "earth"
            ]
            if edge_cmap_default not in self._edge_cmap_options:
                self._edge_cmap_options.append(edge_cmap_default)
            self._edge_cmap_options = sorted(set(self._edge_cmap_options), key=str.lower)
            self._edge_show_widget = pn.widgets.Checkbox(name="Show edges", value=bool(getattr(gv, "show_edges", True)))
            self._edge_show_arrows_widget = pn.widgets.Checkbox(name="Show arrows", value=show_arrows_default)
            self._edge_color_widget = pn.widgets.ColorPicker(name="Edge color", value=edge_color_default, width=95)
            self._edge_cmap_widget = pn.widgets.Select(
                name="Edge cmap", options=self._edge_cmap_options, value=edge_cmap_default, width=110
            )
            self._edge_width_widget = pn.widgets.FloatInput(
                name="Edge width",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "edge_width", 2.0), 2.0)), 2),
                format="0.00",
                width=90,
            )
            self._edge_opacity_widget = pn.widgets.FloatInput(
                name="Edge opacity",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "edge_opacity", 0.8), 0.8)), 2),
                format="0.00",
                width=95,
            )
            self._edge_show_row = pn.Row(
                self._edge_show_widget,
                self._edge_show_arrows_widget,
                pn.Spacer(sizing_mode="stretch_width"),
                sizing_mode="stretch_width"
            )
            self._edge_color_row = pn.Row(self._edge_color_widget, self._edge_cmap_widget, margin=(0, 0, 0, 0))
            self._edge_style_row = pn.Row(self._edge_width_widget, self._edge_opacity_widget, sizing_mode="stretch_width")
            arrow_opacity_default = 1.0
            try:
                arrow_params_now = getattr(gv, "arrow_params", {}) if gv is not None else {}
                if isinstance(arrow_params_now, dict) and "arrow_opacity" in arrow_params_now:
                    arrow_opacity_default = float(self._as_float(arrow_params_now.get("arrow_opacity", 1.0), 1.0))
                else:
                    arrow_opacity_default = float(self._as_float(getattr(gv, "arrow_spec", {}).get("arrow_opacity", 1.0), 1.0))
            except Exception:
                arrow_opacity_default = 1.0
            self._arrow_opacity_widget = pn.widgets.FloatInput(
                name="Arrow opacity",
                step=0.01,
                value=round(float(arrow_opacity_default), 2),
                format="0.00",
                width=95,
            )
            self._arrow_scale_widget = pn.widgets.FloatInput(
                name="Arrow scale",
                step=0.01,
                value=round(float(self._as_float(getattr(gv, "arrow_scale_factor", 1.0), 1.0)), 2),
                format="0.00",
                width=95,
            )
            self._edge_arrow_style_row = pn.Row(
                self._arrow_scale_widget,
                self._arrow_opacity_widget,
                pn.Spacer(sizing_mode="stretch_width"),
                sizing_mode="stretch_width"
            )
            self._edge_reciprocal_strength_row = pn.Row(
                self._reciprocal_edge_curve_strength_widget,
                self._self_loop_scale_widget,
                pn.Spacer(sizing_mode="stretch_width"),
                sizing_mode="stretch_width",
            )
            self.tab_edges = pn.Column(
                self._edge_show_row,
                self._edge_color_row,
                self._edge_style_row,
                pn.Spacer(height=8),
                self._edge_arrow_style_row,
                self._edge_reciprocal_strength_row,
            )

            self.tab_signal_vis = pn.Param(gv, parameters=[
                'show_signal', 'fixed_signal_node_size', 'fixed_signal_edge_width',
                'signal_node_color', 'signal_edge_color',
                'signal_node_scalefactor', 'signal_edge_scalefactor', 'signal_height_scalefactor'
            ], show_name=False, widgets=gv_widgets)
            self._tab_signal.append(pn.Spacer(height=8))
            self._tab_signal.append(self.tab_signal_vis)

            self.tab_dense = pn.Param(gv, parameters=[
                'dense_graph_mode', 'dense_graph_edge_stride', 'dense_graph_hide_node_labels',
                'dense_graph_hide_arrows', 'dense_graph_hide_signal',
                'dense_graph_reduce_node_size', 'dense_graph_node_size'
            ], show_name=False, widgets=gv_widgets)

            self._tab_display_perf = pn.Param(
                gv,
                parameters=['cache_edge_traces', 'lock_scene_on_update'],
                show_name=False,
            )
            self._tab_display_border = pn.Param(gv, parameters=[
                'display_border', 'display_border_color', 'display_border_width'
            ], show_name=False)
            self.tab_display = pn.Column(
                self._tab_display_perf,
                self._tab_display_border,
            )
            self._tab_general.append(pn.Spacer(height=8))
            self._tab_general.append(self.tab_display)

        tabs = [
            ('General', self._tab_general),
            ('Signal', self._tab_signal),
            ('Camera', self._tab_camera),
        ]
        if self.tab_nodes is not None:
            tabs += [
                ('Nodes', self.tab_nodes),
                ('Edges', self.tab_edges),
                ('Dense', self.tab_dense),
            ]
        self._tabs_all = list(tabs)
        self._controls = pn.Tabs(*self._tabs_all)
        self.controls = self._controls
        self._apply_slider_bar_color()
        self._init_arrow_scale_defaults()
        self._sync_camera_ui_state()
        self._refresh_controls()

    def _init_arrow_scale_defaults(self):
        # Explicit per-dimension defaults requested by user.
        self._arrow_scale_default_2d = 1.0
        self._arrow_scale_default_3d = 1.0

    def _apply_slider_bar_color(self):
        controls = getattr(self, "controls", None)
        if controls is None:
            return
        try:
            widgets = controls.select(lambda obj: hasattr(obj, "bar_color"))
        except Exception:
            return
        for w in widgets:
            try:
                w.bar_color = self._slider_bar_color
            except Exception:
                pass

    def _install_watchers(self):
        self._require_open()
        if self._watchers_installed:
            return
        try:
            self._install_owned_watchers()
        except BaseException:
            self._disconnect_watchers()
            raise
        self._watchers_installed = True

    def _install_owned_watchers(self):
        self._subscriptions.watch(self, self._on_dimension_change, "force_3d")
        # Signal controls have one request route; layout, size and camera use dependencies.
        self._subscriptions.watch(self, self._on_signal_control_change, [
            'allow_signal', 'signal_display_option', 'signal_cmap',
            'signal_marker_size', 'signal_bar_width',
            'signal_target',
            'node_signal_enable', 'node_signal_colorize', 'node_signal_vertical_bars', 'node_signal_height',
            'edge_signal_enable', 'edge_signal_colorize', 'edge_signal_width', 'edge_signal_width_scale',
            'node_signal_cmap', 'edge_signal_cmap', 'node_signal_height_scale',
        ], onlychanged=False)
        if not hasattr(self, '_cb_height'):
            self._cb_height = lambda attr, old, new: self._on_height_change_bk(attr, old, new)
            self._cb_width = lambda attr, old, new: self._on_width_change_bk(attr, old, new)
            self._cb_camera_r = lambda attr, old, new: self._on_camera_r_change_bk(attr, old, new)
            self._cb_camera_az = lambda attr, old, new: self._on_camera_az_change_bk(attr, old, new)
            self._cb_camera_el = lambda attr, old, new: self._on_camera_el_change_bk(attr, old, new)
        if hasattr(self, '_force3d_button'):
            self._subscriptions.click(self._force3d_button, self._on_force3d_button)
        if hasattr(self, '_camera_force3d_button'):
            self._subscriptions.click(self._camera_force3d_button, self._on_force3d_button)
        if hasattr(self, '_height_widget'):
            self._subscriptions.change(self._height_pane, 'value_throttled', self._cb_height)
            self._subscriptions.change(self._width_pane, 'value_throttled', self._cb_width)
        if hasattr(self, '_camera_r_widget'):
            self._subscriptions.watch(self._camera_r_widget, self._on_camera_r_change, 'value')
            self._subscriptions.watch(self._camera_az_widget, self._on_camera_az_change, 'value')
            self._subscriptions.watch(self._camera_el_widget, self._on_camera_el_change, 'value')
            self._subscriptions.watch(self._camera_r_widget, self._on_camera_r_drag, 'value')
            self._subscriptions.watch(self._camera_az_widget, self._on_camera_az_drag, 'value')
            self._subscriptions.watch(self._camera_el_widget, self._on_camera_el_drag, 'value')
        if hasattr(self, '_save_btn'):
            self._subscriptions.click(self._save_btn, self._on_save_button)
        if hasattr(self, '_restore_btn'):
            self._subscriptions.click(self._restore_btn, self._on_restore_button)
        if hasattr(self, '_camera_bridge'):
            self._subscriptions.watch(self._camera_bridge, self._on_camera_bridge_change, 'value')
        if hasattr(self, '_settings_load_widget'):
            self._subscriptions.watch(self._settings_load_widget, self._on_settings_upload_change, 'value')
        if hasattr(self, '_reciprocal_edge_curve_strength_widget'):
            self._subscriptions.watch(self._reciprocal_edge_curve_strength_widget, self._on_reciprocal_edge_curve_strength_change, 'value')
        if hasattr(self, '_self_loop_scale_widget'):
            self._subscriptions.watch(self._self_loop_scale_widget, self._on_self_loop_scale_change, 'value')
        if hasattr(self, '_node_color_widget'):
            self._subscriptions.watch(self._node_color_widget, self._on_node_color_change, 'value')
        if hasattr(self, '_node_cmap_widget'):
            self._subscriptions.watch(self._node_cmap_widget, self._on_node_cmap_change, 'value')
        if hasattr(self, '_node_show_widget'):
            self._subscriptions.watch(self._node_show_widget, self._on_show_nodes_change, 'value')
        if hasattr(self, '_node_show_labels_widget'):
            self._subscriptions.watch(self._node_show_labels_widget, self._on_show_node_labels_change, 'value')
        if hasattr(self, '_node_size_widget'):
            self._subscriptions.watch(self._node_size_widget, self._on_node_size_change, 'value')
        if hasattr(self, '_node_opacity_widget'):
            self._subscriptions.watch(self._node_opacity_widget, self._on_node_opacity_change, 'value')
        if hasattr(self, '_node_line_width_widget'):
            self._subscriptions.watch(self._node_line_width_widget, self._on_node_line_width_change, 'value')
        if hasattr(self, '_node_symbol_widget'):
            self._subscriptions.watch(self._node_symbol_widget, self._on_node_symbol_change, 'value')
        if hasattr(self, '_node_textposition_widget'):
            self._subscriptions.watch(self._node_textposition_widget, self._on_node_textposition_change, 'value')
        if hasattr(self, '_node_textfont_color_widget'):
            self._subscriptions.watch(self._node_textfont_color_widget, self._on_node_textfont_color_change, 'value')
        if hasattr(self, '_node_textfont_size_widget'):
            self._subscriptions.watch(self._node_textfont_size_widget, self._on_node_textfont_size_change, 'value')
        if hasattr(self, '_node_textfont_family_select_widget'):
            self._subscriptions.watch(self._node_textfont_family_select_widget, self._on_node_textfont_family_select_change, 'value')
        if hasattr(self, '_edge_show_widget'):
            self._subscriptions.watch(self._edge_show_widget, self._on_show_edges_change, 'value')
        if hasattr(self, '_edge_show_arrows_widget'):
            self._subscriptions.watch(self._edge_show_arrows_widget, self._on_show_arrows_change, 'value')
        if hasattr(self, '_edge_color_widget'):
            self._subscriptions.watch(self._edge_color_widget, self._on_edge_color_change, 'value')
        if hasattr(self, '_edge_cmap_widget'):
            self._subscriptions.watch(self._edge_cmap_widget, self._on_edge_cmap_change, 'value')
        if hasattr(self, '_edge_width_widget'):
            self._subscriptions.watch(self._edge_width_widget, self._on_edge_width_change, 'value')
        if hasattr(self, '_edge_opacity_widget'):
            self._subscriptions.watch(self._edge_opacity_widget, self._on_edge_opacity_change, 'value')
        if hasattr(self, '_arrow_opacity_widget'):
            self._subscriptions.watch(self._arrow_opacity_widget, self._on_arrow_opacity_change, 'value')
        if hasattr(self, '_arrow_scale_widget'):
            self._subscriptions.watch(self._arrow_scale_widget, self._on_arrow_scale_change, 'value')
        # Only exposed renderer controls use this explicit dependency map.
        if hasattr(self, 'vis') and self.vis is not None:
            self._vis_watchers.append(self._subscriptions.watch(
                self.vis, self._on_vis_control_change, list(self._RENDERER_CONTROL_LAYERS)))
            self._vis_watchers.append(self._subscriptions.watch(self.vis, self._on_vis_edge_arrow_change, [
                "show_arrows", "arrow_params", "arrow_scale_factor",
                "separate_reciprocal_edges", "reciprocal_edge_curve_strength", "self_loop_scale"
            ]))
            self._vis_watchers.append(self._subscriptions.watch(self.vis, self._on_vis_plotly_config_change, [
                "enable_lasso_select", "plotly_config", "cache_edge_traces", "lock_scene_on_update"
            ]))

        if self._pane is not None:
            self._pane_subscriptions.watch(self._pane, self._on_relayout, "relayout_data")

    def _disconnect_watchers(self):
        """Detach imperative callbacks only; this is not full viewer disposal."""
        self._subscriptions.clear()
        self._pane_subscriptions.clear()
        self._vis_watchers.clear()
        self._watchers_installed = False

    def _is_3d_pos(self, pos):
        if pos is None:
            return False
        return all(len(v) == 3 for v in pos.values())

    def _has_reciprocal_edges_in_graph(self):
        try:
            edge_set = set(self.G.edges())
            for u, v in edge_set:
                if u != v and (v, u) in edge_set:
                    return True
            return False
        except Exception:
            return False

    def _refresh_controls(self):
        if hasattr(self, 'controls') and self.controls is not None:
            self.controls.height = int(self.height) + 32
            self.controls.width = 320

    def _normalize_signal_controls(self, assigned):
        """Apply node-only compatibility presets; explicit specific fields win a batch."""
        updates = {}
        if "signal_display_option" in assigned:
            updates.update(node_signal_colorize=self.signal_display_option == "colorize_node",
                           node_signal_vertical_bars=self.signal_display_option == "show_vertical_bars")
        if "signal_cmap" in assigned:
            updates["node_signal_cmap"] = self.signal_cmap
        updates = {name: value for name, value in updates.items()
                   if name not in assigned and getattr(self, name) != value}
        self._normalizing_signal_controls = True
        try:
            self.param.update(**updates)
        finally:
            self._normalizing_signal_controls = False
        return bool(updates)

    def _on_signal_control_change(self, *events):
        if self._normalizing_signal_controls or self._loading_settings:
            return
        # Observe unchanged assignments too: explicit specifics still outrank a preset.
        with self.transaction():
            normalized = self._normalize_signal_controls({event.name for event in events})
            effective = any(event.name not in {"signal_display_option", "signal_cmap"}
                            and (event.old != event.new or event.type == "triggered") for event in events)
            if normalized or effective:
                self._bump_update()

    def _sync_signal_preset_widgets(self):
        """Refresh loaded preset/specific widgets without reapplying generic intent."""
        self._normalizing_signal_controls = True
        try:
            for name in ("signal_display_option", "signal_cmap", "node_signal_colorize",
                         "node_signal_vertical_bars", "node_signal_cmap"):
                pane = self._tab_signal[0] if name in {"signal_display_option", "signal_cmap"} else self._tab_signal_node
                widget = pane.widget(name)
                if widget.value != getattr(self, name):
                    widget.value = getattr(self, name)
        finally:
            self._normalizing_signal_controls = False

    def _bump_update(self):
        if self.closed:
            return
        self.trigger_update += 1
        self._render()

    def _trace(self, msg):
        if not bool(getattr(self, "debug_log_enabled", False)):
            return
        try:
            t = float(time.monotonic())
            line = f"{t:.6f} | {str(msg)}"
            self._trace_lines.append(line)
            if len(self._trace_lines) > int(getattr(self, "_trace_max_lines", 40)):
                self._trace_lines = self._trace_lines[-int(self._trace_max_lines):]
            self.trace_debug = "\n".join(self._trace_lines)
            path = str(getattr(self, "debug_log_path", "/tmp/gv_gui_debug.jsonl"))
            payload = {"type": "trace", "t_monotonic": t, "msg": str(msg)}
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(payload, ensure_ascii=True) + "\n")
        except Exception:
            pass

    def _init_debug_log(self):
        if not bool(getattr(self, "debug_log_enabled", False)):
            return
        path = str(getattr(self, "debug_log_path", "/tmp/gv_gui_debug.jsonl"))
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("")
            self._trace_lines = []
            self.trace_debug = ""
            self._trace("debug log initialized")
        except Exception:
            pass

    def clear_debug_log(self):
        path = str(getattr(self, "debug_log_path", "/tmp/gv_gui_debug.jsonl"))
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("")
            self._trace_lines = []
            self.trace_debug = ""
            return path
        except Exception:
            return path

    def debug_state_snapshot(self, tag="snapshot"):
        def _norm_cam(cam):
            try:
                return self._normalize_camera(cam, use_default=False)
            except Exception:
                return None

        vis_fig_cam = None
        pane_obj_cam = None
        pane_fig_cam = None
        relayout_data = None
        try:
            if hasattr(self, "vis") and self.vis is not None and getattr(self.vis, "fig", None) is not None:
                vis_fig_cam = _norm_cam(getattr(getattr(self.vis.fig.layout, "scene", None), "camera", None))
        except Exception:
            vis_fig_cam = None
        try:
            if hasattr(self, "_pane") and self._pane is not None:
                relayout_data = getattr(self._pane, "relayout_data", None)
                pane_obj = getattr(self._pane, "object", None)
                if pane_obj is not None:
                    pane_obj_cam = _norm_cam(getattr(getattr(pane_obj.layout, "scene", None), "camera", None))
                pane_fig = getattr(self._pane, "_figure", None)
                if pane_fig is not None:
                    pane_fig_cam = _norm_cam(getattr(getattr(pane_fig.layout, "scene", None), "camera", None))
        except Exception:
            pane_obj_cam = None
            pane_fig_cam = None

        payload = {
            "tag": str(tag),
            "t_monotonic": float(time.monotonic()),
            "mode": {
                "force_3d": bool(getattr(self, "force_3d", False)),
                "pos_is_3d": bool(self._is_3d_pos(getattr(self, "pos", None))),
            },
            "flags": {
                "loading_settings": bool(getattr(self, "_loading_settings", False)),
                "rendering": bool(getattr(self, "_rendering", False)),
                "pending_render": bool(getattr(self, "_pending_render", False)),
                "suppress_camera_slider_events": bool(getattr(self, "_suppress_camera_slider_events", False)),
            },
            "widgets": {
                "_height_widget": {"value": getattr(getattr(self, "_height_widget", None), "value", None)},
                "_width_widget": {"value": getattr(getattr(self, "_width_widget", None), "value", None)},
                "_camera_r_widget": {"value": getattr(getattr(self, "_camera_r_widget", None), "value", None)},
                "_camera_az_widget": {"value": getattr(getattr(self, "_camera_az_widget", None), "value", None)},
                "_camera_el_widget": {"value": getattr(getattr(self, "_camera_el_widget", None), "value", None)},
                "_node_size_widget": {"value": getattr(getattr(self, "_node_size_widget", None), "value", None)},
                "_edge_width_widget": {"value": getattr(getattr(self, "_edge_width_widget", None), "value", None)},
                "_arrow_scale_widget": {"value": getattr(getattr(self, "_arrow_scale_widget", None), "value", None)},
                "_node_color_widget": {"value": getattr(getattr(self, "_node_color_widget", None), "value", None)},
                "_node_textfont_color_widget": {"value": getattr(getattr(self, "_node_textfont_color_widget", None), "value", None)},
                "_edge_color_widget": {"value": getattr(getattr(self, "_edge_color_widget", None), "value", None)},
            },
            "vis": {
                "node_size": getattr(getattr(self, "vis", None), "node_size", None),
                "edge_width": getattr(getattr(self, "vis", None), "edge_width", None),
                "arrow_scale_factor": getattr(getattr(self, "vis", None), "arrow_scale_factor", None),
                "auto_scale_arrows": getattr(getattr(self, "vis", None), "auto_scale_arrows", None),
                "node_color": getattr(getattr(self, "vis", None), "node_color", None),
                "edge_color": getattr(getattr(self, "vis", None), "edge_color", None),
                "show_nodes": getattr(getattr(self, "vis", None), "show_nodes", None),
                "show_edges": getattr(getattr(self, "vis", None), "show_edges", None),
                "show_arrows": getattr(getattr(self, "vis", None), "show_arrows", None),
                "avg_edge_length": getattr(getattr(self, "vis", None), "avg_edge_length", None),
                "last_3d_arrow_sizing": getattr(getattr(self, "vis", None), "_last_3d_arrow_sizing", None),
            },
            "figure": {
                "trace_count": len(getattr(getattr(self, "vis", None), "fig", type("F", (), {"data": []})) .data)
                if getattr(getattr(self, "vis", None), "fig", None) is not None else 0
            },
            "camera": {
                "camera_params": _norm_cam(getattr(self, "camera_params", None)),
                "saved_camera_params": _norm_cam(getattr(self, "_saved_camera_params", None)),
                "vis_fig_scene_camera": vis_fig_cam,
                "pane_object_scene_camera": pane_obj_cam,
                "pane_internal_scene_camera": pane_fig_cam,
                "relayout_camera": _norm_cam(self._extract_camera_from_relayout(relayout_data)),
                "relayout_keys": list(relayout_data.keys()) if isinstance(relayout_data, dict) else None,
            },
            "controls": {
                "active_tab_index": getattr(getattr(self, "controls", None), "active", None),
            },
        }
        if bool(getattr(self, "debug_log_enabled", False)):
            path = str(getattr(self, "debug_log_path", "/tmp/gv_gui_debug.jsonl"))
            try:
                with open(path, "a", encoding="utf-8") as f:
                    f.write(json.dumps(payload, ensure_ascii=True) + "\n")
            except Exception:
                pass
        return payload

    def debug_camera_report(self):
        """
        Convenience helper for notebook debugging: writes a detailed camera snapshot
        and returns it to the caller.
        """
        return self.debug_state_snapshot(tag="camera_report")

    def _begin_slider_suppression(self):
        self._suppress_camera_slider_events = True

    def _set_panel_slider_value(self, slider, value):
        try:
            slider.value = float(value)
            self._trace(f"set slider {getattr(slider, 'name', 'unknown')} = {float(value):.3f}")
        except Exception:
            try:
                slider.value = float(value)
                self._trace(f"set slider {getattr(slider, 'name', 'unknown')} = {float(value):.3f}")
            except Exception:
                pass

    def _with_bokeh_slider_suppressed(self, slider, callback, value):
        # Writing value cannot fire the read-only value_throttled property.
        # Removing/re-adding a raw callback here duplicates Panel's mounted wrapper.
        slider.value = float(value)

    def _node_color_to_hex(self, value):
        if isinstance(value, str):
            text = value.strip()
            if text.startswith("rgb(") and text.endswith(")"):
                try:
                    parts = [int(float(x.strip())) for x in text[4:-1].split(",")]
                    if len(parts) == 3 and all(0 <= v <= 255 for v in parts):
                        return f"#{parts[0]:02x}{parts[1]:02x}{parts[2]:02x}"
                except Exception:
                    pass
            try:
                return to_hex(text)
            except Exception:
                pass
        return "#add8e6"

    def _as_float(self, value, default):
        try:
            return float(value)
        except Exception:
            return float(default)

    def _allowed_node_symbols(self):
        if self._is_3d_pos(getattr(self, "pos", None)):
            return list(getattr(self, "_node_symbol_options_3d", ["circle"]))
        return list(getattr(self, "_node_symbol_options_2d", ["circle"]))

    def _sanitize_node_symbol(self, symbol):
        allowed = self._allowed_node_symbols()
        sym = str(symbol)
        if sym in allowed:
            return sym
        return "circle" if "circle" in allowed else (allowed[0] if allowed else "circle")

    def _sync_node_symbol_ui_state(self):
        if not hasattr(self, "_node_symbol_widget") or self._node_symbol_widget is None:
            return
        allowed = self._allowed_node_symbols()
        current_widget = str(getattr(self._node_symbol_widget, "value", "circle"))
        vis_symbol = str(getattr(getattr(self, "vis", None), "node_symbol", current_widget))
        target = self._sanitize_node_symbol(vis_symbol if vis_symbol else current_widget)
        self._syncing_node_symbol_widget = True
        try:
            # Do not suppress widget events here; frontend options must be updated
            # immediately when switching dimensions.
            self._node_symbol_widget.options = allowed
            self._node_symbol_widget.value = target
        except Exception:
            pass
        finally:
            self._syncing_node_symbol_widget = False
        if hasattr(self, "vis") and self.vis is not None and str(getattr(self.vis, "node_symbol", "")) != target:
            try:
                with param.parameterized.discard_events(self.vis):
                    self.vis.node_symbol = target
            except Exception:
                try:
                    self.vis.node_symbol = target
                except Exception:
                    pass

    def _resolve_numeric_change(self, event, widget_value, current_value, default):
        evt = self._as_float(getattr(event, "new", widget_value), default)
        wid = self._as_float(widget_value, default)
        cur = self._as_float(current_value, default)
        eps = 1e-12
        evt_changed = abs(evt - cur) > eps
        wid_changed = abs(wid - cur) > eps
        if evt_changed and not wid_changed:
            return evt
        if wid_changed and not evt_changed:
            return wid
        if wid_changed and evt_changed:
            # Prefer widget value when both differ; it tends to represent latest committed input.
            return wid
        return wid

    def _set_control_value(self, widget, value):
        previous = self._suppress_widget_callbacks
        self._suppress_widget_callbacks = True
        try:
            widget.value = value
        finally:
            self._suppress_widget_callbacks = previous

    def _set_node_vis_attr(self, attr_name, value):
        if not hasattr(self, "vis") or self.vis is None:
            return
        if bool(getattr(self, "_suppress_widget_callbacks", False)):
            return
        try:
            self._trace(f"set_node_vis_attr {attr_name}={value}")
        except Exception:
            pass
        try:
            with param.parameterized.discard_events(self.vis):
                setattr(self.vis, attr_name, value)
        except Exception:
            try:
                setattr(self.vis, attr_name, value)
            except Exception:
                self._render()
                return
        if getattr(self, "_loading_settings", False):
            return
        if attr_name == "node_cmap":
            self._request_gui_update(node_palette=True)
        else:
            self._refresh_nodes_only()

    def _update_node_textfont(self, **updates):
        if not hasattr(self, "vis") or self.vis is None:
            return
        current = getattr(self.vis, "node_textfont", {})
        if not isinstance(current, dict):
            current = {}
        new_textfont = dict(current)
        new_textfont.update(updates)
        if "size" in new_textfont:
            try:
                new_textfont["size"] = max(1.0, round(float(self._as_float(new_textfont.get("size", 14.0), 14.0)), 2))
            except Exception:
                new_textfont["size"] = 14.0
        self._set_node_vis_attr("node_textfont", new_textfont)

    def _set_edge_vis_attr(self, attr_name, value):
        if not hasattr(self, "vis") or self.vis is None:
            return
        if bool(getattr(self, "_suppress_widget_callbacks", False)):
            return
        try:
            with param.parameterized.discard_events(self.vis):
                setattr(self.vis, attr_name, value)
        except Exception:
            try:
                setattr(self.vis, attr_name, value)
            except Exception:
                self._render()
                return
        if getattr(self, "_loading_settings", False):
            return
        if attr_name in ("show_arrows", "arrow_params", "arrow_scale_factor"):
            self._refresh_arrows_only()
        else:
            self._refresh_edges_only()

    def _on_vis_edge_arrow_change(self, *events):
        if not hasattr(self, "vis") or self.vis is None:
            return
        try:
            show_arrows = bool(getattr(self.vis, "show_arrows", False))
            self._set_show_arrows_widget_values(show_arrows)
        except Exception:
            pass
        try:
            arrow_params = getattr(self.vis, "arrow_params", {})
            if not isinstance(arrow_params, dict):
                arrow_params = {}
            current = float(self._as_float(arrow_params.get("arrow_opacity", getattr(self.vis, "arrow_spec", {}).get("arrow_opacity", 1.0)), 1.0))
            current = min(1.0, max(0.0, round(current, 2)))
            if hasattr(self, "_arrow_opacity_widget") and self._arrow_opacity_widget is not None:
                self._set_control_value(self._arrow_opacity_widget, current)
        except Exception:
            pass
        try:
            scale = float(self._as_float(getattr(self.vis, "arrow_scale_factor", 1.0), 1.0))
            scale = max(0.0, round(scale, 2))
            if hasattr(self, "_arrow_scale_widget") and self._arrow_scale_widget is not None:
                self._set_control_value(self._arrow_scale_widget, scale)
        except Exception:
            pass
        try:
            curve = float(self._as_float(getattr(self.vis, "reciprocal_edge_curve_strength", 0.12), 0.12))
            curve = max(0.0, round(curve, 2))
            if hasattr(self, "_reciprocal_edge_curve_strength_widget") and self._reciprocal_edge_curve_strength_widget is not None:
                self._set_control_value(self._reciprocal_edge_curve_strength_widget, curve)
        except Exception:
            pass
        try:
            loop_scale = float(self._as_float(getattr(self.vis, "self_loop_scale", 1.0), 1.0))
            loop_scale = max(0.0, round(loop_scale, 2))
            if hasattr(self, "_self_loop_scale_widget") and self._self_loop_scale_widget is not None:
                self._set_control_value(self._self_loop_scale_widget, loop_scale)
        except Exception:
            pass

    def _on_vis_control_change(self, *events):
        layers = {layer for event in events for layer in self._RENDERER_CONTROL_LAYERS[event.name]}
        self._request_gui_update(**dict.fromkeys(layers, True))

    def _on_vis_plotly_config_change(self, event):
        self._request_gui_update(config=True)

    def _sync_effective_box_select(self):
        if not hasattr(self, "vis") or self.vis is None:
            return
        effective = not self._is_3d_pos(getattr(self, "pos", None))
        try:
            with param.parameterized.discard_events(self.vis):
                self.vis.enable_box_select = bool(effective)
        except Exception:
            try:
                self.vis.enable_box_select = bool(effective)
            except Exception:
                pass

    def _sync_display_control_state_from_vis(self):
        if not hasattr(self, "vis") or self.vis is None:
            return
        try:
            if hasattr(self, "_cache_edge_traces_widget") and self._cache_edge_traces_widget is not None:
                self._cache_edge_traces_widget.value = bool(getattr(self.vis, "cache_edge_traces", True))
        except Exception:
            pass
        try:
            if hasattr(self, "_lock_scene_widget") and self._lock_scene_widget is not None:
                self._lock_scene_widget.value = bool(getattr(self.vis, "lock_scene_on_update", True))
        except Exception:
            pass

    def _effective_border_settings(self):
        vis = getattr(self, "vis", None)
        if vis is None:
            return bool(self.display_border), str(self.display_border_color), float(self.display_border_width)
        try:
            show = bool(getattr(vis, "display_border", self.display_border))
            color = str(getattr(vis, "display_border_color", self.display_border_color))
            width = float(getattr(vis, "display_border_width", self.display_border_width))
            return show, color, width
        except Exception:
            return bool(self.display_border), str(self.display_border_color), float(self.display_border_width)

    def _notify_help(self, text):
        shown_in_panel = False
        message = f"**Help**: {str(text)}"
        # Always show in-panel fallback so help remains visible even when
        # notifications are unavailable or not rendered by the host.
        try:
            if self._help_message_pane is not None:
                self._help_message_pane.object = message
                self._help_message_pane.visible = True
                shown_in_panel = True
        except Exception:
            shown_in_panel = False
        try:
            notes = getattr(pn.state, "notifications", None)
            if notes is not None:
                notes.info(str(text), duration=4500)
        except Exception:
            pass
        if not shown_in_panel:
            # Last-resort fallback for environments with neither notifications
            # nor visible panel rendering hooks.
            self.camera_debug = str(text)

    def _on_cache_edge_help_click(self, *_):
        self._notify_help("Reuses edge traces when style/geometry is unchanged; improves performance on dense graphs.")

    def _on_lock_scene_help_click(self, *_):
        self._notify_help("Locks 3D axis ranges during updates so camera framing does not jump.")

    def _on_cache_edge_traces_change(self, event):
        new_val = bool(event.new) if hasattr(event, "new") else bool(self._cache_edge_traces_widget.value)
        self._set_edge_vis_attr("cache_edge_traces", new_val)

    def _on_lock_scene_change(self, event):
        new_val = bool(event.new) if hasattr(event, "new") else bool(self._lock_scene_widget.value)
        self._set_edge_vis_attr("lock_scene_on_update", new_val)

    def _on_node_color_change(self, event):
        if bool(getattr(self, "_suppress_widget_callbacks", False)):
            return
        new_val = event.new if hasattr(event, "new") else self._node_color_widget.value
        if hasattr(self, "vis"):
            self.vis.node_color_mode = "auto"
        try:
            self._trace(f"node_color_change new={new_val}")
        except Exception:
            pass
        self._set_node_vis_attr("node_color", str(new_val))
        self._trace(f"node_color_after vis={getattr(self.vis, 'node_color', None)} widget={getattr(self._node_color_widget, 'value', None)}")

    def _on_node_cmap_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_cmap_widget.value
        self._set_node_vis_attr("node_cmap", str(new_val))

    def _on_show_nodes_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_show_widget.value
        self._set_node_vis_attr("show_nodes", bool(new_val))

    def _on_show_node_labels_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_show_labels_widget.value
        self._set_node_vis_attr("show_node_labels", bool(new_val))

    def _on_reciprocal_edge_curve_strength_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._reciprocal_edge_curve_strength_widget.value,
            current_value=getattr(self.vis, "reciprocal_edge_curve_strength", 0.12) if hasattr(self, "vis") and self.vis is not None else 0.12,
            default=0.12,
        )
        parsed = round(float(resolved), 2)
        parsed = max(0.0, parsed)
        try:
            if hasattr(self, "_reciprocal_edge_curve_strength_widget") and self._reciprocal_edge_curve_strength_widget is not None:
                self._reciprocal_edge_curve_strength_widget.value = parsed
        except Exception:
            pass
        # Separation is now fully driven by separation strength.
        has_recip = self._has_reciprocal_edges_in_graph()
        if hasattr(self, "vis") and self.vis is not None:
            try:
                with param.parameterized.discard_events(self.vis):
                    self.vis.separate_reciprocal_edges = bool(has_recip and parsed > 0.0)
            except Exception:
                try:
                    self.vis.separate_reciprocal_edges = bool(has_recip and parsed > 0.0)
                except Exception:
                    pass
        self._set_edge_vis_attr("reciprocal_edge_curve_strength", parsed)

    def _on_self_loop_scale_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._self_loop_scale_widget.value,
            current_value=getattr(self.vis, "self_loop_scale", 1.0) if hasattr(self, "vis") and self.vis is not None else 1.0,
            default=1.0,
        )
        parsed = round(float(resolved), 2)
        parsed = max(0.0, parsed)
        try:
            if hasattr(self, "_self_loop_scale_widget") and self._self_loop_scale_widget is not None:
                self._self_loop_scale_widget.value = parsed
        except Exception:
            pass
        self._set_edge_vis_attr("self_loop_scale", parsed)

    def _set_show_arrows_widget_values(self, value):
        v = bool(value)
        if getattr(self, "_syncing_show_arrows_widgets", False):
            return
        self._syncing_show_arrows_widgets = True
        try:
            if hasattr(self, "_edge_show_arrows_widget") and self._edge_show_arrows_widget is not None:
                if bool(self._edge_show_arrows_widget.value) != v:
                    self._edge_show_arrows_widget.value = v
        finally:
            self._syncing_show_arrows_widgets = False

    def _on_show_arrows_change(self, event):
        if getattr(self, "_syncing_show_arrows_widgets", False):
            return
        t0 = time.monotonic()
        new_val = bool(event.new) if hasattr(event, "new") else bool(getattr(self.vis, "show_arrows", False))
        self._set_show_arrows_widget_values(new_val)
        self._set_edge_vis_attr("show_arrows", new_val)
        self._trace(f"show_arrows_change handled in {(time.monotonic()-t0):.4f}s value={new_val}")

    def _on_node_size_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._node_size_widget.value,
            current_value=getattr(self.vis, "node_size", 15.0) if hasattr(self, "vis") and self.vis is not None else 15.0,
            default=15.0,
        )
        parsed = round(float(resolved), 2)
        parsed = max(0.0, parsed)
        try:
            if hasattr(self, "_node_size_widget") and self._node_size_widget is not None:
                self._set_control_value(self._node_size_widget, parsed)
        except Exception:
            pass
        self._set_node_vis_attr("node_size", parsed)

    def _on_node_opacity_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._node_opacity_widget.value,
            current_value=getattr(self.vis, "node_opacity", 1.0) if hasattr(self, "vis") and self.vis is not None else 1.0,
            default=1.0,
        )
        parsed = round(float(resolved), 2)
        parsed = min(1.0, max(0.0, parsed))
        try:
            if hasattr(self, "_node_opacity_widget") and self._node_opacity_widget is not None:
                self._set_control_value(self._node_opacity_widget, parsed)
        except Exception:
            pass
        self._set_node_vis_attr("node_opacity", parsed)

    def _on_node_line_width_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._node_line_width_widget.value,
            current_value=getattr(self.vis, "node_line_width", 1.0) if hasattr(self, "vis") and self.vis is not None else 1.0,
            default=1.0,
        )
        parsed = round(float(resolved), 2)
        parsed = max(0.0, parsed)
        try:
            if hasattr(self, "_node_line_width_widget") and self._node_line_width_widget is not None:
                self._set_control_value(self._node_line_width_widget, parsed)
        except Exception:
            pass
        self._set_node_vis_attr("node_line_width", parsed)

    def _on_node_symbol_change(self, event):
        if bool(getattr(self, "_syncing_node_symbol_widget", False)):
            return
        new_val = event.new if hasattr(event, "new") else self._node_symbol_widget.value
        sanitized = self._sanitize_node_symbol(new_val)
        try:
            if hasattr(self, "_node_symbol_widget") and self._node_symbol_widget is not None:
                self._node_symbol_widget.value = sanitized
        except Exception:
            pass
        self._set_node_vis_attr("node_symbol", str(sanitized))

    def _on_node_textposition_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_textposition_widget.value
        self._set_node_vis_attr("node_textposition", str(new_val))

    def _on_node_textfont_color_change(self, event):
        if bool(getattr(self, "_suppress_widget_callbacks", False)):
            return
        new_val = event.new if hasattr(event, "new") else self._node_textfont_color_widget.value
        self._update_node_textfont(color=str(new_val))
        self._trace(
            f"node_text_color_after vis={getattr(getattr(self.vis, 'node_textfont', {}), 'get', lambda *_: None)('color', None)} "
            f"widget={getattr(self._node_textfont_color_widget, 'value', None)}"
        )

    def _on_node_textfont_size_change(self, event):
        textfont = getattr(self.vis, "node_textfont", {}) if hasattr(self, "vis") and self.vis is not None else {}
        if not isinstance(textfont, dict):
            textfont = {}
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._node_textfont_size_widget.value,
            current_value=textfont.get("size", 14.0),
            default=14.0,
        )
        parsed = round(float(resolved), 2)
        parsed = max(1.0, parsed)
        try:
            if hasattr(self, "_node_textfont_size_widget") and self._node_textfont_size_widget is not None:
                self._set_control_value(self._node_textfont_size_widget, parsed)
        except Exception:
            pass
        self._update_node_textfont(size=parsed)

    def _on_node_textfont_family_select_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_textfont_family_select_widget.value
        family = str(new_val).strip()
        if not family:
            family = "Arial"
        self._update_node_textfont(family=family)

    def _on_show_edges_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._edge_show_widget.value
        self._set_edge_vis_attr("show_edges", bool(new_val))

    def _on_edge_color_change(self, event):
        if bool(getattr(self, "_suppress_widget_callbacks", False)):
            return
        new_val = event.new if hasattr(event, "new") else self._edge_color_widget.value
        self._set_edge_vis_attr("edge_color", str(new_val))
        self._trace(f"edge_color_after vis={getattr(self.vis, 'edge_color', None)} widget={getattr(self._edge_color_widget, 'value', None)}")

    def _on_edge_cmap_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._edge_cmap_widget.value
        self._set_edge_vis_attr("edge_cmap", str(new_val))

    def _on_edge_width_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._edge_width_widget.value,
            current_value=getattr(self.vis, "edge_width", 2.0) if hasattr(self, "vis") and self.vis is not None else 2.0,
            default=2.0,
        )
        parsed = round(float(resolved), 2)
        parsed = max(0.0, parsed)
        try:
            if hasattr(self, "_edge_width_widget") and self._edge_width_widget is not None:
                self._set_control_value(self._edge_width_widget, parsed)
        except Exception:
            pass
        self._set_edge_vis_attr("edge_width", parsed)

    def _on_edge_opacity_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._edge_opacity_widget.value,
            current_value=getattr(self.vis, "edge_opacity", 0.8) if hasattr(self, "vis") and self.vis is not None else 0.8,
            default=0.8,
        )
        parsed = round(float(resolved), 2)
        parsed = min(1.0, max(0.0, parsed))
        try:
            if hasattr(self, "_edge_opacity_widget") and self._edge_opacity_widget is not None:
                self._set_control_value(self._edge_opacity_widget, parsed)
        except Exception:
            pass
        self._set_edge_vis_attr("edge_opacity", parsed)

    def _on_arrow_opacity_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._arrow_opacity_widget.value,
            current_value=(getattr(self.vis, "arrow_params", {}) or {}).get("arrow_opacity", getattr(self.vis, "arrow_spec", {}).get("arrow_opacity", 1.0))
            if hasattr(self, "vis") and self.vis is not None else 1.0,
            default=1.0,
        )
        parsed = round(float(resolved), 2)
        parsed = min(1.0, max(0.0, parsed))
        try:
            if hasattr(self, "_arrow_opacity_widget") and self._arrow_opacity_widget is not None:
                self._set_control_value(self._arrow_opacity_widget, parsed)
        except Exception:
            pass
        current = getattr(self.vis, "arrow_params", {}) if hasattr(self, "vis") and self.vis is not None else {}
        if not isinstance(current, dict):
            current = {}
        new_params = dict(current)
        new_params["arrow_opacity"] = parsed
        self._set_edge_vis_attr("arrow_params", new_params)

    def _on_arrow_scale_change(self, event):
        resolved = self._resolve_numeric_change(
            event=event,
            widget_value=self._arrow_scale_widget.value,
            current_value=getattr(self.vis, "arrow_scale_factor", 1.0) if hasattr(self, "vis") and self.vis is not None else 1.0,
            default=1.0,
        )
        parsed = round(float(resolved), 2)
        parsed = max(0.0, parsed)
        try:
            if hasattr(self, "_arrow_scale_widget") and self._arrow_scale_widget is not None:
                self._set_control_value(self._arrow_scale_widget, parsed)
        except Exception:
            pass
        self._set_edge_vis_attr("arrow_scale_factor", parsed)

    def _refresh_nodes_only(self):
        self._request_gui_update(nodes=True)

    def _refresh_edges_only(self):
        self._request_gui_update(edges=True, arrows=True)

    def _refresh_arrows_only(self):
        self._request_gui_update(arrows=True)

    def _preserve_live_camera_on_incremental_update(self):
        # Incremental trace updates should not perturb the current 3D view.
        if not self._is_3d_pos(getattr(self, "pos", None)):
            return
        cam_from_relayout = None
        try:
            if hasattr(self, "_pane") and self._pane is not None:
                cam_from_relayout = self._extract_camera_from_relayout(getattr(self._pane, "relayout_data", None))
        except Exception:
            cam_from_relayout = None
        # Precedence:
        # 1) GUI camera_params (authoritative state adopted from sliders/relayout)
        # 2) live pane camera (current rendered view)
        # 3) relayout snapshot fallback
        # This avoids stale relayout payloads overriding active camera state.
        cam = self._normalize_camera(getattr(self, "camera_params", None), use_default=False)
        if cam is None:
            cam = self._get_live_pane_camera()
        if cam is None:
            cam = cam_from_relayout
        if cam is None:
            return
        try:
            self.camera_params = cam
        except Exception:
            pass
        try:
            self._sync_camera_sliders_from_params()
        except Exception:
            pass
        try:
            if hasattr(self, "vis") and self.vis is not None:
                self.vis.camera_view = dict(cam)
                if getattr(self.vis, "fig", None) is not None:
                    self._set_camera_on_figure(self.vis.fig, cam, uirevision=None)
        except Exception:
            pass

    def _node_traces_match_vis_state(self):
        if not hasattr(self, "vis") or self.vis is None or getattr(self.vis, "fig", None) is None:
            return False
        try:
            node_traces = [t for t in self.vis.fig.data if getattr(t, "name", None) == "Nodes"]
            if not node_traces:
                return False
            # Text position should match whenever labels are shown.
            if bool(getattr(self.vis, "show_node_labels", False)):
                expected_pos = str(getattr(self.vis, "node_textposition", ""))
                actual_pos = str(getattr(node_traces[0], "textposition", ""))
                if expected_pos != actual_pos:
                    return False
            # Color sanity check for constant-color node traces.
            if bool(getattr(self.vis, "show_nodes", False)):
                channel = getattr(self.vis, "_color_channels", {}).get("node_color")
                if channel is not None and channel.values.kind == "numeric":
                    # Numeric marker arrays use the palette/domain in the browser;
                    # comparing their numbers with an RGB string forces a rebuild.
                    if len(node_traces) != 1:
                        return False
                    marker = node_traces[0].marker
                    return (np.array_equal(np.asarray(marker.color), channel.values.numeric)
                            and (marker.cmin, marker.cmax) == channel.limits
                            and tuple(marker.colorscale) == channel.palette.stops)
                expected_color = str(getattr(self.vis, "_get_node_color")(self.vis.node_list[0]))
                actual_color = getattr(getattr(node_traces[0], "marker", None), "color", None)
                if isinstance(actual_color, (list, tuple)):
                    if not actual_color:
                        return False
                    actual_color = actual_color[0]
                if actual_color is None:
                    return False
                # Normalize color formats (e.g. '#rrggbb' vs 'rgb(r,g,b)') to avoid
                # false mismatches that would force a full re-render.
                expected_hex = self._node_color_to_hex(str(expected_color))
                actual_hex = self._node_color_to_hex(str(actual_color))
                if expected_hex and actual_hex:
                    if expected_hex.lower() != actual_hex.lower():
                        return False
                elif str(actual_color) != expected_color:
                    return False
            return True
        except Exception:
            return False

    def _edge_traces_match_vis_state(self):
        if not hasattr(self, "vis") or self.vis is None or getattr(self.vis, "fig", None) is None:
            return False
        try:
            edge_traces = [t for t in self.vis.fig.data if getattr(t, "name", None) == "Edges"]
            if not bool(getattr(self.vis, "show_edges", True)):
                return len(edge_traces) == 0
            if not edge_traces:
                return False

            # For constant edge-color mode, verify first edge trace color matches expected.
            expected_edge_color = getattr(self.vis, "edge_color", None)
            if isinstance(expected_edge_color, str) and self.vis.edge_list:
                expected = self._node_color_to_hex(str(expected_edge_color))
                actual = getattr(getattr(edge_traces[0], "line", None), "color", None)
                if isinstance(actual, (list, tuple)):
                    if not actual:
                        return False
                    actual = actual[0]
                if actual is None:
                    return False
                actual = self._node_color_to_hex(str(actual))
                if expected and actual and expected.lower() != actual.lower():
                    return False

            # Width/opacity sanity checks on first edge trace.
            actual_w = getattr(getattr(edge_traces[0], "line", None), "width", None)
            if actual_w is not None:
                if abs(float(actual_w) - float(getattr(self.vis, "edge_width", actual_w))) > 1e-6:
                    return False
            actual_opacity = getattr(edge_traces[0], "opacity", None)
            if actual_opacity is not None:
                if abs(float(actual_opacity) - float(getattr(self.vis, "edge_opacity", actual_opacity))) > 1e-6:
                    return False
            return True
        except Exception:
            return False

    def _on_height_change(self, event):
        new_val = event.new if hasattr(event, 'new') else self._height_widget.value
        if int(self.height) != int(new_val):
            with param.parameterized.discard_events(self):
                self.height = int(new_val)
        self._update_size()

    def _on_width_change(self, event):
        new_val = event.new if hasattr(event, 'new') else self._width_widget.value
        if int(self.width) != int(new_val):
            with param.parameterized.discard_events(self):
                self.width = int(new_val)
        self._update_size()

    def _on_camera_r_change(self, event):
        if self._suppress_camera_slider_events:
            return
        self._reset_save_feedback()
        new_val = event.new if hasattr(event, 'new') else self._camera_r_widget.value
        with param.parameterized.discard_events(self):
            self.camera_r = float(new_val)
        self._trace(f"slider r -> {float(new_val):.3f}")
        self.set_view_point_from_params()

    def _on_camera_az_change(self, event):
        if self._suppress_camera_slider_events:
            return
        self._reset_save_feedback()
        new_val = event.new if hasattr(event, 'new') else self._camera_az_widget.value
        with param.parameterized.discard_events(self):
            self.camera_azimuth = float(new_val)
        self._trace(f"slider az -> {float(new_val):.3f}")
        self.set_view_point_from_params()

    def _on_camera_el_change(self, event):
        if self._suppress_camera_slider_events:
            return
        self._reset_save_feedback()
        new_val = event.new if hasattr(event, 'new') else self._camera_el_widget.value
        with param.parameterized.discard_events(self):
            self.camera_elevation = float(new_val)
        self._trace(f"slider el -> {float(new_val):.3f}")
        self.set_view_point_from_params()


    def _on_camera_r_drag(self, event):
        if self._suppress_camera_slider_events:
            return
        old = event.old if hasattr(event, 'old') else None
        new = event.new if hasattr(event, 'new') else self._camera_r_widget.value
        if old != new:
            self._reset_save_feedback()
            self._trace(f"slider r mouse {float(new):.3f}")

    def _on_camera_az_drag(self, event):
        if self._suppress_camera_slider_events:
            return
        old = event.old if hasattr(event, 'old') else None
        new = event.new if hasattr(event, 'new') else self._camera_az_widget.value
        if old != new:
            self._reset_save_feedback()
            self._trace(f"slider az mouse {float(new):.3f}")

    def _on_camera_el_drag(self, event):
        if self._suppress_camera_slider_events:
            return
        old = event.old if hasattr(event, 'old') else None
        new = event.new if hasattr(event, 'new') else self._camera_el_widget.value
        if old != new:
            self._reset_save_feedback()
            self._trace(f"slider el mouse {float(new):.3f}")

    def _on_height_change_bk(self, attr, old, new):
        self._on_height_change(type('E', (), {'new': new}))

    def _on_width_change_bk(self, attr, old, new):
        self._on_width_change(type('E', (), {'new': new}))

    def _on_camera_r_change_bk(self, attr, old, new):
        self._on_camera_r_change(type('E', (), {'new': new}))

    def _on_camera_az_change_bk(self, attr, old, new):
        self._on_camera_az_change(type('E', (), {'new': new}))

    def _on_camera_el_change_bk(self, attr, old, new):
        self._on_camera_el_change(type('E', (), {'new': new}))

    def _set_widget_value_silent(self, widget, value):
        if widget is None:
            return
        if bool(getattr(self, "_suppress_widget_callbacks", False)):
            try:
                widget.value = value
                try:
                    widget.param.trigger("value")
                except Exception:
                    pass
                return
            except Exception:
                pass
        try:
            if isinstance(widget, pn.widgets.FloatSlider):
                widget.value = float(value)
                try:
                    widget.param.trigger("value")
                except Exception:
                    pass
                return
            if isinstance(widget, pn.widgets.ColorPicker):
                widget.value = value
                try:
                    widget.param.trigger("value")
                except Exception:
                    pass
                return
        except Exception:
            pass
        try:
            with param.parameterized.discard_events(widget):
                widget.value = value
        except Exception:
            try:
                widget.value = value
            except Exception:
                pass

    def _set_select_value_silent(self, widget, value):
        if widget is None:
            return
        try:
            options = list(getattr(widget, "options", []))
            if options and value not in options:
                options.append(value)
                options = sorted(set(options), key=str.lower)
                with param.parameterized.discard_events(widget):
                    widget.options = options
        except Exception:
            pass
        self._set_widget_value_silent(widget, value)

    def _settings_dict(self):
        vis = getattr(self, "vis", None)
        payload = {
            "schema_version": 2,
            "gui": {
                "height": int(self.height),
                "width": int(self.width),
                "force_3d": bool(self.force_3d),
                "camera_r": float(self.camera_r),
                "camera_azimuth": float(self.camera_azimuth),
                "camera_elevation": float(self.camera_elevation),
                "camera_params": dict(self.camera_params),
                "display_border": bool(self.display_border),
                "display_border_color": str(self.display_border_color),
                "display_border_width": float(self.display_border_width),
                "hide_problematic_camera_modebar_buttons": bool(self.hide_problematic_camera_modebar_buttons),
                "allow_signal": bool(self.allow_signal),
                "signal_target": str(self.signal_target),
                "signal_display_option": str(self.signal_display_option),
                "signal_cmap": str(self.signal_cmap),
                "node_signal_enable": bool(self.node_signal_enable),
                "node_signal_colorize": bool(self.node_signal_colorize),
                "node_signal_vertical_bars": bool(self.node_signal_vertical_bars),
                "node_signal_height": bool(self.node_signal_height),
                "edge_signal_enable": bool(self.edge_signal_enable),
                "edge_signal_colorize": bool(self.edge_signal_colorize),
                "edge_signal_width": bool(self.edge_signal_width),
                "edge_signal_width_scale": float(self.edge_signal_width_scale),
                "node_signal_cmap": str(self.node_signal_cmap),
                "edge_signal_cmap": str(self.edge_signal_cmap),
                "node_signal_height_scale": float(self.node_signal_height_scale),
                "signal_marker_size": float(self.signal_marker_size),
                "signal_bar_width": float(self.signal_bar_width),
            },
            "vis": {
                "node_color": getattr(vis, "node_color", None),
                "node_cmap": getattr(vis, "node_cmap", None),
                **{f"{prefix}_{suffix}": getattr(vis, f"{prefix}_{suffix}", None)
                   for prefix in ("node", "edge", "signal")
                   for suffix in ("clim", "color_center", "color_mode", "colorbar_title", "showscale")},
                "signal_cmap": getattr(vis, "signal_cmap", None),
                "node_size": getattr(vis, "node_size", None),
                "node_opacity": getattr(vis, "node_opacity", None),
                "node_line_width": getattr(vis, "node_line_width", None),
                "show_nodes": getattr(vis, "show_nodes", None),
                "show_node_labels": getattr(vis, "show_node_labels", None),
                "node_symbol": getattr(vis, "node_symbol", None),
                "node_textposition": getattr(vis, "node_textposition", None),
                "node_textfont": dict(getattr(vis, "node_textfont", {})) if isinstance(getattr(vis, "node_textfont", {}), dict) else getattr(vis, "node_textfont", None),
                "edge_color": getattr(vis, "edge_color", None),
                "edge_cmap": getattr(vis, "edge_cmap", None),
                "edge_width": getattr(vis, "edge_width", None),
                "edge_opacity": getattr(vis, "edge_opacity", None),
                "show_edges": getattr(vis, "show_edges", None),
                "show_arrows": getattr(vis, "show_arrows", None),
                "arrow_scale_factor": getattr(vis, "arrow_scale_factor", None),
                "arrow_params": dict(getattr(vis, "arrow_params", {})) if isinstance(getattr(vis, "arrow_params", {}), dict) else getattr(vis, "arrow_params", None),
                "separate_reciprocal_edges": getattr(vis, "separate_reciprocal_edges", None),
                "reciprocal_edge_curve_strength": getattr(vis, "reciprocal_edge_curve_strength", None),
                "self_loop_scale": getattr(vis, "self_loop_scale", None),
                "cache_edge_traces": getattr(vis, "cache_edge_traces", None),
                "lock_scene_on_update": getattr(vis, "lock_scene_on_update", None),
                "display_border": getattr(vis, "display_border", None),
                "display_border_color": getattr(vis, "display_border_color", None),
                "display_border_width": getattr(vis, "display_border_width", None),
            },
        }

        inputs, history = export_color_settings(vis)
        payload["vis"].update(inputs)
        payload["category_history"] = history
        return payload

    def _settings_download_callback(self):
        payload = self._settings_dict()
        return io.BytesIO(json.dumps(payload, indent=2).encode("utf-8"))

    def save_settings(self, path=None):
        self._require_open()
        payload = self._settings_dict()
        if path is None:
            return payload
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        return payload

    def load_settings(self, settings_or_path):
        self._require_open()
        if isinstance(settings_or_path, (str, bytes, os.PathLike)):
            with open(settings_or_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
        elif isinstance(settings_or_path, dict):
            payload = settings_or_path
        else:
            raise TypeError("settings_or_path must be a dict or a filesystem path.")

        version = payload.get("schema_version", 1)
        if type(version) is not int or version not in (1, 2):
            raise ValueError("Unsupported settings schema_version; expected 1 or 2")
        if not isinstance(payload.get("gui", {}), dict) or not isinstance(payload.get("vis", {}), dict):
            raise ValueError("Settings gui and vis must be mappings")
        gui = dict(payload.get("gui", {}))
        vis = dict(payload.get("vis", {}))
        # Legacy files intentionally migrate from current entity order, not receiver history.
        history = payload.get("category_history") if version == 2 else {}
        registries = validate_color_settings(self.vis, vis, history)
        self._trace(
            f"load_settings start force3d={gui.get('force_3d', None)} "
            f"vis.node_color={vis.get('node_color', None)} vis.edge_color={vis.get('edge_color', None)} "
            f"vis.text_color={((vis.get('node_textfont') or {}).get('color') if isinstance(vis.get('node_textfont', {}), dict) else None)}"
        )

        # Runtime signal payload is intentionally not persisted in settings.
        # Clear stale in-memory signal state so loaded style values are honored.
        self.signal = None
        self.vis.signal_values = None
        self.vis.signal_max_value = 1.0
        self.vis._cache_state.invalidate_signals()

        self._loading_settings = True
        self._inhibit_render = True
        self._suppress_widget_callbacks = True
        self._suppress_camera_slider_events = True
        try:
            if "force_3d" in gui and bool(gui["force_3d"]) != bool(self.force_3d):
                self._toggle_dimension(value=bool(gui["force_3d"]), render=False)

            for key in ("height", "width"):
                if key in gui:
                    with param.parameterized.discard_events(self):
                        setattr(self, key, int(gui[key]))
            self._set_widget_value_silent(getattr(self, "_height_widget", None), int(self.height))
            self._set_widget_value_silent(getattr(self, "_width_widget", None), int(self.width))

            for key in ("display_border", "hide_problematic_camera_modebar_buttons", "allow_signal"):
                if key in gui:
                    with param.parameterized.discard_events(self):
                        setattr(self, key, bool(gui[key]))
            for key in ("display_border_color", "signal_target", "signal_display_option", "signal_cmap"):
                if key in gui:
                    with param.parameterized.discard_events(self):
                        setattr(self, key, str(gui[key]))
            for key in ("display_border_width",):
                if key in gui:
                    with param.parameterized.discard_events(self):
                        setattr(self, key, float(gui[key]))

            for key in (
                "node_signal_enable", "node_signal_colorize", "node_signal_vertical_bars", "node_signal_height",
                "edge_signal_enable", "edge_signal_colorize", "edge_signal_width",
            ):
                if key in gui:
                    with param.parameterized.discard_events(self):
                        setattr(self, key, bool(gui[key]))
            for key in ("edge_signal_width_scale", "node_signal_height_scale", "signal_marker_size", "signal_bar_width"):
                if key in gui:
                    with param.parameterized.discard_events(self):
                        setattr(self, key, float(gui[key]))
            for key in ("node_signal_cmap", "edge_signal_cmap"):
                if key in gui:
                    with param.parameterized.discard_events(self):
                        setattr(self, key, str(gui[key]))

            cam = None
            if "camera_params" in gui:
                cam = self._normalize_camera(gui.get("camera_params"), use_default=False)
            if cam is None:
                r = float(gui.get("camera_r", self.camera_r))
                az = float(gui.get("camera_azimuth", self.camera_azimuth))
                el = float(gui.get("camera_elevation", self.camera_elevation))
                with param.parameterized.discard_events(self):
                    self.camera_r = r
                    self.camera_azimuth = az
                    self.camera_elevation = el
                self._apply_camera_params()
                cam = self._normalize_camera(self.camera_params)
            else:
                eye = cam.get("eye", {})
                r, az, el = self._camera_to_rae(cam)
                with param.parameterized.discard_events(self):
                    self.camera_r = float(r)
                    self.camera_azimuth = float(az)
                    self.camera_elevation = float(el)
                    self.camera_params = {
                        "up": dict(cam.get("up", {"x": 0.0, "y": 0.0, "z": 1.0})),
                        "center": dict(cam.get("center", {"x": 0.0, "y": 0.0, "z": 0.0})),
                        "eye": {"x": float(eye.get("x", 0.0)), "y": float(eye.get("y", 0.0)), "z": float(eye.get("z", 1.0))},
                    }
            if hasattr(self, "vis") and self.vis is not None:
                with param.parameterized.discard_events(self.vis):
                    self.vis.camera_view = dict(self.camera_params)
            self._set_widget_value_silent(getattr(self, "_camera_r_widget", None), float(self.camera_r))
            self._set_widget_value_silent(getattr(self, "_camera_az_widget", None), float(self.camera_azimuth))
            self._set_widget_value_silent(getattr(self, "_camera_el_widget", None), float(self.camera_elevation))

            vis_bool_keys = [
                "show_nodes", "show_node_labels", "show_edges", "show_arrows",
                "separate_reciprocal_edges", "cache_edge_traces", "lock_scene_on_update",
                "display_border",
            ]
            vis_float_keys = [
                "node_size", "node_opacity", "node_line_width", "edge_width", "edge_opacity",
                "arrow_scale_factor", "reciprocal_edge_curve_strength", "self_loop_scale", "display_border_width",
            ]
            vis_str_keys = ["node_symbol", "node_textposition", "display_border_color"]
            if hasattr(self, "vis") and self.vis is not None:
                with param.parameterized.discard_events(self.vis):
                    for prefix in ("node", "edge", "signal"):
                        for suffix in ("clim", "color_center", "color_mode", "colorbar_title", "showscale", "cmap"):
                            key = f"{prefix}_{suffix}"
                            if key in vis:
                                value = vis[key]
                                if suffix == "clim" and value is not None:
                                    value = tuple(value)
                                setattr(self.vis, key, value)
                    for key in vis_bool_keys:
                        if key in vis and vis[key] is not None:
                            setattr(self.vis, key, bool(vis[key]))
                    for key in vis_float_keys:
                        if key in vis and vis[key] is not None:
                            setattr(self.vis, key, float(vis[key]))
                    for key in vis_str_keys:
                        if key in vis and vis[key] is not None:
                            setattr(self.vis, key, str(vis[key]))
                    if "node_color" in vis and vis["node_color"] is not None:
                        self.vis.node_color = vis["node_color"]
                    if "edge_color" in vis and vis["edge_color"] is not None:
                        self.vis.edge_color = vis["edge_color"]
                    for attribute in ("signal_node_color", "signal_edge_color"):
                        if attribute in vis:
                            setattr(self.vis, attribute, vis[attribute])
                    if "arrow_params" in vis and isinstance(vis["arrow_params"], dict):
                        self.vis.arrow_params = dict(vis["arrow_params"])
                    if "node_textfont" in vis and isinstance(vis["node_textfont"], dict):
                        self.vis.node_textfont = dict(vis["node_textfont"])
                # When settings are applied under discard_events, param watchers do
                # not fire. Recompute color caches explicitly so rendered traces use
                # loaded colors immediately.
                try:
                    self.vis._set_node_color()
                except Exception:
                    pass
                try:
                    self.vis._set_edge_color()
                except Exception:
                    pass
            self._trace(
                f"load_settings vis_applied node_color={getattr(self.vis, 'node_color', None)} "
                f"edge_color={getattr(self.vis, 'edge_color', None)} "
                f"text_color={((getattr(self.vis, 'node_textfont', {}) or {}).get('color') if isinstance(getattr(self.vis, 'node_textfont', {}), dict) else None)}"
            )

            # Sync widget state from loaded vis/gui values.
            self._set_widget_value_silent(getattr(self, "_node_color_widget", None), self._node_color_to_hex(vis.get("node_color", getattr(self.vis, "node_color", "#add8e6"))))
            self._set_select_value_silent(getattr(self, "_node_cmap_widget", None), str(vis.get("node_cmap", getattr(self.vis, "node_cmap", "viridis"))))
            self._set_widget_value_silent(getattr(self, "_node_show_widget", None), bool(vis.get("show_nodes", getattr(self.vis, "show_nodes", True))))
            self._set_widget_value_silent(getattr(self, "_node_show_labels_widget", None), bool(vis.get("show_node_labels", getattr(self.vis, "show_node_labels", True))))
            self._set_widget_value_silent(getattr(self, "_node_size_widget", None), round(float(self._as_float(vis.get("node_size", getattr(self.vis, "node_size", 15.0)), 15.0)), 2))
            self._set_widget_value_silent(getattr(self, "_node_opacity_widget", None), round(float(self._as_float(vis.get("node_opacity", getattr(self.vis, "node_opacity", 1.0)), 1.0)), 2))
            self._set_widget_value_silent(getattr(self, "_node_line_width_widget", None), round(float(self._as_float(vis.get("node_line_width", getattr(self.vis, "node_line_width", 1.0)), 1.0)), 2))
            symbol = self._sanitize_node_symbol(vis.get("node_symbol", getattr(self.vis, "node_symbol", "circle")))
            self._set_select_value_silent(getattr(self, "_node_symbol_widget", None), symbol)
            self._set_select_value_silent(getattr(self, "_node_textposition_widget", None), str(vis.get("node_textposition", getattr(self.vis, "node_textposition", "middle center"))))
            node_textfont = vis.get("node_textfont", getattr(self.vis, "node_textfont", {}))
            if not isinstance(node_textfont, dict):
                node_textfont = {}
            self._set_widget_value_silent(getattr(self, "_node_textfont_color_widget", None), self._node_color_to_hex(node_textfont.get("color", "black")))
            self._set_widget_value_silent(getattr(self, "_node_textfont_size_widget", None), max(1.0, round(float(self._as_float(node_textfont.get("size", 14.0), 14.0)), 2)))
            self._set_select_value_silent(getattr(self, "_node_textfont_family_select_widget", None), str(node_textfont.get("family", "Arial")))

            # Keep node and node-text colors deterministic after load by
            # normalizing from payload -> vis -> widgets.
            loaded_node_color = vis.get("node_color", getattr(self.vis, "node_color", None))
            if isinstance(loaded_node_color, str):
                try:
                    with param.parameterized.discard_events(self.vis):
                        self.vis.node_color = str(loaded_node_color)
                except Exception:
                    try:
                        self.vis.node_color = str(loaded_node_color)
                    except Exception:
                        pass
                self._set_widget_value_silent(
                    getattr(self, "_node_color_widget", None),
                    self._node_color_to_hex(str(loaded_node_color)),
                )

            loaded_text_color = node_textfont.get("color", None)
            if isinstance(loaded_text_color, str):
                current_textfont = getattr(self.vis, "node_textfont", {})
                if not isinstance(current_textfont, dict):
                    current_textfont = {}
                new_textfont = dict(current_textfont)
                new_textfont["color"] = str(loaded_text_color)
                try:
                    with param.parameterized.discard_events(self.vis):
                        self.vis.node_textfont = new_textfont
                except Exception:
                    try:
                        self.vis.node_textfont = new_textfont
                    except Exception:
                        pass
                self._set_widget_value_silent(
                    getattr(self, "_node_textfont_color_widget", None),
                    self._node_color_to_hex(str(loaded_text_color)),
                )

            self._set_widget_value_silent(getattr(self, "_edge_show_widget", None), bool(vis.get("show_edges", getattr(self.vis, "show_edges", True))))
            self._set_show_arrows_widget_values(bool(vis.get("show_arrows", getattr(self.vis, "show_arrows", False))))
            self._set_widget_value_silent(getattr(self, "_edge_color_widget", None), self._node_color_to_hex(vis.get("edge_color", getattr(self.vis, "edge_color", "#a9a9a9"))))
            self._set_select_value_silent(getattr(self, "_edge_cmap_widget", None), str(vis.get("edge_cmap", getattr(self.vis, "edge_cmap", "viridis"))))
            self._set_widget_value_silent(getattr(self, "_edge_width_widget", None), round(float(self._as_float(vis.get("edge_width", getattr(self.vis, "edge_width", 2.0)), 2.0)), 2))
            self._set_widget_value_silent(getattr(self, "_edge_opacity_widget", None), round(float(self._as_float(vis.get("edge_opacity", getattr(self.vis, "edge_opacity", 0.8)), 0.8)), 2))
            self._set_widget_value_silent(getattr(self, "_arrow_scale_widget", None), round(float(self._as_float(vis.get("arrow_scale_factor", getattr(self.vis, "arrow_scale_factor", 1.0)), 1.0)), 2))
            arrow_params = vis.get("arrow_params", getattr(self.vis, "arrow_params", {}))
            arrow_opacity = 1.0
            if isinstance(arrow_params, dict):
                arrow_opacity = float(self._as_float(arrow_params.get("arrow_opacity", 1.0), 1.0))
            self._set_widget_value_silent(getattr(self, "_arrow_opacity_widget", None), round(min(1.0, max(0.0, arrow_opacity)), 2))
            self._set_widget_value_silent(getattr(self, "_reciprocal_edge_curve_strength_widget", None), round(max(0.0, float(self._as_float(vis.get("reciprocal_edge_curve_strength", getattr(self.vis, "reciprocal_edge_curve_strength", 0.12)), 0.12))), 2))
            self._set_widget_value_silent(getattr(self, "_self_loop_scale_widget", None), round(max(0.0, float(self._as_float(vis.get("self_loop_scale", getattr(self.vis, "self_loop_scale", 1.0)), 1.0))), 2))
            self._trace(
                f"load_settings widgets_applied node_widget={getattr(getattr(self, '_node_color_widget', None), 'value', None)} "
                f"edge_widget={getattr(getattr(self, '_edge_color_widget', None), 'value', None)} "
                f"text_widget={getattr(getattr(self, '_node_textfont_color_widget', None), 'value', None)}"
            )

            # Enforce new reciprocal behavior: separation is on iff strength > 0.
            try:
                curve_now = float(self._as_float(getattr(self.vis, "reciprocal_edge_curve_strength", 0.0), 0.0))
                has_recip = self._has_reciprocal_edges_in_graph()
                self.vis.separate_reciprocal_edges = bool(has_recip and curve_now > 0.0)
            except Exception:
                pass
            self._normalize_signal_controls(set(gui))
            self._sync_signal_preset_widgets()
        finally:
            self._loading_settings = False
            self._inhibit_render = False
            self._suppress_widget_callbacks = False
            self._suppress_camera_slider_events = False

        self.vis._category_indices = registries
        self.vis._color_inputs.clear()
        self.vis._color_channels.clear()
        self.vis._color_scales.clear()
        self._sync_node_symbol_ui_state()
        self._sync_camera_ui_state()
        self._sync_display_control_state_from_vis()
        self._trace("load_settings pre_render")
        self._gui_camera_revision += 1
        self._render()
        self._trace("load_settings end")
        return payload

    def _on_settings_upload_change(self, event):
        raw = getattr(event, "new", None)
        if not raw:
            return
        raw_bytes = None
        try:
            if isinstance(raw, bytes):
                raw_bytes = raw
            elif isinstance(raw, memoryview):
                raw_bytes = raw.tobytes()
            elif isinstance(raw, str):
                raw_bytes = raw.encode("utf-8")
            else:
                raw_bytes = bytes(raw)
        except Exception:
            raw_bytes = None
        self._trace(
            f"settings_upload start type={type(raw).__name__} "
            f"bytes={len(raw_bytes) if raw_bytes is not None else 'NA'}"
        )
        try:
            if raw_bytes is None:
                raise TypeError(f"Unsupported settings upload payload type: {type(raw).__name__}")
            payload = json.loads(raw_bytes.decode("utf-8"))
            self.load_settings(payload)
            self._trace("settings_upload done")
        except Exception as exc:
            self._trace(f"settings_upload failed: {exc}")
            self._notify_help(f"Failed to load settings: {exc}")



    def _pos2d_to_3d(self, pos2d):
        return {k: (float(pos2d[k][0]), float(pos2d[k][1]), 0.0) for k in pos2d}

    def _pos3d_to_2d(self, pos3d):
        return {k: (float(pos3d[k][0]), float(pos3d[k][1])) for k in pos3d}

    def _coerce_pos_dimension(self, pos, force_3d=None):
        if pos is None:
            return None
        use_3d = self.force_3d if force_3d is None else bool(force_3d)
        lens = {len(v) for v in pos.values()}
        if use_3d:
            if lens == {2}:
                return self._pos2d_to_3d(pos)
            return pos
        if lens == {3}:
            return self._pos3d_to_2d(pos)
        return self._pos3d_to_2d(pos)

    @param.depends('reset_layout', watch=True)
    def custom_layout(self):
        if self._initial_pos is not None:
            self.pos = self._coerce_pos_dimension(self._initial_pos)
            self._refresh_controls()
            self._render()
        elif self.custom_pos is not None:
            self.pos = self._coerce_pos_dimension(self.custom_pos)
            self._refresh_controls()
            self._render()
        else:
            self._change_layout()

    @param.depends('layout', watch=True)
    def _change_layout(self):
        pos2d = self.layout(self.G)
        self.pos = self._pos2d_to_3d(pos2d) if self.force_3d else pos2d
        self._refresh_controls()
        self._render()

    def _on_dimension_change(self, event):
        self._toggle_dimension(event=event)

    def _toggle_dimension(self, value=None, event=None, render=True):
        """Prepare one coherent dimensional transition before the update owner flushes."""
        desired = bool(value) if value is not None else (event.new if event is not None else self.force_3d)
        with self.transaction():
            with param.parameterized.discard_events(self):
                self.force_3d = bool(desired)
            self.pos = self._coerce_pos_dimension(self.pos, force_3d=desired)
            self._sync_camera_ui_state()
            target_scale = self._arrow_scale_default_3d if desired else self._arrow_scale_default_2d
            target_scale = max(0.0, float(target_scale))
            with param.parameterized.discard_events(self.vis):
                self.vis.arrow_scale_factor = target_scale
            self._set_widget_value_silent(getattr(self, "_arrow_scale_widget", None), round(target_scale, 2))
            self._sync_effective_box_select()
            self._sync_node_symbol_ui_state()
            self._refresh_controls()
            if render:
                self._render()

    def _on_force3d_button(self, *_):
        self.force_3d = not self.force_3d

    def _sync_camera_ui_state(self):
        label = "Switch to 2D" if bool(self.force_3d) else "Switch to 3D"
        for btn_name in ("_force3d_button", "_camera_force3d_button"):
            btn = getattr(self, btn_name, None)
            if btn is not None:
                try:
                    btn.name = label
                except Exception:
                    pass
        is_3d = bool(self.force_3d)
        for ctrl_name in ("_save_btn", "_restore_btn", "_camera_r_widget", "_camera_az_widget", "_camera_el_widget"):
            ctrl = getattr(self, ctrl_name, None)
            if ctrl is not None:
                try:
                    ctrl.disabled = (not is_3d)
                except Exception:
                    pass

    def show_signal(self, signal):
        self._require_open()
        self.signal = None if signal is None else signal
        if self.allow_signal:
            self._render()

    @staticmethod
    def spherical_to_cartesian(r, azimuth, elevation):
        a = azimuth * math.pi / 180.0
        e = elevation * math.pi / 180.0
        sa = math.sin(a); ca = math.cos(a)
        se = math.sin(e); ce = math.cos(e)
        x = r * ce * ca
        y = r * ce * sa
        z = r * se
        return x, y, z

    def _apply_camera_params(self):
        x, y, z = self.spherical_to_cartesian(self.camera_r, self.camera_azimuth, self.camera_elevation)
        self.camera_params = dict(
            up=dict(x=0, y=0, z=1),
            center=dict(x=0, y=0, z=0),
            eye=dict(x=x, y=y, z=z)
        )

    @param.depends('camera_r', 'camera_azimuth', 'camera_elevation', watch=True)
    def set_view_point_from_params(self):
        self._apply_camera_params()
        if getattr(self, "_loading_settings", False):
            if hasattr(self, 'vis') and self.vis is not None:
                try:
                    self.vis.camera_view = dict(self.camera_params)
                except Exception:
                    pass
            return
        if hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
            self.vis.camera_view = dict(self.camera_params)
            if self._rendering:
                self._pending_render = True
                self._trace("camera update queued (render busy)")
                return
            self._apply_camera_to_pane()
        else:
            self._render()

    @param.depends('height', 'width', watch=True)
    def _update_size(self):
        if self._rendering or getattr(self, "_loading_settings", False):
            return
        self._request_gui_update(size=True)

    def _get_plotly_camera(self):
        cam = None
        source = "none"
        if hasattr(self, '_pane') and self._pane is not None and hasattr(self._pane, '_figure') and self._pane._figure is not None:
            try:
                cam = self._pane._figure.layout.scene.camera
                source = "pane._figure"
            except Exception:
                cam = None
        if cam is None and hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
            try:
                cam = self.vis.fig.layout.scene.camera
                source = "vis.fig"
            except Exception:
                cam = None
        norm = self._normalize_camera(cam, use_default=False)
        if norm is None:
            self._trace(f"get_plotly_camera source={source} camera=None")
        else:
            eye = norm['eye']
            self._trace(f"get_plotly_camera source={source} eye=({eye['x']:.3f},{eye['y']:.3f},{eye['z']:.3f})")
        return cam

    def _get_live_pane_camera(self):
        if not hasattr(self, '_pane') or self._pane is None:
            return None
        cam = None
        if hasattr(self._pane, '_figure') and self._pane._figure is not None:
            try:
                cam = self._pane._figure.layout.scene.camera
            except Exception:
                cam = None
        if cam is None and getattr(self._pane, 'object', None) is not None:
            try:
                cam = self._pane.object.layout.scene.camera
            except Exception:
                cam = None
        return self._normalize_camera(cam, use_default=False)

    def _camera_to_rae(self, camera):
        eye = camera['eye']
        r = math.sqrt(eye['x']**2 + eye['y']**2 + eye['z']**2)
        az = math.degrees(math.atan2(eye['y'], eye['x']))
        el = math.degrees(math.asin(eye['z'] / r)) if r else 0.0
        return r, az, el

    def _set_camera_on_figure(self, fig, camera, uirevision=None):
        if fig is None:
            return
        try:
            if fig.layout.scene.camera.to_plotly_json() == camera:
                return
            fig.update_layout(scene_camera=camera)
            eye = camera.get('eye', {})
            self._trace(f"set scene.camera eye=({eye.get('x', 0.0):.3f},{eye.get('y', 0.0):.3f},{eye.get('z', 0.0):.3f}) uirevision={uirevision}")
        except Exception:
            pass

    def _ensure_3d_uirevision(self, fig):
        if fig is None:
            return
        if not self._is_3d_pos(getattr(self, "pos", None)):
            return
        try:
            revision = f"gui-camera-{self._gui_camera_revision}"
            if fig.layout.uirevision != "gv-camera":
                fig.layout.uirevision = "gv-camera"
            if fig.layout.scene.uirevision != revision:
                fig.layout.scene.uirevision = revision
        except Exception:
            pass

    def _arm_camera_relayout_guard(self, seconds=0.6, reason=""):
        try:
            seconds = max(0.0, float(seconds))
            until = time.monotonic() + seconds
            self._ignore_foreign_camera_relayout_until = max(
                float(getattr(self, "_ignore_foreign_camera_relayout_until", 0.0)),
                until,
            )
            if reason:
                self._trace(f"camera relayout guard {seconds:.2f}s reason={reason}")
        except Exception:
            pass

    def _push_camera_to_frontend(self, camera):
        if self._pane is None:
            return False
        self._gui_camera_revision += 1
        self.vis.fig.update_layout(scene_uirevision=f"gui-camera-{self._gui_camera_revision}")
        payload = self._camera_relayout_payload(camera)
        payload["scene.uirevision"] = f"gui-camera-{self._gui_camera_revision}"
        try:
            self._pane._send_relayout_msg(payload)
            self._trace("frontend relayout push: _send_relayout_msg")
            return True
        except Exception as e_send_relayout:
            self._trace(f"frontend relayout _send_relayout_msg failed: {e_send_relayout}")
            try:
                self._pane._send_update_msg({}, payload, None, None)
                self._trace("frontend relayout push: _send_update_msg")
                return True
            except Exception as e_send_update:
                self._trace(f"frontend relayout _send_update_msg failed: {e_send_update}")
                try:
                    self._pane.relayout_data = payload
                    self._trace("frontend relayout push: relayout_data")
                except Exception as e_relayout_data:
                    self._trace(f"frontend relayout push failed: {e_relayout_data}")
        return False

    def _adopt_camera(self, camera, sync_sliders, write_back=False):
        cam = self._normalize_camera(camera)
        self.camera_params = cam
        eye = cam['eye']
        self._trace(
            f"adopt camera eye=({eye['x']:.3f},{eye['y']:.3f},{eye['z']:.3f}) "
            f"sync_sliders={sync_sliders} write_back={write_back}"
        )
        if hasattr(self, 'vis') and self.vis is not None:
            self.vis.camera_view = dict(cam)
            self._trace("vis.camera_view updated")
            if write_back and getattr(self.vis, 'fig', None) is not None:
                self._set_camera_on_figure(self.vis.fig, cam, uirevision=None)
        # Do not write camera directly to pane.object here; _apply_camera handles
        # frontend transport to avoid duplicate camera transitions.
        if sync_sliders:
            self._sync_camera_sliders_from_params()
        return cam

    def _apply_camera(self, camera, sync_sliders=False):
        if not self._is_3d_pos(self.pos):
            return False
        cam = self._adopt_camera(camera, sync_sliders=sync_sliders, write_back=True)
        if getattr(self, '_rendering', False):
            self._pending_render = True
            self._trace("camera apply queued (render busy)")
            return False
        pushed = False
        if self._pane is not None:
            try:
                self._ignore_relayout_until = max(self._ignore_relayout_until, time.monotonic() + 0.40)
            except Exception:
                pass
            # Guard against delayed stale relayout payloads overriding slider-applied camera.
            self._arm_camera_relayout_guard(1.0, reason="apply_camera")
            # Single frontend transport path for slider/camera updates.
            pushed = bool(self._push_camera_to_frontend(cam))
            if (not pushed) and sync_sliders:
                self._trace("frontend push uncertain; forcing full render sync")
                self._render()
        elif hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
            self._render()
        return pushed

    def _on_save_button(self, *_):
        cam = self._get_live_pane_camera()
        if cam is None:
            cam = self._get_plotly_camera()
        saved = self._normalize_camera(cam, use_default=False)
        if saved is not None:
            self._saved_camera_params = saved
            r, az, el = self._camera_to_rae(self._saved_camera_params)
            self.camera_debug = f"saved r={r:.3f}, az={az:.3f}, el={el:.3f}"
            self._trace(f"SAVE r={r:.3f} az={az:.3f} el={el:.3f}")
        else:
            self._saved_camera_params = dict(self.camera_params)
            r, az, el = self._camera_to_rae(self.camera_params)
            self.camera_debug = f"saved r={r:.3f}, az={az:.3f}, el={el:.3f}"
            self._trace(f"SAVE fallback r={r:.3f} az={az:.3f} el={el:.3f}")
        self._mark_saved_state()

    def _mark_saved_state(self):
        if not hasattr(self, "_save_btn") or self._save_btn is None:
            return
        try:
            self._save_btn.name = "SAVED"
            self._save_btn.button_type = "success"
        except Exception:
            pass

    def _reset_save_feedback(self):
        if not hasattr(self, "_save_btn") or self._save_btn is None:
            return
        try:
            self._save_btn.name = self._save_btn_default_name
            self._save_btn.button_type = self._save_btn_default_type
        except Exception:
            pass

    def _on_restore_button(self, *_):
        if hasattr(self, '_saved_camera_params'):
            cam = self._normalize_camera(self._saved_camera_params)
            r, az, el = self._camera_to_rae(cam)
            self.camera_debug = f"restore saved r={r:.3f}, az={az:.3f}, el={el:.3f}"
            self._trace(f"RESTORE r={r:.3f} az={az:.3f} el={el:.3f}")
            pushed = self._apply_camera(cam, sync_sliders=True)
            self._arm_camera_relayout_guard(1.0, reason="restore")
            # Fallback only when frontend camera transport appears unavailable.
            if not pushed:
                self._render()
            self._mark_saved_state()

    def _apply_camera_to_pane(self):
        if not hasattr(self, 'vis') or getattr(self.vis, 'fig', None) is None:
            return
        # Only applies to 3D views
        if not self._is_3d_pos(self.pos):
            return
        self._trace("apply camera")
        self._apply_camera(self.camera_params, sync_sliders=False)

    def _camera_relayout_payload(self, camera):
        eye = camera.get("eye", {})
        up = camera.get("up", {})
        center = camera.get("center", {})
        return {
            "scene.camera.eye.x": eye.get("x", 0.0),
            "scene.camera.eye.y": eye.get("y", 0.0),
            "scene.camera.eye.z": eye.get("z", 0.0),
            "scene.camera.up.x": up.get("x", 0.0),
            "scene.camera.up.y": up.get("y", 0.0),
            "scene.camera.up.z": up.get("z", 0.0),
            "scene.camera.center.x": center.get("x", 0.0),
            "scene.camera.center.y": center.get("y", 0.0),
            "scene.camera.center.z": center.get("z", 0.0),
        }

    def _normalize_camera(self, cam, use_default=True):
        if cam is None:
            cam = {}

        def _field(container, key):
            if container is None:
                return None
            try:
                if isinstance(container, dict):
                    return container.get(key, None)
            except Exception:
                pass
            try:
                return getattr(container, key, None)
            except Exception:
                return None

        def _point(obj):
            if obj is None:
                return None
            try:
                x = obj.get('x', None)
                y = obj.get('y', None)
                z = obj.get('z', None)
            except Exception:
                try:
                    x = obj['x']; y = obj['y']; z = obj['z']
                except Exception:
                    return None
            if x is None or y is None or z is None:
                return None
            return {
                'x': float(x),
                'y': float(y),
                'z': float(z)
            }
        up = _point(_field(cam, 'up'))
        center = _point(_field(cam, 'center'))
        eye = _point(_field(cam, 'eye'))
        if eye is None and not use_default:
            return None
        if up is None:
            up = {'x': 0.0, 'y': 0.0, 'z': 1.0}
        if center is None:
            center = {'x': 0.0, 'y': 0.0, 'z': 0.0}
        if eye is None:
            eye = {'x': 1.0, 'y': 1.0, 'z': 1.0}
        return {'up': up, 'center': center, 'eye': eye}

    def _sync_camera_sliders_from_params(self):
        eye = self.camera_params['eye']
        r = math.sqrt(eye['x']**2 + eye['y']**2 + eye['z']**2)
        az = math.degrees(math.atan2(eye['y'], eye['x']))
        el = math.degrees(math.asin(eye['z'] / r)) if r else 0.0
        self._set_camera_sliders(r, az, el)

    def _set_camera_sliders(self, r, az, el):
        self._begin_slider_suppression()
        try:
            self._trace(f"sync sliders r={float(r):.3f} az={float(az):.3f} el={float(el):.3f}")
            with param.parameterized.discard_events(self):
                self.camera_r = r
                self.camera_azimuth = az
                self.camera_elevation = el
            if hasattr(self, '_camera_r_widget'):
                self._set_panel_slider_value(self._camera_r_widget, r)
                self._set_panel_slider_value(self._camera_az_widget, az)
                self._set_panel_slider_value(self._camera_el_widget, el)
        finally:
            self._suppress_camera_slider_events = False

    def _extract_camera_from_relayout(self, relayout_data):
        if not relayout_data:
            return None
        if 'scene.camera' in relayout_data:
            cam = relayout_data['scene.camera']
        else:
            cam = {}
            for key, val in relayout_data.items():
                parts = key.split('.')
                if len(parts) < 3 or parts[0] != 'scene' or parts[1] != 'camera':
                    continue
                sub = cam
                for p in parts[2:-1]:
                    sub = sub.setdefault(p, {})
                sub[parts[-1]] = val
        if not cam or 'eye' not in cam:
            return None
        up = cam.get('up', None)
        center = cam.get('center', None)
        if up is None:
            up = self.camera_params.get('up', {'x': 0, 'y': 0, 'z': 1})
        if center is None:
            center = self.camera_params.get('center', {'x': 0, 'y': 0, 'z': 0})
        eye = cam.get('eye', None)
        if eye is None:
            eye = self.camera_params.get('eye', {'x': 0, 'y': 0, 'z': 1})
        try:
            return {
                'up': {'x': float(up['x']), 'y': float(up['y']), 'z': float(up['z'])},
                'center': {'x': float(center['x']), 'y': float(center['y']), 'z': float(center['z'])},
                'eye': {'x': float(eye['x']), 'y': float(eye['y']), 'z': float(eye['z'])}
            }
        except Exception:
            return None

    def _relayout_has_camera(self, relayout_data):
        if not isinstance(relayout_data, dict):
            return False
        if 'scene.camera' in relayout_data:
            return True
        for key in relayout_data.keys():
            if isinstance(key, str) and key.startswith('scene.camera.'):
                return True
        return False

    def _camera_close(self, cam, ref, tol=1e-6):
        try:
            for key in ('up', 'center', 'eye'):
                for comp in ('x', 'y', 'z'):
                    if abs(float(cam[key][comp]) - float(ref[key][comp])) > tol:
                        return False
        except Exception:
            return False
        return True

    def _on_relayout(self, event):
        if self.closed:
            return
        payload = event.new or {}
        keys = list(payload.keys())
        now = time.monotonic()
        self.relayout_debug = f"relayout event: keys={keys} ignore_until={self._ignore_relayout_until:.3f}"
        self._trace(f"relayout keys={keys}")
        if self._ignore_relayout:
            return
        # Modebar drag-tool changes can emit dragmode plus camera fields.
        # Treat these as tool-state events (not camera movement) to prevent jumps.
        has_dragmode_change = any(
            isinstance(k, str) and (k == "dragmode" or k.endswith(".dragmode"))
            for k in keys
        )
        if has_dragmode_change and not self._relayout_has_camera(payload):
            self._trace("relayout ignored (dragmode-only change)")
            return
        cam = self._extract_camera_from_relayout(payload)
        if cam is None:
            return
        if (
            now < float(getattr(self, "_ignore_foreign_camera_relayout_until", 0.0))
            and not has_dragmode_change
            and not self._camera_close(cam, self.camera_params, tol=1e-3)
        ):
            self._trace("relayout ignored (guarded foreign camera event)")
            return
        if now < self._ignore_relayout_until and self._camera_close(cam, self.camera_params):
            self._trace("relayout ignored (self-trigger)")
            return
        self._reset_save_feedback()
        self._adopt_camera(cam, sync_sliders=True, write_back=False)
        eye = cam['eye']
        self._trace(f"relayout cam eye=({eye['x']:.3f},{eye['y']:.3f},{eye['z']:.3f})")

    def _on_camera_bridge_change(self, event):
        # Bridge path disabled in this checkpoint; relayout path is authoritative.
        return

    def _install_camera_bridge(self):
        # Bridge path disabled in this checkpoint; relayout path is authoritative.
        return

    @contextmanager
    def transaction(self):
        """Coalesce GUI update requests; assignments are immediate, not rolled back."""
        self._require_open()
        previous = set(self._gui_pending)
        self._gui_update_depth += 1
        try:
            yield self
        except BaseException:
            if not self.closed:
                self._gui_pending = previous
            raise
        finally:
            self._gui_update_depth -= 1
        if not self.closed and not self._gui_update_depth:
            self._flush_gui_updates()

    def update(self, nodes=True, edges=True, arrows=True, signal=True, rebuild=False):
        """Publish renderer edits through the GUI owner, or queue them in a transaction."""
        self._require_open()
        self._request_gui_update(nodes=nodes, edges=edges, arrows=arrows,
                                 signal=signal, full=rebuild)
        return getattr(self.vis, "fig", None)

    def _request_gui_update(self, **flags):
        if self.closed or not hasattr(self, "vis") or self.vis is None:
            return
        self._gui_pending.update(key for key, enabled in flags.items() if enabled)
        if not self._gui_update_depth and not self._gui_updating:
            self._flush_gui_updates()

    def _flush_gui_updates(self):
        if self.closed or self._gui_updating or self._gui_update_depth or self._inhibit_render:
            return
        while not self.closed and self._gui_pending:
            pending, self._gui_pending = self._gui_pending, set()
            self._gui_updating = self._rendering = True
            suppressed = self._suppress_widget_callbacks
            self._suppress_widget_callbacks = True
            try:
                if "full" in pending or getattr(self.vis, "fig", None) is None:
                    self._build_figure()
                else:
                    palette_only = pending == {"node_palette"} and self.vis._update_node_palette()
                    if not palette_only and pending.intersection({"nodes", "node_palette", "edges", "arrows", "signal"}):
                        self.vis.update(nodes=bool(pending.intersection({"nodes", "node_palette"})), edges="edges" in pending,
                                        arrows="arrows" in pending, signal="signal" in pending,
                                        refresh=False)
                    if "size" in pending:
                        self.vis.fig_size = (int(self.height), int(self.width))
                        self.vis.fig.update_layout(height=int(self.height), width=int(self.width))
                    if self._is_3d_pos(self.pos):
                        camera = self._normalize_camera(self.camera_params, use_default=False)
                        if camera is not None:
                            self.vis.camera_view = dict(camera)
                            self._set_camera_on_figure(self.vis.fig, camera, uirevision=None)
                self._publish_figure()
            finally:
                self._gui_updating = self._rendering = False
                self._suppress_widget_callbacks = suppressed or self.closed
            if self._pending_render:
                self._pending_render = False
                self._apply_camera_to_pane()

    def _render(self):
        self._request_gui_update(full=True)

    def _signal_presentation(self):
        """Prepare reversible overrides; public renderer Params remain base styles."""
        overrides, traces, positions = {}, None, self.pos
        if not self.vis.show_signal or (self.vis.dense_graph_mode and self.vis.dense_graph_hide_signal):
            return overrides, traces, positions
        if self.signal is None or not isinstance(self.signal, dict):
            return overrides, traces, positions
        keys = set(self.signal)
        if keys <= set(self.G.nodes()):
            prefix, entities = "node", list(self.G.nodes())
        elif keys <= set(self.G.edges()):
            prefix, entities = "edge", list(self.G.edges())
        else:
            raise ValueError("signal keys must identify graph nodes or edges")
        if not getattr(self, f"{prefix}_signal_enable"):
            return overrides, traces, positions
        colorize = getattr(self, f"{prefix}_signal_colorize")
        bars = prefix == "node" and self.node_signal_vertical_bars
        widths = prefix == "edge" and self.edge_signal_width
        height = prefix == "node" and self.node_signal_height
        if not (colorize or bars or widths or height):
            return overrides, traces, positions
        try:
            raw_values = np.asarray([self.signal[entity] for entity in entities])
            if np.iscomplexobj(raw_values):
                raise ValueError("complex samples are not real displacements")
            values = raw_values.astype(float)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{prefix} signal requires one real numeric value per {prefix}") from error
        if values.shape != (len(entities),) or not np.isfinite(values).all():
            raise ValueError(f"{prefix} signal requires one finite scalar per {prefix}")
        signal = dict(zip(entities, values))
        if colorize:
            overrides.update({f"{prefix}_color": signal,
                              f"{prefix}_color_mode": "numeric",
                              f"{prefix}_cmap": _canonical_cmap_name(getattr(self, f"{prefix}_signal_cmap"))})
        if (height or bars) and entities:
            base, tips = _signal_geometry(entities, self.pos, values,
                                          self.node_signal_height_scale if height else 1.0)
            if height:
                positions = {node: tuple(float(value) for value in point)
                             for node, point in zip(entities, tips)}
            if bars:
                traces = _signal_bar_traces(entities, base, tips, values,
                                           line_color="darkred", marker_color="darkred",
                                           colorscale=self.node_signal_cmap,
                                           width=self.signal_bar_width, size=self.signal_marker_size)
                if base.shape[1] == 3:
                    low = np.minimum(base.min(axis=0), tips.min(axis=0))
                    high = np.maximum(base.max(axis=0), tips.max(axis=0))
                    overrides["_signal_bounds"] = {axis: (float(a), float(b))
                                                    for axis, a, b in zip("xyz", low, high)}
        if widths:
            maximum = max(0.5, 6.0 * float(self.edge_signal_width_scale))
            overrides["edge_width"] = compute_edge_width(signal, min_width=0.5, max_width=maximum)
        return overrides, traces, positions

    def _build_figure(self):
        overrides, signal_traces, positions = self._signal_presentation()
        self.vis._presentation_overrides = overrides
        self._sync_effective_box_select()
        self._sync_display_control_state_from_vis()
        size_now = (int(self.height), int(self.width))
        with param.parameterized.discard_events(self.vis):
            self.vis.fig_size = size_now
            self.vis.camera_view = self.camera_params
            if positions is not None:
                self.vis.modify_pos(positions)

        self.vis.create_figure()
        # Basic construction is lazy about signals; a GUI rebuild preserves active layers.
        if self.vis.signal_values is not None:
            self.vis.update(nodes=False, edges=False, arrows=False, signal=True, refresh=False)
        self._ensure_3d_uirevision(getattr(self.vis, "fig", None))
        if signal_traces:
            self.vis.fig.add_traces(self.vis._tag_traces("gui_signal", signal_traces))

    def _publish_figure(self):
        """The single GUI owner of complete figure publication and pane settings."""
        if self.closed:
            return
        self._sync_effective_box_select()
        self._sync_display_control_state_from_vis()
        self._ensure_3d_uirevision(self.vis.fig)
        config = self.vis._plotly_config()
        if self.hide_problematic_camera_modebar_buttons:
            config["modeBarButtonsToRemove"] = sorted(set(config.get("modeBarButtonsToRemove", [])) |
                                                      {"zoom3d", "orbitRotation", "tableRotation"})
        self._ignore_relayout = True
        try:
            if self._pane is None:
                self._pane = CameraPreservingPlotly(self.vis.fig, config=config, link_figure=False)
                self._pane_subscriptions.watch(self._pane, self._on_relayout, "relayout_data")
            else:
                if self._pane.config != config:
                    self._pane.config = config
                if self._pane.object is self.vis.fig:
                    self._pane.param.trigger("object")
                else:
                    self._pane.object = self.vis.fig
            if self.closed:
                return
            self._pane.param.update(height=int(self.height), width=int(self.width), sizing_mode="fixed")
            show, color, width = self._effective_border_settings()
            self._pane.styles = ({"border": f"{int(width)}px solid {color}", "padding": "4px",
                                  "box-sizing": "border-box"} if show and width > 0 else {})
            self._pane.margin = (12, 12, 12, 12)
            self.controls.height = int(self.height) + 32
            self.controls.width = 320
            self._height_widget.value = int(self.height)
            self._width_widget.value = int(self.width)
            self._last_size = (int(self.height), int(self.width))
        finally:
            self._ignore_relayout = False

    def _flush_pane_after_load(self):
        self._request_gui_update(config=True)

    def _schedule_post_load_refresh(self):
        # Loading now publishes synchronously through the same GUI owner.
        return

    def view(self):
        """Return the stable GUI layout; reading the view performs no updates."""
        self._require_open()
        if self._view_layout is None:
            prewarm = self._prewarm_pane or pn.Spacer(height=1, width=1, visible=False)
            self._view_layout = _LifecycleRow(self, self.controls,
                pn.Column(prewarm, pn.Spacer(height=20), self._help_message_pane, self._pane),
                sizing_mode="stretch_height")
        return self._view_layout

    def __panel__(self):
        return self.view()

    def debug_loop_traces(self, tol=1e-6):
        """
        Prints and returns figure trace diagnostics for self-loop visibility.

        Args:
            tol (float): Tolerance for considering a segment closed.

        Returns:
            dict: Summary of traces and detected loop-like segments.
        """
        out = {
            "loop_edges": [],
            "trace_count": 0,
            "traces": [],
        }
        vis = getattr(self, "vis", None)
        fig = getattr(vis, "fig", None)
        if fig is None:
            print("No figure found: gui.vis.fig is None")
            return out

        if vis is not None and hasattr(vis, "edge_list"):
            out["loop_edges"] = [e for e in vis.edge_list if len(e) == 2 and e[0] == e[1]]
        out["trace_count"] = len(fig.data)

        print(f"Self-loop edges in graph: {out['loop_edges'] if out['loop_edges'] else 'None'}")
        print(f"Total traces: {out['trace_count']}")

        def _split_segments_xyz(x, y, z=None):
            segs = []
            cur = []
            z_iter = z if z is not None else [None] * len(x)
            for xi, yi, zi in zip(x, y, z_iter):
                if xi is None or yi is None:
                    if cur:
                        segs.append(cur)
                        cur = []
                else:
                    cur.append((float(xi), float(yi), None if zi is None else float(zi)))
            if cur:
                segs.append(cur)
            return segs

        for i, t in enumerate(fig.data):
            name = getattr(t, "name", None)
            ttype = getattr(t, "type", None)
            line = getattr(t, "line", None)
            color = getattr(line, "color", None) if line is not None else None
            width = getattr(line, "width", None) if line is not None else None
            opacity = getattr(t, "opacity", None)

            trace_info = {
                "index": i,
                "name": name,
                "type": ttype,
                "color": color,
                "width": width,
                "opacity": opacity,
                "segments": [],
            }
            print(f"\nTrace {i}: name={name!r}, type={ttype!r}, color={color}, width={width}, opacity={opacity}")

            if name == "Edges" and hasattr(t, "x") and hasattr(t, "y"):
                z = t.z if hasattr(t, "z") else None
                segs = _split_segments_xyz(t.x, t.y, z)
                print(f"  Edge segments in this trace: {len(segs)}")
                for j, seg in enumerate(segs):
                    x0, y0, z0 = seg[0]
                    x1, y1, z1 = seg[-1]
                    xs = [p[0] for p in seg]
                    ys = [p[1] for p in seg]
                    zs = [p[2] for p in seg if p[2] is not None]

                    xspan = max(xs) - min(xs)
                    yspan = max(ys) - min(ys)
                    zspan = (max(zs) - min(zs)) if zs else 0.0
                    d_start_end = math.sqrt(
                        (x1 - x0) ** 2 + (y1 - y0) ** 2 + ((z1 or 0.0) - (z0 or 0.0)) ** 2
                    )
                    closed = d_start_end <= float(tol)
                    is_loop_candidate = bool(closed and (xspan > tol or yspan > tol or zspan > tol))
                    seg_info = {
                        "index": j,
                        "n_points": len(seg),
                        "start": (x0, y0, z0),
                        "end": (x1, y1, z1),
                        "x_span": xspan,
                        "y_span": yspan,
                        "z_span": zspan,
                        "closed": closed,
                        "loop_candidate": is_loop_candidate,
                    }
                    trace_info["segments"].append(seg_info)
                    tag = "LOOP_CANDIDATE" if is_loop_candidate else ""
                    print(
                        f"    seg {j:02d}: n={len(seg)}, "
                        f"start=({x0:.6g},{y0:.6g},{0.0 if z0 is None else z0:.6g}), "
                        f"end=({x1:.6g},{y1:.6g},{0.0 if z1 is None else z1:.6g}), "
                        f"xspan={xspan:.6g}, yspan={yspan:.6g}, zspan={zspan:.6g}, "
                        f"closed={closed} {tag}"
                    )

            if name == "3D Arrow" and hasattr(t, "x"):
                n = len(t.x)
                trace_info["arrow_points"] = n
                print(f"  3D Arrow points: {n}")
                if n:
                    trace_info["first_arrow_head"] = (float(t.x[0]), float(t.y[0]), float(t.z[0]))
                    trace_info["first_arrow_vec"] = (float(t.u[0]), float(t.v[0]), float(t.w[0]))
                    print(
                        "  first arrow head: "
                        f"({float(t.x[0]):.6g}, {float(t.y[0]):.6g}, {float(t.z[0]):.6g})"
                    )
                    print(
                        "  first arrow vec : "
                        f"({float(t.u[0]):.6g}, {float(t.v[0]):.6g}, {float(t.w[0]):.6g})"
                    )

            out["traces"].append(trace_info)

        return out

    @property
    def closed(self):
        """Whether this GUI and its owned renderer have been disposed."""
        return self._closed

    def _require_open(self):
        if self.closed:
            raise RuntimeError("GraphVisualizationGUI is closed")

    def close(self):
        """Permanently detach this GUI and dispose its renderer. Safe to repeat."""
        if self.closed:
            return
        self._closed = True
        self._suppress_widget_callbacks = True
        self._gui_pending.clear()
        self._pending_render = False
        self._disconnect_watchers()
        unwatch_all(self._dependency_watchers)
        layout = self._view_layout
        components = {id(c): c for top in (self.controls, self._pane, self._prewarm_pane)
                      if top is not None for c in top.select()}
        roots = [entry[0] for entry in layout._mounts.roots.values()] if layout is not None else []
        for component in components.values():
            if isinstance(component, pn.Param):
                detach_param_pane(component)
            if isinstance(component, pn.widgets.Widget):
                with param.parameterized.discard_events(component):
                    component.disabled = True
        with param.parameterized.discard_events(self._settings_download_widget):
            self._settings_download_widget.callback = None
        if layout is not None:
            # Update live parents before model/comm teardown, removing plot views.
            layout.objects = []
        if self._pane is not None:
            self._pane.close()
        if self._prewarm_pane is not None:
            self._prewarm_pane.object = None
        cleanup_components(components.values(), roots)
        if layout is not None:
            layout._mounts.dispose(layout)
        for component in components.values():
            if isinstance(component, (pn.Row, pn.Column, pn.Tabs)):
                component.objects = []
        if self.vis is not None:
            self.vis.close()
        for name, value in list(vars(self).items()):
            if isinstance(value, (pn.viewable.Viewable, BkModel)) or name.startswith("_cb_"):
                setattr(self, name, None)
        self._tabs_all = []
        self._trace_lines.clear()
        for name in ("vis", "G", "pos", "custom_pos", "_initial_pos", "signal", "signal_bounds"):
            setattr(self, name, None)
