import networkx as nx
import pytest
import panel as pn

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
    assert hasattr(gui, "_separate_reciprocal_edges_widget")
    assert hasattr(gui, "_reciprocal_edge_curve_strength_widget")
    assert hasattr(gui, "_self_loop_scale_widget")
    assert hasattr(gui, "_edge_show_arrows_widget")
    assert gui._separate_reciprocal_edges_widget.disabled is True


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

    assert len(calls) >= 7
    assert all(c.get("nodes") is False for c in calls)
    assert all(c.get("edges") is True for c in calls)
    assert all(c.get("arrows") is True for c in calls)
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


def test_edge_tab_arrow_controls_trigger_edge_refresh():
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

    assert len(calls) >= 2
    assert all(c.get("nodes") is False for c in calls)
    assert all(c.get("edges") is True for c in calls)
    assert all(c.get("arrows") is True for c in calls)
    assert all(c.get("signal") is False for c in calls)
    assert all(c.get("refresh") is False for c in calls)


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
    assert set(gui._node_symbol_widget.options).issubset(allowed_3d)

    gui._on_node_symbol_change(type("E", (), {"new": "hexagon2"}))
    assert gui._node_symbol_widget.value in allowed_3d
    assert str(gui.vis.node_symbol) in allowed_3d


def test_separate_reciprocal_edges_control_enabled_for_reciprocal_digraph():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0)}
    gui = GraphVisualizationGUI(G, pos=pos)
    assert gui._separate_reciprocal_edges_widget.disabled is False
    gui._separate_reciprocal_edges_widget.value = True
    assert gui.vis.separate_reciprocal_edges is True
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
