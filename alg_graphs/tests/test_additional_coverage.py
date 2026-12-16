import json
import logging
import os
import warnings

import numpy as np
import pytest
import networkx as nx
from unittest.mock import MagicMock
from unittest.mock import AsyncMock
import param
import panel as pn
import asyncio

import alg_graphs
from alg_graphs.color_conversions import convert_to_rgb_batch
from alg_graphs.graphproperties import assign_random_edge_weights
from alg_graphs.graphvisualization import GraphVisualization
from alg_graphs.state_transitions import ParamStateMachine


# -------------------------------------------------------------------------------------------------
# Package exports
# -------------------------------------------------------------------------------------------------

def test_package_exports():
    for name in alg_graphs.__all__:
        assert hasattr(alg_graphs, name), f"Missing export: {name}"


# -------------------------------------------------------------------------------------------------
# graphproperties.assign_random_edge_weights
# -------------------------------------------------------------------------------------------------

def test_assign_random_edge_weights_invalid_range():
    G = nx.Graph()
    G.add_edge(0, 1)

    with pytest.raises(ValueError, match="weight_range must be a sequence"):
        assign_random_edge_weights(G, weight_range="bad")

    with pytest.raises(ValueError, match="weight_range must be a sequence"):
        assign_random_edge_weights(G, weight_range=(1,))

    with pytest.raises(ValueError, match="weight_range must be a sequence"):
        assign_random_edge_weights(G, weight_range=(1, "x"))

    with pytest.raises(ValueError, match="min_weight must be less than max_weight"):
        assign_random_edge_weights(G, weight_range=(5, 5))


def test_assign_random_edge_weights_empty_graph_returns_same_object():
    G = nx.Graph()
    G.add_nodes_from([0, 1])
    out = assign_random_edge_weights(G)
    assert out is G


def test_assign_random_edge_weights_inplace_and_copy():
    G = nx.Graph()
    G.add_edge(0, 1)

    out = assign_random_edge_weights(G, weight_range=(1, 2), inplace=False)
    assert out is not G
    assert "weight" in out[0][1]
    assert 1 <= out[0][1]["weight"] <= 2
    assert "weight" not in G[0][1]

    out_inplace = assign_random_edge_weights(G, weight_range=(2, 3), inplace=True)
    assert out_inplace is G
    assert 2 <= G[0][1]["weight"] <= 3


# -------------------------------------------------------------------------------------------------
# color_conversions.convert_to_rgb_batch
# -------------------------------------------------------------------------------------------------

def test_convert_to_rgb_batch_invalid_inputs():
    with pytest.warns(UserWarning, match="Expected a dictionary of colors"):
        assert convert_to_rgb_batch(["red"]) == {}

    assert convert_to_rgb_batch({"a": None, "b": None}) == {}


# -------------------------------------------------------------------------------------------------
# graphvisualization internal branches
# -------------------------------------------------------------------------------------------------

@pytest.fixture
def small_viz():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G)
    viz._is_3d = False
    return viz


def test_arrow_spec_invalid_type(small_viz):
    with pytest.raises(ValueError):
        small_viz.arrow_params = "bad"


def test_arrow_spec_invalid_keys(small_viz):
    small_viz.arrow_params = {"offset_fraction": 0.3, "bad_key": 1}

    with pytest.warns(UserWarning, match="Ignoring invalid arrow parameters"):
        small_viz._process_arrow_spec()

    assert small_viz.arrow_spec["offset_fraction"] == 0.3
    assert "bad_key" not in small_viz.arrow_spec


def test_validate_pos_failures(small_viz):
    assert small_viz._validate_pos("nope") is False
    assert small_viz._validate_pos({0: (0, 0)}) is False
    assert small_viz._validate_pos({0: (0,), 1: (0, 0)}) is False


def test_cache_array_attribute_length_mismatch(small_viz):
    small_viz.node_size = np.array([1, 2, 3])
    with pytest.warns(UserWarning, match="Array length for `node_size` does not match"):
        small_viz._cache_array_attribute("node_size")
    assert not hasattr(small_viz, "_node_size_array")

    small_viz.node_size = np.array([4, 5])
    small_viz._cache_array_attribute("node_size")
    assert np.array_equal(small_viz._node_size_array, np.array([4, 5]))


def test_get_attribute_value_numeric_dict_with_cmap(small_viz):
    small_viz.node_color = {0: 0.1, 1: 0.9}
    small_viz.node_cmap = "Plasma"

    color = small_viz._get_attribute_value("node_color", 0, "black", cmap=small_viz.node_cmap)

    assert isinstance(color, str)
    assert hasattr(small_viz, "_node_color_map")


def test_get_attribute_value_callable_failure(small_viz):
    def bad_func(_):
        raise RuntimeError("boom")

    small_viz.node_size = bad_func
    with pytest.warns(UserWarning, match="Function `node_size` failed"):
        value = small_viz._get_attribute_value("node_size", 0, 7)

    assert value == 7


def test_get_attribute_value_invalid_type(small_viz):
    small_viz.custom_attr = {1, 2, 3}
    with pytest.warns(UserWarning, match="Invalid format for `custom_attr`"):
        value = small_viz._get_attribute_value("custom_attr", 0, "black")

    assert value == "black"


def test_get_attribute_value_numpy_index_failure(small_viz):
    small_viz.edge_width = np.array([1.0, 2.0])
    with pytest.warns(UserWarning, match="NumPy array"):
        value = small_viz._get_attribute_value("edge_width", ("x", "y"), 3.0)

    assert value == 3.0


# -------------------------------------------------------------------------------------------------
# state_transitions additional coverage
# -------------------------------------------------------------------------------------------------

def test_state_machine_save_and_load_roundtrip(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger="ParamStateMachine")

    sm = ParamStateMachine(viz=MagicMock())
    sm.add_execution_chain("param1", "state1", ["func1"], "state2", priority=1)

    path = tmp_path / "state_machine.json"
    sm.save_configuration_to_file(path)
    assert path.exists()

    sm2 = ParamStateMachine(viz=MagicMock())
    assert sm2.load_configuration_from_file(path) is True
    assert ("param1", "state1") in sm2.state_transitions


def test_state_machine_load_missing_file(tmp_path, caplog):
    caplog.set_level(logging.CRITICAL, logger="ParamStateMachine")

    sm = ParamStateMachine(viz=MagicMock())
    missing = tmp_path / "nope.json"
    assert sm.load_configuration_from_file(missing) is False
    assert "[LOAD ERROR]" in caplog.text


def test_state_machine_show_state_machine():
    sm = ParamStateMachine(viz=MagicMock())
    sm.add_execution_chain("param1", "state1", ["func1"], "state2", priority=1)

    output = sm.show_state_machine()
    assert "param1" in output
    assert "state1" in output
    assert "['func1']" in output


def test_state_machine_debug_execution_flow_empty(caplog):
    caplog.set_level(logging.DEBUG, logger="ParamStateMachine")

    sm = ParamStateMachine(viz=MagicMock())
    sm.execution_graph.clear()
    text = sm.debug_execution_flow()
    assert "No execution dependencies found." in text


@pytest.mark.asyncio
async def test_handle_execution_error_no_recovery(caplog):
    caplog.set_level(logging.INFO, logger="ParamStateMachine")

    sm = ParamStateMachine(viz=MagicMock())
    sm.recovery_chain = []
    await sm._handle_execution_error(Exception("boom"), "f")
    assert "No recovery sequence defined" in caplog.text


@pytest.mark.asyncio
async def test_handle_execution_error_missing_recovery_function(caplog):
    caplog.set_level(logging.INFO, logger="ParamStateMachine")

    sm = ParamStateMachine(viz=MagicMock(spec=[]))
    sm.recovery_chain = ["missing_func"]
    await sm._handle_execution_error(Exception("boom"), "f")

    assert "[RECOVERY] Initiating default recovery sequence." in caplog.text
    assert "Recovery function 'missing_func' not found" in caplog.text
    assert "Execution will not be retried" in caplog.text


# -------------------------------------------------------------------------------------------------
# graphvisualization deeper coverage
# -------------------------------------------------------------------------------------------------

def test_node_traces_hidden_returns_empty(small_viz):
    small_viz.show_nodes = False
    small_viz.show_node_labels = False
    traces = small_viz._create_node_traces()
    assert traces == []


def test_node_traces_labels_only(small_viz):
    small_viz.show_nodes = False
    small_viz.show_node_labels = True
    small_viz.node_text = {0: "A", 1: "B"}
    traces = small_viz._create_node_traces()
    assert traces
    trace = traces[0]
    assert trace.marker.opacity == 0
    assert "A" in trace.text or "B" in trace.text


def test_edge_traces_grouped_by_color_and_width():
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2)])
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0), 2: (2, 0)})
    viz.show_arrows = False
    viz.edge_color = {(0, 1): "red", (1, 2): "red"}
    viz.edge_width = {(0, 1): 2.0, (1, 2): 2.0}
    viz._set_edge_color()
    viz._set_edge_width()

    traces = viz._create_edge_traces()
    assert len(traces) == 1
    assert traces[0].name == "Edges"
    assert len(traces[0].x) == 6


def test_edge_traces_multiple_groups():
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2)])
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0), 2: (2, 0)})
    viz.show_arrows = False
    viz.edge_color = {(0, 1): "red", (1, 2): "red"}
    viz.edge_width = {(0, 1): 1.0, (1, 2): 3.0}
    viz._set_edge_color()
    viz._set_edge_width()

    traces = viz._create_edge_traces()
    assert len(traces) == 2


def test_2d_arrows_annotations():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    pos = {0: (0, 0), 1: (1, 0)}
    viz = GraphVisualization(G, pos=pos)
    viz.show_arrows = True
    viz._is_3d = False
    fig = viz.create_figure()

    assert fig.layout.annotations
    assert any(getattr(a, "name", "") == "2D Arrow" for a in fig.layout.annotations)


def test_3d_arrows_traces():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G)
    viz.show_arrows = True
    viz._is_3d = True
    fig = viz.create_figure()

    assert any(trace.name == "3D Arrow" for trace in fig.data)


def test_signal_traces_added_and_rescaled():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()

    viz.set_signal({0: 1.0, 1: 2.0})
    signal_edges = [t for t in viz.fig.data if t.name.startswith("Signal Edge ")]
    assert signal_edges

    before_y = list(signal_edges[0].y)
    viz.signal_height_scalefactor = 2.0
    viz._rescale_signal_positions()
    signal_edges_after = [t for t in viz.fig.data if t.name.startswith("Signal Edge ")]
    after_y = list(signal_edges_after[0].y)
    assert before_y != after_y


def test_update_nodes_only_replaces_traces():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()
    original_count = len(viz.fig.data)

    viz.node_color = "red"
    viz._update_nodes_only()
    assert len(viz.fig.data) >= original_count
    assert any(trace.name == "Nodes" for trace in viz.fig.data)

def test_update_nodes_only_preserves_edge_trace_object():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()
    edge_trace_before = next(t for t in viz.fig.data if t.name.startswith("Edges"))

    viz.node_color = "red"
    viz._update_nodes_only()
    edge_trace_after = next(t for t in viz.fig.data if t.name.startswith("Edges"))

    assert edge_trace_after is edge_trace_before

def test_update_nodes_only_skips_when_unchanged():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()

    viz._update_nodes_only()
    node_trace_before = next(t for t in viz.fig.data if t.name == "Nodes")

    viz._update_nodes_only()
    node_trace_after = next(t for t in viz.fig.data if t.name == "Nodes")

    assert node_trace_after is node_trace_before

def test_update_signal_only_skips_when_unchanged():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()
    viz.set_signal({0: 1.0, 1: 2.0})

    viz._update_signal_only()
    signal_traces_before = [t for t in viz.fig.data if t.name.startswith("Signal Node ")]

    viz._update_signal_only()
    signal_traces_after = [t for t in viz.fig.data if t.name.startswith("Signal Node ")]

    assert signal_traces_after[0] is signal_traces_before[0]

def test_update_edges_only_skips_when_unchanged():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)}, cache_edge_traces=True)
    viz.create_figure()

    viz._update_edges_only()
    edge_trace_before = next(t for t in viz.fig.data if t.name.startswith("Edges"))

    viz._update_edges_only()
    edge_trace_after = next(t for t in viz.fig.data if t.name.startswith("Edges"))

    assert edge_trace_after is edge_trace_before

def test_selected_edge_and_arrow_updates_hide_both_when_disabled():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.show_arrows = True
    viz.create_figure()
    assert viz.fig.layout.annotations

    viz.show_edges = False
    viz.update(nodes=False, edges=True, arrows=True, signal=False)
    assert not viz.fig.layout.annotations
    assert all(not trace.name.startswith("Edges") for trace in viz.fig.data)


def test_update_arrows_only_2d():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.show_arrows = True
    viz.create_figure()
    assert viz.fig.layout.annotations

    viz._update_arrows_only()
    assert viz.fig.layout.annotations


def test_update_arrows_only_3d():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G)
    viz.show_arrows = True
    viz._is_3d = True
    viz.create_figure()

    viz._update_arrows_only()
    assert any(trace.name == "3D Arrow" for trace in viz.fig.data)


def test_update_signal_only_skips_without_signal():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()
    before_names = [trace.name for trace in viz.fig.data]

    viz._update_signal_only()
    after_names = [trace.name for trace in viz.fig.data]
    assert after_names == before_names


def test_update_signal_only_adds_traces():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()
    viz.set_signal({0: 1.0, 1: 2.0})
    viz._update_signal_only()
    assert any(trace.name.startswith("Signal Node ") for trace in viz.fig.data)


def test_update_figure_runs_all():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.create_figure()
    viz.set_signal({0: 1.0, 1: 2.0})

    viz._update_figure()
    assert any(trace.name == "Nodes" for trace in viz.fig.data)
    assert any(trace.name.startswith("Signal Node ") for trace in viz.fig.data)

def test_update_figure_does_not_recreate_figure():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    fig = viz.create_figure()
    fig_id = id(fig)

    viz._update_figure()
    assert id(viz.fig) == fig_id

def test_refresh_display_reuses_cached_pane():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    pane = viz.view()
    pane_id = id(pane)

    viz.show_arrows = False
    viz._update_arrows_only()
    result = viz.refresh_display()

    assert result is None
    assert id(viz._plotly_pane) == pane_id
    assert viz._plotly_pane.object is viz.fig

def test_refresh_display_plotly_config_and_lasso_toggle():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.plotly_config = {"displaylogo": False}

    viz.enable_lasso_select = False
    viz.refresh_display()
    assert "lasso2d" in viz._plotly_pane.config.get("modeBarButtonsToRemove", [])
    assert "select2d" in viz._plotly_pane.config.get("modeBarButtonsToRemove", [])
    assert viz._plotly_pane.config.get("displaylogo") is False

    viz.enable_lasso_select = True
    viz.refresh_display()
    assert "lasso2d" not in viz._plotly_pane.config.get("modeBarButtonsToRemove", [])


def test_3d_camera_settings_applied():
    G = nx.Graph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G)
    viz._is_3d = True
    fig = viz.create_figure()
    assert "scene" in fig.layout
    assert "camera" in fig.layout.scene


def test_3d_arrows_autoscale_changes_size():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G)
    viz._is_3d = True
    viz.show_arrows = True

    viz.auto_scale_arrows = True
    traces_auto = viz._create_3d_arrows()

    viz.auto_scale_arrows = False
    traces_fixed = viz._create_3d_arrows()

    assert traces_auto and traces_fixed
    mag_auto = float(np.sqrt(float(traces_auto[0].u[0]) ** 2 + float(traces_auto[0].v[0]) ** 2 + float(traces_auto[0].w[0]) ** 2))
    mag_fixed = float(np.sqrt(float(traces_fixed[0].u[0]) ** 2 + float(traces_fixed[0].v[0]) ** 2 + float(traces_fixed[0].w[0]) ** 2))
    assert mag_auto != mag_fixed


def test_2d_bidirectional_arrows_are_separated():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz.show_arrows = True
    viz._is_3d = False
    viz.separate_reciprocal_edges = True

    annotations = viz._create_2d_arrows()
    assert len(annotations) == 2

    y_values = sorted(float(a["y"]) for a in annotations)
    assert y_values[0] < 0.0
    assert y_values[1] > 0.0
    x_values = sorted(float(a["x"]) for a in annotations)
    assert pytest.approx(x_values[0], abs=1e-8) == 0.5
    assert pytest.approx(x_values[1], abs=1e-8) == 0.5


def test_2d_bidirectional_arrows_keep_default_offset_when_not_separated():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz.show_arrows = True
    viz._is_3d = False
    viz.separate_reciprocal_edges = False

    annotations = viz._create_2d_arrows()
    assert len(annotations) == 2
    x_values = sorted(float(a["x"]) for a in annotations)
    assert x_values[0] < 0.5
    assert x_values[1] > 0.5
    y_values = [float(a["y"]) for a in annotations]
    assert all(abs(y) < 1e-8 for y in y_values)


def test_3d_bidirectional_edges_and_arrows_are_separated():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True
    viz.separate_reciprocal_edges = True
    viz.reciprocal_edge_curve_strength = 0.2

    edge_traces = viz._create_edge_traces()
    assert edge_traces
    x_all = [float(v) for tr in edge_traces for v in tr.x if v is not None and np.isfinite(v)]
    y_all = [float(v) for tr in edge_traces for v in tr.y if v is not None and np.isfinite(v)]
    z_all = [float(v) for tr in edge_traces for v in tr.z if v is not None and np.isfinite(v)]
    assert x_all and y_all and z_all
    # Curves must still start/end on nodes.
    assert any(abs(x - 0.0) < 1e-8 for x in x_all)
    assert any(abs(x - 1.0) < 1e-8 for x in x_all)
    assert any(abs(y - 0.0) < 1e-8 for y in y_all)
    # And reciprocal curves should bend to opposite sides.
    assert min(y_all) < 0.0 and max(y_all) > 0.0

    arrows = viz._create_3d_arrows()
    assert arrows
    arrow_y = [float(v) for v in arrows[0].y]
    assert min(arrow_y) < 0.0 and max(arrow_y) > 0.0


def test_3d_arrow_scene_normalization_changes_smoothly_with_reciprocal_separation():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True
    viz.separate_reciprocal_edges = True
    viz.normalize_3d_arrow_screen_size = True

    viz.reciprocal_edge_curve_strength = 0.0
    f0 = float(viz._arrow_scene_normalization_factor_3d())
    viz.reciprocal_edge_curve_strength = 0.05
    f1 = float(viz._arrow_scene_normalization_factor_3d())
    viz.reciprocal_edge_curve_strength = 0.10
    f2 = float(viz._arrow_scene_normalization_factor_3d())

    assert f0 <= f1 <= f2
    assert (f2 - f0) < 0.2


def test_3d_arrow_scene_normalization_is_not_driven_by_plotly_scene_ranges():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True
    viz.separate_reciprocal_edges = True
    viz.reciprocal_edge_curve_strength = 0.1
    viz.normalize_3d_arrow_screen_size = True

    f_before = float(viz._arrow_scene_normalization_factor_3d())
    fig = viz.create_figure()
    fig.update_layout(
        scene=dict(
            xaxis=dict(range=[-100, 100]),
            yaxis=dict(range=[-100, 100]),
            zaxis=dict(range=[-100, 100]),
        )
    )
    f_after = float(viz._arrow_scene_normalization_factor_3d())
    assert pytest.approx(f_after, rel=1e-12, abs=1e-12) == f_before


def test_3d_arrow_size_is_invariant_to_reciprocal_separation():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True
    viz.auto_scale_arrows = False
    viz.arrow_scale_factor = 1.0

    viz.separate_reciprocal_edges = False
    viz.reciprocal_edge_curve_strength = 0.0
    t0 = viz._create_3d_arrows()[0]
    s0 = float(t0.sizeref)
    m0 = float(np.sqrt(float(t0.u[0]) ** 2 + float(t0.v[0]) ** 2 + float(t0.w[0]) ** 2))

    viz.separate_reciprocal_edges = True
    viz.reciprocal_edge_curve_strength = 0.2
    t1 = viz._create_3d_arrows()[0]
    s1 = float(t1.sizeref)
    m1 = float(np.sqrt(float(t1.u[0]) ** 2 + float(t1.v[0]) ** 2 + float(t1.w[0]) ** 2))

    assert pytest.approx(s1, rel=1e-12, abs=1e-12) == s0
    assert pytest.approx(m1, rel=1e-12, abs=1e-12) == m0


def test_3d_arrow_scale_factor_one_uses_reduced_3d_baseline():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True
    viz.auto_scale_arrows = False
    viz.arrow_scale_factor = 1.0

    traces = viz._create_3d_arrows()
    assert traces
    tr = traces[0]
    mag = float(np.sqrt(float(tr.u[0]) ** 2 + float(tr.v[0]) ** 2 + float(tr.w[0]) ** 2))
    assert pytest.approx(float(tr.sizeref), abs=1e-12) == 0.024
    assert pytest.approx(mag, abs=1e-12) == 0.03


def test_3d_arrow_scale_widget_is_intuitive_monotonic():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True
    viz.auto_scale_arrows = False

    viz.arrow_scale_factor = 0.01
    small = viz._create_3d_arrows()[0]
    viz.arrow_scale_factor = 1.0
    mid = viz._create_3d_arrows()[0]
    viz.arrow_scale_factor = 2.0
    big = viz._create_3d_arrows()[0]

    assert float(small.sizeref) < float(mid.sizeref) < float(big.sizeref)


def test_arrow_scale_zero_hides_arrows_2d_and_3d():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    pos2 = {0: (0.0, 0.0), 1: (1.0, 0.0)}
    viz2 = GraphVisualization(G, pos=pos2)
    viz2._is_3d = False
    viz2.show_arrows = True
    viz2.arrow_scale_factor = 0.0
    assert viz2._create_2d_arrows() == []

    pos3 = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz3 = GraphVisualization(G, pos=pos3)
    viz3._is_3d = True
    viz3.show_arrows = True
    viz3.arrow_scale_factor = 0.0
    assert viz3._create_3d_arrows() == []


def test_2d_self_loop_edge_and_arrow_are_rendered():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    pos = {0: (0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = False
    viz.show_arrows = True

    edge_traces = viz._create_edge_traces()
    assert edge_traces
    xs = [float(v) for v in edge_traces[0].x if v is not None and np.isfinite(v)]
    ys = [float(v) for v in edge_traces[0].y if v is not None and np.isfinite(v)]
    assert xs and ys
    assert (max(xs) - min(xs)) > 0.0
    assert (max(ys) - min(ys)) > 0.0
    assert abs(xs[0] - 0.0) < 1e-8 and abs(ys[0] - 0.0) < 1e-8
    assert abs(xs[-1] - 0.0) < 1e-8 and abs(ys[-1] - 0.0) < 1e-8

    annotations = viz._create_2d_arrows()
    assert annotations


def test_3d_self_loop_arrow_is_on_loop_curve():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    pos = {0: (0.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True

    edge_traces = viz._create_edge_traces()
    assert edge_traces
    loop_points = [
        (float(x), float(y), float(z))
        for t in edge_traces for x, y, z in zip(t.x, t.y, t.z)
        if x is not None and np.isfinite(x)
    ]

    arrows = viz._create_3d_arrows()
    assert arrows
    for x, y, z in zip(arrows[0].x, arrows[0].y, arrows[0].z):
        px, py, pz = float(x), float(y), float(z)
        dmin = min(((px - qx) ** 2 + (py - qy) ** 2 + (pz - qz) ** 2) ** 0.5 for qx, qy, qz in loop_points)
        assert dmin < 5e-3


def test_3d_self_loop_stays_on_node_plane():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    pos = {0: (0.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True

    edges = viz._create_edge_traces()
    assert edges
    zs = [float(z) for t in edges for z in t.z if z is not None and np.isfinite(z)]
    assert zs and max(abs(z) for z in zs) < 1e-9


def test_self_loop_3d_has_visible_extent_for_single_node_graph():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    pos = {0: (0.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True

    edges = viz._create_edge_traces()
    assert edges
    xs = [float(x) for t in edges for x in t.x if x is not None and np.isfinite(x)]
    ys = [float(y) for t in edges for y in t.y if y is not None and np.isfinite(y)]
    zs = [float(z) for t in edges for z in t.z if z is not None and np.isfinite(z)]
    assert (max(xs) - min(xs)) > 0.05
    assert (max(ys) - min(ys)) > 0.05 or (max(zs) - min(zs)) > 0.05


def test_2d_self_loop_orients_away_from_incident_neighbor():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    G.add_edge(0, 1)
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = False

    (_, _), (x1, y1), _, _ = viz._self_loop_control_points_2d(0)
    # With a neighbor to the +x direction, first tangent should point away.
    assert x1 < 0.0


def test_self_loop_size_scales_with_graph_extent_for_visibility():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    G.add_node(1)
    # Large coordinate spread but only self-loop edge length is zero.
    pos = {0: (0.0, 0.0, 0.0), 1: (100.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True

    (x0, y0), (x1, y1), _, _ = viz._self_loop_control_points_2d(0)
    d = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    # extent2d ~= 100, so visibility floor from extent is ~6.
    assert d >= 5.5


def test_self_loop_scale_parameter_changes_loop_size():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    pos = {0: (0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = False

    viz.self_loop_scale = 1.0
    (_, _), (x1a, y1a), _, _ = viz._self_loop_control_points_2d(0)
    da = ((x1a - 0.0) ** 2 + (y1a - 0.0) ** 2) ** 0.5

    viz.self_loop_scale = 2.0
    (_, _), (x1b, y1b), _, _ = viz._self_loop_control_points_2d(0)
    db = ((x1b - 0.0) ** 2 + (y1b - 0.0) ** 2) ** 0.5
    assert db > da


def test_node_label_placement_uses_plotly_textposition():
    G = nx.Graph()
    G.add_node(0)
    pos = {0: (0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = False
    viz.show_nodes = True
    viz.show_node_labels = True
    viz.node_text = None

    for pos_name in (
        "top left",
        "top center",
        "top right",
        "middle left",
        "middle center",
        "middle right",
        "bottom left",
        "bottom center",
        "bottom right",
    ):
        viz.node_textposition = pos_name
        traces = viz._create_node_traces()
        node_trace = [t for t in traces if getattr(t, "name", "") == "Nodes"][0]
        assert getattr(node_trace, "textposition", None) == pos_name
        assert [t for t in traces if getattr(t, "name", "") == "Node Labels"] == []


def test_lock_scene_range_has_nonzero_z_span_for_flat_3d_graph():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    pos = {0: (0.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.lock_scene_on_update = True
    viz.create_figure()

    zr = viz.fig.layout.scene.zaxis.range
    assert zr is not None
    assert float(zr[1]) > float(zr[0])
    assert float(zr[1]) > 0.0


def test_lock_scene_range_includes_self_loop_xy_extent():
    G = nx.DiGraph()
    G.add_edge(0, 0)
    G.add_edge(0, 1)
    G.add_node(1)
    pos = {0: (1.0, 0.0, 0.0), 1: (-1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.lock_scene_on_update = True
    viz.create_figure()

    xr = viz.fig.layout.scene.xaxis.range
    assert xr is not None
    _, p1, _, _ = viz._self_loop_control_points_3d(0)
    # Locked x-range should extend past loop control point on +x side.
    assert float(xr[1]) >= float(p1[0])


def test_lock_scene_range_is_stable_vs_reciprocal_separation():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    G.add_edge(1, 0)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.lock_scene_on_update = True

    viz.separate_reciprocal_edges = False
    viz.reciprocal_edge_curve_strength = 0.0
    viz.create_figure()
    yr0 = tuple(float(v) for v in viz.fig.layout.scene.yaxis.range)

    viz.separate_reciprocal_edges = True
    viz.reciprocal_edge_curve_strength = 0.2
    viz.create_figure()
    yr1 = tuple(float(v) for v in viz.fig.layout.scene.yaxis.range)

    assert pytest.approx(yr1[0], abs=1e-12) == yr0[0]
    assert pytest.approx(yr1[1], abs=1e-12) == yr0[1]


def test_3d_arrow_size_normalization_is_independent_of_scene_range():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    pos = {0: (0.0, 0.0, 0.0), 1: (1.0, 0.0, 0.0)}
    viz = GraphVisualization(G, pos=pos)
    viz._is_3d = True
    viz.show_arrows = True
    viz.auto_scale_arrows = False
    viz.normalize_3d_arrow_screen_size = True
    viz._arrow_scene_base_span = 1.0
    viz.create_figure()
    viz.fig.update_layout(scene=dict(
        xaxis=dict(range=[0.0, 2.0]),
        yaxis=dict(range=[0.0, 0.0]),
        zaxis=dict(range=[0.0, 0.0]),
    ))
    traces_wide = viz._create_3d_arrows()

    viz.fig.update_layout(scene=dict(
        xaxis=dict(range=[0.0, 1.0]),
        yaxis=dict(range=[0.0, 0.0]),
        zaxis=dict(range=[0.0, 0.0]),
    ))
    traces_base = viz._create_3d_arrows()
    assert traces_wide and traces_base
    assert pytest.approx(float(traces_wide[0].sizeref), rel=1e-12, abs=1e-12) == float(traces_base[0].sizeref)


# -------------------------------------------------------------------------------------------------
# state_transitions deeper coverage
# -------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_state_machine_run_executes_and_transitions():
    viz = MagicMock()
    viz.f1 = AsyncMock()
    sm = ParamStateMachine(viz=viz)
    sm.add_execution_chain("param1", "state1", ["f1"], "state2", priority=0)

    await sm.param_changed("param1")
    await sm.run()

    assert viz.f1.await_count == 1
    assert sm.param_to_state["param1"] == "state2"


@pytest.mark.asyncio
async def test_param_changed_unknown_param_skipped():
    sm = ParamStateMachine(viz=MagicMock())
    await sm.param_changed("unknown")
    assert sm.execution_queue.empty()


@pytest.mark.asyncio
async def test_param_changed_deduplicates_queue():
    sm = ParamStateMachine(viz=MagicMock())
    sm.add_execution_chain("param1", "state1", [], "state1", priority=0)

    await sm.param_changed("param1")
    await sm.param_changed("param1")

    assert sm.execution_queue.qsize() == 1


@pytest.mark.asyncio
async def test_state_machine_missing_function_still_transitions():
    sm = ParamStateMachine(viz=MagicMock(spec=[]))
    sm.add_execution_chain("param1", "state1", ["missing_func"], "state2", priority=0)

    await sm.param_changed("param1")
    await sm.run()

    assert sm.param_to_state["param1"] == "state2"


@pytest.mark.asyncio
async def test_recovery_chain_success():
    viz = MagicMock()
    viz.fail = AsyncMock(side_effect=RuntimeError("boom"))
    viz.recover = AsyncMock()

    sm = ParamStateMachine(viz=viz)
    sm.add_execution_chain("param1", "state1", ["fail"], "state2", priority=0)
    sm.set_recovery_chain(["recover"])

    await sm.param_changed("param1")
    await sm.run()

    assert viz.fail.await_count == 1
    assert viz.recover.await_count >= 1


@pytest.mark.asyncio
async def test_recovery_chain_failure():
    viz = MagicMock()
    viz.fail = AsyncMock(side_effect=RuntimeError("boom"))
    viz.recover = AsyncMock(side_effect=RuntimeError("nope"))

    sm = ParamStateMachine(viz=viz)
    sm.add_execution_chain("param1", "state1", ["fail"], "state2", priority=0)
    sm.set_recovery_chain(["recover"])

    await sm.param_changed("param1")
    await sm.run()

    assert viz.fail.await_count == 1
    assert viz.recover.await_count >= 1


# -------------------------------------------------------------------------------------------------
# integration-style tests
# -------------------------------------------------------------------------------------------------

def test_integration_graphvisualization_pipeline():
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2)])
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0), 2: (2, 0)})
    viz.node_color = {0: "red", 1: "green", 2: "blue"}
    viz.edge_width = {(0, 1): 1.0, (1, 2): 3.0}
    viz.show_arrows = False
    fig = viz.create_figure()
    assert any(trace.name == "Nodes" for trace in fig.data)
    assert any(trace.name == "Edges" for trace in fig.data)


def test_integration_signal_and_arrows():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.show_arrows = True
    viz.create_figure()
    viz.set_signal({0: 1.0, 1: 2.0})
    assert any(trace.name.startswith("Signal Node ") for trace in viz.fig.data)
    assert viz.fig.layout.annotations


# -------------------------------------------------------------------------------------------------
# State machine trigger wiring (baseline characterization)
# -------------------------------------------------------------------------------------------------

class _TriggerHarness(pn.viewable.Viewer):
    pm1 = param.Action(label="+1")
    sgn = param.Boolean(default=True)
    result = param.Integer(default=0)

    def __init__(self, **params):
        super().__init__(**params)
        self.multiplier = 1
        self.state_machine = ParamStateMachine(self, trigger_mode="auto")
        self.state_machine.add_execution_chain("pm1", "READY", ["plus_1"], "READY")
        self.state_machine.add_execution_chain("sgn", "READY", ["set_multiplier"], "READY")
        self.state_machine.setup_param_triggers()

    def plus_1(self):
        self.result += self.multiplier

    def set_multiplier(self):
        self.multiplier = 1 if self.sgn else -1

    def trigger_statemachine(self, name, event=None):
        import asyncio
        asyncio.create_task(self.state_machine.param_changed(name))


@pytest.mark.asyncio
async def test_trigger_wiring_action_and_watch():
    app = _TriggerHarness()
    app.state_machine.action_debounce_s = 0.0

    # Action click: should enqueue exactly one update (debounced if double-fired)
    app.pm1()
    await asyncio.sleep(0)
    assert app.state_machine.execution_queue.qsize() == 1

    await app.state_machine.run()
    assert app.result == 1

    # Non-action param change: should enqueue and execute
    app.sgn = False
    await asyncio.sleep(0)
    assert app.state_machine.execution_queue.qsize() == 1

    await app.state_machine.run()
    # multiplier updated, action uses -1 now
    app.pm1()
    await asyncio.sleep(0)
    await app.state_machine.run()
    assert app.result == 0


# -------------------------------------------------------------------------------------------------
# Step 2 baseline: param_to_state shape
# -------------------------------------------------------------------------------------------------

def test_param_to_state_is_string():
    app = _TriggerHarness()
    assert isinstance(app.state_machine.param_to_state["pm1"], str)
    assert isinstance(app.state_machine.param_to_state["sgn"], str)


# -------------------------------------------------------------------------------------------------
# Step 3 baseline: state_sequences keying
# -------------------------------------------------------------------------------------------------

def test_state_sequences_has_only_tuple_keys():
    app = _TriggerHarness()
    tuple_keys = [k for k in app.state_machine.state_sequences.keys() if isinstance(k, tuple)]
    non_tuple_keys = [k for k in app.state_machine.state_sequences.keys() if not isinstance(k, tuple)]
    assert tuple_keys, "Expected tuple keys for execution chains."
    assert not non_tuple_keys, f"Unexpected non-tuple keys in state_sequences: {non_tuple_keys}"

# -------------------------------------------------------------------------------------------------
# Batch API: enqueue + flush
# -------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_enqueue_and_flush_run_sequence():
    app = _TriggerHarness()
    app.state_machine.action_debounce_s = 0.0

    # Enqueue the action without auto-run
    enq = await app.state_machine.enqueue("pm1")
    assert enq is True
    assert app.state_machine.execution_queue.qsize() == 1
    assert app.result == 0

    # Flush runs the queued action
    await app.state_machine.flush()
    assert app.result == 1

@pytest.mark.asyncio
async def test_enqueue_deduplicates_pending():
    app = _TriggerHarness()
    app.state_machine.action_debounce_s = 0.0

    enq1 = await app.state_machine.enqueue("pm1")
    enq2 = await app.state_machine.enqueue("pm1")
    assert enq1 is True
    assert enq2 is False
    assert app.state_machine.execution_queue.qsize() == 1


# -------------------------------------------------------------------------------------------------
# Lifecycle hooks
# -------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_lifecycle_hooks_are_called_in_order():
    events = []

    class HookHarness(pn.viewable.Viewer):
        go = param.Action(label="Go")

        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(
                self,
                trigger_mode="direct",
                auto_run=False,
                on_start=lambda: events.append("start"),
                on_finish=lambda: events.append("finish"),
                on_transition=lambda p, s, e: events.append(f"transition:{p}:{s}->{e}"),
            )
            self.sm.add_execution_chain("go", "READY", ["noop"], "READY")
            self.sm.setup_param_triggers(None)

        def noop(self):
            pass

    app = HookHarness()
    await app.sm.enqueue("go")
    await app.sm.flush()

    assert events[0] == "start"
    assert any(e.startswith("transition:go:READY->READY") for e in events)
    assert events[-1] == "finish"

@pytest.mark.asyncio
async def test_on_error_hook_called_on_exception():
    error_events = []

    class HookErrorHarness(pn.viewable.Viewer):
        go = param.Action(label="Go")

        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(
                self,
                trigger_mode="direct",
                auto_run=False,
                on_error=lambda p, s, e, exc: error_events.append((p, s, e, type(exc).__name__)),
            )
            self.sm.add_execution_chain("go", "READY", ["boom"], "READY")
            self.sm.setup_param_triggers(None)

        def boom(self):
            raise ValueError("boom")

    app = HookErrorHarness()
    await app.sm.enqueue("go")
    await app.sm.flush()

    assert error_events
    assert error_events[0][0] == "go"
    assert error_events[0][1] == "READY"

@pytest.mark.asyncio
async def test_hook_exceptions_do_not_break_run(caplog):
    class HookFailHarness(pn.viewable.Viewer):
        go = param.Action(label="Go")

        def __init__(self, **params):
            super().__init__(**params)
            def _boom():
                raise RuntimeError("hook failed")

            self.sm = ParamStateMachine(
                self,
                trigger_mode="direct",
                auto_run=False,
                on_start=_boom,
                on_finish=_boom,
                on_transition=lambda *_: _boom(),
            )
            self.sm.add_execution_chain("go", "READY", ["noop"], "READY")
            self.sm.setup_param_triggers(None)

        def noop(self):
            pass

    app = HookFailHarness()
    await app.sm.enqueue("go")
    await app.sm.flush()

    # Ensure hook errors are logged but run completes
    assert "[HOOK ERROR] on_start failed." in caplog.text
    assert "[HOOK ERROR] on_transition failed." in caplog.text
    assert "[HOOK ERROR] on_finish failed." in caplog.text


# -------------------------------------------------------------------------------------------------
# Validation report
# -------------------------------------------------------------------------------------------------

def test_validation_report_structure_and_errors():
    app = _TriggerHarness()
    sm = app.state_machine

    sm.states.update({"state1", "state2"})
    sm.state_transitions = {("p1", "state1"): "state2", ("p2", "state1"): "missing_state"}
    sm.state_sequences = {
        ("p1", "state1"): {"functions": ["f1"], "end_state": "state2", "priority": 0},
        ("p2", "state1"): {"functions": ["f2", 123], "end_state": "missing_state", "priority": 0},
    }

    report = sm.validation_report()
    assert report["valid"] is False
    assert report["invalid_transitions"]
    assert report["invalid_sequences"]

def test_validate_transitions_report_flag():
    app = _TriggerHarness()
    sm = app.state_machine

    sm.states.update({"state1", "state2"})
    sm.state_transitions = {("p1", "state1"): "state2"}
    sm.state_sequences = {("p1", "state1"): {"functions": [], "end_state": "state2", "priority": 0}}

    result = sm.validate_transitions(report=True)
    assert isinstance(result, dict)
    assert result["valid"] is True


# -------------------------------------------------------------------------------------------------
# Strict mode
# -------------------------------------------------------------------------------------------------

def test_strict_mode_raises_on_invalid_sequence():
    sm = ParamStateMachine(viz=None, strict=True)
    try:
        sm.add_execution_chain("p", "READY", "not-a-list", "READY")
    except ValueError as e:
        assert "Function sequence must be a list" in str(e)
    else:
        raise AssertionError("Expected ValueError for invalid sequence in strict mode.")


# -------------------------------------------------------------------------------------------------
# Visualization helper
# -------------------------------------------------------------------------------------------------

def test_visualize_dot_contains_edges():
    sm = ParamStateMachine(viz=None)
    sm.add_execution_chain("p", "READY", ["f1", "f2"], "READY")
    dot = sm.visualize()
    assert "digraph ParamStateMachine" in dot
    assert "\"f1\" -> \"f2\"" in dot

def test_visualize_invalid_format_raises():
    sm = ParamStateMachine(viz=None)
    try:
        sm.visualize(format="unknown")
    except ValueError as e:
        assert "format must be one of" in str(e)
    else:
        raise AssertionError("Expected ValueError for invalid format.")

def test_visualize_graphviz_optional():
    sm = ParamStateMachine(viz=None)
    sm.add_execution_chain("p", "READY", ["f1"], "READY")
    try:
        import graphviz  # type: ignore
    except Exception:
        try:
            sm.visualize(format="graphviz")
        except ImportError as e:
            assert "graphviz is required" in str(e)
        else:
            raise AssertionError("Expected ImportError when graphviz is missing.")
    else:
        obj = sm.visualize(format="graphviz")
        assert hasattr(obj, "source")

def test_visualize_panel_optional():
    sm = ParamStateMachine(viz=None)
    sm.add_execution_chain("p", "READY", ["f1"], "READY")
    try:
        import panel as pn  # type: ignore
    except Exception:
        try:
            sm.visualize(format="panel")
        except ImportError as e:
            assert "panel is required" in str(e)
        else:
            raise AssertionError("Expected ImportError when panel is missing.")
    else:
        pane = sm.visualize(format="panel")
        assert hasattr(pane, "object")


# -------------------------------------------------------------------------------------------------
# Unwatch safety
# -------------------------------------------------------------------------------------------------

def test_unset_param_triggers_without_reset_param_does_not_error():
    class _UnwatchHarness(pn.viewable.Viewer):
        a = param.Integer(default=0)

        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(self)
            self.sm.add_execution_chain("a", "READY", [], "READY")
            self.sm.setup_param_triggers(None)

    app = _UnwatchHarness()
    # Should not raise even if reset_param is not defined
    app.sm._unset_param_triggers()


def test_setup_param_triggers_idempotent_action():
    class _ActionHarness(pn.viewable.Viewer):
        go = param.Action(label="Go")
        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(self, trigger_mode="direct", auto_run=False)
            self.sm.add_execution_chain("go", "READY", ["noop"], "READY")

        def noop(self):
            pass

    app = _ActionHarness()
    app.sm.setup_param_triggers(None)
    app.sm.setup_param_triggers(None)  # Should not double-wrap

    app.go()
    assert app.sm.execution_queue.qsize() == 1


def test_wiring_state_reports_watchers_and_actions():
    class _WireHarness(pn.viewable.Viewer):
        go = param.Action(label="Go")
        x = param.Integer(default=0)

        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(self, trigger_mode="auto", auto_run=False)
            self.sm.add_execution_chain("go", "READY", ["noop"], "READY")
            self.sm.add_execution_chain("x", "READY", ["noop"], "READY")
            self.sm.setup_param_triggers(None)

        def noop(self):
            pass

    app = _WireHarness()
    state = app.sm.wiring_state()
    assert "go" in state["actions_wrapped"]
    assert "x" in state["watchers"]
    assert state["trigger_mode"] == "auto"


# -------------------------------------------------------------------------------------------------
# Heavy queue performance controls
# -------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_max_steps_per_run_stops_early():
    class _QHarness(pn.viewable.Viewer):
        a = param.Action(label="A")
        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(self, trigger_mode="direct", auto_run=False, max_steps_per_run=2)
            self.sm.add_execution_chain("a", "READY", ["noop"], "READY")
        def noop(self):
            pass

    app = _QHarness()
    app.sm.state_transitions.update({("a2", "READY"): "READY", ("a3", "READY"): "READY"})
    app.sm.state_sequences.update({
        ("a2", "READY"): {"functions": ["noop"], "end_state": "READY", "priority": 0},
        ("a3", "READY"): {"functions": ["noop"], "end_state": "READY", "priority": 0},
    })
    app.sm.param_to_state.update({"a2": "READY", "a3": "READY"})
    await app.sm.enqueue("a")
    await app.sm.enqueue("a2")
    await app.sm.enqueue("a3")
    await app.sm.run()
    assert app.sm.execution_queue.qsize() == 1

@pytest.mark.asyncio
async def test_yield_every_allows_event_loop():
    class _YieldHarness(pn.viewable.Viewer):
        a = param.Action(label="A")
        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(self, trigger_mode="direct", auto_run=False, yield_every=1)
            self.sm.add_execution_chain("a", "READY", ["noop"], "READY")
        def noop(self):
            pass

    app = _YieldHarness()
    for _ in range(3):
        await app.sm.enqueue("a")
    await app.sm.run()
    assert app.sm.execution_queue.qsize() == 0


# -------------------------------------------------------------------------------------------------
# Scheduler and event hook
# -------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_custom_scheduler_is_used():
    calls = []

    def _scheduler(coro):
        calls.append("scheduled")
        asyncio.create_task(coro)

    class _SchedHarness(pn.viewable.Viewer):
        a = param.Action(label="A")
        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(self, trigger_mode="direct", auto_run=False, scheduler=_scheduler)
            self.sm.add_execution_chain("a", "READY", ["noop"], "READY")
            self.sm.setup_param_triggers(None)
        def noop(self):
            pass

    app = _SchedHarness()
    app.a()
    await asyncio.sleep(0)
    assert calls


@pytest.mark.asyncio
async def test_event_hook_receives_events():
    events = []

    class _EventHarness(pn.viewable.Viewer):
        a = param.Action(label="A")
        def __init__(self, **params):
            super().__init__(**params)
            self.sm = ParamStateMachine(self, trigger_mode="direct", auto_run=False, event_hook=events.append)
            self.sm.add_execution_chain("a", "READY", ["noop"], "READY")
            self.sm.setup_param_triggers(None)
        def noop(self):
            pass

    app = _EventHarness()
    await app.sm.enqueue("a")
    await app.sm.run()
    kinds = {e.get("event") for e in events}
    assert "enqueued" in kinds
    assert "run_start" in kinds
    assert "transition" in kinds
    assert "run_end" in kinds


# -------------------------------------------------------------------------------------------------
# verify_consistency uses validate_transitions
# -------------------------------------------------------------------------------------------------

def test_verify_consistency_fails_on_invalid_transition():
    sm = ParamStateMachine(viz=None)
    sm.states.update({"A"})
    sm.state_transitions = {("p", "A"): "MISSING"}
    sm.state_sequences = {("p", "A"): {"functions": [], "end_state": "MISSING", "priority": 0}}
    assert sm.verify_consistency() is False

def test_verify_consistency_strict_orphan_states_raises():
    sm = ParamStateMachine(viz=None, strict=True)
    sm.states.update({"A", "B"})
    sm.state_transitions = {("p", "A"): "A"}
    sm.state_sequences = {("p", "A"): {"functions": [], "end_state": "A", "priority": 0}}
    try:
        sm.verify_consistency()
    except ValueError as e:
        assert "Orphaned states" in str(e)
    else:
        raise AssertionError("Expected strict orphan state failure.")


# -------------------------------------------------------------------------------------------------
# Parallel execution
# -------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_parallel_execution_group_runs_concurrently():
    started = set()
    barrier = asyncio.Event()

    class _ParallelViz:
        async def a(self):
            started.add("a")
            await barrier.wait()

        async def b(self):
            started.add("b")
            await barrier.wait()

    sm = ParamStateMachine(viz=_ParallelViz(), trigger_mode="direct", auto_run=False)
    sm.add_execution_chain("go", "READY", [["a", "b"]], "READY")

    task = asyncio.create_task(sm._execute_function_sequence([["a", "b"]]))

    for _ in range(10):
        if started == {"a", "b"}:
            break
        await asyncio.sleep(0)

    assert started == {"a", "b"}
    barrier.set()
    await task

@pytest.mark.asyncio
async def test_parallel_execution_concurrency_speed():
    import time

    class _ParallelViz:
        async def a(self):
            await asyncio.sleep(0.05)
        async def b(self):
            await asyncio.sleep(0.05)

    sm = ParamStateMachine(viz=_ParallelViz(), trigger_mode="direct", auto_run=False)
    sm.add_execution_chain("go", "READY", [["a", "b"]], "READY")

    t0 = time.monotonic()
    await sm._execute_function_sequence([["a", "b"]])
    dt = time.monotonic() - t0

    # Parallel group should complete in < 0.09s (not ~0.10s+)
    assert dt < 0.09


# -------------------------------------------------------------------------------------------------
# Step 4 baseline: function existence validation is separate from execution graph
# -------------------------------------------------------------------------------------------------

def test_missing_function_detection_does_not_depend_on_execution_graph(caplog):
    app = _TriggerHarness()
    app.state_machine.add_execution_chain("badparam", "READY", ["missing_func"], "READY")
    assert "[MISSING FUNCTION] 'missing_func' not found" in caplog.text


# -------------------------------------------------------------------------------------------------
# Step 5 baseline: optional trigger function
# -------------------------------------------------------------------------------------------------

def test_setup_param_triggers_without_trigger_function():
    app = _TriggerHarness()
    app.state_machine.setup_param_triggers(trigger_function_name=None)


@pytest.mark.asyncio
async def test_auto_run_can_be_disabled():
    app = _TriggerHarness()
    app.state_machine.auto_run = False
    await app.state_machine.param_changed("pm1")
    # Should be enqueued but not executed automatically
    assert app.state_machine.execution_queue.qsize() == 1
    assert app.result == 0
    await app.state_machine.run()
    assert app.result == 1


# -------------------------------------------------------------------------------------------------
# Step 6 baseline: prevent concurrent run loops
# -------------------------------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_run_is_serialized():
    app = _TriggerHarness()
    # enqueue two params quickly
    await app.state_machine.param_changed("pm1")
    await app.state_machine.param_changed("sgn")

    # Start two runs concurrently; second should no-op due to running flag
    await asyncio.gather(app.state_machine.run(), app.state_machine.run())
    assert app.state_machine.running is False
