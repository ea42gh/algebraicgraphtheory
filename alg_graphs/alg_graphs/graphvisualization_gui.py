import math
import time
import json
import numpy as np
import networkx as nx
import panel as pn
import param
from bokeh.models import Slider as BkSlider, TextInput as BkTextInput
from matplotlib.colors import to_hex
try:
    import plotly.graph_objects as go
except Exception:  # pragma: no cover
    go = None

from .graphvisualization import GraphVisualization


def _nx_planar_layout(G):
    try:
        return nx.planar_layout(G)
    except nx.NetworkXException:
        return nx.random_layout(G)


def _graph_signal(s, x, y, z=None, line_color='red', marker_color='red',
                  colorscale='Viridis', colorbar=dict(title='Signal'),
                  width=2, size=8):
    if go is None:
        raise ImportError("Plotly is required for GraphVisualizationGUI signal bars.")

    if z is None:
        return [
            go.Scatter(
                x=x, y=y, mode='lines+markers',
                line=dict(color=line_color, width=width),
                marker=dict(color=marker_color, size=size, colorscale=colorscale, colorbar=colorbar),
                hoverinfo='text',
                text=[f'{v:.3g}' for v in s],
                name='Signal Bars'
            )
        ]

    return [
        go.Scatter3d(
            x=x, y=y, z=z, mode='lines+markers',
            line=dict(color=line_color, width=width),
            marker=dict(color=marker_color, size=size, colorscale=colorscale, colorbar=colorbar),
            hoverinfo='text',
            text=[f'{v:.3g}' for v in s],
            name='Signal Bars'
        )
    ]


def graph_signal(G, pos, signal, line_color='darkred', marker_color='darkred',
                 colorscale='Viridis', colorbar=dict(title='Signal'),
                 width=2, size=8):
    nodes = list(G.nodes())
    s = np.array([signal[n] for n in nodes], dtype=float)
    s_max = np.max(np.abs(s)) if len(s) else 1.0
    s_norm = s / (s_max if s_max != 0 else 1.0)

    if len(next(iter(pos.values()))) == 2:
        x = [pos[n][0] for n in nodes]
        y = [pos[n][1] for n in nodes]
        z = None
    else:
        x = [pos[n][0] for n in nodes]
        y = [pos[n][1] for n in nodes]
        z = [pos[n][2] for n in nodes]

    if z is None:
        y_bar = [y[i] + s_norm[i] for i in range(len(y))]
        x_bar = [val for pair in zip(x, x) for val in pair]
        y_bar2 = [val for pair in zip(y, y_bar) for val in pair]
        return _graph_signal(s, x_bar, y_bar2, line_color=line_color, marker_color=marker_color,
                             colorscale=colorscale, colorbar=colorbar, width=width, size=size)

    z_bar = [z[i] + s_norm[i] for i in range(len(z))]
    x_bar = [val for pair in zip(x, x) for val in pair]
    y_bar2 = [val for pair in zip(y, y) for val in pair]
    z_bar2 = [val for pair in zip(z, z_bar) for val in pair]
    return _graph_signal(s, x_bar, y_bar2, z_bar2, line_color=line_color, marker_color=marker_color,
                         colorscale=colorscale, colorbar=colorbar, width=width, size=size)


class GraphVisualizationGUI(pn.viewable.Viewer):
    _slider_bar_color = "#7CB342"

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
    signal_display_option = param.Selector(objects=['colorize_node', 'show_vertical_bars'],
                                           default='colorize_node',
                                           doc='Signal display mode.')
    signal_cmap = param.Selector(objects=['viridis', 'hot', 'peach', 'reds_r', 'greys_r', 'blues_r',
                                           'greens_r', 'earth'], default='viridis',
                                 doc='Colormap for signal visualization.')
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
        super().__init__(**params)
        try:
            pn.extension()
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
        self._rendering = False
        self._ignore_relayout = False
        self._ignore_relayout_until = 0.0
        self._suppress_camera_slider_events = False
        self._pending_render = False
        self._trace_lines = []
        self._trace_max_lines = 40
        self._last_render_trigger = None
        self._camera_bridge_cb = None
        self.camera_debug = ""
        self.relayout_debug = ""
        self.trace_debug = ""
        # Debug file logging disabled for finalized camera flow.
        # self.debug_log_path = f"/tmp/graphvisualization_gui_camera_{int(time.time() * 1000)}_{os.getpid()}.log"
        # self.debug_log_enabled = True
        # self._init_debug_log()

        self._rendering = False
        self._init_visualization()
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
            self._prewarm_pane = pn.pane.Plotly(fig, height=1, width=1, sizing_mode="fixed", visible=False)
        except Exception:
            self._prewarm_pane = None

    def _build_gui(self):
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
        self._height_pane = pn.pane.Bokeh(self._height_widget)
        self._width_pane = pn.pane.Bokeh(self._width_widget)
        self._camera_r_pane = self._camera_r_widget
        self._camera_az_pane = self._camera_az_widget
        self._camera_el_pane = self._camera_el_widget
        self._force3d_button = pn.widgets.Button(name="Switch to 3D", button_type="primary")
        self._camera_force3d_button = pn.widgets.Button(name="Switch to 3D", button_type="primary")
        self._camera_note = pn.pane.Markdown("**Camera controls are available in 3D mode only.**")
        self._tab_general = pn.Column(
            pn.Param(self, parameters=['reset_layout', 'layout'], show_name=False),
            self._force3d_button,
            self._height_pane,
            self._width_pane
        )
        self._tab_signal = pn.Column(
            pn.Param(self, parameters=['allow_signal', 'signal_display_option', 'signal_cmap',
                                  'signal_marker_size', 'signal_bar_width'],
                    show_name=False, widgets=slider_widgets)
        )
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
            if node_symbol_default not in self._node_symbol_options_3d:
                self._node_symbol_options_3d.append(node_symbol_default)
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
                value=round(float(self._as_float(textfont_default.get("size", 14.0), 14.0)), 2),
                format="0.00",
                width=95,
            )
            self._node_textfont_family_widget = pn.widgets.TextInput(
                name="Font family",
                value=str(textfont_default.get("family", "Arial")),
                width=165,
            )
            self._node_textfont_row = pn.Row(
                self._node_textfont_size_widget,
                self._node_textfont_family_widget,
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

            self.tab_edges = pn.Column(
                pn.Param(gv, parameters=[
                    'show_edges', 'edge_color', 'edge_cmap', 'edge_width', 'edge_opacity'
                ], show_name=False, widgets=gv_widgets),
                pn.Spacer(height=8),
                pn.Param(gv, parameters=[
                    'show_arrows', 'auto_scale_arrows', 'arrow_params'
                ], show_name=False),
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

            self.tab_display = pn.Param(gv, parameters=[
                'cache_edge_traces', 'enable_lasso_select', 'enable_box_select', 'lock_scene_on_update',
                'display_border', 'display_border_color', 'display_border_width'
            ], show_name=False)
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
        self._sync_camera_ui_state()
        self._refresh_controls()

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
        # Any GUI param change increments trigger_update
        self.param.watch(lambda *_: self._bump_update(), [
            'layout',
            'allow_signal', 'signal_display_option', 'signal_cmap',
            'signal_marker_size', 'signal_bar_width'
        ])
        if not hasattr(self, '_cb_height'):
            self._cb_height = lambda attr, old, new: self._on_height_change_bk(attr, old, new)
            self._cb_width = lambda attr, old, new: self._on_width_change_bk(attr, old, new)
            self._cb_camera_r = lambda attr, old, new: self._on_camera_r_change_bk(attr, old, new)
            self._cb_camera_az = lambda attr, old, new: self._on_camera_az_change_bk(attr, old, new)
            self._cb_camera_el = lambda attr, old, new: self._on_camera_el_change_bk(attr, old, new)
        if hasattr(self, '_force3d_button'):
            self._force3d_button.on_click(self._on_force3d_button)
        if hasattr(self, '_camera_force3d_button'):
            self._camera_force3d_button.on_click(self._on_force3d_button)
        if hasattr(self, '_height_widget'):
            self._height_widget.on_change('value_throttled', self._cb_height)
            self._width_widget.on_change('value_throttled', self._cb_width)
        if hasattr(self, '_camera_r_widget'):
            self._camera_r_widget.param.watch(self._on_camera_r_change, 'value_throttled')
            self._camera_az_widget.param.watch(self._on_camera_az_change, 'value_throttled')
            self._camera_el_widget.param.watch(self._on_camera_el_change, 'value_throttled')
            self._camera_r_widget.param.watch(self._on_camera_r_drag, 'value')
            self._camera_az_widget.param.watch(self._on_camera_az_drag, 'value')
            self._camera_el_widget.param.watch(self._on_camera_el_drag, 'value')
        if hasattr(self, '_save_btn'):
            self._save_btn.on_click(self._on_save_button)
        if hasattr(self, '_restore_btn'):
            self._restore_btn.on_click(self._on_restore_button)
        if hasattr(self, '_camera_bridge'):
            self._camera_bridge.param.watch(self._on_camera_bridge_change, 'value')
        if hasattr(self, '_node_color_widget'):
            self._node_color_widget.param.watch(self._on_node_color_change, 'value')
        if hasattr(self, '_node_cmap_widget'):
            self._node_cmap_widget.param.watch(self._on_node_cmap_change, 'value')
        if hasattr(self, '_node_show_widget'):
            self._node_show_widget.param.watch(self._on_show_nodes_change, 'value')
        if hasattr(self, '_node_show_labels_widget'):
            self._node_show_labels_widget.param.watch(self._on_show_node_labels_change, 'value')
        if hasattr(self, '_node_size_widget'):
            self._node_size_widget.param.watch(self._on_node_size_change, 'value')
            if 'value_throttled' in self._node_size_widget.param:
                self._node_size_widget.param.watch(self._on_node_size_change, 'value_throttled')
        if hasattr(self, '_node_opacity_widget'):
            self._node_opacity_widget.param.watch(self._on_node_opacity_change, 'value')
            if 'value_throttled' in self._node_opacity_widget.param:
                self._node_opacity_widget.param.watch(self._on_node_opacity_change, 'value_throttled')
        if hasattr(self, '_node_line_width_widget'):
            self._node_line_width_widget.param.watch(self._on_node_line_width_change, 'value')
            if 'value_throttled' in self._node_line_width_widget.param:
                self._node_line_width_widget.param.watch(self._on_node_line_width_change, 'value_throttled')
        if hasattr(self, '_node_symbol_widget'):
            self._node_symbol_widget.param.watch(self._on_node_symbol_change, 'value')
        if hasattr(self, '_node_textposition_widget'):
            self._node_textposition_widget.param.watch(self._on_node_textposition_change, 'value')
        if hasattr(self, '_node_textfont_color_widget'):
            self._node_textfont_color_widget.param.watch(self._on_node_textfont_color_change, 'value')
        if hasattr(self, '_node_textfont_size_widget'):
            self._node_textfont_size_widget.param.watch(self._on_node_textfont_size_change, 'value')
            if 'value_throttled' in self._node_textfont_size_widget.param:
                self._node_textfont_size_widget.param.watch(self._on_node_textfont_size_change, 'value_throttled')
        if hasattr(self, '_node_textfont_family_widget'):
            self._node_textfont_family_widget.param.watch(self._on_node_textfont_family_change, 'value')
            if 'value_input' in self._node_textfont_family_widget.param:
                self._node_textfont_family_widget.param.watch(self._on_node_textfont_family_change, 'value_input')

        # Watch GraphVisualization params for parity updates
        if hasattr(self, 'vis') and self.vis is not None:
            names = [n for n in self.vis.param if not n.startswith('_') and n != 'camera_view']
            self.vis.param.watch(lambda *_: self._bump_update(), names)

    def _is_3d_pos(self, pos):
        if pos is None:
            return False
        return all(len(v) == 3 for v in pos.values())

    def _refresh_controls(self):
        if hasattr(self, 'controls') and self.controls is not None:
            self.controls.height = int(self.height) + 32
            self.controls.width = 320

    def _bump_update(self):
        if getattr(self, '_rendering', False):
            return
        self.trigger_update += 1

    def _trace(self, msg):
        # Debug tracing disabled for finalized camera flow.
        # Re-enable by restoring trace accumulation and file write logic.
        return

    def _init_debug_log(self):
        # Debug file creation disabled for finalized camera flow.
        return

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
        try:
            slider.remove_on_change('value_throttled', callback)
        except Exception:
            pass
        try:
            slider.value = float(value)
        finally:
            try:
                slider.on_change('value_throttled', callback)
            except Exception:
                pass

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
        target = self._sanitize_node_symbol(current_widget)
        try:
            with param.parameterized.discard_events(self._node_symbol_widget):
                self._node_symbol_widget.options = allowed
                self._node_symbol_widget.value = target
        except Exception:
            try:
                self._node_symbol_widget.options = allowed
                self._node_symbol_widget.value = target
            except Exception:
                pass
        if hasattr(self, "vis") and self.vis is not None and str(getattr(self.vis, "node_symbol", "")) != target:
            self._set_node_vis_attr("node_symbol", target)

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

    def _set_node_vis_attr(self, attr_name, value):
        if not hasattr(self, "vis") or self.vis is None:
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
        self._refresh_nodes_only()

    def _update_node_textfont(self, **updates):
        if not hasattr(self, "vis") or self.vis is None:
            return
        current = getattr(self.vis, "node_textfont", {})
        if not isinstance(current, dict):
            current = {}
        new_textfont = dict(current)
        new_textfont.update(updates)
        self._set_node_vis_attr("node_textfont", new_textfont)

    def _on_node_color_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_color_widget.value
        self._set_node_vis_attr("node_color", str(new_val))

    def _on_node_cmap_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_cmap_widget.value
        self._set_node_vis_attr("node_cmap", str(new_val))

    def _on_show_nodes_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_show_widget.value
        self._set_node_vis_attr("show_nodes", bool(new_val))

    def _on_show_node_labels_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_show_labels_widget.value
        self._set_node_vis_attr("show_node_labels", bool(new_val))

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
                self._node_size_widget.value = parsed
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
                self._node_opacity_widget.value = parsed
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
                self._node_line_width_widget.value = parsed
        except Exception:
            pass
        self._set_node_vis_attr("node_line_width", parsed)

    def _on_node_symbol_change(self, event):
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
        new_val = event.new if hasattr(event, "new") else self._node_textfont_color_widget.value
        self._update_node_textfont(color=str(new_val))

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
        parsed = max(0.0, parsed)
        try:
            if hasattr(self, "_node_textfont_size_widget") and self._node_textfont_size_widget is not None:
                self._node_textfont_size_widget.value = parsed
        except Exception:
            pass
        self._update_node_textfont(size=parsed)

    def _on_node_textfont_family_change(self, event):
        new_val = event.new if hasattr(event, "new") else self._node_textfont_family_widget.value
        self._update_node_textfont(family=str(new_val))

    def _refresh_nodes_only(self):
        if not hasattr(self, "vis") or self.vis is None:
            return
        try:
            if getattr(self.vis, "fig", None) is None:
                self._render()
                return
            self.vis.update(nodes=True, edges=False, arrows=False, signal=False, refresh=False)
            if self._pane is not None:
                self._pane.object = self.vis.fig
                try:
                    self._pane.param.trigger("object")
                except Exception:
                    pass
            if not self._node_traces_match_vis_state():
                self._render()
        except Exception:
            self._render()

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
                expected_color = str(getattr(self.vis, "_get_node_color")(self.vis.node_list[0]))
                actual_color = getattr(getattr(node_traces[0], "marker", None), "color", None)
                if isinstance(actual_color, (list, tuple)):
                    if not actual_color:
                        return False
                    actual_color = actual_color[0]
                if actual_color is None:
                    return False
                if str(actual_color) != expected_color:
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
        if hasattr(self, 'vis'):
            self.vis.modify_pos(self.pos)
        self._refresh_controls()
        self._render()

    def _toggle_dimension(self, value=None, event=None):
        desired = bool(value) if value is not None else (event.new if event is not None and hasattr(event, 'new') else self.force_3d)
        with param.parameterized.discard_events(self):
            self.force_3d = bool(desired)
        self._sync_camera_ui_state()
        if desired:
            self.pos = self._coerce_pos_dimension(self.pos, force_3d=True)
        else:
            self.pos = self._pos3d_to_2d(self.pos) if self.pos is not None else None
        if hasattr(self, 'vis'):
            self.vis.modify_pos(self.pos)
        self._sync_node_symbol_ui_state()
        self._refresh_controls()
        self._render()

    def _on_force3d_button(self, *_):
        desired = not bool(self.force_3d)
        self._toggle_dimension(value=desired)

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
        if self._rendering:
            return
        size_now = (int(self.height), int(self.width))
        if hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
            with param.parameterized.discard_events(self.vis):
                self.vis.fig_size = size_now
            self.vis.fig.update_layout(height=size_now[0], width=size_now[1])
            if self._pane is not None:
                self._pane.height = size_now[0]
                self._pane.width = size_now[1]
                self._pane.sizing_mode = "fixed"
                if self.display_border and self.display_border_width > 0:
                    self._pane.styles = {
                        'border': f'{int(self.display_border_width)}px solid {self.display_border_color}',
                        'padding': '4px',
                        'box-sizing': 'border-box',
                    }
                self._pane.object = self.vis.fig
                return
        self._render()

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
            fig.update_layout(scene_camera=camera)
            eye = camera.get('eye', {})
            self._trace(f"set scene.camera eye=({eye.get('x', 0.0):.3f},{eye.get('y', 0.0):.3f},{eye.get('z', 0.0):.3f}) uirevision={uirevision}")
        except Exception:
            pass

    def _push_camera_to_frontend(self, camera):
        if self._pane is None:
            return False
        payload = self._camera_relayout_payload(camera)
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
        if write_back and self._pane is not None and getattr(self._pane, 'object', None) is not None:
            self._set_camera_on_figure(self._pane.object, cam, uirevision=None)
        if sync_sliders:
            self._sync_camera_sliders_from_params()
        return cam

    def _apply_camera(self, camera, sync_sliders=False):
        if not self._is_3d_pos(self.pos):
            return
        cam = self._adopt_camera(camera, sync_sliders=sync_sliders, write_back=True)
        if getattr(self, '_rendering', False):
            self._pending_render = True
            self._trace("camera apply queued (render busy)")
            return
        if hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
            self._set_camera_on_figure(self.vis.fig, cam, uirevision=None)
        if self._pane is not None:
            try:
                self._ignore_relayout_until = max(self._ignore_relayout_until, time.monotonic() + 0.20)
            except Exception:
                pass
            if hasattr(self._pane, '_figure') and self._pane._figure is not None:
                self._set_camera_on_figure(self._pane._figure, cam, uirevision=None)
            if self._pane.object is not None:
                self._set_camera_on_figure(self._pane.object, cam, uirevision=None)
                try:
                    self._pane.param.trigger('object')
                except Exception:
                    pass
            pushed = self._push_camera_to_frontend(cam)
            if (not pushed) and sync_sliders:
                self._trace("frontend push uncertain; forcing full render sync")
                self._render()
        elif hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
            self._render()

    def _on_save_button(self, *_):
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
            self._apply_camera(cam, sync_sliders=True)
            # Restore must be visually reliable even if frontend relayout transport is flaky.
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
        keys = list((event.new or {}).keys())
        now = time.monotonic()
        self.relayout_debug = f"relayout event: keys={keys} ignore_until={self._ignore_relayout_until:.3f}"
        self._trace(f"relayout keys={keys}")
        if self._ignore_relayout:
            return
        cam = self._extract_camera_from_relayout(event.new)
        if cam is None:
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

    def _render(self):
        if not hasattr(self, 'vis') or self.vis is None:
            return
        if self._rendering:
            return
        self._rendering = True
        try:
            size_now = (int(self.height), int(self.width))
            with param.parameterized.discard_events(self.vis):
                self.vis.fig_size = size_now
                self.vis.camera_view = self.camera_params
                if self.pos is not None:
                    self.vis.modify_pos(self.pos)

            signal_traces = None
            if self.allow_signal and self.signal is not None:
                if self.signal_display_option == 'show_vertical_bars':
                    signal_traces = graph_signal(
                        self.G, self.pos, self.signal,
                        colorscale=self.signal_cmap,
                        width=self.signal_bar_width,
                        size=self.signal_marker_size,
                    )
                else:
                    self.vis.signal_cmap = self.signal_cmap
                    self.vis.signal_node_scalefactor = self.signal_marker_size
                    self.vis.signal_edge_scalefactor = self.signal_bar_width
                    self.vis.set_signal(self.signal)

            self.vis.create_figure()
            if signal_traces:
                self.vis.fig.add_traces(signal_traces)
            config = self.vis._plotly_config() if hasattr(self.vis, "_plotly_config") else {}
            if self.hide_problematic_camera_modebar_buttons:
                remove = set(config.get("modeBarButtonsToRemove", []))
                remove.update(["zoom3d", "orbitRotation", "tableRotation"])
                config["modeBarButtonsToRemove"] = sorted(remove)
            if self._pane is None:
                # Keep Plotly figure linked so backend camera updates are pushed immediately.
                self._pane = pn.pane.Plotly(self.vis.fig, config=config, link_figure=True)
                self._pane.param.watch(self._on_relayout, 'relayout_data')
                self._camera_bridge_cb = None
                self._install_camera_bridge()
            else:
                self._ignore_relayout = True
                try:
                    self._pane.object = self.vis.fig
                    if config:
                        self._pane.config.update(config)
                finally:
                    self._ignore_relayout = False
                self._install_camera_bridge()
            self._pane.height = size_now[0]
            self._pane.width = size_now[1]
            self._pane.sizing_mode = "fixed"
            if self.display_border and self.display_border_width > 0:
                self._pane.styles = {
                    'border': f'{int(self.display_border_width)}px solid {self.display_border_color}',
                    'padding': '4px',
                    'box-sizing': 'border-box',
                }
            self._pane.margin = (12, 12, 12, 12)
            self._last_size = size_now
        finally:
            self._rendering = False
            if self._pending_render:
                self._pending_render = False
                self._trace("render replay (pending)")
                try:
                    doc = pn.state.curdoc
                except Exception:
                    doc = None
                if doc is not None:
                    try:
                        doc.add_next_tick_callback(self._render)
                    except Exception:
                        self._render()
                else:
                    self._render()

    @param.depends('trigger_update', watch=False)
    def view(self):
        needs_render = (self._pane is None) or (self._last_render_trigger != self.trigger_update)
        if needs_render:
            self._render()
            self._last_render_trigger = self.trigger_update
        # Add a bit of extra height to avoid clipping the border
        self.controls.height = int(self.height) + 32
        self.controls.width = 320
        prewarm = self._prewarm_pane if hasattr(self, '_prewarm_pane') and self._prewarm_pane is not None else pn.Spacer(height=1, width=1, visible=False)
        return pn.Row(self.controls, pn.Column(prewarm, pn.Spacer(height=20), self._pane), sizing_mode='stretch_height')

    def __panel__(self):
        return self.view()
