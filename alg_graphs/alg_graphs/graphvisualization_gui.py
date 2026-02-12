import math
import numpy as np
import networkx as nx
import panel as pn
import param
from bokeh.models import Slider as BkSlider, TextInput as BkTextInput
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

    SAVE = param.Event(False, doc='Save the current camera view.')
    RESET = param.Event(False, doc='Restore the saved camera view.')
    camera_r = param.Number(2, bounds=(0, None), softbounds=(0, 20),
                            doc='Camera radius for 3D view.')
    camera_azimuth = param.Number(30.0, bounds=(-360, 360),
                                  doc='Camera azimuth angle (degrees).')
    camera_elevation = param.Number(30.0, bounds=(-90, 90),
                                    doc='Camera elevation angle (degrees).')
    trigger_update = param.Integer(default=0, precedence=-1,
                                   doc='Internal trigger for re-rendering.')
    display_border = param.Boolean(default=True, doc='Draw a border around the plot display.')
    display_border_color = param.String(default='#777777', doc='Border color for the plot display.')
    display_border_width = param.Number(default=1, bounds=(0, None), doc='Border width in pixels.')
    debug_slider_events = param.Boolean(default=False, doc='Show slider click/drag event diagnostics.')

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
        self._ignore_relayout_events = 0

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
            'signal_marker_size': {'throttled': True},
            'signal_bar_width': {'throttled': True},
        }

        self._height_widget = BkSlider(title='Height', start=100, end=2000, value=int(self.height), step=1)
        self._width_widget = BkSlider(title='Width', start=100, end=2000, value=int(self.width), step=1)
        self._camera_r_widget = BkSlider(title='Camera r', start=0, end=20, value=float(self.camera_r), step=0.1)
        self._camera_az_widget = BkSlider(title='Camera azimuth', start=-360, end=360, value=float(self.camera_azimuth), step=1.0)
        self._camera_el_widget = BkSlider(title='Camera elevation', start=-90, end=90, value=float(self.camera_elevation), step=1.0)

        self._height_pane = pn.pane.Bokeh(self._height_widget)
        self._width_pane = pn.pane.Bokeh(self._width_widget)
        self._camera_r_pane = pn.pane.Bokeh(self._camera_r_widget)
        self._camera_az_pane = pn.pane.Bokeh(self._camera_az_widget)
        self._camera_el_pane = pn.pane.Bokeh(self._camera_el_widget)
        self._debug_event_div = BkTextInput(title="Slider Events", value="", visible=False)
        self._debug_event_pane = pn.pane.Bokeh(self._debug_event_div)
        self._tab_general = pn.Column(
            pn.Param(self, parameters=['reset_layout', 'layout', 'force_3d', 'debug_slider_events'], show_name=False),
            self._height_pane,
            self._width_pane,
            self._debug_event_pane
        )
        self._tab_signal = pn.Param(self, parameters=['allow_signal', 'signal_display_option', 'signal_cmap',
                                                'signal_marker_size', 'signal_bar_width'],
                              show_name=False, widgets=slider_widgets)
        self._tab_camera = pn.Column(
            pn.Param(self, parameters=['SAVE', 'RESET'], show_name=False),
            self._camera_r_pane,
            self._camera_az_pane,
            self._camera_el_pane
        )

        # GraphVisualization parameter tabs (full parity)
        gv = None
        try:
            gv = self.vis
        except Exception:
            gv = None

        self.tab_styling = None
        self.tab_edges = None
        self.tab_arrows = None
        self.tab_signal_vis = None
        self.tab_dense = None
        self.tab_display = None

        if gv is not None:
            gv_widgets = {
                'node_size': {'throttled': True},
                'edge_width': {'throttled': True},
                'signal_node_scalefactor': {'throttled': True},
                'signal_edge_scalefactor': {'throttled': True},
                'signal_height_scalefactor': {'throttled': True},
                'dense_graph_edge_stride': {'throttled': True},
                'dense_graph_node_size': {'throttled': True},
            }

            self.tab_styling = pn.Param(gv, parameters=[
                'show_nodes', 'show_node_labels', 'node_color', 'node_cmap', 'node_size',
                'node_opacity', 'node_line_width', 'node_symbol', 'node_textposition', 'node_textfont'
            ], show_name=False, widgets=gv_widgets)

            self.tab_edges = pn.Param(gv, parameters=[
                'show_edges', 'edge_color', 'edge_cmap', 'edge_width', 'edge_opacity'
            ], show_name=False, widgets=gv_widgets)

            self.tab_arrows = pn.Param(gv, parameters=[
                'show_arrows', 'auto_scale_arrows', 'arrow_params'
            ], show_name=False)

            self.tab_signal_vis = pn.Param(gv, parameters=[
                'show_signal', 'fixed_signal_node_size', 'fixed_signal_edge_width',
                'signal_node_color', 'signal_edge_color',
                'signal_node_scalefactor', 'signal_edge_scalefactor', 'signal_height_scalefactor'
            ], show_name=False, widgets=gv_widgets)

            self.tab_dense = pn.Param(gv, parameters=[
                'dense_graph_mode', 'dense_graph_edge_stride', 'dense_graph_hide_node_labels',
                'dense_graph_hide_arrows', 'dense_graph_hide_signal',
                'dense_graph_reduce_node_size', 'dense_graph_node_size'
            ], show_name=False, widgets=gv_widgets)

            self.tab_display = pn.Param(gv, parameters=[
                'cache_edge_traces', 'enable_lasso_select', 'enable_box_select', 'lock_scene_on_update',
                'display_border', 'display_border_color', 'display_border_width'
            ], show_name=False)

        tabs = [
            ('General', self._tab_general),
            ('Signal', self._tab_signal),
            ('Camera', self._tab_camera),
        ]
        if self.tab_styling is not None:
            tabs += [
                ('Styling', self.tab_styling),
                ('Edges', self.tab_edges),
                ('Arrows', self.tab_arrows),
                ('Signal Vis', self.tab_signal_vis),
                ('Dense', self.tab_dense),
                ('Display', self.tab_display),
            ]
        self._tabs_all = list(tabs)
        self._controls = pn.Tabs(*self._tabs_all)
        self.controls = self._controls
        self._refresh_controls()

    def _install_watchers(self):
        # Any GUI param change increments trigger_update
        self.param.watch(lambda *_: self._bump_update(), [
            'layout', 'force_3d',
            'allow_signal', 'signal_display_option', 'signal_cmap',
            'signal_marker_size', 'signal_bar_width'
        ])
        # force_3d is driven by a Bokeh toggle for reliable mouseup behavior
        if hasattr(self, '_height_widget'):
            self._height_widget.on_change('value_throttled', self._on_height_change_bk)
            self._width_widget.on_change('value_throttled', self._on_width_change_bk)
        if hasattr(self, '_camera_r_widget'):
            self._camera_r_widget.on_change('value_throttled', self._on_camera_r_change_bk)
            self._camera_az_widget.on_change('value_throttled', self._on_camera_az_change_bk)
            self._camera_el_widget.on_change('value_throttled', self._on_camera_el_change_bk)
        self.param.watch(lambda *_: self._update_debug_visibility(), 'debug_slider_events')
        self.param.watch(self._toggle_dimension, 'force_3d')

        # Watch GraphVisualization params for parity updates
        if hasattr(self, 'vis') and self.vis is not None:
            names = [n for n in self.vis.param if not n.startswith('_')]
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
        new_val = event.new if hasattr(event, 'new') else self._camera_r_widget.value
        with param.parameterized.discard_events(self):
            self.camera_r = float(new_val)
        self.set_view_point_from_params()

    def _on_camera_az_change(self, event):
        new_val = event.new if hasattr(event, 'new') else self._camera_az_widget.value
        with param.parameterized.discard_events(self):
            self.camera_azimuth = float(new_val)
        self.set_view_point_from_params()

    def _on_camera_el_change(self, event):
        new_val = event.new if hasattr(event, 'new') else self._camera_el_widget.value
        with param.parameterized.discard_events(self):
            self.camera_elevation = float(new_val)
        self.set_view_point_from_params()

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

    def _update_debug_visibility(self):
        if hasattr(self, '_debug_event_div'):
            try:
                self._debug_event_div.visible = bool(self.debug_slider_events)
                self._debug_value_div.visible = bool(self.debug_slider_events)
                self._debug_throttled_div.visible = bool(self.debug_slider_events)
            except Exception:
                pass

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

    def _toggle_dimension(self, event=None):
        desired = event.new if event is not None and hasattr(event, 'new') else self.force_3d
        if hasattr(self, '_force3d_widget'):
            try:
                self._force3d_widget.active = bool(desired)
            except Exception:
                pass
        if desired:
            self.pos = self._coerce_pos_dimension(self.pos, force_3d=True)
        else:
            self.pos = self._pos3d_to_2d(self.pos) if self.pos is not None else None
        if hasattr(self, 'vis'):
            self.vis.modify_pos(self.pos)
        self._refresh_controls()
        self._render()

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
            if 'scene' not in self.vis.fig.layout:
                self.vis.fig.layout['scene'] = {}
            self._ignore_relayout_events = max(self._ignore_relayout_events, 2)
            self.vis.camera_view = dict(self.camera_params)
            if self._pane is not None:
                self._pane.relayout_data = {"scene.camera": self.camera_params}
                self._pane.object = self.vis.fig
            else:
                self.vis.fig.update_layout(scene_camera=self.camera_params)
                self._render()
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
                self._ignore_relayout_events = max(self._ignore_relayout_events, 1)
                self._pane.object = self.vis.fig
                return
        self._render()

    @param.depends('SAVE', watch=True)
    def _save_camera_params(self):
        # Prefer the current figure camera if available (captures user-rotated view)
        if hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
            cam = self.vis.fig.layout.scene.camera
            self._saved_camera_params = self._normalize_camera(cam)
            self.camera_params = dict(self._saved_camera_params)
            self._sync_camera_sliders_from_params()
        else:
            self._saved_camera_params = dict(self.camera_params)

    @param.depends('RESET', watch=True)
    def _reset_camera_params(self):
        if hasattr(self, '_saved_camera_params'):
            self.camera_params = dict(self._saved_camera_params)
            self._sync_camera_sliders_from_params()
            if hasattr(self, 'vis') and getattr(self.vis, 'fig', None) is not None:
                if 'scene' not in self.vis.fig.layout:
                    self.vis.fig.layout['scene'] = {}
                self.vis.camera_view = dict(self.camera_params)
                self._ignore_relayout_events = max(self._ignore_relayout_events, 2)
                if self._pane is not None:
                    self._pane.relayout_data = {"scene.camera": self.camera_params}
                    self._pane.object = self.vis.fig
                else:
                    self.vis.fig.update_layout(scene_camera=self.camera_params)
                    self._render()
            else:
                self._ignore_relayout_events = max(self._ignore_relayout_events, 2)
                self._render()

    def _normalize_camera(self, cam):
        def _point(obj):
            return {
                'x': float(obj['x']),
                'y': float(obj['y']),
                'z': float(obj['z'])
            }
        return {
            'up': _point(cam.up),
            'center': _point(cam.center),
            'eye': _point(cam.eye)
        }

    def _sync_camera_sliders_from_params(self):
        eye = self.camera_params['eye']
        r = math.sqrt(eye['x']**2 + eye['y']**2 + eye['z']**2)
        az = math.degrees(math.atan2(eye['y'], eye['x']))
        el = math.degrees(math.asin(eye['z'] / r)) if r else 0.0
        with param.parameterized.discard_events(self):
            self.camera_r = r
            self.camera_azimuth = az
            self.camera_elevation = el
        if hasattr(self, '_camera_r_widget'):
            self._camera_r_widget.value = float(r)
            self._camera_az_widget.value = float(az)
            self._camera_el_widget.value = float(el)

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
        up = cam.get('up', self.camera_params.get('up', {'x': 0, 'y': 0, 'z': 1}))
        center = cam.get('center', self.camera_params.get('center', {'x': 0, 'y': 0, 'z': 0}))
        eye = cam['eye']
        return {
            'up': {'x': float(up['x']), 'y': float(up['y']), 'z': float(up['z'])},
            'center': {'x': float(center['x']), 'y': float(center['y']), 'z': float(center['z'])},
            'eye': {'x': float(eye['x']), 'y': float(eye['y']), 'z': float(eye['z'])}
        }

    def _on_relayout(self, event):
        if self._ignore_relayout_events > 0:
            self._ignore_relayout_events -= 1
            return
        if self._ignore_relayout:
            return
        cam = self._extract_camera_from_relayout(event.new)
        if cam is None:
            return
        self.camera_params = cam
        self._sync_camera_sliders_from_params()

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
            if self._pane is None:
                self._pane = pn.pane.Plotly(self.vis.fig, config=config, link_figure=True)
                self._pane.param.watch(self._on_relayout, 'relayout_data')
            else:
                self._ignore_relayout = True
                try:
                    self._ignore_relayout_events = max(self._ignore_relayout_events, 1)
                    self._pane.object = self.vis.fig
                    if config:
                        self._pane.config.update(config)
                finally:
                    self._ignore_relayout = False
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

    @param.depends('trigger_update', watch=False)
    def view(self):
        if self._pane is None:
            self._render()
        self._render()
        self._update_debug_visibility()
        # Add a bit of extra height to avoid clipping the border
        self.controls.height = int(self.height) + 32
        self.controls.width = 320
        prewarm = self._prewarm_pane if hasattr(self, '_prewarm_pane') and self._prewarm_pane is not None else pn.Spacer(height=1, width=1, visible=False)
        return pn.Row(self.controls, pn.Column(prewarm, pn.Spacer(height=20), self._pane), sizing_mode='stretch_height')

    def __panel__(self):
        return self.view()
