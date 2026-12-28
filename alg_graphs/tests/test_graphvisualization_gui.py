import networkx as nx
import numpy as np
import pytest
import panel as pn
import param
import json

from alg_graphs.graphvisualization_gui import GraphVisualizationGUI


def _sample_graph():
    G = nx.path_graph(4)
    pos = {n: (float(n), float(n)) for n in G.nodes()}
    return G, pos


def test_force3d_button_toggles_position_dims():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    # Initial state: 2D
    assert gui.force_3d is False
    assert all(len(v) == 2 for v in gui.pos.values())
    assert gui._force3d_button.name == "Switch to 3D"
    assert gui._camera_force3d_button.name == "Switch to 3D"
    assert gui._save_btn.disabled is True
    assert gui._restore_btn.disabled is True
    assert gui._camera_r_widget.disabled is True
    assert gui._camera_az_widget.disabled is True
    assert gui._camera_el_widget.disabled is True

    # Toggle to 3D
    gui._on_force3d_button()
    assert gui.force_3d is True
    assert all(len(v) == 3 for v in gui.pos.values())
    assert gui._force3d_button.name == "Switch to 2D"
    assert gui._camera_force3d_button.name == "Switch to 2D"
    assert gui._save_btn.disabled is False
    assert gui._restore_btn.disabled is False
    assert gui._camera_r_widget.disabled is False
    assert gui._camera_az_widget.disabled is False
    assert gui._camera_el_widget.disabled is False

    # Toggle back to 2D
    gui._on_force3d_button()
    assert gui.force_3d is False
    assert all(len(v) == 2 for v in gui.pos.values())
    assert gui._force3d_button.name == "Switch to 3D"
    assert gui._camera_force3d_button.name == "Switch to 3D"
    assert gui._save_btn.disabled is True
    assert gui._restore_btn.disabled is True
    assert gui._camera_r_widget.disabled is True
    assert gui._camera_az_widget.disabled is True
    assert gui._camera_el_widget.disabled is True


def test_slider_bar_color_is_consistent():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    assert gui._height_widget.bar_color == gui._slider_bar_color
    assert gui._width_widget.bar_color == gui._slider_bar_color
    assert gui._camera_r_widget.bar_color == gui._slider_bar_color
    assert gui._camera_az_widget.bar_color == gui._slider_bar_color
    assert gui._camera_el_widget.bar_color == gui._slider_bar_color


def test_nodes_tab_renamed_and_color_controls_exist():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    tab_titles = [title for title, _ in gui._tabs_all]
    assert "Nodes" in tab_titles
    assert "Styling" not in tab_titles
    assert hasattr(gui, "_node_color_widget")
    assert hasattr(gui, "_node_cmap_widget")
    assert hasattr(gui, "_node_show_widget")
    assert hasattr(gui, "_node_show_labels_widget")
    assert hasattr(gui, "_node_size_widget")
    assert hasattr(gui, "_node_opacity_widget")
    assert hasattr(gui, "_node_line_width_widget")
    assert hasattr(gui, "_node_symbol_widget")
    assert hasattr(gui, "_node_textposition_widget")
    assert hasattr(gui, "_node_textfont_color_widget")
    assert hasattr(gui, "_node_textfont_size_widget")
    assert hasattr(gui, "_node_textfont_family_select_widget")
    assert isinstance(gui._node_textfont_family_select_widget, pn.widgets.Select)
    assert "Times New Roman" in set(gui._node_textfont_family_select_widget.options)
    assert "Helvetica" in set(gui._node_textfont_family_select_widget.options)
    assert hasattr(gui, "_reciprocal_edge_curve_strength_widget")
    assert hasattr(gui, "_self_loop_scale_widget")
    assert hasattr(gui, "_edge_show_arrows_widget")
    assert gui._reciprocal_edge_curve_strength_widget.disabled is True


def test_node_color_and_cmap_widgets_update_visualization():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._node_color_widget.value = "#112233"
    gui._node_cmap_widget.value = "viridis"

    assert str(gui.vis.node_color).lower() == "#112233"
    assert str(gui.vis.node_cmap).lower() == "viridis"
    assert gui._pane.object is gui.vis.fig


def test_node_controls_update_visualization():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._on_show_nodes_change(type("E", (), {"new": False}))
    gui._on_show_node_labels_change(type("E", (), {"new": False}))
    gui._on_node_size_change(type("E", (), {"new": 19.5}))
    gui._on_node_opacity_change(type("E", (), {"new": 0.42}))
    gui._on_node_line_width_change(type("E", (), {"new": 2.3}))
    gui._on_node_symbol_change(type("E", (), {"new": "diamond"}))
    gui._on_node_textposition_change(type("E", (), {"new": "top center"}))
    gui._on_node_textfont_color_change(type("E", (), {"new": "#123456"}))
    gui._on_node_textfont_size_change(type("E", (), {"new": 18.0}))
    gui._on_node_textfont_family_select_change(type("E", (), {"new": "Times New Roman"}))

    assert gui.vis.show_nodes is False
    assert gui.vis.show_node_labels is False
    assert pytest.approx(float(gui.vis.node_size)) == 19.5
    assert pytest.approx(float(gui.vis.node_opacity)) == 0.42
    assert pytest.approx(float(gui.vis.node_line_width)) == 2.3
    assert str(gui.vis.node_symbol).lower() == "diamond"
    assert str(gui.vis.node_textposition).lower() == "top center"
    assert isinstance(gui.vis.node_textfont, dict)
    assert str(gui.vis.node_textfont.get("color", "")).lower() == "#123456"
    assert pytest.approx(float(gui.vis.node_textfont.get("size", 0.0))) == 18.0
    assert str(gui.vis.node_textfont.get("family", "")) == "Times New Roman"
    assert gui._pane.object is gui.vis.fig


def test_font_family_select_updates_visualization():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui._node_textfont_family_select_widget.value = "Times New Roman"
    assert str(gui.vis.node_textfont.get("family", "")) == "Times New Roman"


def test_node_numeric_controls_enforce_bounds_and_rounding():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._on_node_size_change(type("E", (), {"new": -3.14159}))
    assert pytest.approx(float(gui.vis.node_size), abs=1e-9) == 0.0
    assert pytest.approx(float(gui._node_size_widget.value), abs=1e-9) == 0.0

    gui._on_node_line_width_change(type("E", (), {"new": -2.71828}))
    assert pytest.approx(float(gui.vis.node_line_width), abs=1e-9) == 0.0
    assert pytest.approx(float(gui._node_line_width_widget.value), abs=1e-9) == 0.0

    gui._on_node_opacity_change(type("E", (), {"new": 1.23456}))
    assert pytest.approx(float(gui.vis.node_opacity), abs=1e-9) == 1.0
    assert pytest.approx(float(gui._node_opacity_widget.value), abs=1e-9) == 1.0

    gui._on_node_opacity_change(type("E", (), {"new": -0.98765}))
    assert pytest.approx(float(gui.vis.node_opacity), abs=1e-9) == 0.0
    assert pytest.approx(float(gui._node_opacity_widget.value), abs=1e-9) == 0.0

    gui._on_node_textfont_size_change(type("E", (), {"new": -10.0}))
    assert pytest.approx(float(gui.vis.node_textfont.get("size", 0.0)), abs=1e-9) == 1.0
    assert pytest.approx(float(gui._node_textfont_size_widget.value), abs=1e-9) == 1.0


def test_node_color_and_cmap_use_node_only_update_path():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    calls = []
    orig_update = gui.vis.update

    def wrapped_update(*args, **kwargs):
        calls.append(kwargs.copy())
        return orig_update(*args, **kwargs)

    gui.vis.update = wrapped_update
    gui._node_color_widget.value = "#334455"
    gui._node_cmap_widget.value = "hot"

    assert len(calls) >= 2
    assert all(c.get("nodes") is True for c in calls)
    assert all(c.get("edges") is False for c in calls)
    assert all(c.get("arrows") is False for c in calls)
    assert all(c.get("signal") is False for c in calls)
    assert all(c.get("refresh") is False for c in calls)


def test_node_color_change_does_not_force_full_render():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    calls = {"n": 0}
    orig_render = gui._render

    def wrapped_render(*args, **kwargs):
        calls["n"] += 1
        return orig_render(*args, **kwargs)

    gui._render = wrapped_render
    gui._on_node_color_change(type("E", (), {"new": "#445566"}))
    assert calls["n"] == 0
    assert str(gui.vis.node_color).lower() == "#445566"


def test_node_trace_color_validation_accepts_hex_vs_rgb_equivalence():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui._on_node_color_change(type("E", (), {"new": "#445566"}))

    node_traces = [t for t in gui.vis.fig.data if getattr(t, "name", None) == "Nodes"]
    assert node_traces
    node_traces[0].marker.color = "rgb(68,85,102)"

    assert gui._node_traces_match_vis_state() is True


def test_edge_trace_color_validation_accepts_hex_vs_rgb_equivalence():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui._on_edge_color_change(type("E", (), {"new": "#445566"}))

    edge_traces = [t for t in gui.vis.fig.data if getattr(t, "name", None) == "Edges"]
    assert edge_traces
    edge_traces[0].line.color = "rgb(68,85,102)"

    assert gui._edge_traces_match_vis_state() is True


def test_node_controls_use_node_only_update_path():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    calls = []
    orig_update = gui.vis.update

    def wrapped_update(*args, **kwargs):
        calls.append(kwargs.copy())
        return orig_update(*args, **kwargs)

    gui.vis.update = wrapped_update
    gui._on_show_nodes_change(type("E", (), {"new": False}))
    gui._on_show_node_labels_change(type("E", (), {"new": False}))
    gui._on_node_size_change(type("E", (), {"new": 12.0}))
    gui._on_node_opacity_change(type("E", (), {"new": 0.75}))
    gui._on_node_line_width_change(type("E", (), {"new": 3.0}))
    gui._on_node_symbol_change(type("E", (), {"new": "square"}))
    gui._on_node_textposition_change(type("E", (), {"new": "bottom right"}))
    gui._on_node_textfont_color_change(type("E", (), {"new": "#0000ff"}))
    gui._on_node_textfont_size_change(type("E", (), {"new": 20.0}))
    gui._on_node_textfont_family_select_change(type("E", (), {"new": "Courier New"}))

    assert len(calls) >= 10
    assert all(c.get("nodes") is True for c in calls)
    assert all(c.get("edges") is False for c in calls)
    assert all(c.get("arrows") is False for c in calls)
    assert all(c.get("signal") is False for c in calls)
    assert all(c.get("refresh") is False for c in calls)


def test_node_size_widget_change_emits_single_node_refresh():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    calls = []
    orig_update = gui.vis.update

    def wrapped_update(*args, **kwargs):
        calls.append(kwargs.copy())
        return orig_update(*args, **kwargs)

    gui.vis.update = wrapped_update
    gui._node_size_widget.value = 23.0

    node_calls = [c for c in calls if c.get("nodes") is True and c.get("edges") is False and c.get("arrows") is False]
    assert len(node_calls) == 1


def test_edge_width_widget_change_emits_single_edge_refresh():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    calls = []
    orig_update = gui.vis.update

    def wrapped_update(*args, **kwargs):
        calls.append(kwargs.copy())
        return orig_update(*args, **kwargs)

    gui.vis.update = wrapped_update
    gui._edge_width_widget.value = 3.25

    edge_calls = [c for c in calls if c.get("nodes") is False and c.get("edges") is True and c.get("arrows") is True]
    assert len(edge_calls) == 1


def test_camera_slider_apply_does_not_trigger_pane_object_push():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui._on_force3d_button()

    object_triggers = {"n": 0}
    orig_trigger = gui._pane.param.trigger

    def wrapped_trigger(name):
        if name == "object":
            object_triggers["n"] += 1
        return orig_trigger(name)

    gui._pane.param.trigger = wrapped_trigger
    gui._on_camera_r_change(type("E", (), {"new": float(gui.camera_r + 0.25)}))
    assert object_triggers["n"] == 0


def test_node_cmap_options_are_curated():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    expected = {"viridis", "hot", "peach", "reds_r", "greys_r", "blues_r", "greens_r", "earth"}
    assert expected.issubset(set(gui._node_cmap_widget.options))


def test_edge_color_widget_is_colorpicker():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    assert hasattr(gui, "_edge_color_widget")
    assert isinstance(gui._edge_color_widget, pn.widgets.ColorPicker)


def test_help_buttons_show_visible_help_message():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    assert gui._help_message_pane.visible is False
    gui._on_cache_edge_help_click()
    assert gui._help_message_pane.visible is True
    assert "Reuses edge traces" in str(gui._help_message_pane.object)

    gui._on_lock_scene_help_click()
    assert gui._help_message_pane.visible is True
    assert "Locks 3D axis ranges" in str(gui._help_message_pane.object)

def test_signal_disabled_hides_all_signal_related_traces():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui.signal = {n: float(n + 1) for n in gui.vis.node_list}
    gui.node_signal_enable = False
    gui.edge_signal_enable = False
    gui._render()

    names = [str(getattr(t, "name", "")) for t in gui.vis.fig.data]
    assert not any(name.startswith("Signal Node ") for name in names)
    assert not any(name.startswith("Signal Edge ") for name in names)
    assert "Signal Bars" not in names


def test_signal_tab_has_separate_node_and_edge_sections():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    assert hasattr(gui, "_tab_signal_node")
    assert hasattr(gui, "_tab_signal_edge")
    assert isinstance(gui._tab_signal_node, pn.Param)
    assert isinstance(gui._tab_signal_edge, pn.Param)


def test_general_tab_has_settings_save_load_controls():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    assert hasattr(gui, "_settings_load_widget")
    assert hasattr(gui, "_settings_download_widget")
    assert isinstance(gui._settings_load_widget, pn.widgets.FileInput)
    assert gui._settings_load_widget.name == "Load settings"
    assert isinstance(gui._settings_download_widget, pn.widgets.FileDownload)
    assert gui._settings_download_widget.label == "Save Setting"


def test_settings_buttons_use_fileselector_and_fileinput():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    raw = gui._settings_download_callback().getvalue()
    payload = json.loads(raw.decode("utf-8"))
    assert payload.get("schema_version") == 2

    gui._settings_load_widget.filename = "uploaded.json"
    gui._settings_load_widget.value = raw
    assert gui._help_message_pane.visible is False


def test_loading_settings_updates_rendered_graph():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._edge_color_widget.value = "#ff0000"
    saved_raw = gui._settings_download_callback().getvalue()

    gui._edge_color_widget.value = "#0000ff"
    assert str(gui.vis.edge_color).lower() == "#0000ff"

    gui._settings_load_widget.filename = "settings.json"
    gui._settings_load_widget.value = saved_raw

    assert str(gui.vis.edge_color).lower() == "#ff0000"
    edge_traces = [t for t in gui.vis.fig.data if getattr(t, "name", None) == "Edges"]
    assert edge_traces
    line_color = str(getattr(getattr(edge_traces[0], "line", None), "color", "")).lower()
    assert ("ff0000" in line_color) or ("rgb(255,0,0)" in line_color) or ("rgb(255, 0, 0)" in line_color)


def test_load_settings_applies_force3d_and_edge_cmap():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui._on_force3d_button()
    gui._edge_cmap_widget.value = "hot"
    payload = gui.save_settings()

    gui2 = GraphVisualizationGUI(G, pos=pos)
    assert gui2.force_3d is False
    gui2._edge_cmap_widget.value = "viridis"
    gui2.load_settings(payload)

    assert gui2.force_3d is True
    assert all(len(v) == 3 for v in gui2.pos.values())
    assert str(gui2.vis.edge_cmap).lower() == "hot"
    assert str(gui2._edge_cmap_widget.value).lower() == "hot"


def test_load_settings_applies_display_and_modebar_flags():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui.display_border = False
    gui.display_border_color = "#123456"
    gui.display_border_width = 3
    gui.hide_problematic_camera_modebar_buttons = False
    payload = gui.save_settings()

    gui2 = GraphVisualizationGUI(G, pos=pos)
    gui2.display_border = True
    gui2.display_border_color = "#777777"
    gui2.display_border_width = 1
    gui2.hide_problematic_camera_modebar_buttons = True
    gui2.load_settings(payload)

    assert gui2.display_border is False
    assert str(gui2.display_border_color).lower() == "#123456"
    assert pytest.approx(float(gui2.display_border_width)) == 3.0
    assert gui2.hide_problematic_camera_modebar_buttons is False


def test_load_settings_updates_corresponding_widget_state():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui._on_force3d_button()
    gui._on_camera_r_change(type("E", (), {"new": 4.0}))
    gui._on_camera_az_change(type("E", (), {"new": 55.0}))
    gui._on_camera_el_change(type("E", (), {"new": 20.0}))
    gui._node_color_widget.value = "#335577"
    gui._node_textfont_color_widget.value = "#111111"
    gui._node_textfont_size_widget.value = 17.25
    gui._node_textfont_family_select_widget.value = "Helvetica"
    gui._node_size_widget.value = 33.0
    gui._node_opacity_widget.value = 0.61
    gui._node_line_width_widget.value = 2.25
    gui._edge_color_widget.value = "#112233"
    gui._edge_cmap_widget.value = "hot"
    gui._edge_width_widget.value = 4.5
    gui._edge_opacity_widget.value = 0.44
    gui._arrow_scale_widget.value = 1.35
    gui._arrow_opacity_widget.value = 0.72
    payload = gui.save_settings()

    gui2 = GraphVisualizationGUI(G, pos=pos)
    gui2._node_size_widget.value = 7.0
    gui2._node_color_widget.value = "#abcdee"
    gui2._edge_color_widget.value = "#abcdef"
    gui2._height_widget.value = 700
    gui2._width_widget.value = 700
    gui2.load_settings(payload)

    assert gui2.force_3d is True
    assert gui2._camera_r_widget.disabled is False
    assert gui2._camera_az_widget.disabled is False
    assert gui2._camera_el_widget.disabled is False
    assert pytest.approx(float(gui2._camera_r_widget.value), abs=1e-6) == 4.0
    assert pytest.approx(float(gui2._camera_az_widget.value), abs=1e-6) == 55.0
    assert pytest.approx(float(gui2._camera_el_widget.value), abs=1e-6) == 20.0
    assert str(gui2._node_color_widget.value).lower() == "#335577"
    assert str(gui2._node_textfont_color_widget.value).lower() == "#111111"
    assert pytest.approx(float(gui2._node_textfont_size_widget.value), abs=1e-6) == 17.25
    assert str(gui2._node_textfont_family_select_widget.value) == "Helvetica"
    assert pytest.approx(float(gui2._node_size_widget.value), abs=1e-6) == 33.0
    assert pytest.approx(float(gui2._node_opacity_widget.value), abs=1e-6) == 0.61
    assert pytest.approx(float(gui2._node_line_width_widget.value), abs=1e-6) == 2.25
    assert str(gui2._edge_color_widget.value).lower() == "#112233"
    assert str(gui2._edge_cmap_widget.value).lower() == "hot"
    assert pytest.approx(float(gui2._edge_width_widget.value), abs=1e-6) == 4.5
    assert pytest.approx(float(gui2._edge_opacity_widget.value), abs=1e-6) == 0.44
    assert pytest.approx(float(gui2._arrow_scale_widget.value), abs=1e-6) == 1.35
    assert pytest.approx(float(gui2._arrow_opacity_widget.value), abs=1e-6) == 0.72
    assert int(gui2._height_widget.value) == int(payload["gui"]["height"])
    assert int(gui2._width_widget.value) == int(payload["gui"]["width"])


def test_load_settings_preserves_dict_colors_without_coercing_to_string():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    node_sig = {n: float(i + 1) for i, n in enumerate(gui.G.nodes())}
    edge_sig = {e: float(i + 1) for i, e in enumerate(gui.G.edges())}
    payload = gui.save_settings()
    payload["vis"]["node_color"] = node_sig
    payload["vis"]["edge_color"] = edge_sig

    gui2 = GraphVisualizationGUI(G, pos=pos)
    gui2.load_settings(payload)

    assert isinstance(gui2.vis.node_color, dict)
    assert gui2.vis.node_color == node_sig
    assert isinstance(gui2.vis.edge_color, dict)
    assert gui2.vis.edge_color == edge_sig


def test_load_settings_clears_stale_runtime_signal_so_node_color_restores():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui.allow_signal = True  # This rendering test explicitly enables GUI signal presentation.
    gui._node_color_widget.value = "#445566"
    payload = gui.save_settings()

    gui2 = GraphVisualizationGUI(G, pos=pos, allow_signal=True)
    gui2.signal = {n: float(i + 1) for i, n in enumerate(gui2.G.nodes())}
    gui2.node_signal_enable = True
    gui2.node_signal_colorize = True
    gui2._render()
    assert list(next(t.marker.color for t in gui2.vis.fig.data if gui2.vis._owns_trace(t, "nodes"))) == list(gui2.signal.values())

    gui2.load_settings(payload)
    assert gui2.signal is None
    assert str(gui2.vis.node_color).lower() == "#445566"
    assert str(gui2._node_color_widget.value).lower() == "#445566"


def test_save_load_settings_roundtrip_restores_controls(tmp_path):
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._node_color_widget.value = "#112233"
    gui._edge_color_widget.value = "#224466"
    gui._node_size_widget.value = 27.5
    gui._edge_width_widget.value = 4.5
    gui._arrow_scale_widget.value = 1.4
    gui.node_signal_vertical_bars = True
    gui.node_signal_cmap = "hot"

    settings_path = tmp_path / "gui_settings.json"
    saved = gui.save_settings(str(settings_path))
    assert settings_path.exists()
    assert saved.get("schema_version") == 2

    with open(settings_path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    assert "G" not in payload
    assert "signal" not in payload
    assert payload["vis"]["node_color"] == "#112233"
    assert payload["vis"]["edge_color"] == "#224466"

    gui._node_color_widget.value = "#abcdef"
    gui._edge_color_widget.value = "#cccccc"
    gui._node_size_widget.value = 8.0
    gui._edge_width_widget.value = 1.2
    gui._arrow_scale_widget.value = 0.7
    gui.node_signal_vertical_bars = False
    gui.node_signal_cmap = "viridis"

    gui.load_settings(str(settings_path))
    assert str(gui.vis.node_color).lower() == "#112233"
    assert str(gui.vis.edge_color).lower() == "#224466"
    assert pytest.approx(float(gui.vis.node_size)) == 27.5
    assert pytest.approx(float(gui.vis.edge_width)) == 4.5
    assert pytest.approx(float(gui.vis.arrow_scale_factor)) == 1.4
    assert gui.node_signal_vertical_bars is True
    assert gui.node_signal_cmap == "hot"


def test_save_load_settings_roundtrip_restores_reciprocal_and_node_edge_widget_state():
    G = nx.DiGraph()
    G.add_edges_from([(0, 1), (1, 0), (1, 2)])
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0), 2: (2.0, 0.0)}
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._reciprocal_edge_curve_strength_widget.value = 0.31
    gui._self_loop_scale_widget.value = 1.42
    gui._node_cmap_widget.value = "hot"
    gui._node_show_widget.value = False
    gui._node_show_labels_widget.value = False
    gui._node_textposition_widget.value = "top right"
    gui._edge_show_widget.value = False
    gui._edge_opacity_widget.value = 0.46
    gui._arrow_opacity_widget.value = 0.63
    gui._edge_cmap_widget.value = "greens_r"

    payload = gui.save_settings()

    gui2 = GraphVisualizationGUI(G, pos=pos)
    gui2.load_settings(payload)

    assert gui2.vis.separate_reciprocal_edges is True
    assert pytest.approx(float(gui2.vis.reciprocal_edge_curve_strength), abs=1e-6) == 0.31
    assert pytest.approx(float(gui2.vis.self_loop_scale), abs=1e-6) == 1.42
    assert str(gui2._node_cmap_widget.value).lower() == "hot"
    assert gui2._node_show_widget.value is False
    assert gui2._node_show_labels_widget.value is False
    assert str(gui2._node_textposition_widget.value).lower() == "top right"
    assert gui2._edge_show_widget.value is False
    assert pytest.approx(float(gui2._edge_opacity_widget.value), abs=1e-6) == 0.46
    assert pytest.approx(float(gui2._arrow_opacity_widget.value), abs=1e-6) == 0.63
    assert str(gui2._edge_cmap_widget.value).lower() == "greens_r"


def test_edge_signal_widgets_affect_graph():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui.allow_signal = True  # This rendering test explicitly enables GUI signal presentation.
    edge_sig = {e: float(i + 1) for i, e in enumerate(gui.G.edges())}

    gui.signal = edge_sig
    gui.edge_signal_enable = True
    gui.edge_signal_colorize = True
    gui.edge_signal_width = True
    gui.edge_signal_width_scale = 1.5
    gui.edge_signal_cmap = "blues_r"
    gui._render()

    lines = [t.line for t in gui.vis.fig.data if gui.vis._owns_trace(t, "edges") and t.mode == "lines"]
    assert {line.width for line in lines} == {0.5, 4.75, 9.0}
    assert len({line.color for line in lines}) == len(edge_sig)
    assert not isinstance(gui.vis.edge_color, dict)
    assert gui.vis.edge_width == 2.0


def test_signal_widget_changes_update_displayed_graph():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui.allow_signal = True  # This rendering test explicitly enables GUI signal presentation.
    node_sig = {n: float(i + 1) for i, n in enumerate(gui.G.nodes())}

    gui.signal = node_sig
    gui.node_signal_enable = True
    gui.node_signal_colorize = False
    gui.node_signal_vertical_bars = False
    gui.node_signal_height = False
    gui.node_signal_cmap = "hot"
    gui._render()
    names = [str(getattr(t, "name", "")) for t in gui.vis.fig.data]
    assert "Signal Bars" not in names

    gui.node_signal_vertical_bars = True
    names = [str(getattr(t, "name", "")) for t in gui.vis.fig.data]
    assert "Signal Bars" in names

    gui.node_signal_vertical_bars = False
    names = [str(getattr(t, "name", "")) for t in gui.vis.fig.data]
    assert "Signal Bars" not in names


def test_edge_controls_update_visualization():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._edge_show_widget.value = False
    gui._edge_color_widget.value = "#224466"
    gui._edge_cmap_widget.value = "viridis"
    gui._edge_width_widget.value = 5.5
    gui._edge_opacity_widget.value = 0.35
    gui._arrow_opacity_widget.value = 0.4
    gui._arrow_scale_widget.value = 1.25

    assert gui.vis.show_edges is False
    assert str(gui.vis.edge_color).lower() == "#224466"
    assert str(gui.vis.edge_cmap).lower() == "viridis"
    assert pytest.approx(float(gui.vis.edge_width)) == 5.5
    assert pytest.approx(float(gui.vis.edge_opacity)) == 0.35
    assert isinstance(gui.vis.arrow_params, dict)
    assert pytest.approx(float(gui.vis.arrow_params.get("arrow_opacity", 1.0))) == 0.4
    assert pytest.approx(float(gui.vis.arrow_scale_factor)) == 1.25
    assert gui._pane.object is gui.vis.fig


def test_edge_controls_use_edge_update_path():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    calls = []
    orig_update = gui.vis.update

    def wrapped_update(*args, **kwargs):
        calls.append(kwargs.copy())
        return orig_update(*args, **kwargs)

    gui.vis.update = wrapped_update
    gui._edge_show_widget.value = False
    gui._edge_color_widget.value = "#445566"
    gui._edge_cmap_widget.value = "hot"
    gui._edge_width_widget.value = 4.0
    gui._edge_opacity_widget.value = 0.5
    gui._arrow_opacity_widget.value = 0.6
    gui._arrow_scale_widget.value = 0.8

    # Edge controls update edges+arrows; arrow controls now use an arrows-only
    # incremental path for lower latency.
    assert len(calls) >= 5
    assert all(c.get("nodes") is False for c in calls)
    assert any(c.get("edges") is True and c.get("arrows") is True for c in calls)
    assert any(c.get("edges") is False and c.get("arrows") is True for c in calls)
    assert all(c.get("signal") is False for c in calls)
    assert all(c.get("refresh") is False for c in calls)


def test_edge_show_arrows_widget_updates_visualization():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._edge_show_arrows_widget.value = True
    assert gui.vis.show_arrows is True

    gui._edge_show_arrows_widget.value = False
    assert gui.vis.show_arrows is False


def test_arrow_opacity_widget_exists_and_is_bounded():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    assert hasattr(gui, "_arrow_opacity_widget")
    gui._arrow_opacity_widget.value = 2.0
    assert pytest.approx(float(gui._arrow_opacity_widget.value)) == 1.0
    gui._arrow_opacity_widget.value = -1.0
    assert pytest.approx(float(gui._arrow_opacity_widget.value)) == 0.0


def test_arrow_scale_widget_exists_and_is_bounded():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    assert hasattr(gui, "_arrow_scale_widget")
    gui._arrow_scale_widget.value = -1.0
    assert pytest.approx(float(gui._arrow_scale_widget.value)) == 0.0


def test_edge_tab_arrow_controls_only_sync_widgets():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    calls = []
    orig_update = gui.vis.update

    def wrapped_update(*args, **kwargs):
        calls.append(kwargs.copy())
        return orig_update(*args, **kwargs)

    gui.vis.update = wrapped_update
    gui._on_vis_edge_arrow_change(type("E", (), {"name": "show_arrows", "old": False, "new": True}))
    gui._on_vis_edge_arrow_change(type("E", (), {"name": "arrow_scale_factor", "old": 1.0, "new": 0.9}))

    assert len(calls) == 0


def test_unrelated_vis_param_change_does_not_bump_trigger_update():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    before = int(gui.trigger_update)

    # Direct vis changes should not globally bump GUI render trigger unless
    # they are part of explicitly bridged control parity paths.
    gui.vis.node_size = 21.0
    gui.vis.edge_width = 3.0

    assert int(gui.trigger_update) == before


def test_enable_box_select_is_automatic_by_dimension():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)

    gui._on_vis_plotly_config_change(type("E", (), {"name": "plotly_config", "old": None, "new": None}))
    removed = set(gui._pane.config.get("modeBarButtonsToRemove", []))
    assert "select2d" not in removed

    _to_3d(gui)
    gui._on_vis_plotly_config_change(type("E", (), {"name": "plotly_config", "old": None, "new": None}))
    removed = set(gui._pane.config.get("modeBarButtonsToRemove", []))
    assert "select2d" in removed


def test_node_symbol_options_are_restricted_in_3d_and_invalid_symbol_is_sanitized():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    allowed_3d = {"circle", "circle-open", "square", "square-open", "diamond", "diamond-open", "cross", "x"}
    assert allowed_3d.issubset(set(gui._node_symbol_widget.options))

    gui._on_node_symbol_change(type("E", (), {"new": "hexagon2"}))
    assert gui._node_symbol_widget.value in allowed_3d
    assert str(gui.vis.node_symbol) in allowed_3d


def test_node_symbol_options_restricted_in_3d_sanitize_invalid_widget_value():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)
    # Mimic late frontend value from old 2D options.
    gui._node_symbol_widget.value = "triangle-down"
    gui._sync_node_symbol_ui_state()
    # In 3D, widget options are restricted to supported 3D symbols; invalid
    # values are sanitized away.
    assert "triangle-down" not in set(gui._node_symbol_widget.options)
    assert str(gui.vis.node_symbol) in {"circle", "circle-open", "square", "square-open", "diamond", "diamond-open", "cross", "x"}


def test_separate_reciprocal_edges_control_enabled_for_reciprocal_digraph():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0)}
    gui = GraphVisualizationGUI(G, pos=pos)
    assert gui._reciprocal_edge_curve_strength_widget.disabled is False
    gui._reciprocal_edge_curve_strength_widget.value = 0.25
    assert gui.vis.separate_reciprocal_edges is True
    assert pytest.approx(float(gui.vis.reciprocal_edge_curve_strength)) == 0.25
    gui._reciprocal_edge_curve_strength_widget.value = 0.0
    assert gui.vis.separate_reciprocal_edges is False
    gui._reciprocal_edge_curve_strength_widget.value = 0.25
    assert pytest.approx(float(gui.vis.reciprocal_edge_curve_strength)) == 0.25
    gui._self_loop_scale_widget.value = 1.75
    assert pytest.approx(float(gui.vis.self_loop_scale)) == 1.75


def _to_3d(gui):
    if not gui.force_3d:
        gui._on_force3d_button()
    assert gui.force_3d is True
    assert all(len(v) == 3 for v in gui.pos.values())


def test_slider_applies_camera_every_change():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    # Simulate three successive slider drags/releases.
    gui._on_camera_az_change(type("E", (), {"new": 10.0}))
    eye1 = gui._normalize_camera(gui.vis.fig.layout.scene.camera)["eye"]
    gui._on_camera_az_change(type("E", (), {"new": 40.0}))
    eye2 = gui._normalize_camera(gui.vis.fig.layout.scene.camera)["eye"]
    gui._on_camera_az_change(type("E", (), {"new": 70.0}))
    eye3 = gui._normalize_camera(gui.vis.fig.layout.scene.camera)["eye"]

    assert eye1 != eye2
    assert eye2 != eye3
    assert pytest.approx(gui.camera_azimuth) == 70.0


def test_node_update_preserves_camera_in_3d():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_camera_r_change(type("E", (), {"new": 3.0}))
    gui._on_camera_az_change(type("E", (), {"new": 45.0}))
    gui._on_camera_el_change(type("E", (), {"new": 20.0}))
    before = gui._normalize_camera(gui.vis.fig.layout.scene.camera)

    gui._on_node_size_change(type("E", (), {"new": 22.0}))
    after = gui._normalize_camera(gui.vis.fig.layout.scene.camera)

    assert gui._camera_close(before, after, tol=1e-6)


def test_edge_update_preserves_camera_in_3d():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_camera_r_change(type("E", (), {"new": 2.6}))
    gui._on_camera_az_change(type("E", (), {"new": 35.0}))
    gui._on_camera_el_change(type("E", (), {"new": 15.0}))
    before = gui._normalize_camera(gui.vis.fig.layout.scene.camera)

    gui._on_edge_width_change(type("E", (), {"new": 3.5}))
    after = gui._normalize_camera(gui.vis.fig.layout.scene.camera)

    assert gui._camera_close(before, after, tol=1e-6)


def test_node_update_preserves_camera_after_plotly_relayout_drag():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    relayout = {
        "scene.camera.eye.x": 0.8,
        "scene.camera.eye.y": 1.6,
        "scene.camera.eye.z": 2.4,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }
    gui._on_relayout(type("E", (), {"new": relayout}))
    dragged = gui._normalize_camera(gui.camera_params)

    gui._on_node_color_change(type("E", (), {"new": "#445566"}))

    after = gui._normalize_camera(gui.vis.fig.layout.scene.camera)
    assert gui._camera_close(dragged, after, tol=1e-6)
    r, az, el = gui._camera_to_rae(dragged)
    assert pytest.approx(float(gui.camera_r), rel=1e-6, abs=1e-6) == r
    assert pytest.approx(float(gui.camera_azimuth), rel=1e-6, abs=1e-6) == az
    assert pytest.approx(float(gui.camera_elevation), rel=1e-6, abs=1e-6) == el


def test_node_color_change_ignores_stale_relayout_camera_snapshot():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_camera_r_change(type("E", (), {"new": 3.2}))
    gui._on_camera_az_change(type("E", (), {"new": 58.0}))
    gui._on_camera_el_change(type("E", (), {"new": 19.0}))
    active_before = gui._normalize_camera(gui.vis.fig.layout.scene.camera)

    # Inject stale relayout data that should not override the active camera.
    if hasattr(gui, "_pane") and gui._pane is not None:
        gui._ignore_relayout = True
        gui._pane.relayout_data = {
            "scene.camera.eye.x": 0.2,
            "scene.camera.eye.y": 0.4,
            "scene.camera.eye.z": 0.6,
            "scene.camera.up.x": 0.0,
            "scene.camera.up.y": 0.0,
            "scene.camera.up.z": 1.0,
            "scene.camera.center.x": 0.0,
            "scene.camera.center.y": 0.0,
            "scene.camera.center.z": 0.0,
        }
        gui._ignore_relayout = False

    gui._on_node_color_change(type("E", (), {"new": "#334455"}))
    active_after = gui._normalize_camera(gui.vis.fig.layout.scene.camera)

    assert gui._camera_close(active_before, active_after, tol=1e-6)


def test_force3d_toggle_compensates_arrow_scale_to_keep_effective_size():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    gui.vis.auto_scale_arrows = False
    gui.vis.arrow_scale_factor = 2.0

    gui._on_force3d_button()
    assert gui.force_3d is True
    assert pytest.approx(float(gui.vis.arrow_scale_factor), rel=1e-6, abs=1e-6) == 1.0

    gui._on_force3d_button()
    assert gui.force_3d is False
    assert pytest.approx(float(gui.vis.arrow_scale_factor), rel=1e-6, abs=1e-6) == 1.0


def test_force3d_toggle_changes_arrow_scale_with_default_autoscale_setting():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    # default auto_scale_arrows=True; verify toggle still applies dimension compensation
    gui.vis.arrow_scale_factor = 1.0
    gui._arrow_scale_widget.value = 1.0

    gui._on_force3d_button()
    assert gui.force_3d is True
    assert pytest.approx(float(gui.vis.arrow_scale_factor), rel=1e-6, abs=1e-6) == 1.0
    assert pytest.approx(float(gui._arrow_scale_widget.value), rel=1e-6, abs=1e-6) == 1.0

    gui._on_force3d_button()
    assert gui.force_3d is False
    assert pytest.approx(float(gui.vis.arrow_scale_factor), rel=1e-6, abs=1e-6) == 1.0


def test_save_restore_roundtrip_syncs_plot_and_sliders():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_camera_r_change(type("E", (), {"new": 3.0}))
    gui._on_camera_az_change(type("E", (), {"new": 25.0}))
    gui._on_camera_el_change(type("E", (), {"new": 15.0}))
    gui._on_save_button()

    saved = gui._normalize_camera(gui._saved_camera_params)
    gui._on_camera_r_change(type("E", (), {"new": 5.0}))
    gui._on_camera_az_change(type("E", (), {"new": 110.0}))
    gui._on_camera_el_change(type("E", (), {"new": -20.0}))
    gui._on_restore_button()

    assert gui._camera_close(gui.camera_params, saved, tol=1e-9)
    assert gui._camera_close(gui._normalize_camera(gui.vis.fig.layout.scene.camera), saved, tol=1e-9)
    r, az, el = gui._camera_to_rae(saved)
    assert pytest.approx(gui.camera_r, rel=1e-7, abs=1e-7) == r
    assert pytest.approx(gui.camera_azimuth, rel=1e-7, abs=1e-7) == az
    assert pytest.approx(gui.camera_elevation, rel=1e-7, abs=1e-7) == el


def test_save_button_shows_saved_feedback():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_save_button()

    assert gui._save_btn.name == "SAVED"
    assert gui._save_btn.button_type == "success"


def test_save_feedback_resets_on_slider_interaction():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_save_button()
    assert gui._save_btn.name == "SAVED"
    assert gui._save_btn.button_type == "success"

    gui._on_camera_az_drag(type("E", (), {"old": 30.0, "new": 31.0}))
    assert gui._save_btn.name == "SAVE"
    assert gui._save_btn.button_type == "primary"


def test_save_feedback_resets_on_plot_relayout_camera():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_save_button()
    assert gui._save_btn.name == "SAVED"
    assert gui._save_btn.button_type == "success"

    payload = {
        "scene.camera.eye.x": 1.0,
        "scene.camera.eye.y": 2.0,
        "scene.camera.eye.z": 2.0,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }
    gui._on_relayout(type("E", (), {"new": payload}))
    assert gui._save_btn.name == "SAVE"
    assert gui._save_btn.button_type == "primary"


def test_restore_sets_saved_button_state():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    gui._on_save_button()
    gui._on_camera_az_change(type("E", (), {"new": 70.0}))
    assert gui._save_btn.name == "SAVE"
    assert gui._save_btn.button_type == "primary"

    gui._on_restore_button()
    assert gui._save_btn.name == "SAVED"
    assert gui._save_btn.button_type == "success"


def test_relayout_camera_syncs_sliders():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    payload = {
        "scene.camera.eye.x": 1.0,
        "scene.camera.eye.y": 2.0,
        "scene.camera.eye.z": 2.0,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }
    gui._on_relayout(type("E", (), {"new": payload}))

    assert pytest.approx(gui.camera_r, rel=1e-7, abs=1e-7) == 3.0
    assert pytest.approx(gui.camera_azimuth, rel=1e-7, abs=1e-7) == pytest.approx(63.43494882292201)
    assert pytest.approx(gui.camera_elevation, rel=1e-7, abs=1e-7) == pytest.approx(41.810314895778596)
    assert pytest.approx(gui._camera_r_widget.value, rel=1e-7, abs=1e-7) == 3.0
    assert pytest.approx(gui._camera_az_widget.value, rel=1e-7, abs=1e-7) == pytest.approx(63.43494882292201)
    assert pytest.approx(gui._camera_el_widget.value, rel=1e-7, abs=1e-7) == pytest.approx(41.810314895778596)


def test_non_camera_relayout_does_not_overwrite_camera():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)
    gui._on_camera_r_change(type("E", (), {"new": 6.0}))
    before = gui._normalize_camera(gui.camera_params)

    gui._on_relayout(type("E", (), {"new": {"width": 500, "height": 400}}))
    after = gui._normalize_camera(gui.camera_params)

    assert gui._camera_close(before, after, tol=1e-9)


def test_dragmode_relayout_does_not_mutate_camera():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)
    gui._on_camera_r_change(type("E", (), {"new": 6.0}))
    before = gui._normalize_camera(gui.camera_params)
    gui._on_relayout(type("E", (), {"new": {"scene.dragmode": "turntable"}}))

    after = gui._normalize_camera(gui.camera_params)
    assert gui._camera_close(before, after, tol=1e-9)


def test_dragmode_plus_camera_relayout_updates_camera():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)
    gui._on_camera_r_change(type("E", (), {"new": 6.0}))
    before = gui._normalize_camera(gui.camera_params)
    gui._on_relayout(type("E", (), {"new": {
        "scene.dragmode": "pan",
        "dragmode": "pan",
        "scene.camera.eye.x": 0.2,
        "scene.camera.eye.y": 0.4,
        "scene.camera.eye.z": 0.6,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }}))
    after = gui._normalize_camera(gui.camera_params)
    assert not gui._camera_close(before, after, tol=1e-9)


def test_camera_payload_immediately_after_dragmode_is_applied():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)
    before = gui._normalize_camera(gui.camera_params)

    gui._on_relayout(type("E", (), {"new": {"scene.dragmode": "pan", "dragmode": "pan"}}))
    gui._on_relayout(type("E", (), {"new": {
        "scene.camera.eye.x": 0.2,
        "scene.camera.eye.y": 0.4,
        "scene.camera.eye.z": 0.6,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }}))
    after = gui._normalize_camera(gui.camera_params)
    assert not gui._camera_close(before, after, tol=1e-9)


def test_camera_event_after_dragmode_is_applied():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)
    before = gui._normalize_camera(gui.camera_params)

    gui._on_relayout(type("E", (), {"new": {"scene.dragmode": "turntable", "dragmode": "turntable"}}))
    cam = {
        "scene.camera.eye.x": 1.0,
        "scene.camera.eye.y": 2.0,
        "scene.camera.eye.z": 2.0,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }
    gui._on_relayout(type("E", (), {"new": cam}))

    after = gui._normalize_camera(gui.camera_params)
    assert not gui._camera_close(before, after, tol=1e-9)
    assert pytest.approx(gui.camera_r, rel=1e-7, abs=1e-7) == 3.0


def test_second_camera_event_after_dragmode_is_applied():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    cam1 = {
        "scene.camera.eye.x": 1.0,
        "scene.camera.eye.y": 2.0,
        "scene.camera.eye.z": 2.0,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }
    cam2 = {
        "scene.camera.eye.x": 0.5,
        "scene.camera.eye.y": 1.0,
        "scene.camera.eye.z": 1.0,
        "scene.camera.up.x": 0.0,
        "scene.camera.up.y": 0.0,
        "scene.camera.up.z": 1.0,
        "scene.camera.center.x": 0.0,
        "scene.camera.center.y": 0.0,
        "scene.camera.center.z": 0.0,
    }
    gui._on_relayout(type("E", (), {"new": cam1}))
    gui._on_relayout(type("E", (), {"new": cam2}))

    assert pytest.approx(gui.camera_r, rel=1e-7, abs=1e-7) == pytest.approx((0.5**2 + 1.0**2 + 1.0**2) ** 0.5)


def test_single_scene_camera_event_is_applied():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)
    before = gui._normalize_camera(gui.camera_params)

    cam = {
        "scene.camera": {
            "up": {"x": 0.0, "y": 0.0, "z": 1.0},
            "center": {"x": 0.0, "y": 0.0, "z": 0.0},
            "eye": {"x": 0.5, "y": 1.0, "z": 1.0},
        }
    }
    gui._on_relayout(type("E", (), {"new": cam}))
    after = gui._normalize_camera(gui.camera_params)

    assert not gui._camera_close(before, after, tol=1e-9)
    assert pytest.approx(gui.camera_r, rel=1e-7, abs=1e-7) == pytest.approx((0.5**2 + 1.0**2 + 1.0**2) ** 0.5)


def test_second_scene_camera_event_updates_camera():
    G, pos = _sample_graph()
    gui = GraphVisualizationGUI(G, pos=pos)
    _to_3d(gui)

    cam1 = {
        "scene.camera": {
            "up": {"x": 0.0, "y": 0.0, "z": 1.0},
            "center": {"x": 0.0, "y": 0.0, "z": 0.0},
            "eye": {"x": 0.5, "y": 1.0, "z": 1.0},
        }
    }
    cam2 = {
        "scene.camera": {
            "up": {"x": 0.0, "y": 0.0, "z": 1.0},
            "center": {"x": 0.0, "y": 0.0, "z": 0.0},
            "eye": {"x": 1.0, "y": 2.0, "z": 2.0},
        }
    }
    gui._on_relayout(type("E", (), {"new": cam1}))
    gui._on_relayout(type("E", (), {"new": cam2}))

    assert pytest.approx(gui.camera_r, rel=1e-7, abs=1e-7) == 3.0


def _owned_gui(dimension=2):
    graph = nx.DiGraph([(0, 1), (1, 0), (1, 2)])
    pos = {i: tuple(float(i + j) for j in range(dimension)) for i in graph}
    return GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)


def _observe_gui_updates(gui, monkeypatch):
    calls = {"build": [], "update": [], "publish": [], "object": []}
    for key, owner, name in [("build", gui, "_build_figure"),
                             ("update", gui.vis, "update"), ("publish", gui, "_publish_figure")]:
        original = getattr(owner, name)
        def wrapped(*args, original=original, key=key, **kwargs):
            calls[key].append(kwargs)
            return original(*args, **kwargs)
        monkeypatch.setattr(owner, name, wrapped)
    gui._pane.param.watch(lambda event: calls["object"].append(event), "object")
    return calls


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_partial_controls_have_one_publication_owner(monkeypatch, dimension):
    """Node edits update once without replacing edge objects, pane, layout or camera."""
    gui = _owned_gui(dimension)
    calls = _observe_gui_updates(gui, monkeypatch)
    figure, pane, layout = gui.vis.fig, gui._pane, gui.view()
    edges = [t for t in figure.data if t.name.startswith("Edges")]
    camera = figure.layout.scene.camera.to_plotly_json()
    gui._node_size_widget.value = 24
    assert len(calls["update"]) == len(calls["publish"]) == len(calls["object"]) == 1
    assert not calls["build"]
    assert calls["update"][0] == dict(nodes=True, edges=False, arrows=False, signal=False, refresh=False)
    assert gui.vis.fig is figure and gui._pane is pane
    assert gui.view() is layout and gui.view() is layout
    assert len(calls["publish"]) == 1
    assert all(any(current is edge for current in figure.data) for edge in edges)
    assert figure.layout.scene.camera.to_plotly_json() == camera
    assert gui._pane.link_figure is False


@pytest.mark.parametrize("control, value, flags", [
    ("_edge_width_widget", 3.25, dict(nodes=False, edges=True, arrows=True, signal=False, refresh=False)),
    ("_edge_show_arrows_widget", True, dict(nodes=False, edges=False, arrows=True, signal=False, refresh=False)),
])
def test_gui_edge_controls_publish_once(monkeypatch, control, value, flags):
    """Edge and arrow control routes share publication without redundant figure builds."""
    gui = _owned_gui(3)
    calls = _observe_gui_updates(gui, monkeypatch)
    getattr(gui, control).value = value
    assert calls["update"] == [flags]
    assert not calls["build"]
    assert len(calls["publish"]) == len(calls["object"]) == 1


def test_gui_nested_transaction_unions_layers_and_publishes_once(monkeypatch):
    """Several node/edge widgets can commit together through one renderer update."""
    gui = _owned_gui(3)
    calls = _observe_gui_updates(gui, monkeypatch)
    before = gui.vis.fig.to_json()
    with gui.transaction():
        gui._node_color_widget.value = "#334455"
        with gui.transaction():
            gui._node_size_widget.value = 23
            gui._edge_width_widget.value = 4
        assert not calls["publish"]
        assert gui.vis.fig.to_json() == before
    assert calls["update"] == [dict(nodes=True, edges=True, arrows=True, signal=False, refresh=False)]
    assert len(calls["publish"]) == len(calls["object"]) == 1
    assert not calls["build"]


def test_signal_atomic_changes_build_once_and_view_reads_do_not_rebuild(monkeypatch):
    """Signal parameters have one watcher route instead of direct and reactive renders."""
    gui = _owned_gui(3)
    gui.allow_signal = True  # This rendering test explicitly enables GUI signal presentation.
    gui.signal = {node: float(i) for i, node in enumerate(gui.G)}
    calls = _observe_gui_updates(gui, monkeypatch)
    pane, layout = gui._pane, gui.view()
    gui.param.update(node_signal_vertical_bars=True, signal_bar_width=3)
    assert len(calls["build"]) == len(calls["publish"]) == len(calls["object"]) == 1
    assert "Signal Bars" in [t.name for t in gui.vis.fig.data]
    assert gui._pane is pane and gui.view() is layout
    assert len(calls["build"]) == 1


def test_gui_full_request_dominates_partial_requests(monkeypatch):
    """A signal rebuild includes queued styles without an additional partial update."""
    gui = _owned_gui(3)
    gui.signal = {node: float(node + 1) for node in gui.G}
    calls = _observe_gui_updates(gui, monkeypatch)
    with gui.transaction():
        gui._node_size_widget.value = 26
        gui.node_signal_vertical_bars = True
        gui._edge_width_widget.value = 3
    assert len(calls["build"]) == len(calls["publish"]) == len(calls["object"]) == 1
    assert not calls["update"]
    assert list(next(t for t in gui.vis.fig.data if t.name == "Nodes").marker.size) == [26] * 3


def test_gui_aborted_transaction_does_not_publish_and_can_retry(monkeypatch):
    """Aborts discard pending work, preserve the displayed figure and allow correction."""
    gui = _owned_gui()
    calls = _observe_gui_updates(gui, monkeypatch)
    before = gui.vis.fig.to_json()
    with pytest.raises(RuntimeError, match="abort"):
        with gui.transaction():
            gui._node_size_widget.value = 29
            raise RuntimeError("abort")
    assert not calls["publish"] and not gui._gui_pending
    assert gui.vis.fig.to_json() == before
    assert gui.vis.node_size == 29
    gui._refresh_nodes_only()
    assert len(calls["publish"]) == 1


def test_gui_failed_update_does_not_publish_or_hide_validation(monkeypatch):
    """A bad numeric scale fails visibly before publication and does not poison the owner."""
    gui = _owned_gui()
    gui.vis.node_color = [1., 2., 3.]
    gui.vis.node_clim = (1, 1)
    calls = _observe_gui_updates(gui, monkeypatch)
    before = gui.vis.fig.to_json()
    with pytest.raises(ValueError, match="node_clim"):
        gui._refresh_nodes_only()
    assert not calls["publish"] and not gui._gui_updating and not gui._rendering
    assert gui.vis.fig.to_json() == before
    gui.vis.node_clim = (0, 3)
    gui._refresh_nodes_only()
    assert len(calls["publish"]) == 1


def test_gui_settings_load_has_one_synchronous_publication(monkeypatch):
    """Loading settings no longer clones or schedules repeated pane flushes."""
    gui = _owned_gui(3)
    settings = gui.save_settings()
    gui._node_size_widget.value = 27
    calls = _observe_gui_updates(gui, monkeypatch)
    pane = gui._pane
    gui.load_settings(settings)
    assert len(calls["build"]) == len(calls["publish"]) == len(calls["object"]) == 1
    assert gui._pane is pane and pane.object is gui.vis.fig


def test_gui_layout_and_size_changes_each_have_one_owner(monkeypatch):
    """Layout's own dependency handles its change; size edits avoid graph rebuilding."""
    gui = _owned_gui()
    calls = _observe_gui_updates(gui, monkeypatch)
    gui.layout = nx.circular_layout
    assert len(calls["build"]) == len(calls["publish"]) == 1
    figure = gui.vis.fig
    gui.param.update(height=500, width=600)
    assert len(calls["build"]) == 1 and len(calls["publish"]) == 2
    assert gui.vis.fig is figure and figure.layout.height == 500 and figure.layout.width == 600
    assert gui._height_widget.value == 500 and gui._width_widget.value == 600


def test_gui_updates_are_independent_between_viewers(monkeypatch):
    """One GUI transaction cannot defer another GUI's widget change."""
    a, b = _owned_gui(), _owned_gui()
    ca, cb = _observe_gui_updates(a, monkeypatch), _observe_gui_updates(b, monkeypatch)
    with a.transaction():
        a._node_size_widget.value = 21
        b._node_size_widget.value = 25
        assert not ca["publish"] and len(cb["publish"]) == 1
    assert len(ca["publish"]) == len(cb["publish"]) == 1


def test_unlinked_gui_camera_controls_use_relayout_without_object_publication(monkeypatch):
    """Explicit camera changes still reach the Bokeh model without publishing a figure."""
    from bokeh.document import Document
    gui = _owned_gui(3)
    root = gui._pane.get_root(Document())
    model = root.children[0]
    calls = _observe_gui_updates(gui, monkeypatch)
    gui._on_camera_r_change(type("Event", (), {"new": 3.5}))
    assert not calls["publish"] and not calls["object"]
    initializer = gui._pane._camera_initializers[root.id]
    assert initializer.target is model
    assert "scene.camera.eye.x" in initializer.relayout_request["payload"]
    assert initializer.relayout_request["payload"]["scene.uirevision"].startswith("gui-camera-")


@pytest.mark.parametrize("control, value", [
    ("_node_size_widget", 23.56789), ("_edge_width_widget", 3.14159),
    ("_node_opacity_widget", 0.74567), ("_node_line_width_widget", 2.34567),
    ("_node_textfont_size_widget", 17.34567), ("_edge_opacity_widget", 0.64567),
    ("_arrow_opacity_widget", 0.84567), ("_arrow_scale_widget", 1.23456),
])
def test_gui_numeric_rounding_does_not_publish_a_second_update(monkeypatch, control, value):
    """Feedback of a normalized value must not re-enter the update owner."""
    gui = _owned_gui()
    calls = _observe_gui_updates(gui, monkeypatch)
    getattr(gui, control).value = value
    assert len(calls["update"]) == len(calls["publish"]) == len(calls["object"]) == 1
    assert getattr(gui, control).value == round(value, 2)


def test_gui_public_update_publishes_explicit_renderer_edits(monkeypatch):
    """Custom renderer edits have a public route through the GUI publication owner."""
    gui = _owned_gui()
    calls = _observe_gui_updates(gui, monkeypatch)
    gui.vis.node_size = 31
    figure = gui.update(nodes=True, edges=False, arrows=False, signal=False)
    assert figure is gui.vis.fig
    assert list(next(t for t in figure.data if t.name == "Nodes").marker.size) == [31] * 3
    assert len(calls["update"]) == len(calls["publish"]) == 1


def test_gui_camera_request_during_publication_is_delivered_after_commit(monkeypatch):
    """A camera request from a publication observer must not be dropped or rebuild the graph."""
    gui = _owned_gui(3)
    calls = _observe_gui_updates(gui, monkeypatch)
    pushed = []
    original = gui._push_camera_to_frontend
    def push(camera):
        pushed.append(camera)
        return original(camera)
    monkeypatch.setattr(gui, "_push_camera_to_frontend", push)
    gui._pane.param.watch(lambda event: setattr(gui, "camera_r", 3.5), "object")
    gui._node_size_widget.value = 24
    assert len(calls["publish"]) == len(pushed) == 1
    assert not calls["build"] and not gui._pending_render
    eye = pushed[0]["eye"]
    assert sum(value ** 2 for value in eye.values()) ** 0.5 == pytest.approx(3.5)



def test_gui_subscription_installation_is_idempotent(monkeypatch):
    """Repeated setup must not multiply widget or renderer publications."""
    gui = _owned_gui()
    gui._install_watchers()
    gui._install_watchers()
    calls = _observe_gui_updates(gui, monkeypatch)
    gui._node_size_widget.value = 29
    assert len(calls["publish"]) == 1
    gui.vis.param.trigger("plotly_config")
    assert len(calls["publish"]) == 2


def test_disconnect_and_reconnect_preserves_external_subscriptions(monkeypatch):
    """Only GUI-owned widget, renderer, pane and Bokeh handlers are detached."""
    gui = _owned_gui()
    external = []
    gui._node_size_widget.param.watch(lambda e: external.append("widget"), "value")
    gui.vis.param.watch(lambda e: external.append("renderer"), "plotly_config")
    gui._pane.param.watch(lambda e: external.append("pane"), "relayout_data")
    def height(attr, old, new):
        external.append("bokeh")
    gui._height_widget.on_change("value_throttled", height)
    calls = _observe_gui_updates(gui, monkeypatch)
    gui._disconnect_watchers()
    gui._disconnect_watchers()
    gui._node_size_widget.value = 29
    gui.vis.param.trigger("plotly_config")
    gui._pane.relayout_data = {"xaxis.range[0]": 0}
    gui._height_widget.trigger("value_throttled", 400, 450)
    assert external == ["widget", "renderer", "pane", "bokeh"]
    assert not calls["publish"]
    gui._install_watchers()
    gui._install_watchers()
    gui._node_size_widget.value = 31
    assert len(calls["publish"]) == 1
    assert external.count("widget") == 2


def test_partial_subscription_install_failure_can_retry(monkeypatch):
    """A failed installation releases earlier handles rather than leaking callbacks."""
    gui = _owned_gui()
    gui._disconnect_watchers()
    original = gui._subscriptions.click
    def fail(*args):
        raise RuntimeError("installation failed")
    monkeypatch.setattr(gui._subscriptions, "click", fail)
    with pytest.raises(RuntimeError, match="installation failed"):
        gui._install_watchers()
    assert not gui._watchers_installed
    assert not gui._subscriptions._disconnectors
    monkeypatch.setattr(gui._subscriptions, "click", original)
    gui._install_watchers()
    calls = _observe_gui_updates(gui, monkeypatch)
    gui.node_signal_colorize = not gui.node_signal_colorize
    assert len(calls["publish"]) == 1



def test_mounted_bokeh_subscriptions_reconnect_without_duplicate_callbacks(monkeypatch):
    """Notebook dispatch wrappers must be removed by ownership, then restored once."""
    from bokeh.document import Document
    from pyviz_comms import Comm
    gui = _owned_gui()
    gui.view().get_root(Document(), comm=Comm())
    for _ in range(3):
        gui._disconnect_watchers()
        assert not gui._height_widget._callbacks.get("value_throttled")
        assert not gui._width_widget._callbacks.get("value_throttled")
        gui._install_watchers()
        gui._install_watchers()
        assert len(gui._height_widget._callbacks["value_throttled"]) == 1
    calls = _observe_gui_updates(gui, monkeypatch)
    gui._height_widget.trigger("value_throttled", gui.height, gui.height + 1)
    assert len(calls["publish"]) == 1


def test_renderer_subscriptions_deliver_on_successive_gui_instances():
    """Initialization must not leak batching flags to later renderers."""
    for _ in range(3):
        gui = _owned_gui()
        events = []
        gui.vis.param.watch(lambda e: events.append(e), "plotly_config")
        gui.vis.plotly_config = {"displaylogo": True}
        assert len(events) == 1
        assert not gui.vis.param._BATCH_WATCH



def test_disconnect_is_local_and_preserves_mounted_external_bokeh_callback():
    """Removing owned dispatch wrappers cannot disconnect another GUI or application."""
    from bokeh.document import Document
    from pyviz_comms import Comm
    a, b = _owned_gui(), _owned_gui()
    external = []
    a._height_widget.on_change("value_throttled", lambda attr, old, new: external.append(new))
    a.view().get_root(Document(), comm=Comm())
    a._disconnect_watchers()
    a._height_widget.trigger("value_throttled", 400, 450)
    assert external == [450]
    assert len(a._height_widget._callbacks["value_throttled"]) == 1
    b._node_size_widget.value = 25
    assert list(next(t for t in b.vis.fig.data if b.vis._owns_trace(t, "nodes")).marker.size) == [25] * 3


def test_gui_signal_bar_identity_survives_partial_node_refresh():
    """The GUI's historical bars have their own layer, separate from graph markers."""
    gui = _owned_gui()
    gui.signal = {node: float(node + 1) for node in gui.G}
    gui.allow_signal = True
    gui.node_signal_vertical_bars = True
    bars = [t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "gui_signal")]
    assert len(bars) == 1
    identity = bars[0].uid
    bars[0].name = "Nodes"
    gui._node_size_widget.value = 24
    assert any(t is bars[0] and t.uid == identity for t in gui.vis.fig.data)
    gui.update(rebuild=True)
    assert [t.uid for t in gui.vis.fig.data if gui.vis._owns_trace(t, "gui_signal")] == [identity]


@pytest.mark.parametrize("mounted", [False, True])
def test_gui_close_detaches_owned_callbacks_and_preserves_external_observers(mounted):
    """Close owns its UI/renderer, not external Param/Bokeh observers or graph data."""
    from bokeh.document import Document
    from pyviz_comms import Comm
    gui = _owned_gui()
    graph, vis, pane, widget = gui.G, gui.vis, gui._pane, gui._node_size_widget
    slider, download = gui._height_widget, gui._settings_download_widget
    layout = gui.view()
    external = []
    widget.param.watch(lambda e: external.append("widget"), "value")
    slider.on_change("value_throttled", lambda attr, old, new: external.append("bokeh"))
    if mounted:
        layout.get_root(Document(), comm=Comm())
    gui.close(); gui.close()
    assert gui.closed and vis.closed and gui.vis is None
    assert not layout.objects and not layout._models and not pane._models
    assert not pane._camera_initializers and not gui._gui_pending
    assert not gui._subscriptions._disconnectors and not gui._pane_subscriptions._disconnectors
    assert not gui._dependency_watchers
    assert widget.disabled and download.callback is None
    assert gui.G is None and gui.pos is None and gui.signal is None
    assert gui._height_widget is None and gui._width_widget is None
    with pytest.raises(RuntimeError, match="closed"):
        layout.get_root(Document())
    widget.value = 25
    slider.trigger("value_throttled", 400, 450)
    gui.width = 700
    gui.layout = nx.circular_layout
    gui._on_relayout(type("Event", (), {"new": {"scene.camera.eye.x": 99}}))
    assert external == ["widget", "bokeh"]
    assert not gui._gui_pending and vis.fig is None
    assert len(graph) == 3


@pytest.mark.parametrize("entry", ["view", "update", "show_signal", "transaction", "save_settings", "load_settings", "_install_watchers"])
def test_gui_public_entry_points_reject_use_after_close(entry):
    """The terminal API cannot reconnect widgets or publish after disposal."""
    gui = _owned_gui()
    gui.close()
    with pytest.raises(RuntimeError, match="closed"):
        if entry == "transaction":
            with gui.transaction(): pass
        elif entry == "show_signal": gui.show_signal([1., 2., 3.])
        elif entry == "load_settings": gui.load_settings({})
        else: getattr(gui, entry)()


def test_gui_close_discards_pending_transaction_and_exception():
    """Closing an active batch must discard previously queued rebuilds on all exits."""
    gui = _owned_gui()
    with pytest.raises(ValueError):
        with gui.transaction():
            gui.allow_signal = True
            with gui.transaction():
                gui.close()
                raise ValueError("aborted")
    assert gui.closed and not gui._gui_pending and gui._gui_update_depth == 0
    assert gui.vis is None and gui._pane is None


def test_gui_close_during_publication_does_not_resume_or_recreate_resources():
    """An application observer may close the GUI during synchronous publication."""
    gui = _owned_gui()
    gui._pane.param.watch(lambda e: gui.close(), "object")
    gui._node_size_widget.value = 24
    assert gui.closed and not gui._gui_pending and gui._pane is None
    assert not gui._gui_updating and gui._suppress_widget_callbacks


def test_close_one_gui_keeps_a_shared_parent_and_another_gui_usable():
    """Dispose only the owned subtree, preserving a caller-owned enclosing root."""
    from bokeh.document import Document
    from pyviz_comms import Comm
    a, b = _owned_gui(), _owned_gui()
    parent = pn.Column(a.view(), b.view())
    root = parent.get_root(Document(), comm=Comm())
    before = b._pane.object
    a.close()
    assert root.id in pn.state._views and parent._models
    assert not b.closed and b._pane._models
    b._node_size_widget.value = 29
    assert b._pane.object is before
    assert list(next(t for t in before.data if b.vis._owns_trace(t, "nodes")).marker.size) == [29] * 3
    b.close()
    parent._cleanup(root)
    pn.state._views.pop(root.id, None)


def test_gui_server_session_teardown_closes_final_view():
    """Document session destruction must release the complete GUI and renderer."""
    from bokeh.document import Document
    gui = _owned_gui()
    layout = gui.view()
    doc = Document()
    root = layout.get_root(doc)
    callback = layout._mounts.roots[root.id][2]
    assert callback in doc.session_destroyed_callbacks
    callback(type("Context", (), {"_document": doc})())
    assert gui.closed and not layout._models
    assert not layout._mounts.roots and not doc.session_destroyed_callbacks
    assert root.id not in pn.state._views


def test_repeated_gui_mount_update_close_releases_retained_widget_bindings():
    """Retained framework controls/figures/roots cannot keep closed viewers alive."""
    import gc, weakref
    from bokeh.document import Document
    from pyviz_comms import Comm
    references, retained = [], []
    for _ in range(5):
        gui = _owned_gui()
        vis, pane = gui.vis, gui._pane
        layout = gui.view()
        param_pane = layout.select(pn.Param)[0]
        retained.extend([gui._node_size_widget, gui._height_widget, param_pane,
                         gui._settings_download_widget, vis.fig, layout.get_root(Document(), comm=Comm())])
        gui._node_size_widget.value = 25
        references.extend([weakref.ref(gui), weakref.ref(vis), weakref.ref(pane)])
        gui.close()
    del gui, vis, pane, layout, param_pane
    gc.collect()
    assert all(reference() is None for reference in references)
    assert len(retained) == 30



def test_queued_owned_callback_is_inert_and_does_not_retain_closed_gui():
    """An event already dispatched before unwatch cannot execute after close."""
    import gc, weakref
    gui = _owned_gui()
    widget = gui._node_size_widget
    watcher = next(w for w in widget.param.watchers["value"]["value"]
                   if w.fn.__module__ == "alg_graphs.subscriptions")
    callback = watcher.fn
    reference = weakref.ref(gui)
    gui.close()
    callback(type("Event", (), {"new": 28., "old": 15.})())
    assert gui.vis is None
    del gui, watcher
    gc.collect()
    assert reference() is None



def test_close_preserves_external_bokeh_event_callbacks_after_notebook_mount():
    """Disposal preserves application event handlers as well as property observers."""
    from bokeh.document import Document
    from bokeh.events import ModelEvent
    from pyviz_comms import Comm
    gui = _owned_gui()
    slider = gui._height_widget
    events = []
    class ApplicationEvent(ModelEvent):
        event_name = "application_lifecycle_test"
    slider.on_event(ApplicationEvent, lambda event: events.append(event))
    gui.view().get_root(Document(), comm=Comm())
    gui.close()
    event = ApplicationEvent(model=slider)
    slider._trigger_event(event)
    assert events == [event]


@pytest.mark.parametrize("dimension", [2, 3])
def test_numeric_palette_edit_keeps_trace_objects_and_publishes_once(dimension):
    """A palette-only edit must not rebuild validated node arrays or touch other layers."""
    import numpy as np
    from alg_graphs.benchmarks import Workload, make_graph, make_positions, make_gui
    cfg = Workload(nodes=25, dimension=dimension, styles=4)
    graph = make_graph(cfg)
    gui = make_gui(graph, make_positions(graph, cfg), cfg)
    traces = tuple(gui.vis.fig.data)
    publications = []
    gui._pane.param.watch(lambda e: publications.append(e), "object")
    try:
        for cmap in ["hot", "viridis"]:
            gui._node_cmap_widget.value = cmap
            assert all(a is b for a, b in zip(traces, gui.vis.fig.data))
            node = next(t for t in traces if gui.vis._owns_trace(t, "nodes"))
            assert tuple(node.marker.colorscale) == gui.vis._color_channels["node_color"].palette.stops
            np.testing.assert_array_equal(node.customdata, np.arange(25))
        assert len(publications) == 2
    finally:
        gui.close()


def test_unchanged_camera_assignment_skips_plotly_layout_validation(monkeypatch):
    """Style refreshes should not validate an identical requested scene camera again."""
    gui = _owned_gui(3)
    figure = gui.vis.fig
    camera = figure.layout.scene.camera.to_plotly_json()
    calls = []
    original = figure.update_layout
    def record(*args, **kwargs):
        calls.append(kwargs)
        return original(*args, **kwargs)
    monkeypatch.setattr(figure, "update_layout", record)
    try:
        gui._set_camera_on_figure(figure, camera)
        assert not calls
        camera["eye"]["x"] += .25
        gui._set_camera_on_figure(figure, camera)
        assert len(calls) == 1
        assert figure.layout.scene.camera.to_plotly_json() == camera
    finally:
        gui.close()


@pytest.mark.parametrize("change", ["size", "values", "domain", "labels", "dense", "text", "position", "symbol", "literal", "hidden"])
def test_palette_fast_path_falls_back_for_pending_render_changes(change, monkeypatch):
    """A palette edit must still apply unflushed Python style and geometry changes."""
    from alg_graphs.benchmarks import Workload, make_graph, make_positions, make_gui
    cfg = Workload(nodes=12, styles=3)
    graph = make_graph(cfg)
    gui = make_gui(graph, make_positions(graph, cfg), cfg)
    trace = next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
    if change == "size": gui.vis.node_size = 27
    elif change == "values": gui.vis.node_color = list(range(12))
    elif change == "domain": gui.vis.node_clim = (-5, 10)
    elif change == "labels": gui.vis.show_node_labels = True
    elif change == "dense": gui.vis.dense_graph_mode = True
    elif change == "text": gui.vis.node_text = {node: f"N{node}" for node in graph}
    elif change == "position": trace.x = [100.] * 12
    elif change == "symbol": gui.vis.node_symbol = "square"
    elif change == "literal": gui.vis.param.update(node_color="red", node_color_mode="literal")
    elif change == "hidden": gui.vis.show_nodes = False
    calls = _observe_gui_updates(gui, monkeypatch)
    try:
        gui._node_cmap_widget.value = "hot"
        assert len(calls["update"]) == len(calls["publish"]) == 1
        current = [t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes")]
        assert not current or current[0] is not trace
        if change == "size": assert list(current[0].marker.size) == [27] * 12
        if change == "labels": assert current[0].mode == "markers+text"
        if change == "symbol": assert current[0].marker.symbol == "square"
    finally:
        gui.close()


def test_palette_transaction_merges_with_size_and_keeps_generic_update(monkeypatch):
    """A coalesced palette/size transaction must not publish the palette fast path alone."""
    gui = _owned_gui(3)
    calls = _observe_gui_updates(gui, monkeypatch)
    try:
        with gui.transaction():
            gui._node_cmap_widget.value = "hot"
            gui._node_size_widget.value = 29
        assert len(calls["update"]) == len(calls["publish"]) == len(calls["object"]) == 1
        assert list(next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes")).marker.size) == [29] * 3
    finally:
        gui.close()


def test_palette_publication_does_not_toggle_scene_revision(monkeypatch):
    """An unchanged GUI camera revision should not generate transient layout edits."""
    from alg_graphs.benchmarks import Workload, make_graph, make_positions, make_gui
    cfg = Workload(nodes=12, dimension=3, styles=3)
    graph = make_graph(cfg)
    gui = make_gui(graph, make_positions(graph, cfg), cfg)
    relayouts = []
    original = gui.vis.fig.update_layout
    def record(*args, **kwargs):
        relayouts.append(kwargs)
        return original(*args, **kwargs)
    monkeypatch.setattr(gui.vis.fig, "update_layout", record)
    try:
        gui._node_cmap_widget.value = "hot"
        assert not relayouts
        assert gui.vis.fig.layout.scene.uirevision == f"gui-camera-{gui._gui_camera_revision}"
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("values", [(1.0, -2.0), (0.0, 0.0), (3.0,), ()],
                         ids=["signed", "zero", "single", "empty"])
def test_gui_signal_bars_have_independent_stems_and_aligned_hover(dimension, values):
    """Bars represent independent signed samples in graph order, including empty input."""
    from alg_graphs.graphvisualization_gui import graph_signal

    labels = ["right", 17][:len(values)]
    graph = nx.empty_graph(labels)
    pos = {node: (float(i * 10), 2.0, 3.0)[:dimension]
           for i, node in enumerate(labels)}
    signal = dict(reversed(list(zip(labels, values))))
    traces = graph_signal(graph, pos, signal)
    if not values:
        assert traces == []
        return
    assert len(traces) == 1
    trace = traces[0]
    assert trace.type == ("scatter" if dimension == 2 else "scatter3d")
    assert trace.connectgaps is not True
    assert len(trace.text) == len(trace.x) == len(trace.y) == 3 * len(values)
    if dimension == 3:
        assert len(trace.z) == len(trace.x)
    denominator = max(map(abs, values)) or 1.0
    for i, (node, value) in enumerate(zip(labels, values)):
        offset = 3 * i
        base = pos[node]
        tip = list(base)
        tip[-1] += value / denominator
        for axis, field in enumerate(("x", "y", "z")[:dimension]):
            assert list(getattr(trace, field)[offset:offset + 3]) == [base[axis], tip[axis], None]
        expected = f"Node: {node}<br>Signal: {value:.3g}"
        assert list(trace.text[offset:offset + 3]) == [expected, expected, ""]


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_signal_bar_refresh_and_toggle_preserve_separate_samples(dimension):
    """GUI rebuilds publish one separated signal layer and retain graph geometry."""
    graph = nx.path_graph(["right", 17])
    pos = {"right": (0.0, 0.0, 0.0)[:dimension], 17: (10.0, 0.0, 0.0)[:dimension]}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3,
                                node_signal_colorize=False, allow_signal=True)
    try:
        gui.node_signal_vertical_bars = True
        gui.show_signal({17: -2.0, "right": 1.0})

        def bars():
            return [trace for trace in gui.vis.fig.data if gui.vis._owns_trace(trace, "gui_signal")]

        assert len(bars()) == 1
        assert bars()[0].type == ("scatter" if dimension == 2 else "scatter3d")
        identity = bars()[0].uid
        assert list(bars()[0].x) == [0.0, 0.0, None, 10.0, 10.0, None]
        assert list(bars()[0].text) == (
            ["Node: right<br>Signal: 1"] * 2 + [""]
            + ["Node: 17<br>Signal: -2"] * 2 + [""]
        )
        for _ in range(2):
            gui.show_signal({"right": -4.0, 17: 2.0})
            assert len(bars()) == 1
            assert bars()[0].uid == identity
            assert list(bars()[0].text) == (
                ["Node: right<br>Signal: -4"] * 2 + [""]
                + ["Node: 17<br>Signal: 2"] * 2 + [""]
            )
            gui.node_signal_vertical_bars = False
            assert bars() == []
            gui.node_signal_vertical_bars = True
        assert bars()[0].uid == identity
        assert gui.pos == pos
        nodes = next(trace for trace in gui.vis.fig.data if gui.vis._owns_trace(trace, "nodes"))
        assert list(nodes.x) == [0.0, 10.0]
        assert list(nodes.y) == [0.0, 0.0]
        if dimension == 3:
            assert list(nodes.z) == [0.0, 0.0]
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("exit_mode", ["colorize", "enable", "remove"])
def test_node_signal_restores_base_styles(dimension, exit_mode):
    """Signal presentation leaves base inputs intact and restores their actual marker style."""
    graph = nx.path_graph(["left", 17, "right"])
    pos = {node: (float(i), 0.0, 0.0)[:dimension] for i, node in enumerate(graph)}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3,
                                allow_signal=True)
    gui.vis.param.update(node_color="#123456", node_cmap="Plasma")
    try:
        gui.show_signal({"right": 3.0, 17: 2.0, "left": 1.0})
        marker = lambda: next(t.marker for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
        assert list(marker().color) == [1.0, 2.0, 3.0]
        assert gui.vis.node_color == "#123456"
        assert gui.vis.node_cmap == "Plasma"
        if exit_mode == "remove":
            gui.show_signal(None)
        else:
            setattr(gui, "node_signal_" + exit_mode, False)
        assert marker().color == "rgb(18,52,86)"
        assert gui.vis.node_color == "#123456"
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("exit_mode", ["colorize", "width", "enable", "remove"])
def test_edge_signal_restores_independent_base_color_and_width(dimension, exit_mode):
    """Color and width overrides are independently reversible in actual edge traces."""
    graph = nx.path_graph(["left", 17, "right"])
    pos = {node: (float(i), 0.0, 0.0)[:dimension] for i, node in enumerate(graph)}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3,
                                allow_signal=True, edge_signal_enable=True, edge_signal_width=True)
    gui.vis.param.update(edge_color="#123456", edge_width=3.0)
    try:
        gui.show_signal({edge: float(i + 1) for i, edge in enumerate(graph.edges())})
        lines = lambda: [t.line for t in gui.vis.fig.data if gui.vis._owns_trace(t, "edges") and t.mode == "lines"]
        assert {line.width for line in lines()} == {0.5, 6.0}
        assert gui.vis.edge_color == "#123456"
        assert gui.vis.edge_width == 3.0
        if exit_mode == "remove":
            gui.show_signal(None)
        else:
            setattr(gui, "edge_signal_" + exit_mode, False)
        if exit_mode != "width":
            assert {line.color for line in lines()} == {"rgb(18,52,86)"}
        if exit_mode != "colorize":
            assert {line.width for line in lines()} == {3.0}
    finally:
        gui.close()


def test_signal_active_style_edits_and_settings_keep_base_inputs():
    """GUI/Python base edits survive signal overrides and portable settings round trips."""
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos, allow_signal=True)
    clone = GraphVisualizationGUI(graph, pos=pos, allow_signal=True)
    try:
        signal = {node: float(node + 1) for node in graph}
        gui.show_signal(signal)
        gui._node_color_widget.value = "#224466"
        gui._node_cmap_widget.value = "hot"
        assert gui.vis.node_color == "#224466"
        marker = next(t.marker for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
        assert list(marker.color) == [1.0, 2.0, 3.0, 4.0]
        assert gui.vis._color_scales["node_color"].cmap == "viridis"
        payload = json.loads(json.dumps(gui.save_settings()))
        assert payload["vis"]["node_color"] == "#224466"
        clone.signal = signal
        clone.load_settings(payload)
        for view in (gui, clone):
            view.node_signal_enable = False
            marker = next(t.marker for t in view.vis.fig.data if view.vis._owns_trace(t, "nodes"))
            assert marker.color == "rgb(34,68,102)"
            assert view.vis.node_cmap == "hot"
        gui.node_signal_enable = True
        gui.vis.node_color = [4.0, 3.0, 2.0, 1.0]
        gui.update(nodes=True, edges=False, arrows=False, signal=False)
        assert list(next(t.marker.color for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))) == [1., 2., 3., 4.]
        gui.show_signal(None)
        assert list(next(t.marker.color for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))) == [4., 3., 2., 1.]
    finally:
        gui.close()
        clone.close()


@pytest.mark.parametrize("width_only", [False, True])
def test_invalid_signal_preserves_last_valid_figure_and_base_inputs(width_only):
    """Invalid numeric signals fail before replacing presentation or the last valid figure."""
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos, allow_signal=True,
                                edge_signal_enable=True, edge_signal_width=True,
                                edge_signal_colorize=not width_only)
    try:
        signal = ({edge: float(i + 1) for i, edge in enumerate(graph.edges())} if width_only
                  else {node: float(node + 1) for node in graph})
        gui.show_signal(signal)
        figure = gui.vis.fig
        before = figure.to_json()
        base = (gui.vis.node_color, gui.vis.edge_color, gui.vis.edge_width)
        invalid = dict(signal)
        invalid[next(iter(invalid))] = float("nan")
        with pytest.raises(ValueError, match="signal"):
            gui.show_signal(invalid)
        assert gui.vis.fig is figure
        assert figure.to_json() == before
        assert (gui.vis.node_color, gui.vis.edge_color, gui.vis.edge_width) == base
        gui.show_signal(signal)
        gui.show_signal(None)
    finally:
        gui.close()



def test_signal_override_restores_categorical_palette_and_registry():
    """Numeric signal presentation does not alter base categorical inputs or slots."""
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos, allow_signal=True)
    try:
        gui.vis.param.update(node_color=["a", "b", "a", "b"],
                             node_color_mode="categorical", node_cmap="plotly:Safe")
        gui.update(rebuild=True)
        colors = list(next(t.marker.color for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes")))
        slots = dict(gui.vis._category_indices["node_color"])
        gui.show_signal({node: float(node + 1) for node in graph})
        assert gui.vis.node_color_mode == "categorical"
        assert gui.vis.node_cmap == "plotly:Safe"
        assert gui.vis._category_indices["node_color"] == slots
        gui.node_signal_colorize = False
        assert list(next(t.marker.color for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))) == colors
    finally:
        gui.close()


def test_edge_base_edits_during_signal_and_close_release_overrides():
    """Deferred edge edits remain effective on disable and overrides own no data after close."""
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos, allow_signal=True,
                                edge_signal_enable=True, edge_signal_width=True)
    try:
        gui.show_signal({edge: float(i + 1) for i, edge in enumerate(graph.edges())})
        gui._edge_color_widget.value = "#224466"
        gui._edge_width_widget.value = 4.0
        lines = [t.line for t in gui.vis.fig.data if gui.vis._owns_trace(t, "edges") and t.mode == "lines"]
        assert {line.width for line in lines} == {0.5, 3.25, 6.0}
        payload = gui.save_settings()
        assert payload["vis"]["edge_color"] == "#224466"
        assert payload["vis"]["edge_width"] == 4.0
        gui.edge_signal_enable = False
        lines = [t.line for t in gui.vis.fig.data if gui.vis._owns_trace(t, "edges") and t.mode == "lines"]
        assert {line.width for line in lines} == {4.0}
        assert {line.color for line in lines} == {"rgb(34,68,102)"}
        gui.edge_signal_enable = True
        vis = gui.vis
    finally:
        gui.close()
    assert vis._presentation_overrides == {}


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_arrow_opacity_changes_rendered_arrows_once(dimension, monkeypatch):
    """Arrow controls publish one effective opacity update without replacing graph layers."""
    graph = nx.DiGraph([("left", "right")])
    pos = {"left": (0., 0., 0.)[:dimension], "right": (1., 0., 0.)[:dimension]}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)
    try:
        gui._edge_show_arrows_widget.value = True
        nodes = next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
        edges = next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "edges"))
        camera = gui.vis.fig.layout.scene.camera.to_plotly_json()
        calls = []
        publish = gui._publish_figure
        monkeypatch.setattr(gui, "_publish_figure", lambda: (calls.append(True), publish())[-1])
        gui._arrow_opacity_widget.value = 0.2
        assert len(calls) == 1
        arrows = ([t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "arrows_3d")] if dimension == 3
                  else [a for a in gui.vis.fig.layout.annotations if gui.vis._owns_arrow_annotation(a)])
        assert arrows and all(a.opacity == 0.2 for a in arrows)
        assert any(t is nodes for t in gui.vis.fig.data) and any(t is edges for t in gui.vis.fig.data)
        assert gui.vis.fig.layout.scene.camera.to_plotly_json() == camera
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_arrow_settings_roundtrip_preserves_rendered_specification(dimension):
    """Settings and controls resolve the same current arrow opacity and placement."""
    graph = nx.DiGraph([(0, 1)])
    pos = {0: (0., 0., 0.)[:dimension], 1: (1., 0., 0.)[:dimension]}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)
    clone = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)
    try:
        gui.vis.arrow_params = {"offset_fraction": 0.7, "head_size": 2.0, "arrow_opacity": 0.3}
        gui._edge_show_arrows_widget.value = True
        clone.load_settings(json.loads(json.dumps(gui.save_settings())))
        if dimension == 2:
            arrow, = [a for a in clone.vis.fig.layout.annotations if clone.vis._owns_arrow_annotation(a)]
            assert arrow.x == pytest.approx(0.7)
            assert arrow.arrowsize == pytest.approx(2.0)
        else:
            arrow, = [t for t in clone.vis.fig.data if clone.vis._owns_trace(t, "arrows_3d")]
            assert list(arrow.x) == pytest.approx([0.7])
        assert arrow.opacity == 0.3
    finally:
        gui.close()
        clone.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_arrow_batch_notifications_publish_one_resolved_update(dimension, monkeypatch):
    """Param batches deliver multiple events to the shared arrow-control synchronizer."""
    graph = nx.DiGraph([(0, 1)])
    gui = GraphVisualizationGUI(graph, pos={0: (0., 0., 0.)[:dimension],
                                           1: (1., 0., 0.)[:dimension]}, force_3d=dimension == 3)
    try:
        calls = []
        publish = gui._publish_figure
        monkeypatch.setattr(gui, "_publish_figure", lambda: (calls.append(True), publish())[-1])
        with gui.transaction():
            gui.vis.param.update(show_arrows=True, arrow_scale_factor=2.0,
                                 arrow_params={"arrow_opacity": 0.2, "offset_fraction": 0.7})
            gui.update(nodes=False, edges=False, arrows=True, signal=False)
        assert len(calls) == 1
        arrows = ([t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "arrows_3d")] if dimension == 3
                  else [a for a in gui.vis.fig.layout.annotations if gui.vis._owns_arrow_annotation(a)])
        assert arrows and all(a.opacity == 0.2 for a in arrows)
        assert gui._arrow_opacity_widget.value == 0.2
    finally:
        gui.close()



def test_gui_arrow_feedback_does_not_replace_invalid_or_unrounded_python_input():
    """Widget feedback cannot sanitize invalid input or round a caller's valid arrow spec."""
    gui = GraphVisualizationGUI(nx.DiGraph([(0, 1)]), pos={0: (0., 0.), 1: (1., 0.)})
    try:
        gui._edge_show_arrows_widget.value = True
        before = gui.vis.fig.to_json()
        gui.vis.arrow_params = {"arrow_opacity": float("nan")}
        with pytest.raises(ValueError, match="arrow_opacity"):
            gui.update(nodes=False, edges=False, arrows=True, signal=False)
        assert gui.vis.fig.to_json() == before
        gui.vis.arrow_params = {"arrow_opacity": 0.333}
        gui.update(nodes=False, edges=False, arrows=True, signal=False)
        assert gui.vis.arrow_params["arrow_opacity"] == 0.333
        assert all(a.opacity == 0.333 for a in gui.vis.fig.layout.annotations)
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_edge_only_updates_preserve_arrows_and_controls_refresh_dependencies(dimension, monkeypatch):
    """Custom excluded-layer edits preserve arrows; ordinary controls request both layers."""
    graph = nx.DiGraph([(0, 1), (1, 0), (0, 0)])
    gui = GraphVisualizationGUI(graph, pos={0: (0., 0., 0.)[:dimension],
                                           1: (1., 0.3, 0.2)[:dimension]}, force_3d=dimension == 3)
    try:
        gui._edge_show_arrows_widget.value = True
        def arrows():
            return ([t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "arrows_3d")] if dimension == 3
                    else [a for a in gui.vis.fig.layout.annotations if gui.vis._owns_arrow_annotation(a)])
        original = [a.to_plotly_json() for a in arrows()]
        calls = []
        publish = gui._publish_figure
        monkeypatch.setattr(gui, "_publish_figure", lambda: (calls.append(True), publish())[-1])
        gui.vis.edge_width = 4.
        gui.update(nodes=False, edges=True, arrows=False, signal=False)
        assert len(calls) == 1
        assert [a.to_plotly_json() for a in arrows()] == original
        calls.clear()
        gui._edge_color_widget.value = "#224466"
        assert len(calls) == 1 and arrows()
        if dimension == 3:
            assert all(a.colorscale[0][1] == "rgb(34,68,102)" for a in arrows())
        else:
            assert all(a.arrowcolor == "rgb(34,68,102)" for a in arrows())
        for _ in range(2):
            gui._edge_show_widget.value = False
            assert not arrows()
            gui._edge_show_widget.value = True
            assert arrows()
    finally:
        gui.close()


@pytest.mark.parametrize("kind", ["change", "event"])
@pytest.mark.parametrize("mounted", [False, True])
@pytest.mark.parametrize("late", [False, True])
def test_owned_bokeh_cleanup_preserves_decorator_identity_and_order(kind, mounted, late):
    """Cleanup preserves caller decoration and registration order before/after mounting."""
    from functools import wraps
    from bokeh.document import Document
    from bokeh.events import ModelEvent
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh
    model = Slider(start=0, end=10, value=0)
    pane = _OwnedBokeh(model)
    calls = []
    class ApplicationEvent(ModelEvent):
        event_name = "decorated_cleanup_test"
    if kind == "change":
        def base(attr, old, new): calls.append("body")
    else:
        def base(event): calls.append("body")
    def decorate(callback, name):
        @wraps(callback)
        def decorated(*args):
            calls.append(name)
            return callback(*args)
        return decorated
    first = decorate(decorate(base, "inner"), "outer")
    second = decorate(base, "second")
    def register():
        if kind == "change": model.on_change("value", first, second)
        else: model.on_event(ApplicationEvent, first, second)
    if not late: register()
    root = pane.get_root(Document(), comm=Comm()) if mounted else None
    if late: register()
    try:
        pane._cleanup(root)
        pane._cleanup(root)
        callbacks = model._callbacks["value"] if kind == "change" else model._event_callbacks[ApplicationEvent.event_name]
        assert len(callbacks) == 2 and callbacks[0] is first and callbacks[1] is second
        if kind == "change": model.value = 1
        else: model._trigger_event(ApplicationEvent(model=model))
        assert calls == ["outer", "inner", "body", "second", "body"]
    finally:
        pane._cleanup(root)


@pytest.mark.parametrize("mounted", [False, True])
@pytest.mark.parametrize("decorated_owned", [False, True])
@pytest.mark.parametrize("cleanup_first", [False, True])
def test_owned_bokeh_disconnect_distinguishes_decorators_of_the_same_function(mounted, decorated_owned, cleanup_first):
    """Disconnect removes the exact owned callable while retaining an external wrapper of its base."""
    from functools import wraps
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh
    calls = []
    def base(attr, old, new): calls.append("body")
    @wraps(base)
    def owned(*args):
        calls.append("owned")
        base(*args)
    @wraps(base)
    def external(*args):
        calls.append("external")
        base(*args)
    model = Slider(start=0, end=10, value=0)
    model.on_change("value", external)
    pane = _OwnedBokeh(model)
    root = pane.get_root(Document(), comm=Comm()) if mounted else None
    disconnect = pane.watch_change("value", owned if decorated_owned else base)
    try:
        if cleanup_first: pane._cleanup(root)
        disconnect()
        disconnect()
        pane._cleanup(root)
        assert model._callbacks["value"] == [external]
        model.value = 1
        assert calls == ["external", "body"]
    finally:
        pane._cleanup(root)


@pytest.mark.parametrize("kind", ["change", "event"])
@pytest.mark.parametrize("mounted", [False, True])
def test_gui_close_preserves_decorated_application_observers(kind, mounted):
    """Closing twice retains caller decorators without keeping the disposed viewer alive."""
    import gc
    from functools import wraps
    from weakref import ref
    from bokeh.document import Document
    from bokeh.events import ModelEvent
    from pyviz_comms import Comm
    gui = _owned_gui()
    reference = ref(gui)
    slider = gui._height_widget
    calls = []
    class ApplicationEvent(ModelEvent):
        event_name = "decorated_gui_close_test"
    if kind == "change":
        def base(attr, old, new): calls.append("body")
    else:
        def base(event): calls.append("body")
    @wraps(base)
    def external(*args):
        calls.append("decorator")
        base(*args)
    if kind == "change": slider.on_change("value_throttled", external)
    else: slider.on_event(ApplicationEvent, external)
    if mounted: gui.view().get_root(Document(), comm=Comm())
    gui.close()
    gui.close()
    if kind == "change": slider.trigger("value_throttled", 400, 450)
    else: slider._trigger_event(ApplicationEvent(model=slider))
    assert calls == ["decorator", "body"]
    del gui
    gc.collect()
    assert reference() is None


@pytest.mark.parametrize("kind", ["change", "event"])
def test_caller_wrapper_copying_dispatch_metadata_is_not_owned(kind):
    """functools.wraps of an adapter wrapper does not transfer callback ownership."""
    from functools import wraps
    from bokeh.document import Document
    from bokeh.events import ModelEvent
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh
    model = Slider(start=0, end=10, value=0)
    calls = []
    class ApplicationEvent(ModelEvent):
        event_name = "copied_dispatch_metadata_test"
    if kind == "change":
        def base(attr, old, new): calls.append("body")
        model.on_change("value", base)
    else:
        def base(event): calls.append("body")
        model.on_event(ApplicationEvent, base)
    pane = _OwnedBokeh(model)
    root = pane.get_root(Document(), comm=Comm())
    group = model._callbacks["value"] if kind == "change" else model._event_callbacks[ApplicationEvent.event_name]
    @wraps(group[0])
    def external(*args): calls.append("external")
    # New upstream dispatchers are callable objects with a generic signature.
    # The caller still supplies a valid public Bokeh callback signature.
    from inspect import signature
    external.__signature__ = signature(base)
    if kind == "change": model.on_change("value", external)
    else: model.on_event(ApplicationEvent, external)
    pane._cleanup(root)
    group = model._callbacks["value"] if kind == "change" else model._event_callbacks[ApplicationEvent.event_name]
    assert group == [base, external]
    if kind == "change": model.value = 1
    else: model._trigger_event(ApplicationEvent(model=model))
    assert calls == ["body", "external"]


@pytest.mark.parametrize("kind", ["change", "event"])
def test_owned_dispatch_tracking_does_not_retain_wrappers(kind):
    """The ownership index must not retain callback/doc/comm closure graphs."""
    import gc
    from weakref import ref
    from bokeh.document import Document
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh
    if kind == "change":
        def callback(attr, old, new): pass
    else:
        def callback(event): pass
    from bokeh.models import Slider
    from bokeh.events import ModelEvent
    class ApplicationEvent(ModelEvent):
        event_name = "dispatch_retention_test"
    references = []
    for _ in range(10):
        model = Slider(start=0, end=10, value=0)
        if kind == "change": model.on_change("value", callback)
        else: model.on_event(ApplicationEvent, callback)
        pane = _OwnedBokeh(model)
        root = pane.get_root(Document(), comm=Comm())
        group = model._callbacks["value"] if kind == "change" else model._event_callbacks[ApplicationEvent.event_name]
        references.append(ref(group[0]))
        pane._cleanup(root)
        del group, root, pane, model

    gc.collect()
    assert all(reference() is None for reference in references)


def test_owned_bokeh_cleanup_preserves_unhashable_callable_observer():
    """Callable objects require no function metadata, hashing or unwrapping support."""
    from dataclasses import dataclass
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh
    @dataclass
    class Observer:
        calls: list
        def __call__(self, attr, old, new): self.calls.append(new)
    observer = Observer([])
    model = Slider(start=0, end=10, value=0)
    model.on_change("value", observer)
    pane = _OwnedBokeh(model)
    root = pane.get_root(Document(), comm=Comm())
    pane._cleanup(root)
    assert model._callbacks["value"][0] is observer
    model.value = 1
    assert observer.calls == [1]


def test_decorated_owned_callback_registered_before_mount_is_disconnected():
    """A pre-mount decorated owned handler stays identifiable through nested dispatchers."""
    from functools import wraps
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh
    def base(attr, old, new): pass
    @wraps(base)
    def decorated(*args): base(*args)
    model = Slider(start=0, end=10, value=0)
    pane = _OwnedBokeh(model)
    disconnect = pane.watch_change("value", decorated)
    root = pane.get_root(Document(), comm=Comm())
    # Exercise a real second notebook mount, rather than a private factory.
    second_root = pane.get_root(Document(), comm=Comm())
    disconnect()
    disconnect()
    assert model._callbacks["value"] == []
    pane._cleanup(root)
    pane._cleanup(second_root)


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_full_build_uses_renderer_dimension_preparation_once(dimension, monkeypatch):
    """The GUI delegates cache preparation to construction and publishes fresh dimensions once."""
    graph = nx.path_graph(["right", 17, "left"])
    gui = GraphVisualizationGUI(graph, pos={node: (float(i), 0., 0.)[:dimension]
                                           for i, node in enumerate(graph)}, force_3d=dimension == 3)
    calls, published = [], []
    def size(node):
        calls.append(node)
        return 30.
    try:
        publish = gui._publish_figure
        monkeypatch.setattr(gui, "_publish_figure", lambda: (published.append(True), publish())[-1])
        with gui.transaction():
            gui.vis.param.update(node_size=size, edge_width=7.)
            gui.update(rebuild=True)
        assert calls == list(graph.nodes())
        assert len(published) == 1
        marker = next(t.marker for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
        assert list(marker.size) == [30.] * len(graph)
        assert {t.line.width for t in gui.vis.fig.data if gui.vis._owns_trace(t, "edges") and t.mode == "lines"} == {7.}
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("values", [(1., -2., 0.), (0., 0., 0.)], ids=["signed", "zero"])
@pytest.mark.parametrize("scale", [0., 2.])
def test_signal_elevation_uses_derived_positions_and_aligned_bars(dimension, values, scale):
    """Elevation, edges/arrows and bar tips share signed geometry without mutating base positions."""
    import numpy as np
    nodes = ["right", 17, "left"]
    graph = nx.DiGraph(zip(nodes[:-1], nodes[1:]))
    pos = {node: (float(i), 0.25, 0.5)[:dimension] for i, node in enumerate(nodes)}
    original = dict(pos)
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                                node_signal_colorize=False, node_signal_height=True,
                                node_signal_height_scale=scale, node_signal_vertical_bars=True)
    try:
        gui._edge_show_arrows_widget.value = True
        signal = dict(reversed(list(zip(nodes, values))))
        gui.show_signal(signal)
        offsets = scale * np.asarray(values) / (max(map(abs, values)) or 1.)
        expected = {node: tuple(value + (offsets[i] if axis == dimension - 1 else 0.)
                                for axis, value in enumerate(pos[node])) for i, node in enumerate(nodes)}
        assert gui.pos == original and pos == original
        assert gui.vis.pos == expected
        node_trace = next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
        field = "z" if dimension == 3 else "y"
        assert list(getattr(node_trace, field)) == pytest.approx([expected[node][-1] for node in nodes])
        bars, = [t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "gui_signal")]
        for i, node in enumerate(nodes):
            assert list(getattr(bars, field)[3*i:3*i+3]) == [pos[node][-1], expected[node][-1], None]
        for i, (start, end) in enumerate(graph.edges()):
            edge_field = gui.vis.edge_z if dimension == 3 else gui.vis.edge_y
            assert list(edge_field[3*i:3*i+2]) == pytest.approx([expected[start][-1], expected[end][-1]])
        arrows = ([t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "arrows_3d")] if dimension == 3
                  else [a for a in gui.vis.fig.layout.annotations if gui.vis._owns_arrow_annotation(a)])
        assert arrows
        if dimension == 3:
            assert list(arrows[0].z) == pytest.approx([
                expected[start][2] + gui.vis.arrow_spec["offset_fraction"] * (expected[end][2] - expected[start][2])
                for start, end in graph.edges()])
        else:
            assert [a.y for a in arrows] == pytest.approx([
                expected[start][1] + gui.vis.arrow_spec["offset_fraction"] * (expected[end][1] - expected[start][1])
                for start, end in graph.edges()])
        gui.update(rebuild=True)
        assert gui.vis.pos == expected and gui.pos == original
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("exit_mode", ["height", "enable", "remove"])
def test_signal_elevation_restores_base_geometry(dimension, exit_mode):
    """Disabling height/node signal or removing data restores the latest base positions."""
    graph = nx.path_graph(["right", 17])
    pos = {"right": (0., 0., 0.)[:dimension], 17: (1., 0., 0.)[:dimension]}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                                node_signal_colorize=False, node_signal_height=True)
    try:
        gui.show_signal({"right": 1., 17: -2.})
        assert gui.vis.pos != gui.pos
        if exit_mode == "remove": gui.show_signal(None)
        else: setattr(gui, "node_signal_" + exit_mode, False)
        assert gui.vis.pos == pos and gui.pos == pos
    finally:
        gui.close()


def test_signal_elevation_scale_dimension_transitions_and_settings(monkeypatch):
    """Height edits publish once, remain derived across dimensions, and survive settings flags."""
    graph = nx.path_graph(["right", 17])
    pos = {"right": (0., 0., 0.25), 17: (1., 0.5, 0.5)}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=True, allow_signal=True,
                                node_signal_colorize=False, node_signal_height=True)
    clone = GraphVisualizationGUI(graph, pos=pos, force_3d=True, allow_signal=True)
    try:
        gui.show_signal({"right": 1., 17: -2.})
        calls = []
        publish = gui._publish_figure
        monkeypatch.setattr(gui, "_publish_figure", lambda: (calls.append(True), publish())[-1])
        gui.node_signal_height_scale = 3.
        assert len(calls) == 1
        assert list(gui.vis.node_z) == pytest.approx([1.75, -2.5])
        gui._on_force3d_button()
        assert not gui.vis._is_3d and all(len(point) == 2 for point in gui.pos.values())
        assert list(gui.vis.node_y) == pytest.approx([1.5, -2.5])
        gui._on_force3d_button()
        assert gui.vis._is_3d
        assert list(gui.vis.node_z) == pytest.approx([1.5, -3.])
        clone.load_settings(json.loads(json.dumps(gui.save_settings())))
        assert clone.node_signal_height and clone.node_signal_height_scale == 3.
        assert clone.signal is None
        assert clone.vis.pos == clone.pos
        clone.show_signal({"right": 1., 17: -2.})
        assert list(clone.vis.node_z) == pytest.approx([1.75, -2.5])
    finally:
        gui.close()
        clone.close()


def test_elevated_signal_bars_expand_locked_bounds_after_partial_updates():
    """Locked 3D axes include base-to-tip bars even when every elevated node is above its base."""
    graph = nx.path_graph(2)
    gui = GraphVisualizationGUI(graph, pos={0: (0., 0., 0.), 1: (1., 0., 0.)}, force_3d=True,
                                allow_signal=True, node_signal_colorize=False, node_signal_height=True,
                                node_signal_height_scale=4., node_signal_vertical_bars=True)
    try:
        gui.show_signal({0: 1., 1: 2.})
        assert list(gui.vis.node_z) == [2., 4.]
        for _ in range(2):
            low, high = gui.vis.fig.layout.scene.zaxis.range
            assert low < 0 and high > 4.
            gui._node_size_widget.value = 25. if gui.vis.node_size != 25. else 15.
    finally:
        gui.close()


@pytest.mark.parametrize("invalid", [float("inf"), float("nan")])
def test_invalid_elevation_scale_preserves_last_valid_geometry(invalid):
    """Invalid active elevation is rejected before changing rendered positions or the figure."""
    gui = GraphVisualizationGUI(nx.path_graph(2), pos={0: (0., 0., 0.), 1: (1., 0., 0.)},
                                force_3d=True, allow_signal=True, node_signal_colorize=False,
                                node_signal_height=True)
    try:
        gui.show_signal({0: 1., 1: -2.})
        figure, snapshot, positions = gui.vis.fig, gui.vis.fig.to_json(), dict(gui.vis.pos)
        with pytest.raises(ValueError):
            gui.node_signal_height_scale = invalid
        assert gui.vis.fig is figure and figure.to_json() == snapshot and gui.vis.pos == positions
        gui.node_signal_height_scale = 2.
        assert list(gui.vis.node_z) == [1., -2.]
    finally:
        gui.close()


@pytest.mark.parametrize("value", [complex(1., 1.), np.complex128(1.+1.j), float("nan"), [1.]])
def test_height_only_signal_rejects_nonreal_or_nonscalar_samples(value):
    """Height-only rendering must not silently discard imaginary or malformed samples."""
    gui = GraphVisualizationGUI(nx.path_graph(2), pos={0: (0., 0., 0.), 1: (1., 0., 0.)},
                                force_3d=True, allow_signal=True, node_signal_colorize=False,
                                node_signal_height=True)
    try:
        gui.show_signal({0: 1., 1: -2.})
        previous, snapshot = gui.vis.fig, gui.vis.fig.to_json()
        with pytest.raises(ValueError, match="signal"):
            gui.show_signal({0: value, 1: 2.})
        assert gui.vis.fig is previous and previous.to_json() == snapshot
    finally:
        gui.close()


def test_elevation_uses_latest_base_layout_without_affecting_another_viewer():
    """Rebuilds derive offsets from current base positions and keep viewer geometry independent."""
    graph = nx.path_graph(2)
    pos = {0: (0., 0., 0.), 1: (1., 0., 0.)}
    first = GraphVisualizationGUI(graph, pos=pos, force_3d=True, allow_signal=True,
                                  node_signal_colorize=False, node_signal_height=True)
    second = GraphVisualizationGUI(graph, pos=pos, force_3d=True)
    try:
        first.show_signal({0: 1., 1: -2.})
        first.pos = {0: (0., 0., 2.), 1: (1., 0., 3.)}
        first.update(rebuild=True)
        assert list(first.vis.node_z) == [2.5, 2.]
        assert second.pos == pos and second.vis.pos == pos
        first.show_signal(None)
        assert first.vis.pos == first.pos
        first.close()
        second._node_size_widget.value = 25.
        assert second.vis.pos == pos
    finally:
        first.close()
        second.close()


def test_edge_signal_does_not_apply_node_elevation():
    """Node height controls leave edge-domain signal geometry unchanged."""
    graph = nx.path_graph(2)
    pos = {0: (0., 0., 0.), 1: (1., 0., 0.)}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=True, allow_signal=True,
                                node_signal_height=True, edge_signal_enable=True)
    try:
        gui.show_signal({(0, 1): 2.})
        assert gui.vis.pos == pos
    finally:
        gui.close()


@pytest.mark.parametrize("start_3d", [False, True])
@pytest.mark.parametrize("route", ["assignment", "param_update", "button", "settings"])
def test_dimension_routes_match_rendered_geometry_and_controls(start_3d, route, monkeypatch):
    """All dimension entry points project base geometry and publish coherent controls once."""
    graph = nx.DiGraph([("right", 17), (17, "zero")])
    base = {n: (float(i), .25, .75)[:3 if start_3d else 2] for i, n in enumerate(graph)}
    gui = GraphVisualizationGUI(graph, pos=base, force_3d=start_3d)
    try:
        gui._arrow_scale_default_2d, gui._arrow_scale_default_3d = .7, .2
        gui.vis.node_symbol = "star" if not start_3d else "circle"
        gui.camera_r = 3.
        camera = json.loads(json.dumps(gui.camera_params))
        saved = gui.save_settings()
        saved["gui"]["force_3d"] = not start_3d
        saved["vis"].pop("arrow_scale_factor")
        published = []
        publish = gui._publish_figure
        monkeypatch.setattr(gui, "_publish_figure", lambda: (published.append(True), publish())[-1])
        if route == "assignment": gui.force_3d = not start_3d
        elif route == "param_update": gui.param.update(force_3d=not start_3d)
        elif route == "button": gui._on_force3d_button()
        else: gui.load_settings(json.loads(json.dumps(saved)))
        desired = not start_3d
        expected = {n: (point[:2] + (0.,) if desired else point[:2]) for n, point in base.items()}
        assert gui.pos == expected and gui.vis.pos == expected
        assert gui.vis._is_3d is desired
        trace = next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
        assert trace.type == ("scatter3d" if desired else "scatter")
        assert gui._force3d_button.name == gui._camera_force3d_button.name == ("Switch to 2D" if desired else "Switch to 3D")
        assert gui._camera_r_widget.disabled is not desired
        assert gui.vis.enable_box_select is not desired
        assert gui.vis.node_symbol in gui._node_symbol_widget.options
        assert gui.vis.arrow_scale_factor == (.2 if desired else .7)
        assert gui._arrow_scale_widget.value == gui.vis.arrow_scale_factor
        assert gui.camera_params == camera
        if desired: assert gui.vis.fig.layout.scene.camera.to_plotly_json() == camera
        assert len(published) == 1
    finally:
        gui.close()


@pytest.mark.parametrize("start_3d", [False, True])
def test_direct_dimension_transaction_preserves_signal_and_base_layout(start_3d, monkeypatch):
    """Nested dimension/style edits publish once without accumulating signal offsets."""
    base = {"right": (0., .2, .4)[:3 if start_3d else 2], 17: (1., .3, .5)[:3 if start_3d else 2]}
    gui = GraphVisualizationGUI(nx.path_graph(base), pos=base, force_3d=start_3d,
                                allow_signal=True, node_signal_height=True, node_signal_vertical_bars=True)
    try:
        signal = {17: -2., "right": 1.}
        gui.show_signal(signal)
        publications = []
        publish = gui._publish_figure
        monkeypatch.setattr(gui, "_publish_figure", lambda: (publications.append(True), publish())[-1])
        for desired in [not start_3d, start_3d, not start_3d]:
            with gui.transaction():
                gui.force_3d = desired
                with gui.transaction():
                    gui.node_signal_height_scale = 2. if gui.node_signal_height_scale == 1. else 1.
            assert len(publications) == 1
            publications.clear()
            assert gui.signal is signal
            expected_base = {n: (p[:2] + (0.,) if desired else p[:2]) for n, p in base.items()}
            assert gui.pos == expected_base
            expected = np.asarray(list(expected_base.values()))
            expected[:, -1] += gui.node_signal_height_scale * np.array([.5, -1.])
            np.testing.assert_allclose(list(gui.vis.pos.values()), expected)
            bars, = [t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "gui_signal")]
            assert bars.type == ("scatter3d" if desired else "scatter")
    finally:
        gui.close()


def test_same_dimension_assignment_and_closed_dimension_edits_do_not_publish(monkeypatch):
    """Same-value assignments are no-ops, and close disconnects the dimension subscription."""
    gui = GraphVisualizationGUI(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    calls=[]
    monkeypatch.setattr(gui, "_publish_figure", lambda: calls.append(True))
    gui.force_3d = False
    assert calls == []
    gui.close()
    gui.force_3d = True
    assert calls == []



def _category_settings_viewer(dimension=2):
    graph = nx.path_graph(["right", 17, "zero"])
    pos = {node: (float(i), .2, .3)[:dimension] for i, node in enumerate(graph)}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)
    with gui.transaction():
        gui.vis.param.update(node_color_mode="categorical", edge_color_mode="categorical",
                             node_cmap="plotly:Safe", edge_cmap="plotly:Safe",
                             node_color=["old", "keep", "old"], edge_color=["gone", "stay"])
        gui.update(rebuild=True)
    with gui.transaction():
        gui.vis.param.update(node_color=["keep", "new", "keep"], edge_color=["stay", "next"])
        gui.update(rebuild=True)
    return gui


@pytest.mark.parametrize("dimension", [2, 3])
def test_category_settings_json_roundtrip_preserves_history_and_rendered_colors(dimension, monkeypatch):
    """Hidden categories keep their slots across JSON load, new categories and dimensional changes."""
    gui = _category_settings_viewer(dimension)
    clone = GraphVisualizationGUI(gui.G, pos=gui.pos, force_3d=dimension == 3)
    try:
        expected = {a: tuple(gui.vis._color_channels[a].colors) for a in ("node_color", "edge_color")}
        payload = json.loads(json.dumps(gui.save_settings(), allow_nan=False))
        assert payload["schema_version"] == 2
        assert payload["category_history"]["node_color"]["categories"] == ["old", "keep", "new"]
        publications=[]
        publish=clone._publish_figure
        monkeypatch.setattr(clone, "_publish_figure", lambda: (publications.append(True), publish())[-1])
        clone.load_settings(payload)
        assert len(publications) == 1
        for attr, colors in expected.items():
            assert tuple(clone.vis._color_channels[attr].colors) == colors
            assert clone.vis._category_indices[attr] == gui.vis._category_indices[attr]
        node_trace = next(t for t in clone.vis.fig.data if clone.vis._owns_trace(t, "nodes"))
        assert list(node_trace.marker.color) == list(expected["node_color"])
        assert {t.line.color for t in clone.vis.fig.data if clone.vis._owns_trace(t, "edges") and t.mode == "lines"} == set(expected["edge_color"])
        with clone.transaction():
            clone.vis.node_color = ["new", "fresh", "old"]
            clone.force_3d = not clone.force_3d
        assert clone.vis._category_indices["node_color"] == {"old": 0, "keep": 1, "new": 2, "fresh": 3}
        assert clone.vis._get_node_color("zero") == gui.vis._color_channels["node_color"].palette.stops[0][1]
        assert "fresh" not in gui.vis._category_indices["node_color"]
    finally:
        gui.close()
        clone.close()


@pytest.mark.parametrize("legacy_version", [None, 1])
def test_legacy_category_settings_reset_history_deterministically(legacy_version):
    """Legacy settings lack history and migrate in current entity order, independent of receiver state."""
    gui = _category_settings_viewer()
    clone = _category_settings_viewer()
    try:
        payload = json.loads(json.dumps(gui.save_settings()))
        payload.pop("category_history", None)
        if legacy_version is None: payload.pop("schema_version", None)
        else: payload["schema_version"] = legacy_version
        clone.load_settings(payload)
        assert clone.vis._category_indices["node_color"] == {"keep": 0, "new": 1}
        assert clone.vis._category_indices["edge_color"] == {"stay": 0, "next": 1}
        assert "old" not in clone.vis._category_indices["node_color"]
        assert clone.save_settings()["schema_version"] == 2
    finally:
        gui.close()
        clone.close()


@pytest.mark.parametrize("channel", ["node_color", "edge_color", "signal_node_color", "signal_edge_color"])
def test_category_settings_snapshot_numpy_mappings_and_signal_channels(channel):
    """Categorical inputs are portable ordered snapshots; tuple edges never become JSON keys."""
    gui = _category_settings_viewer()
    clone = GraphVisualizationGUI(gui.G, pos=gui.pos)
    try:
        prefix = "signal" if channel.startswith("signal") else channel.split("_")[0]
        entities = gui.vis.edge_list if channel == "edge_color" else gui.vis.node_list
        values = [np.int64(12), np.float64(3.5), "12"][:len(entities)]
        source = dict(zip(entities, values))
        gui.vis.param.update(**{prefix+"_color_mode": "categorical", prefix+"_cmap": "plotly:Safe", channel: source})
        gui.vis.signal_values = np.ones(3)
        gui.vis.refresh_color_values(channel, reset_categories=True)
        before = dict(gui.vis._category_indices[channel])
        payload = json.loads(json.dumps(gui.save_settings(), allow_nan=False))
        assert payload["vis"][channel] == [12, 3.5, "12"][:len(entities)]
        clone.load_settings(payload)
        clone.vis.signal_values = np.ones(3)
        clone.vis.refresh_color_values(channel)
        assert clone.vis._category_indices[channel] == before
        assert clone.vis._color_channels[channel].colors == gui.vis._color_channels[channel].colors
        assert isinstance(payload["category_history"][channel]["categories"][0], int)
    finally:
        gui.close()
        clone.close()


@pytest.mark.parametrize("invalid_version", [0, 3, 1.5, True, "2"])
def test_invalid_settings_version_preserves_current_view(invalid_version):
    """Unsupported schemas fail before changing Params, signals, history or the displayed figure."""
    gui = _category_settings_viewer()
    try:
        gui.allow_signal = True
        signal = {"right": 1., 17: -2., "zero": 0.}
        gui.show_signal(signal)
        before, figure = gui.save_settings(), gui.vis.fig
        payload = dict(before, schema_version=invalid_version)
        with pytest.raises(ValueError, match="schema_version"):
            gui.load_settings(payload)
        assert gui.save_settings() == before and gui.vis.fig is figure and gui.signal is signal
    finally:
        gui.close()


@pytest.mark.parametrize("defect", ["not_mapping", "unknown_channel", "not_entry", "unknown_field", "not_list", "none", "nonscalar", "nonfinite", "duplicate", "bool_collision", "fingerprint", "capacity", "missing_history"])
def test_invalid_category_history_rejected_before_application(defect):
    """Malformed registries and incompatible palettes cannot partially apply a settings load."""
    gui = _category_settings_viewer()
    try:
        before, figure = gui.save_settings(), gui.vis.fig
        payload = json.loads(json.dumps(before))
        history = payload.setdefault("category_history", {"node_color": {"categories": ["old", "keep", "new"], "palette": "absent"}})
        entry = history["node_color"]
        if defect == "not_mapping": payload["category_history"] = []
        elif defect == "unknown_channel": history["other"] = entry
        elif defect == "not_entry": history["node_color"] = []
        elif defect == "unknown_field": entry["slots"] = [0, 1, 2]
        elif defect == "not_list": entry["categories"] = {"old": 0}
        elif defect == "none": entry["categories"] = [None]
        elif defect == "nonscalar": entry["categories"] = [["old"]]
        elif defect == "nonfinite": entry["categories"] = [float("nan")]
        elif defect == "duplicate": entry["categories"] = ["old", "old"]
        elif defect == "bool_collision": entry["categories"] = [1, True]
        elif defect == "fingerprint": entry["palette"] = "0" * 64
        elif defect == "capacity": entry["categories"] = list(range(100))
        else: payload.pop("category_history")
        payload["gui"]["force_3d"] = True
        with pytest.raises(ValueError, match="category_history"):
            gui.load_settings(payload)
        assert gui.save_settings() == before and gui.vis.fig is figure and not gui.force_3d
    finally:
        gui.close()


def test_saved_category_palette_change_requires_compatible_history():
    """A different palette cannot silently remap previously saved category colors."""
    gui = _category_settings_viewer()
    try:
        payload = json.loads(json.dumps(gui.save_settings()))
        payload["vis"]["node_cmap"] = "plotly:Pastel"
        with pytest.raises(ValueError, match="palette"):
            gui.load_settings(payload)
    finally:
        gui.close()



def test_category_settings_save_snapshots_base_inputs_without_mutating_active_overrides():
    """Saving under numeric GUI signal overrides keeps categorical base styles and private history."""
    gui = _category_settings_viewer()
    clone = GraphVisualizationGUI(gui.G, pos=gui.pos)
    try:
        gui.allow_signal = True
        gui.show_signal({"right": 1., 17: -2., "zero": 0.})
        assert gui.vis._color_channels["node_color"].values.kind == "numeric"
        gui.vis.node_color = lambda node: "later" if node == 17 else "keep"
        history = {key: dict(value) for key, value in gui.vis._category_indices.items()}
        payload = json.loads(json.dumps(gui.save_settings()))
        assert gui.vis._category_indices == history
        assert payload["vis"]["node_color"] == ["keep", "later", "keep"]
        clone.load_settings(payload)
        assert clone.signal is None
        assert clone.vis._category_indices["node_color"] == {"old": 0, "keep": 1, "new": 2, "later": 3}
        assert clone.vis._color_channels["node_color"].values.kind == "categorical"
        assert gui.vis._color_channels["node_color"].values.kind == "numeric"
    finally:
        gui.close()
        clone.close()


def test_category_settings_reset_and_inactive_history_roundtrip():
    """Inactive registries survive reload; explicit category reset removes old assignments."""
    gui = _category_settings_viewer()
    clone = GraphVisualizationGUI(gui.G, pos=gui.pos)
    try:
        gui.vis.node_color_mode = "literal"
        gui.vis.node_color = "red"
        gui.update(rebuild=True)
        payload = json.loads(json.dumps(gui.save_settings()))
        clone.load_settings(payload)
        assert clone.vis._category_indices["node_color"] == {"old": 0, "keep": 1, "new": 2}
        clone.vis.node_color_mode = "categorical"
        clone.vis.node_color = ["new", "keep", "new"]
        clone.vis.refresh_color_values("node_color", reset_categories=True)
        reset = clone.save_settings()
        assert reset["category_history"]["node_color"]["categories"] == ["new", "keep"]
        assert gui.vis._category_indices["node_color"] == {"old": 0, "keep": 1, "new": 2}
    finally:
        gui.close()
        clone.close()



def test_category_settings_file_and_upload_roundtrip(tmp_path):
    """Filesystem and FileInput routes preserve the same categorical colors as in-memory JSON."""
    gui = _category_settings_viewer()
    clone = GraphVisualizationGUI(gui.G, pos=gui.pos)
    try:
        path = tmp_path / "viewer.json"
        gui.save_settings(path)
        clone.load_settings(path)
        assert clone.vis._color_channels["node_color"].colors == gui.vis._color_channels["node_color"].colors
        clone.vis.node_color = ["new", "new", "new"]
        clone.update(rebuild=True)
        clone._settings_load_widget.filename = "viewer.json"
        clone._settings_load_widget.value = gui._settings_download_callback().getvalue()
        assert clone.vis._color_channels["node_color"].colors == gui.vis._color_channels["node_color"].colors
        assert clone._help_message_pane.visible is False
    finally:
        gui.close()
        clone.close()


@pytest.mark.parametrize("palette", ["PLOTLY:safe", [[0., "red"], [.5, "green"], [1., "blue"]]])
def test_category_settings_named_alias_and_custom_palette_roundtrip(palette):
    """Fingerprints use canonical palette content and accept JSON custom stop lists."""
    gui = _category_settings_viewer()
    clone = GraphVisualizationGUI(gui.G, pos=gui.pos)
    try:
        gui.vis.node_cmap = palette
        gui.update(rebuild=True)
        payload = json.loads(json.dumps(gui.save_settings()))
        if isinstance(palette, str): payload["vis"]["node_cmap"] = "plotly:Safe"
        clone.load_settings(payload)
        assert clone.vis._color_channels["node_color"].colors == gui.vis._color_channels["node_color"].colors
    finally:
        gui.close()
        clone.close()



def _review_controls_gui(dimension, *, graph_signal=True, renderer_signal=True):
    graph = nx.DiGraph([("right", 17), (17, "zero")])
    pos = {node: (float(i) / 2., .2, .3)[:dimension] for i, node in enumerate(graph)}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                                node_signal_height=True, node_signal_vertical_bars=True)
    with gui.transaction():
        gui.vis.show_arrows = True
        if graph_signal:
            gui.show_signal({"zero": 0., 17: -2., "right": 1.})
        gui.update(rebuild=True)
    if renderer_signal:
        with gui.transaction():
            gui.vis.set_signal([1., -2., 0.])
            gui.update(nodes=False, edges=False, arrows=False, signal=True)
    return gui



def _commit_review_widget(widget, value):
    """Deliver a committed frontend edit, including older Panel's throttled input event."""
    if "value_throttled" in widget.param:
        widget._process_events({"value": value, "value_throttled": value})
    else:
        widget.value = value


def _review_owned_layers(gui, layer):
    return [trace for trace in gui.vis.fig.data if gui.vis._owns_trace(trace, layer)]


def _review_arrow_count(gui):
    if gui.force_3d:
        return sum(len(trace.x) for trace in _review_owned_layers(gui, "arrows_3d"))
    return sum(gui.vis._owns_arrow_annotation(a) for a in gui.vis.fig.layout.annotations)


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("control,value", [
    ("dense_graph_mode", True), ("dense_graph_edge_stride", 2),
    ("dense_graph_hide_node_labels", False), ("dense_graph_hide_arrows", False),
    ("dense_graph_hide_signal", False), ("dense_graph_reduce_node_size", False),
    ("dense_graph_node_size", 11),
])
def test_actual_dense_widgets_update_selected_rendered_layers_once(dimension, control, value, monkeypatch):
    """Every Dense pn.Param widget publishes its specified graph/signal effect in both dimensions."""
    gui = _review_controls_gui(dimension)
    try:
        with gui.transaction():
            gui.vis.param.update(dense_graph_mode=control != "dense_graph_mode",
                                 dense_graph_hide_arrows=control != "dense_graph_edge_stride")
            gui.update(rebuild=True)
        camera = json.loads(json.dumps(gui.camera_params))
        pane, layout = gui._pane, gui.view()
        signal, renderer_values = gui.signal, gui.vis.signal_values
        calls = _observe_gui_updates(gui, monkeypatch)
        _commit_review_widget(gui.tab_dense._widgets[control], value)
        assert len(calls["publish"]) == len(calls["object"]) == 1
        node, = _review_owned_layers(gui, "nodes")
        expected_labels = not (gui.vis.dense_graph_mode and gui.vis.dense_graph_hide_node_labels)
        assert node.mode == ("markers+text" if expected_labels else "markers")
        expected_size = (gui.vis.dense_graph_node_size if gui.vis.dense_graph_mode and gui.vis.dense_graph_reduce_node_size else gui.vis.node_size)
        assert list(node.marker.size) == [expected_size] * 3
        expected_edges = len(gui.vis._render_edge_indices())
        assert sum(np.isfinite(np.asarray(t.x, dtype=float)).sum() // 2
                   for t in _review_owned_layers(gui, "edges") if t.mode == "lines") == expected_edges
        assert _review_arrow_count(gui) == (0 if gui.vis.dense_graph_mode and gui.vis.dense_graph_hide_arrows else expected_edges)
        hidden = gui.vis.dense_graph_mode and gui.vis.dense_graph_hide_signal
        assert bool(_review_owned_layers(gui, "gui_signal")) is not hidden
        assert bool(_review_owned_layers(gui, "signal_nodes")) is not hidden
        assert bool(_review_owned_layers(gui, "signal_edges")) is not hidden
        assert gui.signal is signal and gui.vis.signal_values is renderer_values
        assert gui._pane is pane and gui.view() is layout
        assert gui.camera_params == camera
        if dimension == 3: assert gui.vis.fig.layout.scene.camera.to_plotly_json() == camera
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("control,value", [
    ("fixed_signal_node_size", False), ("fixed_signal_edge_width", False),
    ("signal_node_color", "red"), ("signal_edge_color", "green"),
    ("signal_node_scalefactor", 4.), ("signal_edge_scalefactor", 3.),
    ("signal_height_scalefactor", 2.),
])
def test_actual_renderer_signal_widgets_publish_semantic_changes_once(dimension, control, value, monkeypatch):
    """Endpoint/stem controls update actual sizes, widths, colors and geometry without rebuilding graph layers."""
    gui = _review_controls_gui(dimension, graph_signal=False)
    try:
        graph_layers = [*_review_owned_layers(gui, "nodes"), *_review_owned_layers(gui, "edges")]
        positions = dict(gui.vis.pos)
        camera = json.loads(json.dumps(gui.camera_params))
        calls = _observe_gui_updates(gui, monkeypatch)
        _commit_review_widget(gui.tab_signal_vis._widgets[control], value)
        assert len(calls["publish"]) == len(calls["object"]) == 1
        assert not calls["build"]
        assert calls["update"] == [dict(nodes=False, edges=False, arrows=False, signal=True, refresh=False)]
        endpoint, = _review_owned_layers(gui, "signal_nodes")
        magnitude = np.array([.5, 1., 0.])
        expected_sizes = (np.full(3, gui.vis.signal_node_scalefactor) if gui.vis.fixed_signal_node_size
                          else gui.vis.signal_node_scalefactor * magnitude)
        np.testing.assert_allclose(endpoint.marker.size, expected_sizes)
        field = "z" if dimension == 3 else "y"
        base = np.array([positions[node][-1] for node in gui.vis.node_list])
        np.testing.assert_allclose(getattr(endpoint, field), base + gui.vis.signal_height_scalefactor * np.array([.5, -1., 0.]))
        expected_widths = (np.full(3, gui.vis.signal_edge_scalefactor) if gui.vis.fixed_signal_edge_width
                           else gui.vis.signal_edge_scalefactor * magnitude)
        stems = [t for t in _review_owned_layers(gui, "signal_edges") if t.mode == "lines"]
        for trace in stems:
            for i in trace.customdata[::3]: assert trace.line.width == expected_widths[int(i)]
        if control == "signal_node_color": assert endpoint.marker.color == "rgb(255,0,0)"
        if control == "signal_edge_color": assert {trace.line.color for trace in stems} == {"rgb(0,128,0)"}
        assert all(any(current is trace for current in gui.vis.fig.data) for trace in graph_layers)
        assert gui.vis.pos == positions and gui.camera_params == camera
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("route", ["show_signal", "dense_graph_mode", "dense_graph_hide_signal"])
def test_signal_visibility_widgets_restore_both_signal_apis_and_base_geometry(dimension, route, monkeypatch):
    """Global/Dense hiding restores base graph presentation while retaining data for both signal APIs."""
    gui = _review_controls_gui(dimension)
    try:
        if route == "dense_graph_hide_signal":
            with gui.transaction():
                gui.vis.param.update(dense_graph_mode=True, dense_graph_hide_signal=False)
                gui.update(rebuild=True)
        signal, renderer_values = gui.signal, gui.vis.signal_values
        elevated = dict(gui.vis.pos)
        widget = (gui.tab_signal_vis if route == "show_signal" else gui.tab_dense).widget(route)
        calls = _observe_gui_updates(gui, monkeypatch)
        widget.value = route != "show_signal"
        assert len(calls["publish"]) == 1
        assert gui.vis.pos == gui.pos
        assert gui.vis._color_channels["node_color"].values.kind == "literal"
        assert not any(_review_owned_layers(gui, layer) for layer in ("gui_signal", "signal_nodes", "signal_edges"))
        assert gui.signal is signal and gui.vis.signal_values is renderer_values
        calls["publish"].clear()
        widget.value = route == "show_signal"
        assert len(calls["publish"]) == 1
        assert gui.vis.pos == elevated and gui.vis.pos != gui.pos
        assert gui.vis._color_channels["node_color"].values.kind == "numeric"
        assert all(_review_owned_layers(gui, layer) for layer in ("gui_signal", "signal_nodes", "signal_edges"))
        gui.update(rebuild=True)
        assert all(_review_owned_layers(gui, layer) for layer in ("gui_signal", "signal_nodes", "signal_edges"))
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("route", ["param_batch", "nested_widgets"])
def test_renderer_control_requests_coalesce_with_existing_gui_owner(dimension, route, monkeypatch):
    """Multi-Param notifications and nested widget edits merge full and partial work into one publication."""
    gui = _review_controls_gui(dimension)
    try:
        calls = _observe_gui_updates(gui, monkeypatch)
        if route == "param_batch":
            gui.vis.param.update(dense_graph_mode=True, show_signal=False, signal_height_scalefactor=2.)
        else:
            with gui.transaction():
                gui.tab_dense.widget("dense_graph_mode").value = True
                with gui.transaction():
                    gui.tab_signal_vis.widget("show_signal").value = False
                    gui.tab_signal_vis.widget("signal_height_scalefactor").value = 2.
                    gui._node_size_widget.value = 20.
        assert len(calls["build"]) == len(calls["publish"]) == len(calls["object"]) == 1
        assert gui.vis.pos == gui.pos
        assert not any(_review_owned_layers(gui, layer) for layer in ("gui_signal", "signal_nodes", "signal_edges"))
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_renderer_signal_widget_validation_preserves_display_and_allows_retry(dimension, monkeypatch):
    """Invalid endpoint color fails before publishing and corrected input uses the same update owner."""
    gui = _review_controls_gui(dimension, graph_signal=False)
    try:
        figure, snapshot = gui.vis.fig, gui.vis.fig.to_json()
        calls = _observe_gui_updates(gui, monkeypatch)
        widget = gui.tab_signal_vis.widget("signal_node_color")
        with pytest.raises(ValueError): widget.value = "not-a-real-color"
        assert not calls["publish"] and gui.vis.fig is figure and figure.to_json() == snapshot
        widget.value = "red"
        assert len(calls["publish"]) == 1
        assert _review_owned_layers(gui, "signal_nodes")[0].marker.color == "rgb(255,0,0)"
    finally:
        gui.close()


def test_renderer_control_subscriptions_detach_on_close_and_keep_other_viewers_independent(monkeypatch):
    """Actual renderer widgets have per-viewer ownership and cannot revive closed displays."""
    first, second = _review_controls_gui(3), _review_controls_gui(3)
    try:
        other_figure, other_snapshot = second.vis.fig, second.vis.fig.to_json()
        calls = _observe_gui_updates(first, monkeypatch)
        widget = first.tab_signal_vis.widget("show_signal")
        renderer = first.vis
        widget.value = False
        assert len(calls["publish"]) == 1
        assert second.vis.fig is other_figure and other_figure.to_json() == other_snapshot
        first.close()
        first.close()
        calls["publish"].clear()
        renderer.dense_graph_mode = True
        widget.value = True
        assert not calls["publish"] and renderer.closed and renderer.fig is None
        second.tab_dense.widget("dense_graph_mode").value = True
        assert _review_owned_layers(second, "nodes")[0].mode == "markers"
    finally:
        first.close()
        second.close()



@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("route", ["show_signal", "dense_graph_mode", "dense_graph_hide_signal"])
def test_signal_visibility_widgets_restore_edge_domain_base_styles(dimension, route, monkeypatch):
    """The global visibility gate restores derived edge colors/widths as well as node presentation."""
    gui = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    try:
        gui.edge_signal_enable = gui.edge_signal_width = True
        signal = dict(zip(gui.vis.edge_list, [1., -2.]))
        gui.show_signal(signal)
        if route == "dense_graph_hide_signal":
            with gui.transaction():
                gui.vis.param.update(dense_graph_mode=True, dense_graph_hide_signal=False)
        assert gui.vis._color_channels["edge_color"].values.kind == "numeric"
        active_widths = [gui.vis._get_edge_width(edge) for edge in gui.vis.edge_list]
        widget = (gui.tab_signal_vis if route == "show_signal" else gui.tab_dense).widget(route)
        calls = _observe_gui_updates(gui, monkeypatch)
        widget.value = route != "show_signal"
        assert len(calls["publish"]) == 1
        assert gui.vis._color_channels["edge_color"].values.kind == "literal"
        assert {t.line.width for t in _review_owned_layers(gui, "edges") if t.mode == "lines"} == {gui.vis.edge_width}
        assert gui.signal is signal
        widget.value = route == "show_signal"
        assert len(calls["publish"]) == 2
        assert gui.vis._color_channels["edge_color"].values.kind == "numeric"
        assert [gui.vis._get_edge_width(edge) for edge in gui.vis.edge_list] == active_widths
    finally:
        gui.close()



@pytest.mark.parametrize("dimension", [2, 3])
def test_settings_load_clears_both_runtime_signals_before_full_build(dimension):
    """Preserving renderer layers on rebuild must not revive signal data explicitly excluded from settings."""
    gui = _review_controls_gui(dimension)
    try:
        payload = json.loads(json.dumps(gui.save_settings()))
        gui.load_settings(payload)
        assert gui.signal is None and gui.vis.signal_values is None
        assert gui.vis.pos == gui.pos
        assert not any(_review_owned_layers(gui, layer) for layer in ("gui_signal", "signal_nodes", "signal_edges"))
        with gui.transaction():
            gui.vis.set_signal([0., 1., -1.])
            gui.update(nodes=False, edges=False, arrows=False, signal=True)
        assert _review_owned_layers(gui, "signal_nodes")
    finally:
        gui.close()



def _preset_gui(dimension=2, **params):
    graph = nx.path_graph(["right", 17, "zero"])
    pos = {node: (float(i), .2, .3)[:dimension] for i, node in enumerate(graph)}
    return GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                                signal={"zero": 0., 17: -2., "right": 1.}, **params)


@pytest.mark.parametrize("dimension", [2, 3])
def test_generic_mode_widget_applies_node_presets_once(dimension, monkeypatch):
    """The actual legacy mode dropdown switches rendered node colorization/bars and updates specific widgets."""
    gui = _preset_gui(dimension)
    try:
        calls = _observe_gui_updates(gui, monkeypatch)
        camera, positions, pane = dict(gui.camera_params), dict(gui.pos), gui._pane
        mode = gui._tab_signal[0].widget("signal_display_option")
        mode.value = "show_vertical_bars"
        assert len(calls["build"]) == len(calls["publish"]) == 1
        assert not gui.node_signal_colorize and gui.node_signal_vertical_bars
        assert not gui._tab_signal_node.widget("node_signal_colorize").value
        assert gui._tab_signal_node.widget("node_signal_vertical_bars").value
        assert len(_review_owned_layers(gui, "gui_signal")) == 1
        assert gui.vis._color_channels["node_color"].values.kind == "literal"
        calls["publish"].clear()
        mode.value = "colorize_node"
        assert len(calls["publish"]) == 1
        assert gui.node_signal_colorize and not gui.node_signal_vertical_bars
        assert not _review_owned_layers(gui, "gui_signal")
        node, = _review_owned_layers(gui, "nodes")
        np.testing.assert_array_equal(node.marker.color, [1., -2., 0.])
        assert gui.pos == positions and gui._pane is pane and gui.camera_params == camera
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("bars", [False, True])
def test_generic_palette_widget_updates_node_palette_with_shared_tables(dimension, bars, monkeypatch):
    """A palette preset reaches numeric graph markers; literal bars stay independent of continuous scales."""
    from alg_graphs.color_scales import get_palette, palette_cache_info
    gui = _preset_gui(dimension, node_signal_vertical_bars=bars, edge_signal_cmap="earth")
    try:
        expected = get_palette("hot")
        before = palette_cache_info().misses
        calls = _observe_gui_updates(gui, monkeypatch)
        gui._tab_signal[0].widget("signal_cmap").value = "hot"
        assert gui.node_signal_cmap == "hot" and gui.edge_signal_cmap == "earth"
        assert gui._tab_signal_node.widget("node_signal_cmap").value == "hot"
        assert len(calls["build"]) == len(calls["publish"]) == 1
        node, = _review_owned_layers(gui, "nodes")
        assert tuple(node.marker.colorscale) == expected.stops
        assert gui.vis._color_channels["node_color"].palette is expected
        assert palette_cache_info().misses == before
        if bars:
            assert _review_owned_layers(gui, "gui_signal")[0].marker.colorscale is None
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize("specific,expected", [
    ({"node_signal_colorize": True}, (True, True)),
    ({"node_signal_vertical_bars": False}, (False, False)),
    ({"node_signal_colorize": True, "node_signal_vertical_bars": False}, (True, False)),
])
def test_specific_mode_values_win_in_param_batches_even_when_unchanged(dimension, reverse, specific, expected, monkeypatch):
    """Explicit specific assignments outrank generic presets within a batch, independent of order or equality."""
    gui = _preset_gui(dimension)
    try:
        calls = _observe_gui_updates(gui, monkeypatch)
        changes = {"signal_display_option": "show_vertical_bars", **specific}
        if reverse: changes = dict(reversed(list(changes.items())))
        gui.param.update(**changes)
        assert (gui.node_signal_colorize, gui.node_signal_vertical_bars) == expected
        assert len(calls["publish"]) == (0 if expected == (True, False) else 1)
        assert bool(_review_owned_layers(gui, "gui_signal")) == expected[1]
        assert gui.vis._color_channels["node_color"].values.kind == ("numeric" if expected[0] else "literal")
    finally: gui.close()


@pytest.mark.parametrize("reverse", [False, True])
def test_specific_palette_batch_precedence_skips_ineffective_rebuild(reverse, monkeypatch):
    """A same-value specific palette beats a changed preset without rendering or resolving any palette."""
    gui = _preset_gui()
    try:
        calls = _observe_gui_updates(gui, monkeypatch)
        snapshot = gui.vis.fig.to_json()
        def forbidden(*args, **kwargs): raise AssertionError("Ineffective preset resolved a palette")
        monkeypatch.setattr("alg_graphs.color_scales.get_palette", forbidden)
        changes = {"signal_cmap": "hot", "node_signal_cmap": "viridis"}
        if reverse: changes = dict(reversed(list(changes.items())))
        gui.param.update(**changes)
        assert gui.signal_cmap == "hot" and gui.node_signal_cmap == "viridis"
        assert not calls["publish"] and gui.vis.fig.to_json() == snapshot
    finally: gui.close()


def test_presets_reapply_same_value_and_sequential_transaction_uses_latest_intent(monkeypatch):
    """Reapplying a preset restores its intent, while later specific edits remain authoritative."""
    gui = _preset_gui()
    try:
        gui.node_signal_colorize = False
        calls = _observe_gui_updates(gui, monkeypatch)
        gui.signal_display_option = "colorize_node"
        assert gui.node_signal_colorize and len(calls["publish"]) == 1
        calls["publish"].clear()
        with gui.transaction():
            gui.signal_display_option = "show_vertical_bars"
            gui.node_signal_colorize = True
            with gui.transaction():
                gui.signal_cmap = "hot"
                gui.node_signal_cmap = "earth"
        assert gui.node_signal_colorize and gui.node_signal_vertical_bars
        assert gui.node_signal_cmap == "earth" and gui.signal_cmap == "hot"
        assert len(calls["publish"]) == 1
        gui.signal_cmap = "hot"
        assert gui.node_signal_cmap == "hot"
    finally: gui.close()


@pytest.mark.parametrize("specific", [False, True])
def test_constructor_and_settings_normalize_presets_with_specific_precedence(specific):
    """Constructor and legacy settings use the same preset policy; saved specific combinations survive reload."""
    options = dict(signal_display_option="show_vertical_bars", signal_cmap="hot")
    if specific: options.update(node_signal_colorize=True, node_signal_vertical_bars=False, node_signal_cmap="earth")
    gui = _preset_gui(**options)
    clone = _preset_gui()
    try:
        expected = (True, False, "earth") if specific else (False, True, "hot")
        assert (gui.node_signal_colorize, gui.node_signal_vertical_bars, gui.node_signal_cmap) == expected
        clone.load_settings({"schema_version": 1, "gui": options})
        assert (clone.node_signal_colorize, clone.node_signal_vertical_bars, clone.node_signal_cmap) == expected
        assert clone._tab_signal[0].widget("signal_display_option").value == "show_vertical_bars"
        assert clone._tab_signal[0].widget("signal_cmap").value == "hot"
        assert clone._tab_signal_node.widget("node_signal_cmap").value == expected[2]
        clone.show_signal(dict(gui.signal))
        assert bool(_review_owned_layers(clone, "gui_signal")) == expected[1]
        clone.load_settings(json.loads(json.dumps(gui.save_settings())))
        assert (clone.node_signal_colorize, clone.node_signal_vertical_bars, clone.node_signal_cmap) == expected
    finally: gui.close(); clone.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_node_presets_do_not_change_edge_signal_options_or_colors(dimension):
    """Historical node-only presets preserve the independent edge-signal presentation."""
    gui = _preset_gui(dimension, edge_signal_enable=True, edge_signal_width=True, edge_signal_cmap="earth")
    try:
        gui.show_signal(dict(zip(gui.vis.edge_list, [1., 2.])))
        before = [(t.line.color, t.line.width) for t in _review_owned_layers(gui, "edges") if t.mode == "lines"]
        gui.param.update(signal_display_option="show_vertical_bars", signal_cmap="hot")
        assert gui.node_signal_vertical_bars and gui.node_signal_cmap == "hot"
        assert gui.edge_signal_enable and gui.edge_signal_width and gui.edge_signal_cmap == "earth"
        assert [(t.line.color, t.line.width) for t in _review_owned_layers(gui, "edges") if t.mode == "lines"] == before
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_preset_failure_retry_hidden_state_and_close_are_owned(dimension, monkeypatch):
    """Preset preparation can recover after validation failure and cannot revive closed or independent views."""
    gui, other = _preset_gui(dimension), _preset_gui(dimension)
    try:
        calls = _observe_gui_updates(gui, monkeypatch)
        snapshot, other_snapshot = gui.vis.fig.to_json(), other.vis.fig.to_json()
        gui.signal = {"right": float("nan"), 17: 1., "zero": 0.}
        with pytest.raises(ValueError): gui.signal_display_option = "show_vertical_bars"
        assert not calls["publish"] and gui.vis.fig.to_json() == snapshot
        gui.show_signal({"right": 1., 17: -2., "zero": 0.})
        assert gui.node_signal_vertical_bars and not gui.node_signal_colorize
        assert _review_owned_layers(gui, "gui_signal")
        gui.vis.show_signal = False
        gui.signal_display_option = "colorize_node"
        assert not _review_owned_layers(gui, "gui_signal")
        gui.vis.show_signal = True
        assert gui.vis._color_channels["node_color"].values.kind == "numeric"
        assert other.vis.fig.to_json() == other_snapshot
        widget = gui._tab_signal[0].widget("signal_display_option")
        gui.close()
        calls["publish"].clear()
        widget.value = "show_vertical_bars"
        gui.signal_cmap = "hot"
        assert not calls["publish"]
    finally: gui.close(); other.close()



_SETTINGS_MISSING_FIELDS = [
    ("vis", "dense_graph_mode", True), ("vis", "dense_graph_edge_stride", 2),
    ("vis", "dense_graph_hide_node_labels", False), ("vis", "dense_graph_hide_arrows", False),
    ("vis", "dense_graph_hide_signal", False), ("vis", "dense_graph_reduce_node_size", False),
    ("vis", "dense_graph_node_size", 11.), ("vis", "show_signal", False),
    ("vis", "fixed_signal_node_size", False), ("vis", "fixed_signal_edge_width", False),
    ("vis", "signal_node_color", "red"), ("vis", "signal_edge_color", "green"),
    ("vis", "signal_node_scalefactor", 12.), ("vis", "signal_edge_scalefactor", 4.),
    ("vis", "signal_height_scalefactor", 2.), ("vis", "auto_scale_arrows", True),
    ("vis", "normalize_3d_arrow_screen_size", False), ("vis", "enable_lasso_select", True),
    ("vis", "plotly_config", {"displaylogo": False, "scrollZoom": True}),
    ("gui", "layout", nx.circular_layout),
]


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("section,name,value", _SETTINGS_MISSING_FIELDS, ids=[name for _, name, _ in _SETTINGS_MISSING_FIELDS])
def test_settings_inventory_roundtrips_missing_nondata_fields(dimension, section, name, value, monkeypatch):
    """Every previously omitted non-data option survives JSON into a differently configured receiver and its widgets."""
    source = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    target = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    try:
        owner = source if section == "gui" else source.vis
        with source.transaction():
            with param.parameterized.discard_events(owner):
                setattr(owner, name, value)
            source.update(rebuild=True)
        payload = json.loads(json.dumps(source.save_settings(), allow_nan=False))
        assert name in payload[section]
        if name == "layout": assert payload[section][name] == "circular_layout"
        pane, layout, positions = target._pane, target.view(), dict(target.pos)
        calls = _observe_gui_updates(target, monkeypatch)
        target.load_settings(payload)
        loaded_owner = target if section == "gui" else target.vis
        assert getattr(loaded_owner, name) == value
        assert len(calls["publish"]) == len(calls["object"]) == 1
        assert target._pane is pane and target.view() is layout and target.pos == positions
        for param_pane in target.controls.select(pn.Param):
            if param_pane.object is loaded_owner and name in param_pane.parameters:
                assert param_pane._widgets[name].value == value
    finally: source.close(); target.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_loaded_dense_and_signal_settings_match_rendered_layers_after_data_supply(dimension, monkeypatch):
    """Restored controls reproduce graph reduction, arrow selection and endpoint/stem styling after runtime data is supplied."""
    source = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    target = _review_controls_gui(dimension)
    try:
        with source.transaction():
            source.vis.param.update(dense_graph_mode=True, dense_graph_edge_stride=2,
                dense_graph_hide_node_labels=False, dense_graph_hide_arrows=False,
                dense_graph_hide_signal=False, dense_graph_reduce_node_size=True,
                dense_graph_node_size=9., fixed_signal_node_size=False, fixed_signal_edge_width=False,
                signal_node_scalefactor=12., signal_edge_scalefactor=4., signal_height_scalefactor=.6,
                signal_node_color="orange", signal_edge_color="blue", enable_lasso_select=True,
                plotly_config={"displaylogo": False, "scrollZoom": True})
        calls = _observe_gui_updates(target, monkeypatch)
        target.load_settings(json.loads(json.dumps(source.save_settings())))
        assert len(calls["publish"]) == 1
        assert target.signal is None and target.vis.signal_values is None
        assert not _review_owned_layers(target, "signal_nodes")
        with target.transaction():
            target.vis.set_signal([1., -2., 0.])
            target.update(nodes=False, edges=False, arrows=False, signal=True)
        node, = _review_owned_layers(target, "nodes")
        assert node.mode == "markers+text" and list(node.marker.size) == [9.] * 3
        assert _review_arrow_count(target) == 1
        assert sum(np.isfinite(np.asarray(t.x, dtype=float)).sum() // 2 for t in _review_owned_layers(target, "edges") if t.mode == "lines") == 1
        endpoint, = _review_owned_layers(target, "signal_nodes")
        assert list(endpoint.marker.size) == [6., 12., 0.] and endpoint.marker.color == "rgb(255,165,0)"
        field = "z" if dimension == 3 else "y"
        expected = np.asarray([target.pos[n][-1] for n in target.vis.node_list]) + np.array([.3, -.6, 0.])
        np.testing.assert_allclose(getattr(endpoint, field), expected)
        assert {t.line.width for t in _review_owned_layers(target, "signal_edges")} == {0., 2., 4.}
        assert {t.line.color for t in _review_owned_layers(target, "signal_edges")} == {"rgb(0,0,255)"}
        assert target._pane.config["displaylogo"] is False and target._pane.config["scrollZoom"] is True
    finally: source.close(); target.close()


def test_settings_field_inventory_accounts_for_all_project_parameters():
    """New project Params must receive a persistence field or an explicit exclusion reason."""
    import param
    from alg_graphs.graphvisualization import GraphVisualization
    from alg_graphs.viewer_settings import GUI_SETTINGS_FIELDS, VIS_SETTINGS_FIELDS, GUI_SETTINGS_EXCLUDED, VIS_SETTINGS_EXCLUDED
    for cls, fields, excluded in [(GraphVisualizationGUI, GUI_SETTINGS_FIELDS, GUI_SETTINGS_EXCLUDED),
                                  (GraphVisualization, VIS_SETTINGS_FIELDS, VIS_SETTINGS_EXCLUDED)]:
        declared = {name for name, value in vars(cls).items() if isinstance(value, param.Parameter)}
        assert declared <= set(fields) | set(excluded)
        assert not set(fields) & set(excluded)
        assert all(isinstance(reason, str) and reason for reason in excluded.values())


@pytest.mark.parametrize("section,name,value", [
    ("vis", "dense_graph_mode", "false"), ("vis", "dense_graph_edge_stride", 1.5),
    ("vis", "signal_height_scalefactor", float("inf")), ("vis", "plotly_config", []),
    ("gui", "layout", "unregistered_layout"),
])
def test_settings_conversion_rejects_malformed_fields_before_state_changes(section, name, value):
    """Shared conversions reject invalid portable values before clearing data, changing flags or publishing."""
    gui = _review_controls_gui(3)
    try:
        payload = json.loads(json.dumps(gui.save_settings()))
        payload[section][name] = value
        figure, snapshot, signal, values = gui.vis.fig, gui.vis.fig.to_json(), gui.signal, gui.vis.signal_values
        before = gui.save_settings()
        with pytest.raises(ValueError, match=name): gui.load_settings(payload)
        assert gui.vis.fig is figure and figure.to_json() == snapshot
        assert gui.signal is signal and gui.vis.signal_values is values
        assert gui.save_settings() == before
    finally: gui.close()


@pytest.mark.parametrize("version", [None, 1, 2])
def test_partial_legacy_settings_retain_absent_options_and_ignore_runtime_fields(version):
    """Partial older files retain receiver-only options; runtime/derived fields never enter persisted state."""
    gui = _review_controls_gui(2)
    try:
        gui.vis.dense_graph_mode = True
        payload = {"gui": {"width": 550}, "vis": {"node_opacity": .4, "enable_box_select": False, "signal_values": [9., 9., 9.]}}
        if version is not None: payload["schema_version"] = version
        if version == 2: payload["category_history"] = {}
        gui.load_settings(payload)
        assert gui.width == 550 and gui.vis.node_opacity == .4 and gui.vis.dense_graph_mode
        assert gui.signal is None and gui.vis.signal_values is None
        assert gui.vis.enable_box_select
        saved = gui.save_settings()
        assert "enable_box_select" not in saved["vis"] and "signal_values" not in saved["vis"]
        assert "node_text" not in saved["vis"]
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_shared_settings_conversions_preserve_custom_palettes_dimensions_and_deep_copy(dimension):
    """Portable arrays, tuple limits, palettes and nested dictionaries round-trip without aliasing source state."""
    source = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    target = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    try:
        with source.transaction():
            source.vis.param.update(node_size=np.array([5., 10., 15.]), node_color=np.array([-2., 0., 2.]),
                node_clim=(-3., 3.), node_cmap=[[0., "red"], [1., "blue"]],
                plotly_config={"toImageButtonOptions": {"filename": "saved-view"}})
            source.update(rebuild=True)
        payload = source.save_settings()
        payload["vis"]["plotly_config"]["toImageButtonOptions"]["filename"] = "copy"
        assert source.vis.plotly_config["toImageButtonOptions"]["filename"] == "saved-view"
        target.load_settings(json.loads(json.dumps(source.save_settings(), allow_nan=False)))
        np.testing.assert_array_equal(target.vis.node_size, [5., 10., 15.])
        assert target.vis.node_clim == (-3., 3.)
        node, = _review_owned_layers(target, "nodes")
        assert list(node.marker.size) == [5., 10., 15.]
        np.testing.assert_array_equal(node.marker.color, [-2., 0., 2.])
        assert target.vis.node_cmap == source.vis.node_cmap
    finally: source.close(); target.close()


def test_settings_new_fields_file_download_and_upload_roundtrip(tmp_path):
    """Filesystem and FileInput routes use the same complete settings fields and typed conversions."""
    source, target = _review_controls_gui(2, graph_signal=False, renderer_signal=False), _review_controls_gui(2)
    try:
        _commit_review_widget(source.tab_dense._widgets["dense_graph_node_size"], 13.)
        source.tab_signal_vis._widgets["signal_node_color"].value = "orange"
        _commit_review_widget(source.tab_signal_vis._widgets["signal_height_scalefactor"], 2.)
        path = tmp_path / "complete-settings.json"
        source.save_settings(path)
        target.load_settings(path)
        assert target.vis.dense_graph_node_size == 13. and target.vis.signal_height_scalefactor == 2.
        assert target.tab_signal_vis._widgets["signal_node_color"].value == "orange"
        target.vis.signal_height_scalefactor = 5.
        target._settings_load_widget.filename = "complete-settings.json"
        target._settings_load_widget.value = source._settings_download_callback().getvalue()
        assert target.vis.signal_height_scalefactor == 2. and not target._help_message_pane.visible
    finally: source.close(); target.close()



def test_settings_null_legacy_border_overrides_restore_gui_fallbacks():
    """Explicit null legacy overrides reset receiver overrides instead of retaining hidden receiver-specific styles."""
    source, target = _preset_gui(), _preset_gui()
    try:
        target.vis.display_border, target.vis.display_border_color, target.vis.display_border_width = False, "#000000", 5.
        target.load_settings(json.loads(json.dumps(source.save_settings())))
        assert target._effective_border_settings() == source._effective_border_settings()
        assert not any(hasattr(target.vis, name) for name in ("display_border", "display_border_color", "display_border_width"))
        source.vis.display_border = False
        source.vis.display_border_color = "#123456"
        source.vis.display_border_width = 4.
        target.load_settings(json.loads(json.dumps(source.save_settings())))
        assert target._effective_border_settings() == (False, "#123456", 4.)
    finally: source.close(); target.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_settings_preserve_explicit_reciprocal_separation_flag(dimension):
    """An explicit saved separation flag overrides curvature-derived fallback when loading into another viewer."""
    graph = nx.DiGraph([(10, 20), (20, 10)])
    pos = {10: (0., 0., 0.)[:dimension], 20: (1., 0., 0.)[:dimension]}
    source = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)
    target = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)
    try:
        source.vis.separate_reciprocal_edges = False
        target.load_settings(json.loads(json.dumps(source.save_settings())))
        assert target.vis.separate_reciprocal_edges is False
        assert target.vis.reciprocal_edge_curve_strength == source.vis.reciprocal_edge_curve_strength
        assert sum(len(t.x) for t in _review_owned_layers(target, "edges") if t.mode == "lines") == 6
    finally: source.close(); target.close()


def test_nonportable_settings_fail_before_overwriting_files_or_evaluating_callbacks(tmp_path):
    """Unsupported style callables are rejected clearly before writes; runtime label callables are excluded entirely."""
    gui = _preset_gui()
    try:
        calls = []
        gui.vis.node_text = lambda node: calls.append(node) or "label"
        assert "node_text" not in gui.save_settings()["vis"] and not calls
        gui.vis.node_size = lambda node: calls.append(node) or 15.
        path = tmp_path / "settings.json"
        path.write_text("existing settings", encoding="utf-8")
        with pytest.raises(ValueError, match="node_size"): gui.save_settings(path)
        assert path.read_text(encoding="utf-8") == "existing settings" and not calls
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_legacy_in_memory_color_mappings_copy_values_without_changing_entity_keys(dimension):
    """Python mapping loads retain graph identities and copy nested colors; nonportable saves fail clearly."""
    gui = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    try:
        colors = {node: [255, 0, 0] for node in gui.vis.node_list}
        gui.load_settings({"vis": {"node_color": colors}})
        assert gui.vis.node_color == colors
        colors[gui.vis.node_list[0]][0] = 0
        assert gui.vis.node_color[gui.vis.node_list[0]] == [255, 0, 0]
        with pytest.raises(ValueError, match="node_color"):
            gui.save_settings()
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_settings_sync_reuses_displayed_widgets_and_subscriptions(dimension):
    """Repeated loads synchronize displayed controls without manufacturing linked widgets or growing callbacks."""
    gui = _review_controls_gui(dimension, graph_signal=False, renderer_signal=False)
    try:
        panes = gui.controls.select(pn.Param)
        widgets = [dict(pane._widgets) for pane in panes]
        callbacks = [len(pane._internal_callbacks) for pane in panes]
        payload = json.loads(json.dumps(gui.save_settings()))
        payload["vis"]["dense_graph_node_size"] = 19.
        for _ in range(3):
            gui.load_settings(payload)
            assert gui.tab_dense._widgets["dense_graph_node_size"].value == 19.
            assert [dict(pane._widgets) for pane in panes] == widgets
            assert [len(pane._internal_callbacks) for pane in panes] == callbacks
    finally: gui.close()



def _history_arrow_gui(dimension):
    graph = nx.DiGraph([("left", 17)])
    gui = GraphVisualizationGUI(graph, pos={"left": (0., 0., 0.)[:dimension],
                                           17: (1., .2, .3)[:dimension]}, force_3d=dimension == 3)
    gui._edge_show_arrows_widget.value = True
    return gui


def _apply_arrow_patch(gui, patch):
    with gui.transaction():
        gui.vis.arrow_params = patch
        gui.update(nodes=False, edges=False, arrows=True, signal=False)


def _arrow_render_signature(gui, dimension):
    if dimension == 2:
        return [{key: value for key, value in a.to_plotly_json().items() if key != "templateitemname"}
                for a in gui.vis.fig.layout.annotations if gui.vis._owns_arrow_annotation(a)]
    return [{key: (list(value) if isinstance(value, np.ndarray) else value)
             for key, value in trace.to_plotly_json().items() if key not in {"meta", "uid"}}
            for trace in gui.vis.fig.data if gui.vis._owns_trace(trace, "arrows_3d")]


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("edited_receiver", [False, True])
def test_effective_arrow_settings_survive_successive_patches_and_receiver_history(dimension, edited_receiver, monkeypatch):
    """Saving the effective six-field specification preserves rendered arrows after multiple disjoint patches."""
    source, target = _history_arrow_gui(dimension), _history_arrow_gui(dimension)
    try:
        _apply_arrow_patch(source, {"offset_fraction": .73, "head_size": 2.4, "style": 5})
        _apply_arrow_patch(source, {"shaft_length": .11, "arrow_width": 2.3})
        _apply_arrow_patch(source, {"arrow_opacity": .35})
        assert source.vis.arrow_params == {"arrow_opacity": .35}
        if edited_receiver:
            _apply_arrow_patch(target, {"offset_fraction": .2, "head_size": .5, "style": 1,
                                        "shaft_length": .01, "arrow_width": .2, "arrow_opacity": .9})
        payload = json.loads(json.dumps(source.save_settings(), allow_nan=False))
        assert payload["vis"]["arrow_params"] == source.vis.arrow_spec
        source_spec, source_render = source.vis.arrow_spec, _arrow_render_signature(source, dimension)
        calls = _observe_gui_updates(target, monkeypatch)
        target.load_settings(payload)
        assert len(calls["publish"]) == 1
        assert target.vis.arrow_spec == source_spec
        assert _arrow_render_signature(target, dimension) == source_render
        assert target._arrow_opacity_widget.value == .35
        _apply_arrow_patch(target, {"arrow_opacity": .6})
        assert target.vis.arrow_spec == dict(source_spec, arrow_opacity=.6)
        assert source.vis.arrow_spec == source_spec
        assert target.save_settings()["vis"]["arrow_params"] == target.vis.arrow_spec
        payload["vis"]["arrow_params"]["head_size"] = 8.
        assert source.vis.arrow_spec["head_size"] == target.vis.arrow_spec["head_size"] == 2.4
    finally: source.close(); target.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("version", [None, 1, 2])
@pytest.mark.parametrize("patch", [{}, {"arrow_opacity": .4}])
def test_legacy_arrow_patches_load_against_defaults_independently_of_receiver(dimension, version, patch):
    """Old partial/empty patches reset omitted arrow fields to defaults; saving migration emits a complete spec."""
    target, expected = _history_arrow_gui(dimension), _history_arrow_gui(dimension)
    try:
        _apply_arrow_patch(target, {"offset_fraction": .2, "head_size": 4., "style": 8,
                                    "shaft_length": .2, "arrow_width": 4., "arrow_opacity": .8})
        _apply_arrow_patch(expected, patch)
        payload = {"vis": {"arrow_params": dict(patch)}}
        if version is not None: payload["schema_version"] = version
        if version == 2: payload["category_history"] = {}
        target.load_settings(payload)
        assert target.vis.arrow_spec == expected.vis.arrow_spec
        assert _arrow_render_signature(target, dimension) == _arrow_render_signature(expected, dimension)
        assert target._arrow_opacity_widget.value == expected.vis.arrow_spec["arrow_opacity"]
        assert target.save_settings()["vis"]["arrow_params"] == expected.vis.arrow_spec
    finally: target.close(); expected.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_omitted_arrow_settings_retain_effective_receiver_state(dimension):
    """A partial settings file without the arrow field retains all cumulative arrow choices."""
    gui = _history_arrow_gui(dimension)
    try:
        _apply_arrow_patch(gui, {"arrow_opacity": .4})
        _apply_arrow_patch(gui, {"head_size": 2.8, "offset_fraction": .65})
        spec, rendered = gui.vis.arrow_spec, _arrow_render_signature(gui, dimension)
        gui.load_settings({"vis": {"node_size": 20.}})
        assert gui.vis.arrow_spec == spec and _arrow_render_signature(gui, dimension) == rendered
        assert gui._arrow_opacity_widget.value == .4
    finally: gui.close()


@pytest.mark.parametrize("patch", [{"style": True}, {"style": 9}, {"head_size": .1},
    {"arrow_opacity": float("nan")}, {"offset_fraction": 1.1}, {"shaft_length": -1.},
    {"arrow_width": "2"}, None, [], "invalid"])
def test_arrow_settings_preflight_rejects_bad_patch_before_active_state_changes(patch):
    """Malformed arrow settings fail before clearing signals, changing fields or installing a candidate spec."""
    gui = _history_arrow_gui(3)
    try:
        gui.vis.set_signal([1., -2.])
        snapshot, spec, signal = gui.vis.fig.to_json(), gui.vis.arrow_spec, gui.vis.signal_values
        before = gui.save_settings()
        with pytest.raises(ValueError, match="arrow_params"):
            gui.load_settings({"gui": {"width": 550}, "vis": {"arrow_params": patch}})
        assert gui.vis.fig.to_json() == snapshot and gui.vis.arrow_spec == spec
        assert gui.vis.signal_values is signal and gui.save_settings() == before
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_arrow_cumulative_settings_file_and_upload_routes(dimension, tmp_path):
    """Filesystem and General download/upload restore cumulative arrow appearance into an edited receiver."""
    source, target = _history_arrow_gui(dimension), _history_arrow_gui(dimension)
    try:
        _apply_arrow_patch(source, {"offset_fraction": .7, "head_size": 2.2})
        source._arrow_opacity_widget.value = .45
        path = tmp_path / "cumulative-arrows.json"
        source.save_settings(path)
        _apply_arrow_patch(target, {"head_size": 4., "arrow_width": 5.})
        target.load_settings(path)
        assert target.vis.arrow_spec == source.vis.arrow_spec
        assert _arrow_render_signature(target, dimension) == _arrow_render_signature(source, dimension)
        _apply_arrow_patch(target, {"head_size": 6.})
        target._settings_load_widget.value = source._settings_download_callback().getvalue()
        assert target.vis.arrow_spec == source.vis.arrow_spec
        assert _arrow_render_signature(target, dimension) == _arrow_render_signature(source, dimension)
    finally: source.close(); target.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_runtime_empty_arrow_patch_keeps_history_but_settings_empty_patch_resets(dimension):
    """The public runtime patch API stays cumulative while loading an explicit empty patch means defaults."""
    gui, default = _history_arrow_gui(dimension), _history_arrow_gui(dimension)
    try:
        _apply_arrow_patch(gui, {"head_size": 2.5, "arrow_opacity": .42})
        spec = gui.vis.arrow_spec
        _apply_arrow_patch(gui, {})
        assert gui.vis.arrow_spec == spec
        assert gui.save_settings()["vis"]["arrow_params"] == spec
        gui.load_settings({"vis": {"arrow_params": {}}})
        assert gui.vis.arrow_spec == default.vis.arrow_spec
        assert _arrow_render_signature(gui, dimension) == _arrow_render_signature(default, dimension)
    finally: gui.close(); default.close()


def test_arrow_settings_ignore_unknown_patch_keys_and_export_only_effective_fields():
    """Unknown runtime arrow keys retain warning/ignore compatibility and do not enter normalized snapshots."""
    gui = _history_arrow_gui(2)
    try:
        with pytest.warns(UserWarning, match="Ignoring invalid arrow parameters"):
            _apply_arrow_patch(gui, {"old_unknown": 10., "head_size": 2.})
        with pytest.warns(UserWarning, match="Ignoring invalid arrow parameters"):
            payload = gui.save_settings()
        assert "old_unknown" not in payload["vis"]["arrow_params"]
        with pytest.warns(UserWarning, match="Ignoring invalid arrow parameters"):
            gui.load_settings({"vis": {"arrow_params": {"old_unknown": 10., "arrow_opacity": .5}}})
        assert gui.vis.arrow_spec["head_size"] == 1.5 and gui.vis.arrow_spec["arrow_opacity"] == .5
    finally: gui.close()



def test_arrow_save_includes_deferred_patch_without_mutating_active_spec_or_figure():
    """Export combines committed history with a valid unrendered public patch without publishing or committing it."""
    gui = _history_arrow_gui(2)
    try:
        _apply_arrow_patch(gui, {"head_size": 2.4, "offset_fraction": .73})
        spec, figure = gui.vis.arrow_spec, gui.vis.fig.to_json()
        with param.parameterized.discard_events(gui.vis):
            gui.vis.arrow_params = {"arrow_opacity": .35}
        payload = gui.save_settings()
        assert payload["vis"]["arrow_params"] == dict(spec, arrow_opacity=.35)
        assert gui.vis.arrow_spec == spec and gui.vis.fig.to_json() == figure
        assert gui.vis.arrow_params == {"arrow_opacity": .35}
    finally: gui.close()


def test_invalid_deferred_arrow_save_preserves_existing_file_and_effective_state(tmp_path):
    """An invalid pending patch cannot overwrite a settings file or silently replace the last usable arrow spec."""
    gui = _history_arrow_gui(3)
    try:
        _apply_arrow_patch(gui, {"head_size": 2.4})
        spec, figure = gui.vis.arrow_spec, gui.vis.fig.to_json()
        path = tmp_path / "arrows.json"
        path.write_text("existing settings", encoding="utf-8")
        with param.parameterized.discard_events(gui.vis):
            gui.vis.arrow_params = {"head_size": float("inf")}
        with pytest.raises(ValueError, match="arrow_params"):
            gui.save_settings(path)
        assert path.read_text(encoding="utf-8") == "existing settings"
        assert gui.vis.arrow_spec == spec and gui.vis.fig.to_json() == figure
    finally: gui.close()



def _domain_signal_gui(dimension, directed=False, **options):
    graph = nx.DiGraph() if directed else nx.Graph()
    graph.add_nodes_from([0, 1, (0, 1)])
    graph.add_edge(0, 1)
    pos = {0: (0., 0., 0.)[:dimension], 1: (1., .2, .3)[:dimension],
           (0, 1): (.3, .7, .1)[:dimension]}
    return GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                                 edge_signal_enable=True, **options)


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("domain", ["node", "edge", "auto"])
def test_signal_explicit_domains_and_auto_resolve_colliding_tuple_labels(dimension, domain, monkeypatch):
    """Explicit domains control colliding keys; automatic inference requires a complete node or edge payload."""
    gui = _domain_signal_gui(dimension, signal_target=domain)
    try:
        calls = _observe_gui_updates(gui, monkeypatch)
        payload = {0: 1., 1: -2., (0, 1): 0.} if domain == "node" else {(0, 1): 3.}
        gui.show_signal(payload)
        prefix = "node" if domain == "node" else "edge"
        channel = gui.vis._color_channels[prefix + "_color"]
        np.testing.assert_array_equal(channel.values.numeric, [1., -2., 0.] if prefix == "node" else [3.])
        other = "edge" if prefix == "node" else "node"
        assert gui.vis._color_channels[other + "_color"].values.kind == "literal"
        assert len(calls["publish"]) == 1
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("domain", ["edge", "auto"])
def test_undirected_reversed_signal_keys_use_canonical_graph_order(dimension, domain):
    """Reversed edge keys, including tuple node labels and loops, map to graph edge order without sorting labels."""
    graph = nx.Graph()
    graph.add_nodes_from(["left", ("tuple", 17), 9])
    graph.add_edges_from([("left", ("tuple", 17)), (("tuple", 17), 9), (9, 9)])
    pos = {node: (float(i), .2 * i, .1 * i)[:dimension] for i, node in enumerate(graph)}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                                signal_target=domain, edge_signal_enable=True, edge_signal_width=True)
    try:
        edges = list(graph.edges())
        gui.show_signal({(v, u): value for (u, v), value in zip(edges, [3., -2., 0.])})
        np.testing.assert_array_equal(gui.vis._color_channels["edge_color"].values.numeric, [3., -2., 0.])
        assert all(np.isfinite(trace.line.width) for trace in gui.vis.fig.data if gui.vis._owns_trace(trace, "edges"))
        assert gui.vis.edge_list == edges
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_directed_signal_reciprocal_values_keep_distinct_orientation(dimension):
    """Directed reciprocal edge samples remain distinct and may not substitute a reverse key for a missing edge."""
    graph = nx.DiGraph([(0, 1), (1, 0)])
    pos = {0: (0., 0., 0.)[:dimension], 1: (1., .3, .2)[:dimension]}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                                signal_target="edge", edge_signal_enable=True)
    try:
        gui.show_signal({(1, 0): -2., (0, 1): 5.})
        np.testing.assert_array_equal(gui.vis._color_channels["edge_color"].values.numeric, [5., -2.])
        signal, before = gui.signal, gui.vis.fig.to_json()
        with pytest.raises(ValueError, match="signal"):
            gui.show_signal({(1, 0): 3.})
        assert gui.signal is signal and gui.vis.fig.to_json() == before
    finally: gui.close()


@pytest.mark.parametrize("gate", ["enabled", "node_disabled", "edge_disabled", "global_hidden", "dense_hidden", "styles_disabled"])
@pytest.mark.parametrize("bad", ["missing", "extra", "duplicate", "nan", "complex", "vector", "container"])
def test_signal_domain_validation_is_complete_before_assignment_even_when_hidden(gate, bad):
    """Invalid candidate payloads never replace runtime signal data, including disabled or hidden presentations."""
    gui = _domain_signal_gui(2, signal_target="edge")
    try:
        good = {(1, 0): 2.}
        gui.show_signal(good)
        if gate == "node_disabled": gui.node_signal_enable = False
        elif gate == "edge_disabled": gui.edge_signal_enable = False
        elif gate == "global_hidden": gui.vis.show_signal = False
        elif gate == "dense_hidden": gui.vis.dense_graph_mode = True
        elif gate == "styles_disabled": gui.edge_signal_colorize = False
        before, signal = gui.vis.fig.to_json(), gui.signal
        invalid = {"missing": {}, "extra": {(0, 1): 2., (0, 99): 1.},
                   "duplicate": {(0, 1): 2., (1, 0): 2.}, "nan": {(1, 0): float("nan")},
                   "complex": {(1, 0): 1 + 2j}, "vector": {(1, 0): [1., 2.]},
                   "container": [1.]}[bad]
        with pytest.raises(ValueError, match="signal"):
            gui.show_signal(invalid)
        assert gui.signal is signal and gui.vis.fig.to_json() == before
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_domain_selector_widgets_and_channel_enables_have_independent_effects(dimension, monkeypatch):
    """The displayed selector routes payloads while separate node/edge enable controls gate only their own channel."""
    gui = _domain_signal_gui(dimension)
    try:
        pane = gui._tab_signal[0]
        assert "signal_target" in pane.parameters
        selector = pane._widgets["signal_target"]
        assert selector.value == "auto"
        calls = _observe_gui_updates(gui, monkeypatch)
        with gui.transaction():
            selector.value = "edge"
            gui.show_signal({(1, 0): 2.})
        assert len(calls["publish"]) == 1
        gui._tab_signal_node._widgets["node_signal_enable"].value = False
        assert gui.vis._color_channels["edge_color"].values.kind == "numeric"
        gui._tab_signal_edge._widgets["edge_signal_enable"].value = False
        assert gui.vis._color_channels["edge_color"].values.kind == "literal"
        gui._tab_signal_edge._widgets["edge_signal_enable"].value = True
        assert gui.vis._color_channels["edge_color"].values.kind == "numeric"
        with gui.transaction():
            gui.show_signal(None)
            selector.value = "node"
            gui.show_signal({0: 1., 1: -2., (0, 1): 0.})
            gui._tab_signal_node._widgets["node_signal_enable"].value = True
        assert gui.vis._color_channels["node_color"].values.kind == "numeric"
        assert gui.vis._color_channels["edge_color"].values.kind == "literal"
        clone = _domain_signal_gui(dimension)
        try:
            clone.load_settings(json.loads(json.dumps(gui.save_settings())))
            assert clone.signal_target == clone._tab_signal[0]._widgets["signal_target"].value == "node"
            assert clone.signal is None
        finally: clone.close()
    finally: gui.close()



@pytest.mark.parametrize("dimension", [2, 3])
def test_explicit_node_domain_rejects_edge_shaped_partial_node_payload_and_recovers(dimension):
    """Selecting nodes cannot silently reinterpret an edge-shaped tuple label as an edge-domain payload."""
    gui = _domain_signal_gui(dimension, signal_target="node")
    try:
        good = {0: 1., 1: -2., (0, 1): 0.}
        gui.show_signal(good)
        before = gui.vis.fig.to_json()
        with pytest.raises(ValueError, match="node signal"):
            gui.show_signal({(0, 1): 3.})
        assert gui.signal is good and gui.vis.fig.to_json() == before
        with gui.transaction():
            gui.signal_target = "edge"
            gui.show_signal({(0, 1): 3.})
        np.testing.assert_array_equal(gui.vis._color_channels["edge_color"].values.numeric, [3.])
    finally: gui.close()


@pytest.mark.parametrize("domain", ["auto", "node", "edge"])
@pytest.mark.parametrize("empty_graph", [False, True])
def test_signal_domains_empty_payloads_match_exact_selected_entity_sets(domain, empty_graph):
    """Empty mappings are complete only for an empty selected domain, including edgeless graphs with isolates."""
    graph = nx.Graph() if empty_graph else nx.empty_graph(["isolate"])
    pos = {} if empty_graph else {"isolate": (0., 0.)}
    gui = GraphVisualizationGUI(graph, pos=pos, allow_signal=True, signal_target=domain, edge_signal_enable=True)
    try:
        if domain == "node" and not empty_graph:
            with pytest.raises(ValueError, match="signal"): gui.show_signal({})
            assert gui.signal is None
        else:
            gui.show_signal({})
            assert gui.signal == {}
    finally: gui.close()


@pytest.mark.parametrize("bad", [float("inf"), None, True, "1.5", np.datetime64("2026-01-01")])
def test_signal_domains_reject_nonreal_scalar_types_while_controls_are_disabled(bad):
    """Signal acceptance does not depend on visibility and matches the renderer's finite real numeric policy."""
    gui = _domain_signal_gui(2, signal_target="node", node_signal_enable=False)
    try:
        with pytest.raises(ValueError, match="signal"):
            gui.show_signal({0: bad, 1: 0., (0, 1): 1.})
        assert gui.signal is None
    finally: gui.close()


def test_signal_constructor_and_manual_refresh_apply_same_domain_validation():
    """Constructor data and legacy direct signal assignment use the same domain and completeness rules as show_signal."""
    graph = nx.Graph([(0, 1)])
    with pytest.raises(ValueError, match="node signal"):
        GraphVisualizationGUI(graph, pos={0: (0., 0.), 1: (1., 0.)}, signal={0: 1.}, signal_target="node")
    gui = _domain_signal_gui(2, signal_target="edge")
    try:
        gui.show_signal({(1, 0): 2.})
        gui.vis.show_signal = False
        before = gui.vis.fig.to_json()
        gui.signal = {(1, 0): float("nan")}
        with pytest.raises(ValueError, match="signal"): gui.update(rebuild=True)
        assert gui.vis.fig.to_json() == before
        gui.show_signal({(1, 0): 3.})
        gui.vis.show_signal = True
        np.testing.assert_array_equal(gui.vis._color_channels["edge_color"].values.numeric, [3.])
    finally: gui.close()



@pytest.mark.parametrize("force_3d", [False, True])
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 1 + 0j, "1", None, True])
def test_gui_position_constructor_validates_before_padding_or_projection(force_3d, bad):
    """GUI dimension coercion never hides invalid coordinates, including a discarded z component."""
    graph = nx.path_graph(["left", 17])
    with pytest.raises(ValueError, match="pos"):
        GraphVisualizationGUI(graph, pos={"left": (0., 0., 0.), 17: (1., .2, bad)}, force_3d=force_3d)


@pytest.mark.parametrize("force_3d", [False, True])
def test_gui_rejects_mixed_position_dimensions_before_coercion(force_3d):
    """Mixed 2D/3D inputs fail instead of silently padding or discarding selected coordinates."""
    with pytest.raises(ValueError, match="pos"):
        GraphVisualizationGUI(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0., 0.)}, force_3d=force_3d)


@pytest.mark.parametrize("force_3d", [False, True])
def test_invalid_layout_keeps_gui_positions_renderer_geometry_and_figure(force_3d):
    """A layout result is a validated candidate before replacing active GUI positions or renderer geometry."""
    gui = GraphVisualizationGUI(nx.path_graph(2), pos={0: (0., 0.), 1: (1., .2)}, force_3d=force_3d)
    try:
        positions, renderer_pos, figure, snapshot = dict(gui.pos), dict(gui.vis.pos), gui.vis.fig, gui.vis.fig.to_json()
        token = gui.vis._cache_state.position_token
        def invalid_layout(graph): return {0: (0., 0.), 1: (float("nan"), 0.)}
        with param.parameterized.discard_events(gui):
            gui.param.layout.objects = [*gui.param.layout.objects, invalid_layout]
        with pytest.raises(ValueError, match="pos"): gui.layout = invalid_layout
        assert gui.pos == positions and gui.vis.pos == renderer_pos
        assert gui.vis.fig is figure and gui.vis.fig.to_json() == snapshot
        assert gui.vis._cache_state.position_token == token
        gui.custom_layout()
        assert gui.pos == positions
    finally: gui.close()


@pytest.mark.parametrize("force_3d", [False, True])
@pytest.mark.parametrize("route", ["button", "parameter", "settings"])
@pytest.mark.parametrize("positions", [None, {}])
def test_empty_gui_dimension_controls_settings_and_renderer_agree(force_3d, route, positions, monkeypatch):
    """Empty views have coherent controls, renderer dimension, selection config and stable pane across transitions."""
    gui = GraphVisualizationGUI(nx.Graph(), pos=positions, force_3d=force_3d)
    try:
        pane, layout = gui._pane, gui.view()
        for desired in [force_3d, not force_3d, force_3d]:
            calls = _observe_gui_updates(gui, monkeypatch)
            if desired != gui.force_3d:
                if route == "button": gui._force3d_button.clicks += 1
                elif route == "parameter": gui.force_3d = desired
                else: gui.load_settings({"gui": {"force_3d": desired}})
                assert len(calls["publish"]) == 1
            assert gui.force_3d == gui.vis._is_3d == gui._is_3d_pos(gui.pos) == desired
            assert gui.vis.enable_box_select == (not desired)
            assert ("Box Select" not in gui._pane.config.get("modeBarButtonsToRemove", [])) or desired
            assert gui._force3d_button.name == ("Switch to 2D" if desired else "Switch to 3D")
            assert gui._pane is pane and gui.view() is layout
            assert gui.pos == gui.vis.pos == {}
            assert ("triangle-up" in gui._node_symbol_widget.options) == (not desired)
            assert gui._camera_r_widget.disabled == (not desired)
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_invalid_direct_gui_positions_refresh_preserves_renderer_then_recovers(dimension):
    """Direct attribute assignment is checked at refresh without replacing active renderer geometry or figure."""
    gui = _history_arrow_gui(dimension)
    try:
        good, rendered, figure, snapshot = dict(gui.pos), dict(gui.vis.pos), gui.vis.fig, gui.vis.fig.to_json()
        token = gui.vis._cache_state.position_token
        gui.pos = dict(good)
        gui.pos[17] = (1., float("nan"), 0.)[:dimension]
        with pytest.raises(ValueError, match="pos"): gui.update(rebuild=True)
        assert gui.vis.pos == rendered and gui.vis.fig is figure and gui.vis.fig.to_json() == snapshot
        assert gui.vis._cache_state.position_token == token
        gui.pos = good
        gui.update(rebuild=True)
        assert gui.vis.pos == rendered
    finally: gui.close()



@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_owns_reset_positions_and_recovers_invalid_dimension_candidate(dimension):
    """Caller edits cannot corrupt reset geometry, and a rejected dimension candidate restores the dimension Param."""
    graph = nx.empty_graph(["isolate", ("tuple", 17)])
    incoming = {"isolate": np.array([0., .2, .3]), ("tuple", 17): np.array([1., .3, .4])}
    gui = GraphVisualizationGUI(graph, pos=incoming, force_3d=dimension == 3)
    try:
        initial = dict(gui.pos)
        incoming["isolate"][0] = float("nan")
        gui.custom_layout()
        assert gui.pos == initial and gui.vis.pos == initial
        assert all(t.type == ("scatter3d" if dimension == 3 else "scatter") for t in gui.vis.fig.data)
        snapshot = gui.vis.fig.to_json()
        gui.pos = dict(initial)
        gui.pos["isolate"] = (0., float("nan"), 0.)[:dimension]
        with pytest.raises(ValueError, match="pos"): gui.force_3d = not gui.force_3d
        assert gui.force_3d == gui.vis._is_3d == (dimension == 3)
        assert gui.vis.fig.to_json() == snapshot
        gui.custom_layout()
        assert gui.pos == initial
    finally: gui.close()



@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("route", ["full", "partial", "settings"])
def test_gui_render_failure_retains_complete_display_geometry_and_category_history(dimension, route, monkeypatch):
    """GUI failures cannot publish or leave renderer geometry/category state describing an unrendered candidate."""
    gui = _history_arrow_gui(dimension)
    try:
        gui.vis.set_signal([1., -2.])
        gui.update(signal=True)
        figure, snapshot, positions = gui.vis.fig, gui.vis.fig.to_json(), dict(gui.vis.pos)
        registry = {key: list(value) for key, value in gui.vis._trace_registry.items()}
        categories = {key: dict(value) for key, value in gui.vis._category_indices.items()}
        cache = vars(gui.vis._cache_state).copy()
        calls = _observe_gui_updates(gui, monkeypatch)
        if route == "settings":
            payload = json.loads(json.dumps(gui.save_settings()))
            payload["vis"]["node_textfont"] = {"size": -1}
            with pytest.raises(ValueError): gui.load_settings(payload)
        else:
            with param.parameterized.discard_events(gui.vis):
                gui.vis.node_textfont = {"size": -1}
                gui.vis.node_color_mode, gui.vis.node_color = "categorical", ["new-a", "new-b"]
            if route == "full": gui.pos = {node: tuple(value + .2 for value in point) for node, point in gui.pos.items()}
            with pytest.raises(ValueError): gui.update(rebuild=route == "full")
        assert gui.vis.fig is figure and figure.to_json() == snapshot and gui._pane.object is figure
        assert gui.vis.pos == positions and gui.vis._trace_registry == registry
        assert gui.vis._category_indices == categories and vars(gui.vis._cache_state) == cache
        assert not calls["publish"] and not calls["object"]
        with param.parameterized.discard_events(gui.vis): gui.vis.node_textfont = {"size": 14}
        gui.update(rebuild=True)
        assert len(calls["publish"]) == 1 and gui._pane.object is gui.vis.fig
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("stage", ["renderer_signal", "gui_signal", "final_layout"])
def test_gui_full_build_late_failure_preserves_last_complete_candidate(dimension, stage, monkeypatch):
    """Failure after base construction, while adding signal or final GUI layout, retains the prior complete view."""
    gui = _review_controls_gui(dimension)
    try:
        figure, snapshot, positions = gui.vis.fig, gui.vis.fig.to_json(), dict(gui.vis.pos)
        cache, history = vars(gui.vis._cache_state).copy(), {k: dict(v) for k, v in gui.vis._category_indices.items()}
        calls = _observe_gui_updates(gui, monkeypatch)
        target, name = (gui.vis, "_create_signal_traces") if stage == "renderer_signal" else ((gui, "_ensure_3d_uirevision") if stage == "final_layout" else (None, None))
        def fail(*args, **kwargs): raise ValueError("injected late GUI failure")
        if stage == "gui_signal":
            def invalid_bars(*args, **kwargs):
                import plotly.graph_objects as go
                return [go.Scatter(marker={"size": -1}, _validate=False)]
            monkeypatch.setattr("alg_graphs.graphvisualization_gui._signal_bar_traces", invalid_bars)
        else: monkeypatch.setattr(target, name, fail)
        gui.pos = {node: tuple(value + .2 for value in point) for node, point in gui.pos.items()}
        with pytest.raises(ValueError): gui.update(rebuild=True)
        assert gui.vis.fig is figure and figure.to_json() == snapshot and gui._pane.object is figure
        assert gui.vis.pos == positions and vars(gui.vis._cache_state) == cache and gui.vis._category_indices == history
        assert not calls["publish"]
    finally: gui.close()



@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("failure", [None, "body", "render"])
def test_nested_gui_settings_wait_for_outer_render_commit(dimension, failure, monkeypatch):
    """Nested settings load never publishes early and derived category/cache state rolls back on outer failure."""
    gui = _history_arrow_gui(dimension)
    try:
        figure, snapshot = gui.vis.fig, gui.vis.fig.to_json()
        cache, history = vars(gui.vis._cache_state).copy(), {k: dict(v) for k, v in gui.vis._category_indices.items()}
        calls = _observe_gui_updates(gui, monkeypatch)
        payload = json.loads(json.dumps(gui.save_settings()))
        payload["vis"]["node_size"] = 24.
        def run():
            with gui.transaction():
                with gui.transaction():
                    gui.load_settings(payload)
                    assert not calls["publish"] and gui._pane.object is figure
                if failure == "body": raise ValueError("body failure")
                if failure == "render":
                    with param.parameterized.discard_events(gui.vis): gui.vis.node_textfont = {"size": -1}
        if failure is None:
            run()
            assert len(calls["publish"]) == len(calls["object"]) == 1
            assert gui.vis.fig is gui._pane.object and gui.vis.fig is not figure
        else:
            with pytest.raises(ValueError): run()
            assert gui.vis.fig is figure and figure.to_json() == snapshot and gui._pane.object is figure
            assert vars(gui.vis._cache_state) == cache and gui.vis._category_indices == history
            assert not calls["publish"] and not calls["object"]
            assert gui.vis.node_size == 24.
            with param.parameterized.discard_events(gui.vis): gui.vis.node_textfont = {"size": 14}
            gui.update(rebuild=True)
            assert len(calls["publish"]) == 1
    finally: gui.close()



def test_failed_gui_transaction_cannot_revive_closed_renderer():
    """Disposal inside a failing render boundary must not restore disposed figures, caches or geometry references."""
    gui = _history_arrow_gui(3)
    renderer = gui.vis
    with pytest.raises(ValueError, match="closed inside"):
        with gui.transaction():
            gui.close()
            raise ValueError("closed inside")
    assert gui.closed and renderer.closed
    assert renderer.fig is None and renderer._cache_state is None and renderer.pos is None
    assert renderer.node_list == [] and renderer._category_indices == {}



@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("samples", [[-2., 0., 3.], [0., 0., 0.], [-2., -2., -2.], [4., 4., 4.], [1., -3., 0.]])
@pytest.mark.parametrize("route", ["gui", "helper"])
def test_literal_signal_bars_have_no_unrelated_continuous_scale(dimension, samples, route):
    """Literal stems/endpoints keep signed geometry and raw hover without misleading numeric colorbar metadata."""
    from alg_graphs.graphvisualization_gui import graph_signal
    nodes = ["left", 17, ("tuple", 0)]
    graph = nx.path_graph(nodes)
    pos = {node: (float(i), .2 * i, .1 * i)[:dimension] for i, node in enumerate(nodes)}
    signal = dict(zip(nodes, samples))
    gui = None
    try:
        if route == "gui":
            gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3, allow_signal=True,
                node_signal_colorize=False, node_signal_vertical_bars=True)
            gui.show_signal(signal)
            bars = _review_owned_layers(gui, "gui_signal")
        else: bars = graph_signal(graph, pos, signal)
        bar, = bars
        assert bar.marker.color == bar.line.color == "darkred"
        assert bar.marker.showscale is False and bar.marker.colorscale is None
        assert bar.marker.colorbar.to_plotly_json() == {}
        assert bar.connectgaps is False
        axis = "z" if dimension == 3 else "y"
        expected = np.array([pos[node][-1] for node in nodes]) + np.asarray(samples) / (max(map(abs, samples)) or 1.)
        np.testing.assert_allclose(np.asarray(getattr(bar, axis)[1::3], dtype=float), expected)
        assert all(point is None for point in bar.x[2::3])
        assert list(bar.text[::3]) == [f"Node: {node}<br>Signal: {value:.3g}" for node, value in zip(nodes, samples)]
    finally:
        if gui is not None: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_literal_bar_palette_edits_visibility_and_failed_samples_preserve_truthful_state(dimension):
    """Palette edits affect numeric graph nodes only; bars stay literal across hide/show, presets, load and rejected data."""
    from alg_graphs.color_scales import get_palette
    gui = _preset_gui(dimension, node_signal_vertical_bars=True)
    try:
        def check():
            bar, = _review_owned_layers(gui, "gui_signal")
            assert bar.marker.showscale is False and bar.marker.colorscale is None
            assert bar.marker.colorbar.to_plotly_json() == {} and bar.marker.color == "darkred"
        check()
        gui._tab_signal[0]._widgets["signal_cmap"].value = "hot"
        check()
        assert gui.vis._color_channels["node_color"].palette is get_palette("hot")
        gui.vis.show_signal = False
        assert not _review_owned_layers(gui, "gui_signal")
        gui.vis.show_signal = True
        check()
        figure, snapshot, signal = gui.vis.fig, gui.vis.fig.to_json(), gui.signal
        with pytest.raises(ValueError): gui.show_signal({"right": 1.})
        assert gui.signal is signal and gui.vis.fig is figure and figure.to_json() == snapshot
        saved = json.loads(json.dumps(gui.save_settings()))
        gui.load_settings(saved)
        gui.show_signal(signal)
        check()
    finally: gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_numeric_signal_marker_helper_customization_remains_supported(dimension):
    """The existing numeric marker customization route keeps its palette metadata while literal routes suppress it."""
    from alg_graphs.graphvisualization_gui import _graph_signal
    args = dict(s=[-1., 2.], x=[0., 1.], y=[0., 1.], marker_color=[-1., 2.], colorscale="Viridis")
    if dimension == 3: args["z"] = [0., 1.]
    bar, = _graph_signal(**args)
    assert bar.marker.colorscale is not None
    assert list(bar.marker.color) == [-1., 2.]


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("failure", [False, True])
def test_full_gui_build_resolves_one_style_snapshot_and_recovers(monkeypatch, dimension, failure):
    """GUI geometry never resolves a discarded style snapshot; failed builds publish nothing."""
    nodes = ["left", 17, ("tuple", 0)]
    graph = nx.path_graph(nodes)
    positions = {n: (float(i), float(i % 2), .2 * i)[:dimension] for i, n in enumerate(nodes)}
    gui = GraphVisualizationGUI(graph, pos=positions, force_3d=dimension == 3)
    widths, sizes, colors, publications = [], [], [], []
    def width(edge):
        widths.append(edge)
        return float(len(widths))
    def size(node):
        sizes.append(node)
        return 12.
    original_color = gui.vis._set_edge_color
    def edge_color():
        colors.append(1)
        original_color()
    monkeypatch.setattr(gui.vis, "_set_edge_color", edge_color)
    watcher = gui._pane.param.watch(lambda e: publications.append(1), "object")
    try:
        with param.parameterized.discard_events(gui.vis):
            gui.vis.param.update(edge_width=width, node_size=size)
        previous, geometry = gui.vis.fig, gui.vis.node_x
        if failure:
            original = gui.vis._builder.create_node_traces
            def fail(*args, **kwargs):
                raise RuntimeError("rebuild failure")
            monkeypatch.setattr(gui.vis._builder, "create_node_traces", fail)
            with pytest.raises(RuntimeError, match="rebuild failure"):
                gui.update(rebuild=True)
            assert gui.vis.fig is previous and gui.vis.node_x is geometry
            assert publications == []
            assert widths == list(graph.edges()) and sizes == nodes and colors == [1]
            monkeypatch.setattr(gui.vis._builder, "create_node_traces", original)
            widths.clear(); sizes.clear(); colors.clear()
        gui.update(rebuild=True)
        assert widths == list(graph.edges()) and sizes == nodes and colors == [1]
        assert list(gui.vis._edge_width_cache.values()) == [1., 2.]
        assert publications == [1]
        assert gui.vis._is_3d == (dimension == 3)
    finally:
        gui._pane.param.unwatch(watcher)
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_full_rebuild_resolves_effective_signal_widths_without_base_callback(dimension):
    """An active signal override replaces base width work; hiding it resolves the base once."""
    graph = nx.path_graph(["a", 17, ("tuple", 0)])
    positions = {n: (float(i), 0., .2 * i)[:dimension] for i, n in enumerate(graph)}
    gui = GraphVisualizationGUI(graph, pos=positions, force_3d=dimension == 3,
                                allow_signal=True, edge_signal_enable=True, edge_signal_width=True, signal_target="edge")
    calls = []
    def width(edge):
        calls.append(edge)
        return 2. + len(calls)
    try:
        with param.parameterized.discard_events(gui.vis):
            gui.vis.edge_width = width
        gui.show_signal(dict(zip(graph.edges(), [1., -2.])))
        assert calls == []
        expected = dict(gui.vis._edge_width_cache)
        gui.update(rebuild=True)
        assert calls == [] and gui.vis._edge_width_cache == expected
        gui.tab_signal_vis._widgets["show_signal"].value = False
        assert calls == list(graph.edges())
        assert list(gui.vis._edge_width_cache.values()) == [3., 4.]
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_accessibility_mounts_name_all_widgets_and_release_initializers(dimension):
    """Frontend semantics belong to each mounted GUI and are disposed with its models."""
    from bokeh.document import Document
    graph, pos = _sample_graph()
    if dimension == 3: pos = {n: (*p, .2 * i) for i, (n, p) in enumerate(pos.items())}
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3)
    layout = gui.view()
    root = layout.get_root(Document())
    initializer = layout._accessibility_initializers[root.ref["id"]]
    assert "Load settings" in initializer.labels.values()
    assert {"Show nodes", "Node size"}.issubset(set(initializer.labels.values()))
    assert (gui._height_widget.title, gui._width_widget.title) == ("Height", "Width")
    assert initializer.fields["height"] == [gui._height_widget.id]
    assert initializer.fields["width"] == [gui._width_widget.id]
    assert gui._height_widget.id not in initializer.labels
    assert gui._width_widget.id not in initializer.labels
    gui.close(); gui.close()
    assert initializer.disposed and not layout._accessibility_initializers


def test_settings_upload_error_is_persistent_named_escaped_and_clears_on_recovery():
    """A failed upload announces the offending input without replacing the committed figure."""
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos)
    try:
        figure = gui.vis.fig
        gui._notify_help('<img src=x onerror=alert(1)>', error=True, field="Load settings")
        assert 'role="alert"' in gui._help_message_pane.object
        assert '<img' not in gui._help_message_pane.object and '&lt;img' in gui._help_message_pane.object
        gui._on_settings_upload_change(type("Event", (), {"new": b'{invalid json'})())
        assert gui.vis.fig is figure
        assert gui._help_message_pane.visible
        assert 'data-gv-field="Load settings"' in gui._help_message_pane.object
        assert "Failed to load settings" in gui._help_message_pane.object
        gui._on_settings_upload_change(type("Event", (), {"new": json.dumps(gui.save_settings()).encode()})())
        assert not gui._help_message_pane.visible
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_render_validation_announces_field_and_recovers_without_extra_publication(dimension):
    """A visible validation error complements Python exceptions and atomic display rollback."""
    gui = _review_controls_gui(dimension, graph_signal=False)
    publications = []
    watcher = gui._pane.param.watch(lambda e: publications.append(1), "object")
    try:
        figure = gui.vis.fig
        with pytest.raises(ValueError):
            gui.vis.signal_node_color = 'not-a-color'
        assert gui.vis.fig is figure and publications == []
        assert gui._help_message_pane.visible and 'role="alert"' in gui._help_message_pane.object
        assert 'signal_node_color' in gui._help_message_pane.object
        gui.vis.signal_node_color = 'red'
        assert publications == [1] and not gui._help_message_pane.visible
    finally:
        gui._pane.param.unwatch(watcher)
        gui.close()



def test_gui_close_handles_initializer_models_already_destroyed_by_document():
    """Bokeh can destroy reactive data before session callbacks; close must still release ownership."""
    from bokeh.document import Document
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos)
    layout = gui.view()
    layout.get_root(Document())
    initializers = [*layout._accessibility_initializers.values(), *gui._pane._camera_initializers.values()]
    for initializer in initializers:
        for model, _ in list(initializer._models.values()):
            model.destroy()
    gui.close(); gui.close()
    assert gui.closed and not layout._accessibility_initializers



@pytest.mark.parametrize("dimension", [2, 3])
def test_frontend_validation_finishes_callback_for_notebook_alert_delivery(dimension):
    from bokeh.document import Document
    from panel.io.state import set_curdoc
    gui = _review_controls_gui(dimension, graph_signal=False)
    widget = gui.tab_signal_vis._widgets["signal_node_color"]
    publications = []
    watcher = gui._pane.param.watch(lambda e: publications.append(1), "object")
    try:
        figure = gui.vis.fig
        with set_curdoc(Document()):
            widget._process_events({"value": "'not-a-color'"})
            assert gui.vis.fig is figure and publications == []
            assert gui._help_message_pane.visible
            assert 'role="alert"' in gui._help_message_pane.object
            widget._process_events({"value": "'red'"})
            assert publications == [1] and not gui._help_message_pane.visible
            # A direct API call in the same document must still raise.
            with pytest.raises(ValueError):
                gui.vis.signal_node_color = 'still-not-a-color'
    finally:
        gui._pane.param.unwatch(watcher)
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("kind,field,bad", [("node", "node_opacity", 2.), ("edge", "edge_opacity", -1.)])
def test_base_control_validation_fails_once_without_fallback_publication(dimension, kind, field, bad):
    """Rejected Param values must identify the field, preserve the display, and never retry/render old state."""
    gui = _review_controls_gui(dimension)
    publications = []
    watcher = gui._pane.param.watch(lambda e: publications.append(1), "object")
    try:
        figure, value = gui.vis.fig, getattr(gui.vis, field)
        setter = getattr(gui, f"_set_{kind}_vis_attr")
        with pytest.raises(ValueError):
            setter(field, bad)
        assert gui.vis.fig is figure and getattr(gui.vis, field) == value
        assert publications == [] and not gui._gui_pending
        assert gui._help_message_pane.visible and field in gui._help_message_pane.object
        setter(field, .45)
        assert getattr(gui.vis, field) == .45 and publications == [1]
        assert not gui._help_message_pane.visible
    finally:
        gui._pane.param.unwatch(watcher)
        gui.close()


@pytest.mark.parametrize("kind,field", [("node", "node_opacity"), ("edge", "edge_opacity")])
def test_unexpected_base_assignment_failure_is_not_retried_or_replaced_with_a_render(kind, field, monkeypatch):
    """Programming/callback failures must propagate once instead of a broad recovery render hiding them."""
    gui = _review_controls_gui(2)
    original = type(gui.vis).__setattr__
    calls = []
    def fail(instance, name, value):
        if instance is gui.vis and name == field:
            calls.append(name)
            raise RuntimeError("assignment failed")
        return original(instance, name, value)
    try:
        monkeypatch.setattr(type(gui.vis), "__setattr__", fail)
        with pytest.raises(RuntimeError, match="assignment failed"):
            getattr(gui, f"_set_{kind}_vis_attr")(field, .4)
        assert calls == [field]
    finally:
        monkeypatch.undo()
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_signal_helper_imports_preserve_graph_order_signed_geometry_and_legacy_path(dimension):
    """Extracting GUI bars preserves existing import paths, independent stems and literal scale semantics."""
    from alg_graphs import gui_signals
    from alg_graphs.graphvisualization_gui import graph_signal
    nodes = ['left', 17, ('tuple', 0)]
    graph = nx.path_graph(nodes)
    positions = {node: (float(i), 0., .2 * i)[:dimension] for i, node in enumerate(nodes)}
    assert graph_signal is gui_signals.graph_signal
    bars, = graph_signal(graph, positions, dict(zip(nodes, [-2., 0., 3.])))
    coordinates = getattr(bars, 'z' if dimension == 3 else 'y')
    for i, node in enumerate(nodes):
        base = positions[node][-1]
        assert coordinates[3*i:3*i+2] == pytest.approx((base, base + [-2., 0., 3.][i]/3.))
        assert coordinates[3*i+2] is None
    assert bars.marker.showscale is False

@pytest.mark.parametrize('dimension', [2, 3])
@pytest.mark.parametrize('domain', ['node', 'edge'])
@pytest.mark.parametrize('constructor_signal', [False, True])
def test_allow_signal_is_history_independent_gate(dimension, domain, constructor_signal):
    """Disabled GUI payloads never leak through rebuilds and toggles retain data/base styles."""
    graph = nx.path_graph(['first', 17, 'last'])
    pos = {n: (float(i), .2, .3)[:dimension] for i, n in enumerate(graph)}
    entities = list(graph) if domain == 'node' else list(graph.edges())
    payload = dict(zip(entities, range(1, len(entities) + 1)))
    gui = GraphVisualizationGUI(graph, pos=pos, force_3d=dimension == 3,
        signal=payload if constructor_signal else None, signal_target=domain,
        edge_signal_enable=True, edge_signal_width=True, node_signal_height=True,
        node_signal_vertical_bars=True)
    try:
        if not constructor_signal:
            gui.show_signal(payload)
        gui.update(rebuild=True)
        assert gui.vis._presentation_overrides == {}
        assert not _review_owned_layers(gui, 'gui_signal')
        gui.allow_signal = True
        assert gui.vis._presentation_overrides
        gui.allow_signal = False
        assert gui.vis._presentation_overrides == {}
        assert gui.signal == payload
        assert not _review_owned_layers(gui, 'gui_signal')
        saved = gui.save_settings()
        gui.load_settings(saved)
        gui.show_signal(payload)
        gui.update(rebuild=True)
        assert gui.vis._presentation_overrides == {}
        gui.allow_signal = True
        assert gui.vis._presentation_overrides
        gui.vis.set_signal([1., 2., 3.])
        gui.allow_signal = False
        assert _review_owned_layers(gui, 'signal_nodes')
    finally:
        gui.close()

@pytest.mark.parametrize('initial', [False, True])
@pytest.mark.parametrize('invalid_positions', [False, True])
def test_viewer_preserves_panel_global_throttling(initial, invalid_positions):
    """Independent widgets and overlapping/failed viewer lifetimes preserve application policy."""
    previous = pn.config.throttled
    viewers = []
    try:
        pn.config.throttled = initial
        unrelated = pn.widgets.FloatSlider(start=0,end=10,value=1)
        graph = nx.path_graph(2)
        pos = {0:(0.,0.),1:(1.,0.)}
        viewers.append(GraphVisualizationGUI(graph,pos=pos))
        if invalid_positions:
            with pytest.raises(ValueError):
                GraphVisualizationGUI(graph,pos={0:(float('nan'),0.),1:(1.,0.)})
        else:
            viewers.append(GraphVisualizationGUI(graph,pos=pos))
        assert pn.config.throttled is initial
        viewers[0].close()
        assert pn.config.throttled is initial
        # Panel's processing must still follow the host application's policy.
        changed = unrelated._process_property_change({'value':7.})
        assert ('value' in changed) is (not initial)
        unrelated.value = 4.
        assert unrelated.value == 4.
    finally:
        for gui in viewers: gui.close()
        pn.config.throttled = previous


def test_camera_widget_frontend_release_and_python_assignment(monkeypatch):
    """Frontend rounding echoes are ignored; release and explicit Python edits still apply."""
    gui = _preset_gui(3)
    try:
        calls = []
        def changed(e):
            calls.append(e.new)
            with param.parameterized.discard_events(gui): gui.camera_r = e.new
        monkeypatch.setattr(gui, '_on_camera_r_change', changed)
        monkeypatch.setattr(gui, '_on_camera_r_drag', lambda e: None)
        monkeypatch.setattr(gui, '_handling_frontend_input', lambda: True)
        from types import SimpleNamespace
        gui._on_camera_widget_change(SimpleNamespace(obj=gui._camera_r_widget,name='value',new=2.1))
        assert calls == []
        gui._on_camera_widget_change(SimpleNamespace(obj=gui._camera_r_widget,name='value_throttled',new=2.1))
        assert calls == []
        monkeypatch.setattr(gui, '_handling_frontend_input', lambda: False)
        gui._camera_r_widget.value = 3.2
        assert calls == [3.2]
        monkeypatch.setattr(gui, '_handling_frontend_input', lambda: True)
        with param.edit_constant(gui._camera_r_widget):
            gui._camera_r_widget.param.update(value=4.2, value_throttled=4.2)
        assert calls == [3.2]
    finally: gui.close()

@pytest.mark.parametrize('attribute,bad', [('node_cmap','missing-palette'),('node_clim',(2.,1.)),('node_color_center',float('inf'))])
def test_color_validation_preserves_originating_field(attribute,bad):
    """Palette and domain errors identify their source control instead of the color payload."""
    graph = nx.path_graph(3)
    gui = GraphVisualizationGUI(graph,pos={i:(float(i),0.) for i in graph})
    try:
        gui.vis.node_color = np.array([0.,1.,2.])
        gui.update(rebuild=True)
        setattr(gui.vis,attribute,bad)
        with pytest.raises(ValueError) as caught:
            gui.update(rebuild=True)
        assert getattr(caught.value,'field',None) == attribute
        assert f'data-gv-field="{attribute}"' in gui._help_message_pane.object
    finally: gui.close()


def test_accessibility_fields_use_actual_owned_model_ids():
    """Aliased labels, font subfields and uploader map by identity and stay isolated per viewer."""
    from bokeh.document import Document
    from alg_graphs.accessibility import _field_model_ids
    first, second = _preset_gui(2), _preset_gui(3)
    try:
        mappings=[]
        for gui in (first,second):
            root=gui.view().get_root(Document())
            fields=_field_model_ids(gui,root.ref['id'])
            assert fields['node_opacity'] == [gui._node_opacity_widget._models[root.ref['id']][0].id]
            assert fields['node_line_width'] == [gui._node_line_width_widget._models[root.ref['id']][0].id]
            assert fields['Load settings'] == [gui._settings_load_widget._models[root.ref['id']][0].id]
            for field, attr in {'node_color':'_node_color_widget', 'edge_color':'_edge_color_widget',
                                'node_textfont.color':'_node_textfont_color_widget'}.items():
                picker_id=getattr(gui,attr)._models[root.ref['id']][0].id
                entry_id=gui._color_text_widgets[field]._models[root.ref['id']][0].id
                assert set(fields[field])=={picker_id,entry_id}
                assert gui.view()._accessibility_service.color_entries[picker_id]==entry_id
            assert len(fields['node_textfont']) == 4
            assert gui._color_text_widgets['node_textfont.color']._models[root.ref['id']][0].id in fields['node_textfont.color']
            assert fields['node_textfont.size'] == [gui._node_textfont_size_widget._models[root.ref['id']][0].id]
            mappings.append({identity for values in fields.values() for identity in values})
        assert mappings[0].isdisjoint(mappings[1])
    finally:
        first.close(); second.close()


def test_font_validation_preserves_subfield_origin():
    """Renderer errors from an immediate font edit identify its specific owned input."""
    gui=_preset_gui(2)
    try:
        committed=gui.vis.fig.to_json()
        with pytest.raises(ValueError):
            gui._update_node_textfont(color='not-a-color')
        assert 'data-gv-field="node_textfont.color"' in gui._help_message_pane.object
        assert gui.vis.fig.to_json()==committed
        gui._update_node_textfont(color='red')
        assert 'data-gv-error' not in gui._help_message_pane.object
    finally: gui.close()

@pytest.mark.parametrize('dimension',[2,3])
def test_widget_labels_and_settings_sync_are_warning_free_and_stable(dimension):
    """Current labels avoid deprecated APIs while minimum-Panel widgets and mounted identities survive sync."""
    import warnings
    from bokeh.document import Document
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always',PendingDeprecationWarning)
        gui=_preset_gui(dimension)
        doc=Document()
        root=None
        try:
            root=gui.view().get_root(doc)
            doc.add_root(root)
            widgets=tuple(gui.controls.select(pn.widgets.Widget))
            identities={id(w):w._models[root.ref['id']][0].id for w in widgets if root.ref['id'] in w._models}
            settings=gui.save_settings()
            gui._mark_saved_state()
            assert gui._save_btn.name=='SAVED'
            gui._reset_save_feedback()
            gui._on_force3d_button();gui._on_force3d_button()
            gui.load_settings(settings)
            assert {id(w) for w in gui.controls.select(pn.widgets.Widget)}=={id(w) for w in widgets}
            assert identities=={id(w):w._models[root.ref['id']][0].id for w in widgets if root.ref['id'] in w._models}
        finally:
            gui.close()
            if root is not None: doc.remove_root(root)
    assert not [w for w in seen if 'Widget.name is deprecated' in str(w.message)]


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("layer", ["node", "edge"])
def test_custom_palette_reselection_and_bounded_load_history(dimension, layer):
    """R18: typed palettes survive actual selectors without retaining load history."""
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos={n: (*p, .2)[:dimension] for n,p in pos.items()}, force_3d=dimension == 3)
    try:
        settings = gui.save_settings()
        settings['vis'][layer + '_color'] = list(range(len(graph) if layer == 'node' else graph.number_of_edges()))
        widget = getattr(gui, '_' + layer + '_cmap_widget')
        baseline = len(widget.options)
        for i in range(12):
            palette = [[0., 'black'], [.5, f'rgb({i},20,30)'], [1., 'white']]
            settings['vis'][layer + '_cmap'] = palette
            gui.load_settings(settings)
            custom = widget.value
            assert custom == palette
            widget.value = 'hot'
            widget.value = custom
            assert getattr(gui.vis, layer + '_cmap') == palette
            assert len(widget.options) <= baseline + 1
    finally:
        gui.close()


@pytest.mark.parametrize('history', ['prior_snapshot', 'rejected_late_event'])
def test_save_camera_uses_accepted_command_not_raw_transport(history):
    """R19: rejected or older pane events cannot override the accepted SAVE pose."""
    gui = _owned_gui(3)
    old = gui._normalize_camera({'eye': {'x': 1.8, 'y': 0., 'z': 0.}})
    try:
        gui._pane.relayout_data = {'scene.camera': old}
        gui.camera_r = 4.
        expected = gui._normalize_camera(gui.camera_params)
        if history == 'rejected_late_event':
            gui._pane.relayout_data = {'scene.camera': dict(old, eye={'x': 1.7, 'y': 0., 'z': 0.})}
        assert gui.camera_params == expected
        gui._on_save_button()
        assert gui._saved_camera_params == expected
        gui.camera_r = 5.
        gui._on_restore_button()
        assert gui.camera_params == expected
        gui._ignore_foreign_camera_relayout_until = gui._ignore_relayout_until = 0.
        old = dict(old, eye={'x': 1.6, 'y': 0., 'z': 0.})
        gui._pane.relayout_data = {'scene.camera': old}
        gui._on_save_button()
        assert gui._saved_camera_params == old
    finally:
        gui.close()


def test_public_camera_param_actions_match_buttons_and_dispose(monkeypatch):
    """R21: public Events and buttons execute the same command exactly once."""
    gui = _owned_gui(3)
    calls = []
    monkeypatch.setattr(gui, '_mark_saved_state', lambda: calls.append('save'))
    try:
        gui.camera_r = 3.
        gui.param.trigger('SAVE')
        assert gui._camera_to_rae(gui._saved_camera_params)[0] == pytest.approx(3.)
        assert calls == ['save']
        gui.camera_r = 4.
        gui.param.trigger('RESTORE')
        assert gui.camera_r == pytest.approx(3.)
        assert calls == ['save', 'save']
        gui.camera_r = 5.
        gui._save_btn.clicks += 1
        assert calls == ['save', 'save', 'save']
        gui.camera_r = 4.
        gui._restore_btn.clicks += 1
        assert gui.camera_r == pytest.approx(5.)
    finally:
        gui.close()
    gui.param.trigger('SAVE', 'RESTORE')
    assert calls == ['save', 'save', 'save', 'save']


@pytest.mark.parametrize('dimension', [2,3])
def test_accessibility_initializer_is_owned_across_public_row_mutations(dimension):
    """R22: Panel composition cannot drop the service or retain removed mounts."""
    from bokeh.document import Document
    gui = _owned_gui(dimension)
    row = gui.view()
    root = row.get_root(Document())
    initializer = row._accessibility_initializers[root.id]
    try:
        assert initializer in row.objects
        extra = pn.pane.Markdown('Application legend')
        row.append(extra)
        assert initializer._models[root.id][0] in root.references()
        row[-1] = pn.pane.Markdown('Replacement legend')
        assert initializer._models[root.id][0] in root.references()
        row.pop(-1)
        assert initializer._models[root.id][0] in root.references()
        second = row.get_root(Document())
        assert len(row._accessibility_initializers) == 2
        row._cleanup(root)
        assert not gui.closed and not initializer.disposed
        assert second.id in row._accessibility_initializers
        assert 'node_size' in row._accessibility_initializers[second.id].fields
    finally:
        gui.close()
    assert initializer.disposed and not row._accessibility_initializers


@pytest.mark.parametrize('dimension', [2,3])
@pytest.mark.parametrize('field,value', [('color','bad-color'), ('size',-3), ('family',{})])
@pytest.mark.parametrize('history', ['public', 'nested'])
def test_deferred_font_validation_retains_structured_field(dimension, field, value, history):
    """R24: rendering errors retain provenance after public/nested transaction scopes."""
    gui = _owned_gui(dimension)
    before = gui.vis.fig.to_json()
    try:
        with pytest.raises(ValueError) as captured:
            with gui.transaction():
                if history == 'nested':
                    with gui.transaction():
                        gui.vis.node_textfont = {field:value}
                        gui.update(nodes=True, edges=False, arrows=False, signal=False)
                else:
                    gui.vis.node_textfont = {field:value}
                    gui.update(nodes=True, edges=False, arrows=False, signal=False)
        assert getattr(captured.value, 'field', None) == 'node_textfont.' + field
        assert f'data-gv-field="node_textfont.{field}"' in gui._help_message_pane.object
        assert gui.vis.fig.to_json() == before
        gui.vis.node_textfont = {'color':'black', 'size':14, 'family':'Arial'}
        gui.update(nodes=True, edges=False, arrows=False, signal=False)
        assert not gui._help_message_pane.visible
    finally:
        gui.close()


@pytest.mark.parametrize('dimension', [2,3])
def test_batched_font_helper_and_multiple_invalid_properties_recover(dimension):
    """R24: helper scopes and multiple failures use render-time identities, then clear."""
    gui = _owned_gui(dimension)
    try:
        with pytest.raises(ValueError) as captured:
            with gui.transaction():
                gui._update_node_textfont(color='bad-color')
        assert captured.value.field == 'node_textfont.color'
        with pytest.raises(ValueError) as captured:
            with gui.transaction():
                gui.vis.node_textfont = {'color':'bad-color', 'size':-3}
                gui.update()
        assert captured.value.field in {'node_textfont.color', 'node_textfont.size'}
        gui.vis.node_textfont = {'color':'black', 'size':14}
        gui.update()
        assert not gui._help_message_pane.visible
    finally:
        gui.close()


@pytest.mark.parametrize('initial', [False, True])
@pytest.mark.parametrize('failed', [False, True])
def test_notification_policy_belongs_to_host_across_viewer_lifetimes(initial, failed, monkeypatch):
    """R25: construction, failure and overlapping closes cannot own host policy."""
    previous = pn.config.notifications
    viewers = []
    try:
        pn.config.notifications = initial
        if failed:
            def fail(*args, **kwargs):
                raise RuntimeError('construction failure')
            with monkeypatch.context() as patch:
                patch.setattr(GraphVisualizationGUI, '_build_figure', fail)
                with pytest.raises(RuntimeError, match='construction failure'):
                    _owned_gui()
        else:
            viewers.extend([_owned_gui(), _owned_gui(3)])
        assert pn.config.notifications is initial
        if viewers:
            viewers[0]._notify_help('Invalid host-policy probe', error=True, field='node_size')
            assert viewers[0]._help_message_pane.visible
            pn.config.notifications = not initial
            viewers[0].close()
            assert pn.config.notifications is (not initial)
            viewers[1]._node_size_widget.value = 24
            viewers[1].close()
            assert pn.config.notifications is (not initial)
    finally:
        for gui in viewers:
            gui.close()
        pn.config.notifications = previous


@pytest.mark.parametrize('history', ['current', 'old_revision', 'replay'])
def test_camera_interaction_provenance_distinguishes_new_drag_from_stale_event(history):
    """R26: a current view interaction bypasses time guards; old/replayed intents do not."""
    from bokeh.document import Document
    gui = _owned_gui(3)
    root = gui.view().get_root(Document())
    model = gui._pane._plot_models[root.id][0]
    try:
        gui.camera_r = 4.
        command = gui._normalize_camera(gui.camera_params)
        camera = gui._normalize_camera({'eye':{'x':-2.,'y':1.,'z':1.}})
        revision = f'gui-camera-{gui._gui_camera_revision}'
        def payload(sequence=1, revision=revision):
            return {'scene.camera':camera, '_alg_graphs_camera':{'source':model.id, 'revision':revision, 'sequence':sequence}}
        if history == 'old_revision':
            gui._ignore_foreign_camera_relayout_until = 0.
            gui._pane.relayout_data = payload(revision='gui-camera-0')
            assert gui.camera_params == command
        else:
            gui._pane.relayout_data = payload()
            assert gui.camera_params == camera
            gui.param.trigger('SAVE')
            assert gui._saved_camera_params == camera
            if history == 'replay':
                stale=payload();stale['scene.camera']=command
                gui._pane.relayout_data=stale
                assert gui.camera_params == camera
    finally:
        gui.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_public_styles_sync_controls_and_next_edit_without_extra_publication(dimension):
    """R29: canonical renderer edits synchronize controls before the next user edit."""
    gui=_owned_gui(dimension);publications=[]
    watch=gui._pane.param.watch(lambda e:publications.append(1),'object')
    try:
        with gui.transaction():
            gui.vis.node_size=24.
            gui.vis.edge_width=4.
            gui.vis.node_textfont={'color':'red','size':24.,'family':'Verdana'}
            gui.update(nodes=True,edges=True,arrows=False,signal=False)
        assert gui._node_size_widget.value==24.
        assert gui._edge_width_widget.value==4.
        assert gui._node_textfont_size_widget.value==24.
        assert gui._node_textfont_family_select_widget.value=='Verdana'
        assert len(publications)==1
        gui._node_size_widget.value += 1.
        assert gui.vis.node_size==25. and len(publications)==2
        values=np.array([1.,2.,3.])
        gui.vis.node_size=values
        gui.update(nodes=True,edges=False,arrows=False,signal=False)
        assert gui._node_size_widget.value is None
        assert 'Multiple' in gui._node_size_widget.placeholder
        assert gui.vis.node_size is values
        gui._node_size_widget.value=26.
        assert gui.vis.node_size==26.
    finally:
        gui._pane.param.unwatch(watch)
        gui.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_data_driven_style_projection_preserves_sources_and_explicit_uniform_actions(dimension):
    """R29: projection does not sample callables or overwrite vector font/color sources."""
    gui=_owned_gui(dimension);calls=[]
    def size(node):calls.append(node);return 12.+len(calls)
    try:
        sizes=[12.,14.,16.];families=['Arial','Verdana','Arial']
        gui.vis.node_size=size
        gui.vis.node_color=np.array([0.,1.,2.])
        gui.vis.node_textfont={'color':['red','green','blue'],'size':sizes,'family':families}
        calls.clear()
        gui.update(nodes=True,edges=False,arrows=False,signal=False)
        assert calls==gui.vis.node_list
        assert gui.vis.node_size is size and gui._node_size_widget.value is None
        assert gui._node_color_widget.disabled
        assert gui._node_textfont_size_widget.value is None
        assert gui._node_textfont_family_select_widget.value is None
        gui._uniform_color_buttons['node_textfont.color'].clicks += 1
        assert isinstance(gui.vis.node_textfont['color'],str)
        assert gui.vis.node_textfont['size']==sizes and gui.vis.node_textfont['family']==families
        gui._uniform_color_buttons['node_color'].clicks += 1
        assert isinstance(gui.vis.node_color,str) and not gui._node_color_widget.disabled
    finally:gui.close()


def test_mixed_numeric_control_model_uses_null_not_nan():
    """R29: formatted numeric models must expose a real blank placeholder."""
    from bokeh.document import Document
    gui=_owned_gui();root=gui.view().get_root(Document())
    try:
        gui.vis.node_size=np.array([1.,2.,3.])
        gui.update(nodes=True,edges=False,arrows=False,signal=False)
        model=gui._node_size_widget._models[root.id][0]
        assert model.value is None
        assert model.placeholder.startswith('Multiple values')
    finally:gui.close()


@pytest.mark.parametrize('array',[False,True])
def test_wider_numpy_settings_convert_to_native_json_and_roundtrip(array,tmp_path):
    """R30: finite longdouble scalars/arrays use shared dict/file conversions."""
    gui=_owned_gui();other=None
    try:
        gui.vis.node_clim=(np.longdouble('1.5'),np.longdouble('2.5'))
        if array:gui.vis.node_size=np.array([12.,14.,16.],dtype=np.longdouble)
        payload=gui.save_settings()
        assert payload['vis']['node_clim']==[1.5,2.5]
        json.dumps(payload,allow_nan=False)
        destination=tmp_path/'wide.json'
        gui.save_settings(destination)
        other=_owned_gui();other.load_settings(destination)
        assert other.vis.node_clim==(1.5,2.5)
        if array:np.testing.assert_array_equal(other.vis.node_size,[12.,14.,16.])
    finally:
        gui.close()
        if other is not None:other.close()


@pytest.mark.parametrize('value',[np.clongdouble(1+2j),np.datetime64('2026-12-16'),np.void(b'abc')])
def test_unsupported_numpy_settings_have_fielded_value_errors(value):
    """R30: unsupported NumPy types reject clearly instead of recursive scalar peeling."""
    gui=_owned_gui()
    try:
        gui.vis.node_textfont={'color':value}
        with pytest.raises(ValueError,match='settings.vis.node_textfont'):
            gui.save_settings()
    finally:gui.close()


@pytest.mark.parametrize('value',[np.longdouble('inf'),np.longdouble('nan')])
def test_nonfinite_numpy_settings_fail_before_opening_file(value,tmp_path):
    """R30: numeric conversion failure preserves existing destinations and names the field."""
    gui=_owned_gui();destination=tmp_path/'settings.json';destination.write_text('keep',encoding='utf-8')
    try:
        gui.vis.node_textfont={'size':value}
        with pytest.raises(ValueError,match='settings.vis.node_textfont'):
            gui.save_settings(destination)
        assert destination.read_text(encoding='utf-8')=='keep'
    finally:gui.close()


@pytest.mark.parametrize('radius',[1e200,1e-200])
def test_finite_camera_norms_preserve_large_and_tiny_radius_through_settings(radius):
    """R32: camera norm conversion must neither overflow nor silently underflow."""
    gui=_owned_gui(3);other=None
    try:
        gui.camera_r=radius
        gui.param.trigger('SAVE')
        assert gui._camera_to_rae(gui._saved_camera_params)[0]==pytest.approx(radius,rel=1e-14,abs=0.)
        payload=gui.save_settings()
        other=_owned_gui(3);other.load_settings(payload)
        assert other.camera_r==pytest.approx(radius,rel=1e-14,abs=0.)
        gui.camera_r=3.;gui.param.trigger('RESTORE')
        assert gui.camera_r==pytest.approx(radius,rel=1e-14,abs=0.)
    finally:
        gui.close()
        if other is not None:other.close()


def test_unrepresentable_camera_norm_rejects_before_adoption_and_recovers():
    """R32: invalid native norms cannot replace accepted orientation or figure."""
    gui=_owned_gui(3);camera=gui._normalize_camera(gui.camera_params);before=gui.vis.fig.to_json()
    try:
        payload={'gui':{'camera_params':{'eye':{'x':1.7e308,'y':1.7e308,'z':1.7e308}}}}
        with pytest.raises(ValueError,match='finite'):
            gui.load_settings(payload)
        assert gui.camera_params==camera and gui.vis.fig.to_json()==before
        gui.load_settings({'gui':{'camera_params':{'eye':{'x':2.,'y':1.,'z':1.}}}})
        assert gui.camera_r==pytest.approx(np.sqrt(6.))
    finally:gui.close()


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('mode',['numeric','categorical'])
def test_uniform_edge_action_commits_mode_color_and_arrows_once(dimension,mode,monkeypatch):
    """R33: replace data colors uniformly without interpreting the picker as data."""
    gui=_owned_gui(dimension)
    try:
        gui.vis.show_arrows=True
        source=np.arange(len(gui.vis.edge_list),dtype=float) if mode=='numeric' else ['A','B','A']
        gui.vis.edge_color_mode=mode;gui.vis.edge_color=source;gui.update()
        history={k:dict(v) for k,v in gui.vis._category_indices.items()}
        calls=_observe_gui_updates(gui,monkeypatch)
        gui._uniform_color_buttons['edge_color'].clicks+=1
        assert gui.vis.edge_color_mode=='auto' and not gui._edge_color_widget.disabled
        assert not gui._uniform_color_buttons['edge_color'].visible
        assert len(calls['object'])==1 and gui.vis._category_indices==history
        for selected,expected in [('#a9a9a9','rgb(169,169,169)'),('#ff0000','rgb(255,0,0)')]:
            if selected!='#a9a9a9':gui._edge_color_widget.value=selected
            lines=[t for t in gui.vis.fig.data if gui.vis._owns_trace(t,'edges') and t.mode=='lines']
            assert lines and all(t.line.color==expected for t in lines)
            if dimension==2:
                assert gui.vis.fig.layout.annotations and all(a.arrowcolor==expected for a in gui.vis.fig.layout.annotations)
            else:
                cones=[t for t in gui.vis.fig.data if t.type=='cone']
                assert cones and all(t.colorscale[0][1]==expected for t in cones)
        assert len(calls['object'])==2
        payload=gui.save_settings();gui.load_settings(payload)
        assert gui.vis.edge_color_mode=='auto' and gui._edge_color_widget.value=='#ff0000'
    finally:gui.close()


def test_camera_sequence_ledgers_remain_owned_across_independent_mount_cleanup():
    """R34: each live model owns its sequence; detached models cannot replay into survivors."""
    from bokeh.document import Document
    gui=_owned_gui(3);layout=gui.view();roots=[layout.get_root(Document()) for _ in range(2)]
    a,b=[gui._pane._plot_models[root.id][0].id for root in roots]
    try:
        cam=gui._normalize_camera({'eye':{'x':-2.,'y':1.,'z':1.}})
        def send(source,sequence,camera):
            gui._pane.relayout_data={'scene.camera':camera,'_alg_graphs_camera':{'source':source,'sequence':sequence,'revision':f'gui-camera-{gui._gui_camera_revision}'}}
        send(a,5,cam);assert gui.camera_params==cam
        layout._cleanup(roots[0]);assert not gui.closed
        other=gui._normalize_camera({'eye':{'x':1.,'y':-2.,'z':1.}})
        send(b,1,other);assert gui.camera_params==other and gui._camera_interactions=={b:1}
        send(a,6,cam);assert gui.camera_params==other
        send(b,1,cam);assert gui.camera_params==other
    finally:gui.close()


def test_identical_settled_camera_acknowledgement_preserves_save_feedback():
    """R34: a later sequence with the identical accepted camera is not a new edit."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import get_widget_label
    gui=_owned_gui(3);root=gui.view().get_root(Document())
    model=gui._pane._plot_models[root.id][0]
    try:
        cam=gui._normalize_camera(gui.camera_params)
        gui.param.trigger('SAVE')
        gui._pane.relayout_data={'scene.camera':cam,'_alg_graphs_camera':{'source':model.id,'sequence':1,'revision':f'gui-camera-{gui._gui_camera_revision}'}}
        assert get_widget_label(gui._save_btn)=='SAVED'
        changed=gui._normalize_camera({'eye':{'x':-2.,'y':1.,'z':1.}})
        gui._pane.relayout_data={'scene.camera':changed,'_alg_graphs_camera':{'source':model.id,'sequence':2,'revision':f'gui-camera-{gui._gui_camera_revision}'}}
        assert get_widget_label(gui._save_btn)=='SAVE'
    finally:gui.close()


@pytest.mark.parametrize('target',['renderer','gui','other_widget'])
@pytest.mark.parametrize('nested',[False,True])
def test_projection_observers_keep_semantic_update_routes(target,nested,monkeypatch):
    """R35: suppress projected feedback only; observers retain automatic update ownership."""
    from contextlib import nullcontext
    gui=_owned_gui();widget=gui._node_size_widget
    try:
        if target=='renderer':gui.vis.dense_graph_mode=True
        calls=_observe_gui_updates(gui,monkeypatch)
        seen=[]
        def changed(event):
            seen.append(event.new)
            if event.new!=21.:return
            with gui.transaction() if nested else nullcontext():
                if target=='renderer':gui.vis.dense_graph_node_size=4.
                elif target=='gui':gui.force_3d=True
                else:gui._edge_width_widget.value=9.
        watcher=widget.param.watch(changed,'value')
        with gui.transaction():
            gui.vis.node_size=21.;gui.update()
        node=next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t,'nodes'))
        if target=='renderer':np.testing.assert_array_equal(node.marker.size,[4.,4.,4.])
        elif target=='gui':assert node.type=='scatter3d' and all(len(p)==3 for p in gui.pos.values())
        else:
            assert gui.vis.edge_width==gui._edge_width_widget.value==9.
            assert all(t.line.width==9. for t in gui.vis.fig.data if gui.vis._owns_trace(t,'edges') and t.mode=='lines')
        assert seen==[21.] and len(calls['object'])==2 and not gui._gui_pending
        assert getattr(gui,'_projecting_widget',None) is None
    finally:
        if 'watcher' in locals():widget.param.unwatch(watcher)
        gui.close()


def test_projection_observer_can_close_without_republishing_or_retaining_sources():
    """R35: closing from an external observer leaves no projection or owned callback active."""
    gui=_owned_gui();widget=gui._node_size_widget
    watcher=widget.param.watch(lambda e:gui.close(),'value')
    try:
        gui.vis.node_size=21.;gui.update()
        assert gui.closed and not gui._gui_pending and not gui._subscriptions._disconnectors
        assert getattr(gui,'_projecting_widget',None) is None
        assert gui._suppress_widget_callbacks
    finally:widget.param.unwatch(watcher);gui.close()


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('field',['node','edge','text'])
@pytest.mark.parametrize('source,rgb,opaque',[
    ('hsl(120,100%,50%)','#00ff00',True),('rgb(100%,0%,0%)','#ff0000',True),
    ('rgba(255,0,0,0.5)','#ff0000',False),('rgba(0,0,0,0)','#000000',False)])
def test_literal_css_projection_preserves_sources_and_represents_opacity(dimension,field,source,rgb,opaque):
    """R36: only opaque scalar literals are editable; explicit replacement preserves RGB."""
    gui=_owned_gui(dimension)
    try:
        name={'node':'node_color','edge':'edge_color','text':'node_textfont.color'}[field]
        if field=='text':gui.vis.node_textfont={'color':source,'size':14}
        else:setattr(gui.vis,name,source)
        gui.update()
        widget=getattr(gui,{'node':'_node_color_widget','edge':'_edge_color_widget','text':'_node_textfont_color_widget'}[field])
        assert widget.value==rgb and widget.disabled is (not opaque)
        assert gui._uniform_color_buttons[name].visible is (not opaque)
        assert (gui.vis.node_textfont['color'] if field=='text' else getattr(gui.vis,name))==source
        if not opaque:
            gui._uniform_color_buttons[name].clicks+=1
            assert not widget.disabled and not gui._uniform_color_buttons[name].visible
            assert (gui.vis.node_textfont['color'] if field=='text' else getattr(gui.vis,name))==rgb
        widget.value='#0000ff'
        assert (gui.vis.node_textfont['color'] if field=='text' else getattr(gui.vis,name))=='#0000ff'
    finally:gui.close()


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('layer',['node','edge'])
def test_scalar_categories_never_masquerade_as_editable_literal_colors(dimension,layer):
    """R36: a category that happens to be a CSS name still requires explicit replacement."""
    gui=_owned_gui(dimension)
    try:
        setattr(gui.vis,layer+'_color_mode','categorical');setattr(gui.vis,layer+'_color','red');gui.update()
        widget=getattr(gui,'_'+layer+'_color_widget')
        assert widget.disabled and gui._uniform_color_buttons[layer+'_color'].visible
        gui._uniform_color_buttons[layer+'_color'].clicks+=1
        assert getattr(gui.vis,layer+'_color_mode')=='auto' and not widget.disabled
    finally:gui.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_extreme_finite_edge_signal_widths_and_failed_scale_recovery(dimension):
    """R37: finite signal extremes map to bounded widths and invalid scales retain display."""
    gui=_owned_gui(dimension)
    try:
        gui.param.update(allow_signal=True,edge_signal_enable=True,edge_signal_width=True,signal_target='edge')
        gui.show_signal(dict(zip(gui.vis.edge_list,[-1e308,0.,1e308])))
        widths=sorted(t.line.width for t in gui.vis.fig.data if gui.vis._owns_trace(t,'edges') and t.mode=='lines')
        assert widths==pytest.approx([.5,3.25,6.])
        before=gui.vis.fig.to_json()
        with pytest.raises(ValueError,match='finite'):
            gui.edge_signal_width_scale=1e308
        assert gui.vis.fig.to_json()==before
        gui.edge_signal_width_scale=2.
        widths=sorted(t.line.width for t in gui.vis.fig.data if gui.vis._owns_trace(t,'edges') and t.mode=='lines')
        assert widths==pytest.approx([.5,6.25,12.])
    finally:gui.close()


@pytest.mark.parametrize('history',['repeat','rapid','stale','replay','foreign','disabled'])
def test_owned_slider_release_identity_and_external_presentation_epoch(history):
    """Q1: release identity is distinct from numeric echoes and command presentation changes."""
    from bokeh.document import Document
    gui=_owned_gui(3);root=gui.view().get_root(Document())
    initializer=gui._camera_slider_commits._initializers[root.id]
    source=gui._camera_r_widget._models[root.id][0].id
    try:
        gui.camera_r=2.;gui.param.trigger('SAVE')
        epoch=gui._camera_slider_epoch
        def send(sequence,value,revision=None,source_id=source):
            initializer.commit={'source':source_id,'sequence':sequence,'revision':gui._camera_slider_epoch if revision is None else revision,'value':value}
        send(1,2.1);assert gui.camera_r==2.1 and gui._camera_r_widget.value==2.1
        if history=='rapid':
            send(2,2.2,epoch);send(3,2.3,epoch);assert gui.camera_r==2.3
        elif history=='repeat':
            gui.param.trigger('RESTORE');assert gui.camera_r==pytest.approx(2.)
            send(2,2.1);assert gui.camera_r==2.1
        elif history=='stale':
            gui.param.trigger('RESTORE');send(2,3.,epoch);assert gui.camera_r==pytest.approx(2.)
        elif history=='replay':send(1,3.);assert gui.camera_r==2.1
        elif history=='foreign':send(2,3.,source_id='foreign');assert gui.camera_r==2.1
        else:
            gui._camera_r_widget.disabled=True;send(2,3.);assert gui.camera_r==2.1
    finally:gui.close()


def test_slider_commit_service_releases_each_mount_without_changing_widget_identity():
    """Q1: native widgets stay reusable and each root owns/detaches its commit subscription."""
    from bokeh.document import Document
    gui=_owned_gui(3);layout=gui.view();roots=[layout.get_root(Document()) for _ in range(2)]
    service=gui._camera_slider_commits
    first,second=[service._initializers[root.id] for root in roots]
    try:
        assert len(first.targets)==len(second.targets)==3 and set(first.targets).isdisjoint(second.targets)
        layout._cleanup(roots[0]);assert not gui.closed and first.disposed
        assert roots[0].id not in service._initializers and roots[1].id in service._initializers
        assert gui._camera_r_widget._models[roots[1].id][0].id in second.targets
        gui.close();gui.close()
        assert second.disposed and not service._models and not service._subscriptions
    finally:gui.close()


@pytest.mark.parametrize('field,widget,values', [
    ('node_size', '_node_size_widget', [12.,16.,20.,24.]),
    ('edge_width', '_edge_width_widget', [1.,3.,5.]),
])
def test_settings_project_mixed_values_once_without_temporary_defaults(field,widget,values):
    """Q2: linked controls never observe an invented scalar during mixed-style loading."""
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    observed=[];control=getattr(gui,widget)
    control.param.watch(lambda event:observed.append(event.new),'value')
    try:
        gui.load_settings({'vis':{field:values}})
        assert observed==[None]
        assert control.value is None
        np.testing.assert_array_equal(getattr(gui.vis,field),values)
        assert gui.save_settings()['vis'][field]==values
    finally:gui.close()


def test_camera_transport_failure_propagates_without_fabricated_acknowledgement(monkeypatch):
    """Q2: a supported transport failure is visible and cannot become a fake inbound event."""
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos,force_3d=True)
    calls=[];before=gui._pane.relayout_data
    def fail(*args,**kwargs):
        calls.append('relayout');raise RuntimeError('transport unavailable')
    def retry(*args,**kwargs):calls.append('update')
    try:
        with monkeypatch.context() as patch:
            patch.setattr(gui._pane,'_send_relayout_msg',fail)
            patch.setattr(gui._pane,'_send_update_msg',retry)
            with pytest.raises(RuntimeError,match='transport unavailable'):
                gui._push_camera_to_frontend(gui.camera_params)
        assert calls==['relayout']
        assert gui._pane.relayout_data==before
        assert gui._push_camera_to_frontend(gui.camera_params) is True
    finally:gui.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_warm_palette_edits_validate_immutable_tables_once_and_live_assignments_always(dimension,monkeypatch):
    """Q3: bounded palette reuse avoids repeat preflight, retaining Plotly assignment checks."""
    from _plotly_utils.basevalidators import ColorscaleValidator
    from alg_graphs.benchmarks import BrowserBenchmark,Workload
    from alg_graphs.color_scales import _compile_palette
    _compile_palette.cache_clear()
    benchmark=BrowserBenchmark(Workload(nodes=12,styles=2,dimension=dimension),samples=2)
    calls=[];original=ColorscaleValidator.validate_coerce
    def count(self,value):
        calls.append(value)
        return original(self,value)
    try:
        monkeypatch.setattr(ColorscaleValidator,'validate_coerce',count)
        for i in range(6):benchmark.gui._node_cmap_widget.value='hot' if i%2==0 else 'viridis'
        assert len(calls)==8
        assert _compile_palette.cache_info().currsize<=64
    finally:benchmark.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_slider_cleanup_does_not_publish_child_mutation_after_parent_removal(dimension):
    """R39: parent removal owns wrapper detachment; cleanup must not queue a stale child patch."""
    from bokeh.document import Document
    gui=_owned_gui(dimension);layout=gui.view();root=layout.get_root(Document())
    service=gui._camera_slider_commits
    wrapper=service._models[root.id][0];initializer=service._initializers[root.id]
    mutations=[]
    wrapper.on_change('children',lambda attr,old,new:mutations.append(new))
    try:
        gui.close();gui.close()
        assert mutations==[]
        assert initializer.disposed
        assert not service._models and not service._initializers and not service._subscriptions
        assert not service._roots
    finally:gui.close()


@pytest.mark.parametrize('route,attribute,value', [
    ('slider','_camera_r_widget',3.), ('silent','_camera_r_widget',3.),
    ('symbol','_node_symbol_widget','square'),
    ('display','_cache_edge_traces_widget',False),
    ('arrows','_arrow_scale_widget',2.),
    ('numeric','_node_size_widget',22.),
])
def test_projection_observer_failure_surfaces_once_and_recovers(route,attribute,value):
    """R40: projection cannot hide an observer failure, retry it, or retain suppression."""
    gui=_owned_gui(2)
    if route=='display':
        from alg_graphs.widget_compat import displayed_param_widgets
        widget=displayed_param_widgets(gui._tab_display_perf)['cache_edge_traces']
    else:widget=getattr(gui,attribute)
    observed=[]
    def fail(event):
        observed.append(event.new);raise RuntimeError('projection observer failed')
    watcher=widget.param.watch(fail,'value')
    try:
        def project():
            if route=='slider':gui._set_panel_slider_value(widget,value)
            elif route=='silent':gui._set_widget_value_silent(widget,value)
            elif route=='symbol':
                with param.parameterized.discard_events(gui.vis):gui.vis.node_symbol=value
                gui._sync_node_symbol_ui_state()
            elif route=='display':
                with param.parameterized.discard_events(gui.vis):gui.vis.cache_edge_traces=value
                gui._sync_display_control_state_from_vis()
            elif route=='arrows':
                with param.parameterized.discard_events(gui.vis):gui.vis.arrow_scale_factor=value
                gui._on_vis_edge_arrow_change()
            else:
                from types import SimpleNamespace
                gui._on_node_size_change(SimpleNamespace(new=value))
        with pytest.raises(RuntimeError,match='projection observer failed'):project()
        assert observed==[value]
        assert not gui._syncing_node_symbol_widget
        assert getattr(gui,'_projecting_widget',None) is None
        widget.param.unwatch(watcher);watcher=None
        project()
        assert widget.value==value
        gui.update(rebuild=True)
    finally:
        if watcher is not None:widget.param.unwatch(watcher)
        gui.close();gui.close()


def test_projection_same_value_does_not_force_notifications_or_publish():
    """R40: canonical projection assigns once and never fabricates a semantic edit."""
    gui=_owned_gui(3);events=[];publications=[]
    gui._camera_r_widget.param.watch(lambda e:events.append(e.new),'value')
    gui._pane.param.watch(lambda e:publications.append(e.new),'object')
    try:
        for _ in range(2):gui._set_widget_value_silent(gui._camera_r_widget,gui._camera_r_widget.value)
        assert events==[] and publications==[]
    finally:gui.close()


@pytest.mark.parametrize('error_type',[RuntimeError,ValueError,TypeError])
def test_committed_projection_errors_never_enter_frontend_validation_recovery(error_type,monkeypatch):
    """R40: observer errors after validation remain visible even in a frontend callback."""
    gui=_owned_gui(2);observed=[]
    def fail(event):
        observed.append(event.new);raise error_type('external projection failure')
    watcher=gui._node_size_widget.param.watch(fail,'value')
    try:
        monkeypatch.setattr(gui,'_handling_frontend_input',lambda:True)
        gui.vis.node_size=23.
        with pytest.raises(error_type,match='external projection failure'):gui.update()
        assert observed==[23.]
        assert not gui._gui_updating and not gui._rendering
        gui._node_size_widget.param.unwatch(watcher);watcher=None
        gui.update();assert gui._node_size_widget.value==23.
    finally:
        if watcher is not None:gui._node_size_widget.param.unwatch(watcher)
        gui.close()


@pytest.mark.parametrize('prior',[False,True])
def test_camera_projection_failure_restores_nested_suppression(prior):
    """R40: a failed projection restores the caller's suppression scope, not a hardcoded false."""
    gui=_owned_gui(3);widget=gui._camera_r_widget
    def fail(event):raise RuntimeError('nested observer failure')
    watcher=widget.param.watch(fail,'value')
    try:
        gui._suppress_camera_slider_events=prior
        with pytest.raises(RuntimeError,match='nested observer failure'):gui._set_camera_sliders(3.,20.,30.)
        assert gui._suppress_camera_slider_events is prior
        assert getattr(gui,'_projecting_widget',None) is None
        widget.param.unwatch(watcher);watcher=None
        gui._set_camera_sliders(3.,20.,30.)
        assert gui._suppress_camera_slider_events is prior
    finally:
        if watcher is not None:widget.param.unwatch(watcher)
        gui.close()


def test_projection_validation_failure_does_not_retry_or_replace_widget_value():
    """R40: invalid backend presentation stays visible to the caller and can recover."""
    gui=_owned_gui(3);widget=gui._camera_r_widget;before=widget.value
    try:
        with pytest.raises(ValueError):gui._set_widget_value_silent(widget,"not-a-radius")
        assert widget.value==before
        assert getattr(gui,'_projecting_widget',None) is None
        gui._set_widget_value_silent(widget,3.)
        assert widget.value==3.
    finally:gui.close()



def test_style_projection_batches_observers_without_snapshotting_unrelated_parameters(monkeypatch):
    """R41: projection needs a coherent batch, not Param.update's unused restoration snapshot."""
    from types import SimpleNamespace
    from alg_graphs.gui_styles import _project
    from alg_graphs.widget_compat import StyleFloatInput
    widget=StyleFloatInput(value=1.,placeholder='old')
    owner=SimpleNamespace(_projecting_widget=None);observed=[];snapshots=[];updates=[]
    original=param.parameterized.Parameters.values
    original_update=param.parameterized.Parameters.update
    def update(self,*args,**kwargs):
        if self.self_or_cls is widget:updates.append(True)
        return original_update(self,*args,**kwargs)
    def values(self,*args,**kwargs):
        if self.self_or_cls is widget:snapshots.append(True)
        return original(self,*args,**kwargs)
    widget.param.watch(lambda *events:observed.append(([(e.name,e.new) for e in events],widget.value,widget.placeholder)),
                       ['value','placeholder'],onlychanged=False)
    monkeypatch.setattr(param.parameterized.Parameters,'values',values)
    monkeypatch.setattr(param.parameterized.Parameters,'update',update)
    _project(owner,widget,value=2.,placeholder='new')
    _project(owner,widget,value=2.,placeholder='new')
    assert observed==[([('value',2.),('placeholder','new')],2.,'new')]*2
    assert snapshots==[] and updates==[]
    assert owner._projecting_widget is None


@pytest.mark.parametrize('field,attr',[('node_color','_node_color_widget'),('edge_color','_edge_color_widget'),('node_textfont.color','_node_textfont_color_widget')])
def test_keyboard_color_entry_shares_projection_settings_and_disposal(field,attr):
    graph,pos=_sample_graph()
    gui=GraphVisualizationGUI(graph,pos=pos)
    entry=gui._color_text_widgets[field]
    picker=getattr(gui,attr)
    calls=[]
    pane=gui._pane
    handle=pane.param.watch(lambda e:calls.append(e.new),'object')
    try:
        entry.value='#ff0000'
        assert picker.value.lower()=='#ff0000'
        assert len(calls)==1
        saved=gui.save_settings()
        picker.value='#008000'
        assert entry.value.lower()=='#008000'
        assert len(calls)==2
        gui.load_settings(saved)
        assert entry.value.lower()==picker.value.lower()=='#ff0000'
        count=len(gui.vis.edge_list) if field=='edge_color' else len(graph)
        values=['red' if i%2==0 else 'blue' for i in range(count)]
        if field=='node_textfont.color':
            gui.vis.node_textfont={**gui.vis.node_textfont,'color':values}
        else:
            setattr(gui.vis,field,values)
        gui.update()
        assert entry.disabled and picker.disabled
        from types import SimpleNamespace
        gui._on_uniform_color(SimpleNamespace(obj=gui._uniform_color_buttons[field]))
        assert not entry.disabled and not picker.disabled
        gui.close();gui.close()
        count=len(calls)
        entry.value='#0000ff'
        assert len(calls)==count and picker.value.lower()=='#ff0000'
    finally:
        pane.param.unwatch(handle)
        gui.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_signal_scroll_layout_retains_models_values_and_update_ownership(dimension):
    from bokeh.document import Document
    from alg_graphs.widget_compat import displayed_param_widgets
    graph=nx.path_graph(['a','b','c'])
    positions={node:(float(i),float(i%2),.2*i)[:dimension] for i,node in enumerate(graph)}
    gui=GraphVisualizationGUI(graph,pos=positions,force_3d=dimension==3,height=180,allow_signal=True)
    gui.show_signal(dict(zip(graph,[-1.,0.,1.])))
    view=gui.view();root=view.get_root(Document())
    signal_model=gui._tab_signal._models[root.id][0]
    fields=displayed_param_widgets(gui.tab_signal_vis)
    field=fields['signal_edge_scalefactor']
    model=field._models[root.id][0]
    pane=gui._pane;renderer=gui.vis;calls=[]
    handle=pane.param.watch(lambda e:calls.append(e.new),'object')
    try:
        renderer.signal_edge_scalefactor=2.5
        assert field.value==2.5 and len(calls)==1
        saved=gui.save_settings()
        for height in (100,800):
            gui.height=height
            assert gui.controls.height==height+32
            assert gui._tab_signal._models[root.id][0] is signal_model
            assert field._models[root.id][0] is model
            assert field.value==2.5
        gui.load_settings(saved)
        assert gui.height==180 and field.value==2.5
        assert gui._tab_signal._models[root.id][0] is signal_model
        assert gui._tab_signal.sizing_mode=='stretch_width' and gui._tab_signal.scroll
        gui.close();gui.close()
        before=len(calls);field.value=3.
        assert len(calls)==before and renderer.signal_edge_scalefactor==2.5 and renderer.closed
    finally:
        pane.param.unwatch(handle);gui.close();view._cleanup(root)


@pytest.mark.parametrize("mounted", [False, True])
@pytest.mark.parametrize("multiple", [False, True])
def test_close_finishes_owned_cleanup_before_reporting_application_errors(mounted, multiple):
    """R45: an observer failure cannot strand an already-closed renderer."""
    from bokeh.document import Document
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos)
    layout = gui.view()
    renderer = gui.vis
    pane = gui._pane
    controls = gui.controls
    if mounted:
        layout.get_root(Document())
    def fail(event):
        raise RuntimeError("application cleanup observer")
    handles = [(layout, layout.param.watch(fail, "objects"))]
    if multiple:
        handles.append((controls, controls.param.watch(fail, "objects")))
    expected = ExceptionGroup if multiple else RuntimeError
    with pytest.raises(expected, match="cleanup"):
        gui.close()
    gui.close()
    assert gui.closed and renderer.closed
    assert renderer.fig is None and gui.vis is None
    assert pane.object is None and layout.objects == []
    assert not layout._mounts.roots and not pane._mounts.roots
    assert controls.objects == []
    assert list(graph) == list(pos)
    for component, handle in handles:
        component.param.unwatch(handle)


@pytest.mark.parametrize("height", [100, 180, 500])
def test_all_tab_viewports_follow_shared_height_without_rebuilding_controls(height):
    """R48: every sidebar tab owns overflow across height changes and settings load."""
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos, height=height)
    panes = [pane for _, pane in gui._tabs_all]
    widget = gui._node_size_widget
    for pane in panes:
        assert isinstance(pane, pn.Column)
        assert pane.height == height and pane.scroll is True
    gui.height = 500 if height != 500 else 180
    assert [pane for _, pane in gui._tabs_all] == panes
    assert gui._node_size_widget is widget
    assert all(pane.height == gui.height for pane in panes)
    gui.load_settings({'gui': {'height': 100}})
    assert all(pane.height == 100 for pane in panes)
    gui.close()


@pytest.mark.parametrize('route',['number','literal'])
def test_accessibility_live_labels_preserve_semantics_and_release_subscriptions(route):
    """R51: live names follow labels, while invalid markers stay separate."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import set_widget_label, displayed_param_widgets
    graph,pos = _sample_graph()
    gui = GraphVisualizationGUI(graph,pos=pos)
    row = gui.view()
    root = row.get_root(Document())
    widget = gui._node_size_widget if route=='number' else displayed_param_widgets(gui.tab_signal_vis)['signal_node_color']
    key = 'label' if 'label' in widget.param else 'name'
    calls=[]
    external=widget.param.watch(lambda event:calls.append(event.new),key)
    try:
        set_widget_label(widget,'Renamed control')
        model=widget._models[root.id][0]
        assert row._accessibility_service.labels[model.id] == 'Renamed control'
        if route=='literal':
            changes=widget._process_property_change({'value':'not-a-literal'})
            widget.param.update(**changes)
            assert row._accessibility_service.labels[model.id] == 'Renamed control'
            changes=widget._process_property_change({'value':"'red'"})
            widget.param.update(**changes)
            assert row._accessibility_service.labels[model.id] == 'Renamed control'
        gui.close()
        labels=dict(row._accessibility_service.labels)
        set_widget_label(widget,'After close')
        assert calls[-1] == 'After close'
        assert row._accessibility_service.labels == labels
        assert not row._accessibility_watchers
    finally:
        widget.param.unwatch(external)
        gui.close()


def test_accessibility_label_ownership_tracks_added_and_retired_controls():
    """R51: mounted control mutations release only owned label subscriptions."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import make_widget,set_widget_label
    graph,pos=_sample_graph()
    gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document())
    extra=make_widget(pn.widgets.TextInput,'Extra control')
    gui.controls.append(('Extra',pn.Column(extra)))
    try:
        model=extra._models[root.id][0]
        set_widget_label(extra,'Extra renamed')
        assert row._accessibility_service.labels[model.id] == 'Extra renamed'
        gui.controls.pop(-1)
        assert extra not in row._accessibility_watchers
        assert model.id not in row._accessibility_service.labels
    finally:
        gui.close()


def test_accessibility_raw_slider_title_updates_preserve_caller_handlers():
    """R51: raw Bokeh slider titles have the same owned label lifecycle."""
    from bokeh.document import Document
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();row.get_root(Document())
    slider=gui._height_widget
    calls=[]
    def external(attr,old,new):calls.append(new)
    slider.on_change('title',external)
    try:
        slider.title='Plot height (px)'
        assert slider.id not in row._accessibility_service.labels
        assert slider.title=='Plot height (px)'
        gui.close()
        labels=dict(row._accessibility_service.labels)
        slider.title='After close'
        assert calls==['Plot height (px)','After close']
        assert row._accessibility_service.labels==labels
        assert not row._accessibility_watchers
    finally:
        slider.remove_on_change('title',external)
        gui.close()


@pytest.mark.parametrize('attribute',['_force3d_button','_camera_force3d_button','_save_btn'])
def test_primary_action_contrast_style_is_in_initial_model_before_accessibility_layout(attribute):
    """The primary action must not wait for an observer frame to receive its colors."""
    from bokeh.document import Document
    gui=GraphVisualizationGUI(nx.path_graph(3))
    button=getattr(gui,attribute)
    model=button.get_root(Document())
    try:
        assert any('background-color: #286090' in (sheet if isinstance(sheet,str) else getattr(sheet,'css','')) for sheet in model.stylesheets)
    finally:
        button._cleanup(model)
        gui.close()


@pytest.mark.parametrize('label',['Motor (invalid)','Motor (wrong type)','Reading (invalid) channel',''])
def test_accessibility_literal_labels_preserve_user_text_and_explicit_valid_state(label):
    """R58: names containing status words are data, never validation signals."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import set_widget_label,displayed_param_widgets
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document())
    widget=displayed_param_widgets(gui.tab_signal_vis)['signal_node_color']
    try:
        set_widget_label(widget,label)
        model=widget._models[root.id][0]
        assert row._accessibility_service.labels[model.id]==label
        assert row._accessibility_service.validation[model.id]==''
    finally:gui.close()


def test_owned_literal_validation_and_recovery_preserve_caller_label_suffixes():
    """R58: native parsing must not delete user text matching its status suffix."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import set_widget_label,displayed_param_widgets,get_widget_label
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document())
    widget=displayed_param_widgets(gui.tab_signal_vis)['signal_node_color']
    try:
        set_widget_label(widget,'Motor (invalid)')
        model=widget._models[root.id][0]
        for raw,state in [('not-a-literal','invalid'),("'red'",'')]:
            widget.param.update(**widget._process_property_change({'value':raw}))
            assert row._accessibility_service.labels[model.id]=='Motor (invalid)'
            assert row._accessibility_service.validation[model.id]==state
        assert get_widget_label(widget)=='Motor (invalid)'
        widget.param.update(**widget._process_property_change({'value':'not-a-literal'}))
        set_widget_label(widget,'Fresh (wrong type)')
        widget.param.update(**widget._process_property_change({'value':"'blue'"}))
        assert get_widget_label(widget)=='Fresh (wrong type)'
        assert row._accessibility_service.labels[model.id]=='Fresh (wrong type)'
        assert row._accessibility_service.validation[model.id]==''
    finally:gui.close()


def test_accessibility_literal_wrong_type_is_explicit_and_retires_with_widget():
    """R58: actual type errors remain observable and release their metadata."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import make_widget
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document())
    widget=make_widget(pn.widgets.LiteralInput,'Object (invalid)',value={},type=dict)
    gui.controls.append(('Validation',pn.Column(widget)))
    model=widget._models[root.id][0]
    try:
        widget.param.update(**widget._process_property_change({'value':'5'}))
        assert row._accessibility_service.validation[model.id]=='wrong_type'
        widget.param.update(**widget._process_property_change({'value':'{}'}))
        assert row._accessibility_service.validation[model.id]==''
        gui.controls.pop(-1)
        assert model.id not in row._accessibility_service.validation
    finally:gui.close()


@pytest.mark.parametrize('layout_type',[pn.FlexBox,pn.GridBox,pn.Accordion,pn.GridSpec])
@pytest.mark.parametrize('action',['remove','replace','retire_container'])
def test_nested_layout_mutations_release_accessibility_ownership_without_refresh(layout_type,action):
    """R59: nested insertion/retirement must not wait for unrelated label edits."""
    import gc,weakref
    from bokeh.document import Document
    from alg_graphs.widget_compat import make_widget,set_widget_label
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document())
    container=layout_type();outer=pn.Column(container)
    gui.controls.append(('Extension',outer))
    widget=make_widget(pn.widgets.TextInput,'Nested value')
    if layout_type is pn.GridSpec:container[0,0]=widget
    else:container.append(('Nested',widget) if layout_type is pn.Accordion else widget)
    try:
        model_id=widget._models[root.id][0].id
        assert widget in row._accessibility_watchers
        assert row._accessibility_service.labels[model_id]=='Nested value'
        set_widget_label(widget,'Renamed nested value')
        assert row._accessibility_service.labels[model_id]=='Renamed nested value'
        reference=weakref.ref(widget)
        if action=='remove':
            if layout_type is pn.GridSpec:del container[0,0]
            else:container.clear()
        elif action=='replace':
            replacement=make_widget(pn.widgets.TextInput,'Replacement')
            if layout_type is pn.GridSpec:container[0,0]=replacement
            else:container[0]=('Replacement',replacement) if layout_type is pn.Accordion else replacement
            assert replacement in row._accessibility_watchers
        else:
            outer.clear()
            assert container not in row._accessibility_watchers
            del container
        assert widget not in row._accessibility_watchers
        assert model_id not in row._accessibility_service.labels
        assert not widget._models
        del widget
        gc.collect()
        assert reference() is None
    finally:gui.close()


@pytest.mark.parametrize('layout_type',[pn.FlexBox,pn.GridBox,pn.Accordion,pn.GridSpec])
def test_nested_retirement_preserves_caller_label_callbacks(layout_type):
    """R59: removing a nested widget releases only the viewer's own watchers."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import make_widget,set_widget_label
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();row.get_root(Document())
    widget=make_widget(pn.widgets.TextInput,'Caller observed')
    container=layout_type()
    if layout_type is pn.GridSpec:container[0,0]=widget
    else:container.append(('Nested',widget) if layout_type is pn.Accordion else widget)
    gui.controls.append(('Extension',container))
    field='label' if 'label' in widget.param else 'name'
    calls=[];external=widget.param.watch(lambda event:calls.append(event.new),field)
    try:
        if layout_type is pn.GridSpec:del container[0,0]
        else:container.clear()
        assert widget not in row._accessibility_watchers
        set_widget_label(widget,'After retirement')
        assert calls==['After retirement']
    finally:
        widget.param.unwatch(external)
        gui.close()



def test_saved_success_contrast_is_available_in_the_initial_button_model():
    """R60: success feedback has adequate text contrast before any layout script."""
    import re
    from bokeh.document import Document
    from matplotlib.colors import to_rgb
    from alg_graphs.widget_compat import get_widget_label
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos,force_3d=True)
    button=gui._save_btn;model=button.get_root(Document())
    try:
        gui._mark_saved_state()
        assert model.button_type=='success' and get_widget_label(button)=='SAVED'
        css='\n'.join(sheet if isinstance(sheet,str) else getattr(sheet,'css','') for sheet in model.stylesheets)
        rule=re.search(r'button\.bk-btn-success\s*\{([^}]+)\}',css)
        assert rule,'Saved-success contrast must ship with the initial model'
        values=dict(part.strip().split(':',1) for part in rule[1].split(';') if ':' in part)
        def luminance(value):
            rgb=to_rgb(value.split()[0])
            return sum(weight*(channel/12.92 if channel<=.04045 else ((channel+.055)/1.055)**2.4)
                       for weight,channel in zip((.2126,.7152,.0722),rgb))
        a,b=luminance(values['color']),luminance(values['background-color'])
        assert (max(a,b)+.05)/(min(a,b)+.05)>=4.5
        gui._reset_save_feedback()
        assert model.button_type=='primary' and get_widget_label(button)=='SAVE'
    finally:
        button._cleanup(model)
        gui.close()



def test_action_focus_boundary_targets_only_the_owned_gui_actions():
    """R60: the native render boundary must not adopt a caller's extra Button."""
    from bokeh.document import Document
    from alg_graphs.widget_compat import make_widget
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document())
    caller=make_widget(pn.widgets.Button,'Caller action')
    gui.controls.append(('Caller',pn.Column(caller)))
    try:
        expected={getattr(gui,name)._models[root.id][0].id for name in ('_force3d_button','_camera_force3d_button','_save_btn')}
        assert set(row._accessibility_service.focus_buttons)==expected
        assert caller._models[root.id][0].id not in expected
    finally:gui.close()



def test_mapping_retirement_preserves_attached_models_and_other_caller_roots():
    """R59 audit: legacy detached-model cleanup must be scoped to owned roots."""
    from bokeh.document import Document
    from alg_graphs.lifecycle import _cleanup_detached_widget_models
    from alg_graphs.widget_compat import make_widget
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document())
    widget=make_widget(pn.widgets.TextInput,'Shared grid field')
    grid=pn.GridSpec();grid[0,0]=widget
    gui.controls.append(('Grid',grid))
    caller=pn.Column(widget);caller_root=caller.get_root(Document())
    caller_model=widget._models[caller_root.id][0]
    try:
        _cleanup_detached_widget_models(widget,{root.id:root})
        assert root.id in widget._models
        del grid[0,0]
        assert root.id not in widget._models
        assert caller_root.id in widget._models
        widget.value='caller survives'
        assert caller_model.value=='caller survives'
        gui.close()
        widget.value='after GUI close'
        assert caller_model.value=='after GUI close'
    finally:
        caller._cleanup(caller_root)
        gui.close()



def test_tab_header_lifetime_removes_only_owned_root_callback_and_is_idempotent():
    """Hidden-view disposal retains its signal until owned native hooks can release."""
    from bokeh.document import Document
    from bokeh.events import DocumentReady
    from bokeh.models import CustomJS
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos)
    row=gui.view();root=row.get_root(Document());lifetime=row._tab_header_lifetimes[root.id]
    caller=CustomJS(code='void 0');root.js_on_event(DocumentReady,caller)
    assert lifetime.callback in root.js_event_callbacks['document_ready']
    assert row._accessibility_service._models[root.id][0].data.tab_lifetime is lifetime.signal
    gui.close();gui.close()
    assert lifetime.signal.data=={'closed':[True]}
    assert root.js_event_callbacks['document_ready']==[caller]
    assert row._tab_header_lifetimes=={}


def test_tab_header_lifetimes_are_independent_across_documents():
    """A second notebook mount must not link a first document's cleanup model."""
    from bokeh.document import Document
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    roots=[row.get_root(Document()),row.get_root(Document())]
    try:
        lifetimes=[row._tab_header_lifetimes[r.id] for r in roots]
        assert lifetimes[0].signal is not lifetimes[1].signal
        for root,lifetime in zip(roots,lifetimes):
            assert row._accessibility_service._models[root.id][0].data.tab_lifetime is lifetime.signal
            assert lifetime.signal.document is root.document
    finally:gui.close()
    assert all(lifetime.closed for lifetime in lifetimes)



def test_tab_header_root_callback_rolls_back_if_service_model_construction_fails(monkeypatch):
    """Failed construction must not leave a reachable initializer on a caller root."""
    from bokeh.document import Document
    from bokeh.models import Row
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    root=Row();doc=Document();doc.add_root(root)
    def fail(*args,**kwargs):raise RuntimeError('native service build failed')
    monkeypatch.setattr(pn.reactive.ReactiveHTML,'_get_model',fail)
    try:
        with pytest.raises(RuntimeError,match='native service build failed'):
            row._accessibility_service._get_model(doc,root,root)
        assert row._tab_header_lifetimes=={}
        assert row._accessibility_initializers=={}
        assert root.js_event_callbacks=={}
    finally:gui.close()



def test_tab_header_cleanup_observer_failure_still_releases_owned_root_callback():
    """The tab lifetime must retain R45's finish-all-cleanup-before-raising contract."""
    from bokeh.document import Document
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    root=row.get_root(Document());lifetime=row._tab_header_lifetimes[root.id];renderer=gui.vis
    def fail(attr,old,new):raise RuntimeError('tab cleanup observer')
    lifetime.signal.on_change('data',fail)
    with pytest.raises(RuntimeError,match='tab cleanup observer'):gui.close()
    assert lifetime.callback not in root.js_event_callbacks.get('document_ready',[])
    assert row._tab_header_lifetimes=={}
    assert row._accessibility_watchers=={}
    assert gui.closed and renderer.closed and gui.vis is None
    gui.close()


@pytest.mark.parametrize("rollback_fails", [False, True])
def test_tab_header_registration_observer_failure_rolls_back_partial_acquisition(rollback_fails):
    """R63: callbacks are inserted before Bokeh notifies a raising observer."""
    from bokeh.document import Document
    from bokeh.events import DocumentReady
    from bokeh.models import Row, CustomJS
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    root=Row();doc=Document();doc.add_root(root)
    caller=CustomJS(code='void 0');root.js_on_event(DocumentReady,caller)
    acquired=[]
    def fail(attr,old,new):
        owned=[callback for callback in new.get('document_ready',[]) if callback is not caller]
        if owned:
            acquired.extend(owned)
            raise RuntimeError('registration observer')
        if rollback_fails:
            raise ValueError('rollback observer')
    root.on_change('js_event_callbacks',fail)
    try:
        expected=ExceptionGroup if rollback_fails else RuntimeError
        with pytest.raises(expected) as result:
            row._accessibility_service._get_model(doc,root,root)
        errors=result.value.exceptions if rollback_fails else [result.value]
        assert any('registration observer' in str(error) for error in errors)
        if rollback_fails:assert any('rollback observer' in str(error) for error in errors)
        assert acquired and all(callback.args['lifetime'].data=={'closed':[True]} for callback in acquired)
        assert root.js_event_callbacks=={'document_ready':[caller]}
        assert row._tab_header_lifetimes=={}
        assert row._accessibility_initializers=={}
    finally:
        root.remove_on_change('js_event_callbacks',fail)
        gui.close();gui.close()


def test_tab_header_service_build_and_cleanup_errors_are_both_reported(monkeypatch):
    """R63: cleanup errors must not mask a model-construction failure."""
    from bokeh.document import Document
    from bokeh.models import Row
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    root=Row();doc=Document();doc.add_root(root)
    def fail_build(*args,**kwargs):
        def fail(attr,old,new):raise ValueError('rollback source observer')
        row._tab_header_lifetimes[root.id].signal.on_change('data',fail)
        raise RuntimeError('service build failure')
    monkeypatch.setattr(pn.reactive.ReactiveHTML,'_get_model',fail_build)
    try:
        with pytest.raises(ExceptionGroup) as result:row._accessibility_service._get_model(doc,root,root)
        assert {str(error) for error in result.value.exceptions}=={'service build failure','rollback source observer'}
        assert not row._tab_header_lifetimes and not row._accessibility_initializers
        assert not root.js_event_callbacks
    finally:gui.close()


@pytest.mark.parametrize('interrupt_type',[KeyboardInterrupt,SystemExit])
@pytest.mark.parametrize('rollback_interrupts',[False,True])
def test_tab_header_cancelled_registration_finishes_owned_cleanup(interrupt_type,rollback_interrupts):
    """R69: cancellation after observable insertion cannot escape ownership rollback."""
    from bokeh.document import Document
    from bokeh.events import DocumentReady
    from bokeh.models import Row,CustomJS
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    root=Row();doc=Document();doc.add_root(root);caller=CustomJS(code='void 0');root.js_on_event(DocumentReady,caller)
    acquired=[];original=interrupt_type('registration cancelled')
    def source_interrupt(attr,old,new):raise KeyboardInterrupt('source cleanup cancelled')
    def interrupt(attr,old,new):
        owned=[callback for callback in new.get('document_ready',[]) if callback is not caller]
        if owned:
            acquired.extend(owned)
            if rollback_interrupts:owned[0].args['lifetime'].on_change('data',source_interrupt)
            raise original
        if rollback_interrupts:raise SystemExit('detach cleanup cancelled')
    root.on_change('js_event_callbacks',interrupt)
    def leaves(error):
        if isinstance(error,BaseExceptionGroup):return [leaf for child in error.exceptions for leaf in leaves(child)]
        return [error]
    try:
        with pytest.raises(BaseException) as result:row._accessibility_service._get_model(doc,root,root)
        errors=leaves(result.value);assert original in errors
        if rollback_interrupts:
            assert {str(error) for error in errors}=={'registration cancelled','source cleanup cancelled','detach cleanup cancelled'}
        else:assert result.value is original
        assert acquired and all(callback.args['lifetime'].data=={'closed':[True]} for callback in acquired)
        assert root.js_event_callbacks=={'document_ready':[caller]}
        assert not row._tab_header_lifetimes and not row._accessibility_initializers
    finally:
        root.remove_on_change('js_event_callbacks',interrupt);gui.close();gui.close()


@pytest.mark.parametrize('interrupt_type',[KeyboardInterrupt,SystemExit])
def test_tab_header_model_build_cancellation_preserves_original_and_rollback_failures(monkeypatch,interrupt_type):
    """R69: cancellation after acquisition also drains source and root cleanup."""
    from bokeh.document import Document
    from bokeh.models import Row
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    root=Row();doc=Document();doc.add_root(root);original=interrupt_type('model build cancelled');signals=[]
    def fail_build(*args,**kwargs):
        signal=row._tab_header_lifetimes[root.id].signal;signals.append(signal)
        def interrupt(attr,old,new):raise SystemExit('rollback cancelled')
        signal.on_change('data',interrupt)
        raise original
    monkeypatch.setattr(pn.reactive.ReactiveHTML,'_get_model',fail_build)
    try:
        with pytest.raises(BaseExceptionGroup) as result:row._accessibility_service._get_model(doc,root,root)
        assert result.value.exceptions[0] is original
        assert str(result.value.exceptions[1])=='rollback cancelled'
        assert signals[0].data=={'closed':[True]}
        assert not root.js_event_callbacks and not row._tab_header_lifetimes and not row._accessibility_initializers
    finally:gui.close()


def test_cleanup_errors_cancellation_is_explicit_and_preserves_base_exception_groups():
    """R69: other cleanup callers retain the existing default exception policy."""
    from alg_graphs.lifecycle import CleanupErrors
    def interrupt():raise KeyboardInterrupt('cancel')
    with pytest.raises(KeyboardInterrupt):CleanupErrors().run(interrupt)
    errors=CleanupErrors(catch=BaseException);errors.run(interrupt)
    errors.run(lambda:(_ for _ in ()).throw(ValueError('ordinary failure')))
    with pytest.raises(BaseExceptionGroup) as result:errors.raise_if_any()
    assert [type(error) for error in result.value.exceptions]==[KeyboardInterrupt,ValueError]


@pytest.mark.parametrize('stage',['source','root','model'])
@pytest.mark.parametrize('mounted',[False,True])
def test_tab_header_reentrant_close_aborts_publication_and_drains_pending_ownership(monkeypatch,stage,mounted):
    """R70: normal-return observers cannot create an open lifetime after GUI close."""
    from bokeh.document import Document
    from bokeh.events import DocumentReady
    from bokeh.models import Row,CustomJS
    from alg_graphs.tab_headers import TabHeaderLifetime
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view();renderer=gui.vis
    prior=row.get_root(Document()) if mounted else None
    prior_signals=[life.signal for life in row._tab_header_lifetimes.values()]
    root=Row();doc=Document();doc.add_root(root);caller=CustomJS(code='void 0');root.js_on_event(DocumentReady,caller)
    observed=[]
    if stage=='source':
        register=TabHeaderLifetime.register
        def watch_then_register(life):
            observed.append(life.signal)
            life.signal.on_change('js_property_callbacks',lambda attr,old,new:gui.close())
            return register(life)
        monkeypatch.setattr(TabHeaderLifetime,'register',watch_then_register)
    elif stage=='root':
        def close_on_attach(attr,old,new):
            callbacks=[cb for cb in new.get('document_ready',[]) if cb is not caller]
            if callbacks:
                observed.extend(cb.args['lifetime'] for cb in callbacks);gui.close()
        root.on_change('js_event_callbacks',close_on_attach)
    else:
        build=pn.reactive.ReactiveHTML._get_model
        def close_after_build(*args,**kwargs):
            model=build(*args,**kwargs);observed.append(model.data.tab_lifetime or row._tab_header_lifetimes[root.id].signal)
            gui.close();return model
        monkeypatch.setattr(pn.reactive.ReactiveHTML,'_get_model',close_after_build)
    with pytest.raises(RuntimeError,match='closed'):
        row._accessibility_service._get_model(doc,root,root)
    assert gui.closed and renderer.closed and gui.vis is None
    assert observed and all(signal.data=={'closed':[True]} for signal in [*observed,*prior_signals])
    assert root.js_event_callbacks=={'document_ready':[caller]}
    assert doc.roots==[root]
    assert not row._tab_header_lifetimes and not row._accessibility_initializers
    assert not row._accessibility_watchers and not row._mounts.roots
    assert not row._accessibility_service._models
    if prior is not None:assert prior.id not in row._models
    gui.close();assert root.js_event_callbacks=={'document_ready':[caller]}


def test_tab_header_reentrant_close_preserves_later_observer_failure():
    """R70: an error after reentrant close remains visible without orphan ownership."""
    from bokeh.document import Document
    from bokeh.events import DocumentReady
    from bokeh.models import Row,CustomJS
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    root=Row();doc=Document();doc.add_root(root);caller=CustomJS(code='void 0');root.js_on_event(DocumentReady,caller)
    original=ValueError('observer after close')
    def close_then_fail(attr,old,new):
        if any(cb is not caller for cb in new.get('document_ready',[])):
            gui.close();raise original
    root.on_change('js_event_callbacks',close_then_fail)
    with pytest.raises(ValueError) as result:row._accessibility_service._get_model(doc,root,root)
    assert result.value is original
    assert gui.closed and not row._tab_header_lifetimes and not row._accessibility_initializers
    assert root.js_event_callbacks=={'document_ready':[caller]}
    gui.close()


def test_tab_header_deferred_lifetime_cannot_register_after_close():
    """R70: explicit pre-registration close is final and never attaches to callers."""
    from bokeh.models import Row
    from alg_graphs.tab_headers import TabHeaderLifetime
    root=Row();life=TabHeaderLifetime(root,root,register=False);life.close()
    with pytest.raises(RuntimeError,match='closed'):life.register()
    assert life.signal.data=={'closed':[True]} and not root.js_event_callbacks
    life.close()


@pytest.mark.parametrize('mounted',[False,True])
def test_tab_header_reentrant_close_cleans_pending_owned_widget_models_only(mounted):
    """R70: pending roots count for owned cleanup without destroying caller models."""
    from bokeh.document import Document
    from bokeh.events import DocumentReady
    from bokeh.models import CustomJS
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos);row=gui.view()
    if mounted:row.get_root(Document())
    doc=Document();caller=pn.widgets.TextInput(value='caller');container=pn.Column(caller)
    root=container.get_root(doc);doc.add_root(root);caller_model=caller._models[root.id][0]
    caller.value='before close';assert caller_model.value=='before close'
    owned=gui._node_size_widget;owned._get_model(doc,root,root)
    callback=CustomJS(code='void 0');root.js_on_event(DocumentReady,callback)
    def close_on_attach(attr,old,new):
        if any(cb is not callback for cb in new.get('document_ready',[])):gui.close()
    root.on_change('js_event_callbacks',close_on_attach)
    try:
        with pytest.raises(RuntimeError,match='closed'):row._accessibility_service._get_model(doc,root,root)
        assert root.id not in owned._models
        assert root.id in caller._models and caller._models[root.id][0] is caller_model
        caller.value='caller survives';assert caller_model.value=='caller survives'
        assert root.js_event_callbacks=={'document_ready':[callback]} and doc.roots==[root]
        assert not row._tab_header_lifetimes and not row._accessibility_initializers
        gui.close()
    finally:container._cleanup(root);gui.close()

@pytest.mark.parametrize('provided_root', [False, True])
@pytest.mark.parametrize('mounted', [False, True])
@pytest.mark.parametrize('action', ['close', 'error', 'cancel'])
def test_pending_construction_refresh_failure_releases_owned_models(provided_root, mounted, action):
    """R74: observable refresh before lifetime allocation cannot orphan child models."""
    from bokeh.document import Document
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos)
    row = gui.view()
    service, widget = row._accessibility_service, gui._node_size_widget
    prior = row.get_root(Document()) if mounted else None
    doc = Document()
    caller = pn.widgets.TextInput(value='caller')
    container = pn.Column(caller)
    root = container.get_root(doc) if provided_root else None
    if root is not None: doc.add_root(root)
    original = KeyboardInterrupt('refresh cancelled') if action == 'cancel' else ValueError('refresh failed')
    fired = False
    def during_refresh(event):
        nonlocal fired
        if fired: return
        fired = True
        if action == 'close': gui.close()
        else: raise original
    watcher = service.param.watch(during_refresh, 'labels')
    try:
        with pytest.raises(RuntimeError if action == 'close' else type(original)) as result:
            if root is None: row.get_root(doc)
            else: row._get_model(doc, root, root)
        assert fired
        if action != 'close': assert result.value is original
        expected = {prior.id} if prior is not None and action != 'close' else set()
        assert set(row._models) == expected
        assert set(widget._models) == expected
        assert set(row._tab_header_lifetimes) == expected
        assert set(row._mounts.roots) == expected
        assert not row._mounts.pending
        if root is not None:
            caller.value = 'caller after failed construction'
            assert caller._models[root.id][0].value == caller.value
        if action != 'close':
            assert not gui.closed and not service.disposed
            retry = row.get_root(Document())
            gui._node_size_widget.value = 29
            assert gui.vis.node_size == 29 and retry.id in widget._models
        gui.close(); gui.close()
        assert not row._models and not widget._models
    finally:
        service.param.unwatch(watcher)
        gui.close()
        if root is not None:
            container._cleanup(root)
            doc.remove_root(root)

@pytest.mark.parametrize('interrupt_type', [ValueError, KeyboardInterrupt])
def test_pending_construction_preserves_error_and_independent_rollback_failures(monkeypatch, interrupt_type):
    """R74: failed child cleanup cannot mask acquisition failure or strand siblings."""
    from bokeh.document import Document
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos)
    row = gui.view()
    service, widget, sibling = row._accessibility_service, gui._node_size_widget, gui._edge_width_widget
    original = interrupt_type('refresh interrupted')
    def fail_refresh(event): raise original
    watcher = service.param.watch(fail_refresh, 'labels')
    cleanup = widget._cleanup
    fired = False
    def fail_cleanup(root=None):
        nonlocal fired
        cleanup(root)
        if not fired:
            fired = True
            raise RuntimeError('independent widget cleanup failure')
    monkeypatch.setattr(widget, '_cleanup', fail_cleanup)
    def leaves(error):
        if isinstance(error, BaseExceptionGroup): return [leaf for child in error.exceptions for leaf in leaves(child)]
        return [error]
    try:
        with pytest.raises(BaseExceptionGroup) as result: row.get_root(Document())
        errors = leaves(result.value)
        assert original in errors
        assert any(str(error) == 'independent widget cleanup failure' for error in errors)
        assert fired and not widget._models and not sibling._models and not row._models
        assert not row._mounts.pending and not row._tab_header_lifetimes
    finally:
        service.param.unwatch(watcher)
        monkeypatch.setattr(widget, '_cleanup', cleanup)
        gui.close()

@pytest.mark.parametrize('provided_root', [False, True])
def test_pending_construction_close_during_child_build_drains_late_models(monkeypatch, provided_root):
    """R74: Panel may finish captured child builds after close empties the row."""
    from bokeh.document import Document
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos)
    row = gui.view()
    components = list(row.select())
    widget = gui._node_size_widget
    build = widget._get_model
    fired = False
    def close_after_child(*args, **kwargs):
        nonlocal fired
        model = build(*args, **kwargs)
        if not fired:
            fired = True
            gui.close()
        return model
    monkeypatch.setattr(widget, '_get_model', close_after_child)
    doc = Document()
    caller = pn.widgets.TextInput(value='caller')
    host = pn.Column(caller)
    root = host.get_root(doc) if provided_root else None
    if root is not None: doc.add_root(root)
    try:
        with pytest.raises(RuntimeError, match='closed'):
            if root is None: row.get_root(doc)
            else: row._get_model(doc, root, root)
        assert fired and gui.closed
        assert all(not getattr(component, '_models', {}) for component in components)
        assert not row._mounts.pending
        if root is not None:
            caller.value = 'caller after early close'
            assert caller._models[root.id][0].value == caller.value
    finally:
        gui.close()
        if root is not None:
            host._cleanup(root)
            doc.remove_root(root)

@pytest.mark.parametrize('action', ['close', 'error', 'cancel'])
@pytest.mark.parametrize('depth', [1, 2])
@pytest.mark.parametrize('mounted', [False, True])
def test_nested_construction_preserves_exact_root_ownership(action, depth, mounted):
    """R79: nested successful roots never become the outer attempt's rollback targets."""
    from bokeh.document import Document
    graph, pos = _sample_graph()
    gui = GraphVisualizationGUI(graph, pos=pos)
    row = gui.view(); service = row._accessibility_service; widget = gui._node_size_widget
    prior = row.get_root(Document()) if mounted else None
    inner = []; entered = 0
    original = KeyboardInterrupt('outer cancelled') if action == 'cancel' else ValueError('outer failed')
    def nested(event):
        nonlocal entered
        if entered >= depth: return
        entered += 1
        level = entered
        inner.append(row.get_root(Document()))
        if level == 1:
            if action == 'close': gui.close()
            else: raise original
    watcher = service.param.watch(nested, 'labels')
    try:
        with pytest.raises(RuntimeError if action == 'close' else type(original)) as result:
            row.get_root(Document())
        assert len(inner) == depth
        if action != 'close': assert result.value is original
        expected = set() if action == 'close' else {root.id for root in inner} | ({prior.id} if prior is not None else set())
        assert set(row._models) == set(widget._models) == set(row._mounts.roots) == set(row._tab_header_lifetimes) == expected
        assert not row._mounts.pending
        if action != 'close':
            assert not gui.closed and not service.disposed
            assert all(not life.closed for life in row._tab_header_lifetimes.values())
            widget.value = 29
            assert gui.vis.node_size == 29
            assert all(model.value == 29 for model, _ in widget._models.values())
            retry = row.get_root(Document())
            assert retry.id in row._models
        gui.close(); gui.close()
        assert not row._models and not widget._models and not row._mounts.roots
    finally:
        service.param.unwatch(watcher); gui.close()

@pytest.mark.parametrize('mounted', [False, True])
def test_nested_construction_rejects_reentrant_same_root_before_allocation(mounted):
    """R79: colliding private same-root acquisition cannot overwrite an active attempt."""
    from bokeh.document import Document
    graph, pos = _sample_graph(); gui = GraphVisualizationGUI(graph, pos=pos)
    row = gui.view(); service = row._accessibility_service; widget = gui._node_size_widget
    prior = row.get_root(Document()) if mounted else None
    caller = pn.widgets.TextInput(value='caller'); host = pn.Column(caller)
    doc = Document(); root = host.get_root(doc); doc.add_root(root)
    fired = False
    def nested(event):
        nonlocal fired
        if fired: return
        fired = True; row._get_model(doc, root, root)
    watcher = service.param.watch(nested, 'labels')
    try:
        with pytest.raises(RuntimeError, match='already being constructed for this root'):
            row._get_model(doc, root, root)
        expected = {prior.id} if prior is not None else set()
        assert set(row._models) == set(widget._models) == set(row._mounts.roots) == expected
        assert not row._mounts.pending and not gui.closed
        caller.value = 'caller after collision'
        assert caller._models[root.id][0].value == caller.value
    finally:
        service.param.unwatch(watcher); gui.close(); host._cleanup(root); doc.remove_root(root)


@pytest.mark.parametrize('action', ['error', 'cancel', 'close'])
@pytest.mark.parametrize('mounted', [False, True])
@pytest.mark.parametrize('nested', [False, True])
def test_final_accessibility_refresh_is_inside_acquisition(action, mounted, nested):
    """R82: final labels observers cannot strand an acquisition or publish after close."""
    from bokeh.document import Document
    graph, pos = _sample_graph(); gui = GraphVisualizationGUI(graph, pos=pos)
    row = gui.view(); service = row._accessibility_service; widget = gui._node_size_widget
    prior = row.get_root(Document()) if mounted else None
    doc = Document(); caller = lambda context: None; doc.on_session_destroyed(caller)
    original = KeyboardInterrupt('final refresh cancelled') if action == 'cancel' else ValueError('final refresh failed')
    calls = 0; inner = []; fired = False
    def final(event):
        nonlocal calls, fired
        calls += 1
        if calls != 2 or fired: return
        fired = True
        if nested: inner.append(row.get_root(Document()))
        if action == 'close': gui.close()
        else: raise original
    watcher = service.param.watch(final, 'labels', onlychanged=False)
    try:
        with pytest.raises(RuntimeError if action == 'close' else type(original)) as result:
            row.get_root(doc)
        if action != 'close': assert result.value is original
        expected = set() if action == 'close' else {r.id for r in inner} | ({prior.id} if prior is not None else set())
        assert set(row._models) == set(widget._models) == set(row._mounts.roots) == set(row._tab_header_lifetimes) == expected
        assert doc.session_destroyed_callbacks == {caller}
        assert not row._mounts.pending
        assert all(view[0] is not row or key in expected for key, view in pn.state._views.items())
        service.param.unwatch(watcher); watcher = None
        if action != 'close':
            widget.value = 28
            assert all(model.value == 28 for model, _ in widget._models.values())
            retry = row.get_root(doc); assert retry.id in row._mounts.roots
        gui.close(); gui.close()
        assert not row._models and not row._mounts.roots
    finally:
        if watcher is not None: service.param.unwatch(watcher)
        gui.close()


@pytest.mark.parametrize('action', ['error', 'cancel', 'close'])
@pytest.mark.parametrize('mounted', [False, True])
def test_public_root_preprocessing_is_inside_acquisition(monkeypatch, action, mounted):
    """R82: root preprocessing has the same rollback and terminal-publication contract."""
    from bokeh.document import Document
    graph, pos = _sample_graph(); gui = GraphVisualizationGUI(graph, pos=pos)
    row = gui.view(); prior = row.get_root(Document()) if mounted else None
    doc = Document(); preprocess = row._preprocess
    original = KeyboardInterrupt('preprocess cancelled') if action == 'cancel' else ValueError('preprocess failed')
    def finalize(*args, **kwargs):
        preprocess(*args, **kwargs)
        if action == 'close': gui.close()
        else: raise original
    monkeypatch.setattr(row, '_preprocess', finalize)
    try:
        with pytest.raises(RuntimeError if action == 'close' else type(original)) as result: row.get_root(doc)
        if action != 'close': assert result.value is original
        expected = {prior.id} if mounted and action != 'close' else set()
        assert set(row._models) == set(row._mounts.roots) == expected
        assert not doc.session_destroyed_callbacks
        assert all(view[0] is not row or key in expected for key, view in pn.state._views.items())
        monkeypatch.setattr(row, '_preprocess', preprocess)
        if action != 'close': assert row.get_root(doc).id in row._models
    finally:
        monkeypatch.setattr(row, '_preprocess', preprocess)
        gui.close()



def test_owned_camera_snapshot_opt_in_does_not_change_generic_relayout_contract():
    """R95: only viewer camera snapshots opt in to frontend coalescing; generic commands stay ordered."""
    from bokeh.document import Document
    graph,pos=_sample_graph();gui=GraphVisualizationGUI(graph,pos=pos,force_3d=True)
    surface=gui.view();root=surface.get_root(Document());pane=gui._pane
    try:
        gui._camera_r_widget.value=2.8
        request=pane._camera_initializers[root.id].relayout_request
        assert request['coalesce_camera'] is True
        assert request['payload']['scene.uirevision'].startswith('gui-camera-')
        pane._send_relayout_msg({'scene.camera.eye.x':4.5})
        ordered=pane._camera_initializers[root.id].relayout_request
        assert ordered['coalesce_camera'] is False and ordered['sequence']>request['sequence']
    finally:
        gui.close();pn.state._views.pop(root.id,None)


@pytest.mark.parametrize("dimension", [2, 3])
def test_owned_prewarm_uses_native_lifecycle_and_closes_with_gui(dimension):
    """R102 follow-up: every owned renderer, including hidden prewarm work, shares terminal cleanup."""
    from bokeh.document import Document
    from alg_graphs.camera_pane import CameraPreservingPlotly
    graph = nx.path_graph(3)
    gui = GraphVisualizationGUI(graph, pos={i: (float(i), float(i % 2), .2*i)[:dimension] for i in graph}, force_3d=dimension == 3)
    prewarm = gui._prewarm_pane
    try:
        assert isinstance(prewarm, CameraPreservingPlotly)
        doc = Document()
        root = gui.view().get_root(doc)
        assert prewarm._plot_models and prewarm._camera_initializers
        gui.close()
        gui.close()
        assert prewarm._disposed and prewarm.object is None
        assert not prewarm._models and not prewarm._plot_models and not prewarm._camera_initializers
        assert not prewarm._mounts.roots and not prewarm._mounts.pending
    finally:
        gui.close()


@pytest.mark.parametrize('field,attribute,value',[
    ('camera_r','_camera_r_widget',4.),('camera_azimuth','_camera_az_widget',73.),
    ('camera_elevation','_camera_el_widget',-12.),
])
def test_public_camera_parameters_project_to_existing_controls_once(field,attribute,value):
    """R150 verification: direct camera Params must reach their existing controls without owned feedback or lost caller events."""
    gui=_owned_gui(3);widget=getattr(gui,attribute);events=[]
    handle=widget.param.watch(lambda event:events.append(event.new),'value')
    try:
        setattr(gui,field,value)
        assert getattr(gui,attribute) is widget and widget.value==pytest.approx(value)
        assert events==[value]
        expected=gui.spherical_to_cartesian(gui.camera_r,gui.camera_azimuth,gui.camera_elevation)
        assert list(gui.camera_params['eye'].values())==pytest.approx(expected)
        assert gui.vis.camera_view==gui.camera_params
    finally:
        widget.param.unwatch(handle);gui.close()


def test_public_camera_projection_failure_propagates_and_can_be_repaired():
    """R150 verification: a caller observer failure remains visible and the accepted camera can be projected after repair."""
    gui=_owned_gui(3);widget=gui._camera_r_widget
    def fail(event):raise RuntimeError('camera caller observer failed')
    handle=widget.param.watch(fail,'value')
    try:
        with pytest.raises(RuntimeError,match='camera caller observer failed'):gui.camera_r=4.
        assert gui.camera_r==4. and widget.value==4.
        widget.param.unwatch(handle);handle=None
        gui.param.trigger('camera_r')
        assert gui.vis.camera_view==gui.camera_params
        assert np.linalg.norm(list(gui.camera_params['eye'].values()))==pytest.approx(4.)
    finally:
        if handle is not None:widget.param.unwatch(handle)
        gui.close()


@pytest.mark.parametrize("mounts", [1, 2])
def test_late_owned_bokeh_registration_releases_each_real_notebook_root(mounts):
    """R151: late owned callbacks leave no dispatcher or caller context after real root cleanup."""
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh
    model = Slider(start=0, end=10, value=0)
    calls = []
    def external(attr, old, new): calls.append(("external", new))
    def owned(attr, old, new): calls.append(("owned", new))
    model.on_change("value", external)
    pane = _OwnedBokeh(model)
    roots = [pane.get_root(Document(), comm=Comm()) for _ in range(mounts)]
    disconnect = pane.watch_change("value", owned)
    disconnect()
    disconnect()
    for root in reversed(roots):
        pane._cleanup(root)
        pane._cleanup(root)
    assert model._callbacks["value"] == [external]
    model.value = 1
    assert calls == [("external", 1)]
    assert not pane._models


@pytest.mark.parametrize('error_type', [RuntimeError, KeyboardInterrupt])
@pytest.mark.parametrize('after', [False, True])
def test_late_bokeh_registration_failure_preserves_caller_dispatch(monkeypatch, error_type, after):
    """R152: failed owned registration cannot replace caller dispatch or leave its own physical route."""
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh, _Subscriptions
    model = Slider(start=0, end=10, value=0)
    observed = []
    def caller(attr, old, new): observed.append(new)
    model.on_change('value', caller)
    pane = _OwnedBokeh(model)
    root = pane.get_root(Document(), comm=Comm())
    dispatcher = model._callbacks['value'][0]
    ledger = _Subscriptions()
    native = type(model).on_change
    primary = error_type('late registration failed')
    def acquire(source, name, *callbacks):
        if source is not model: return native(source, name, *callbacks)
        if after: native(source, name, *callbacks)
        raise primary
    try:
        with monkeypatch.context() as scoped:
            scoped.setattr(type(model), 'on_change', acquire)
            with pytest.raises(error_type) as caught: ledger.change(pane, 'value', lambda *args: None)
        assert caught.value is primary
        assert model._callbacks['value'] == [dispatcher]
        assert not ledger._disconnectors
        from unittest.mock import patch
        with patch('panel.pane.plot.push') as push:
            model.value = 1
            assert push.call_count == 1
        assert observed == [1]
        ledger.change(pane, 'value', lambda *args: observed.append('owned'))
        model.value = 2
        assert observed == [1, 2, 'owned']
        ledger.clear()
        assert model._callbacks['value'] == [dispatcher]
    finally:
        ledger.clear()
        pane._cleanup(root)


def test_late_bokeh_registration_never_rewraps_existing_caller(monkeypatch):
    """R152: an unavailable rewrapping provider cannot break an unrelated mounted caller dispatcher."""
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh, _Subscriptions
    model = Slider(start=0, end=10, value=0)
    events = []
    model.on_change('value', lambda attr, old, new: events.append('caller'))
    pane = _OwnedBokeh(model)
    root = pane.get_root(Document(), comm=Comm())
    dispatcher = model._callbacks['value'][0]
    ledger = _Subscriptions()
    def forbidden(*args): raise RuntimeError('existing roots must not be rewrapped')
    try:
        monkeypatch.setattr(pane, '_wrap_bokeh_callbacks', forbidden)
        ledger.change(pane, 'value', lambda *args: events.append('owned'))
        assert model._callbacks['value'][0] is dispatcher
        model.value = 1
        assert events == ['caller', 'owned']
        ledger.clear()
        assert model._callbacks['value'] == [dispatcher]
    finally:
        ledger.clear()
        pane._cleanup(root)


@pytest.mark.parametrize('shared_comm', [False, True])
@pytest.mark.parametrize('guarded', [False, True])
@pytest.mark.parametrize('retire', ['neither', 'first', 'second'])
def test_owned_bokeh_disconnect_tracks_replacement_across_panes(shared_comm, guarded, retire):
    """R153: same-document borrowed dispatch contexts cannot hide an owned physical route from exact disconnect."""
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from alg_graphs.subscriptions import _OwnedBokeh, _Subscriptions
    doc = Document()
    model = Slider(start=0, end=10, value=0)
    a, b = _OwnedBokeh(model), _OwnedBokeh(model)
    calls = []
    def caller(attr, old, new): calls.append(('caller', new))
    def owned(attr, old, new): calls.append(('owned', new))
    model.on_change('value', caller)
    ledger = _Subscriptions()
    if guarded:
        ledger.change(a, 'value', owned)
        disconnect = ledger.clear
    else: disconnect = a.watch_change('value', owned)
    comm = Comm()
    first = a.get_root(doc, comm=comm)
    second = b.get_root(doc, comm=comm if shared_comm else Comm())
    try:
        if retire == 'first': a._cleanup(first)
        elif retire == 'second': b._cleanup(second)
        disconnect()
        disconnect()
        assert len(model._callbacks['value']) == 1
        model.value = 1
        assert calls == [('caller', 1)]
        a._cleanup(first)
        b._cleanup(second)
        assert model._callbacks['value'] == [caller]
    finally:
        ledger.clear()
        a._cleanup(first)
        b._cleanup(second)


def test_owned_bokeh_dispatch_identity_index_does_not_retain_native_contexts():
    """R153: trusted dispatcher lookup cannot keep retired root/callback/doc/comm graphs alive."""
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from weakref import ref
    import gc
    from alg_graphs.subscriptions import _OwnedBokeh
    model = Slider(start=0, end=10, value=0)
    def caller(attr, old, new): pass
    model.on_change('value', caller)
    pane = _OwnedBokeh(model)
    root = pane.get_root(Document(), comm=Comm())
    wrapper = model._callbacks['value'][0]
    reference = ref(wrapper)
    pane._cleanup(root)
    del wrapper
    gc.collect()
    assert reference() is None
    assert model._callbacks['value'] == [caller]


@pytest.mark.parametrize('shared_comm', [False, True])
@pytest.mark.parametrize('guarded', [False, True])
@pytest.mark.parametrize('first_cleanup', [0, 1])
def test_r156_late_cross_pane_cleanup_restores_exact_callbacks(shared_comm, guarded, first_cleanup):
    """Late local dispatch revealed by another pane's cleanup restores exact callbacks in either order."""
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from functools import wraps
    from unittest.mock import patch
    from alg_graphs.subscriptions import _OwnedBokeh, _Subscriptions
    model = Slider(start=0,end=10,value=0)
    calls = []
    def decorated(attr,old,new): calls.append(('caller',new))
    @wraps(decorated)
    def caller(attr,old,new): return decorated(attr,old,new)
    def owned(attr,old,new):
        calls.append(('owned',new))
        model.title = str(new)
    model.on_change('value',caller)
    a,b = _OwnedBokeh(model),_OwnedBokeh(model)
    doc,comm = Document(),Comm()
    roots = [a.get_root(doc,comm=comm)]
    doc.add_root(roots[0])
    ledger = _Subscriptions()
    if guarded:
        with patch.object(a,'watch_change',wraps=a.watch_change) as watch:
            ledger.change(a,'value',owned)
            exact = watch.call_args.args[1]
        disconnect = ledger.clear
    else:
        exact = owned
        disconnect = a.watch_change('value',owned)
    roots.append(b.get_root(doc,comm=comm if shared_comm else Comm()))
    panes = [a,b]
    try:
        panes[first_cleanup]._cleanup(roots[first_cleanup])
        if hasattr(a,'_callback_contexts'):
            with patch('panel.pane.plot.push') as push, patch('panel.io.notebook.push') as held_push:
                model.value = 1
                assert push.call_count + held_push.call_count > 0
            assert calls == [('caller',1),('owned',1)]
        other = 1-first_cleanup
        panes[other]._cleanup(roots[other])
        assert model._callbacks['value'] == [caller,exact]
        disconnect()
        disconnect()
        assert model._callbacks['value'] == [caller]
        calls.clear()
        model.value = 2
        assert calls == [('caller',2)]
    finally:
        ledger.clear()
        for pane,root in zip(panes,roots): pane._cleanup(root)


def test_r156_local_dispatch_index_does_not_retain_pane_or_callback():
    """Inactive local dispatch identities cannot retain collected panes or replace caller decorators."""
    from bokeh.document import Document
    from bokeh.models import Slider
    from pyviz_comms import Comm
    from weakref import ref
    import gc
    from alg_graphs.subscriptions import _OwnedBokeh
    model = Slider(start=0,end=10,value=0)
    def callback(attr,old,new): pass
    pane = _OwnedBokeh(model)
    root = pane.get_root(Document(),comm=Comm())
    disconnect = pane.watch_change('value',callback)
    wrapper = model._callbacks['value'][0]
    weak_wrapper,weak_pane = ref(wrapper),ref(pane)
    pane._cleanup(root)
    pn.state._views.pop(root.id,None)
    assert model._callbacks['value'] == [callback]
    del wrapper,disconnect,pane
    gc.collect()
    assert weak_wrapper() is None and weak_pane() is None
