import networkx as nx
import pytest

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
