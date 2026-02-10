import json
import logging
import os
import warnings

import numpy as np
import pytest
import networkx as nx
from unittest.mock import MagicMock
from unittest.mock import AsyncMock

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
    sm.debug_execution_flow()
    assert "[GRAPH EMPTY]" in caplog.text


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


def test_update_edges_only_removes_arrows_when_disabled():
    G = nx.DiGraph()
    G.add_edge(0, 1)
    viz = GraphVisualization(G, pos={0: (0, 0), 1: (1, 0)})
    viz.show_arrows = True
    viz.create_figure()
    assert viz.fig.layout.annotations

    viz.show_edges = False
    viz._update_edges_only()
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
    assert traces_auto[0].sizeref != traces_fixed[0].sizeref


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
