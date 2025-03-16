import pytest
import networkx as nx
import numpy as np
import plotly.graph_objects as go
import warnings
import types
import panel as pn
import param
import matplotlib.pyplot as plt
from collections import defaultdict

import colorcet as cc
import colorsys
from matplotlib.colors import CSS4_COLORS

# -----------------------------------------------------------------------------------------------------------------
from alg_graphs.graphvisualization import (
    GraphVisualization
)
from alg_graphs.assign_colors_and_sizes import (
    all_values_equal, normalize_values, compute_node_size, compute_edge_width, assign_colors
)
from alg_graphs.color_conversions import (
    convert_to_rgb, convert_to_rgb_batch,
    convert_rgba_to_rgb, convert_hsl_to_rgb,
    convert_hex_to_rgb, convert_named_color_to_rgb
)
from alg_graphs.color_conversions import (
    convert_to_rgb_batch
)

@pytest.fixture
def sample_graph():
    """Returns a simple test graph."""
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2), (2, 3)])
    return G

@pytest.fixture
def graph_2d():
    """Fixture to initialize a 2D GraphVisualization object."""
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2), (2, 3)])
    graph = GraphVisualization(G)
    graph.use_3d = False  # Ensure it's a 2D graph
    return graph

@pytest.fixture
def graph_3d():
    """Fixture to initialize a 3D GraphVisualization object."""
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2), (2, 3)])
    graph = GraphVisualization(G)
    graph.use_3d = True  # Enable 3D mode
    return graph

def get_trace_by_name(graph, trace_name):
    """Helper function to retrieve a trace by its name."""
    graph.create_figure()
    return next((trace for trace in graph.fig.data if trace.name == trace_name), None)

################################################################################################


def test_gv_initialization(sample_graph):
    """Test that GraphVisualization can be instantiated without errors."""
    gv = GraphVisualization(sample_graph)
    assert gv._G is sample_graph
    assert gv.pos is not None  # Default position should be assigned

def test_gv_create_figure(sample_graph):
    """Test that create_figure() runs without errors and returns a figure."""
    gv = GraphVisualization(sample_graph)
    fig = gv.create_figure()
    
    assert fig is not None
    assert len(fig.data) > 0  # Must contain traces

def test_gv_edge_traces(sample_graph):
    """Ensure _create_edge_traces() generates valid edge traces."""
    gv = GraphVisualization(sample_graph)
    traces = gv._create_edge_traces()

    assert isinstance(traces, list)
    assert len(traces) > 0
    assert all(isinstance(t, (go.Scatter, go.Scatter3d)) for t in traces)


def test_show_nodes(graph_2d, graph_3d):
    """Test that toggling `show_nodes` affects node visibility."""
    for graph in [graph_2d, graph_3d]:
        graph.show_nodes = False
        graph._update_node_traces()  # Manually trigger update
        trace = get_trace_by_name(graph, "Nodes")
        assert trace is None, "Nodes should be hidden"

        graph.show_nodes = True
        graph._update_node_traces()  # Manually trigger update
        trace = get_trace_by_name(graph, "Nodes")
        assert trace is not None, "Nodes should be visible"


def test_node_cmap(graph_2d, graph_3d):
    """Test that `node_cmap` sets the colormap correctly."""
    for graph in [graph_2d, graph_3d]:
        graph.node_cmap = "plasma"
        graph._update_node_color()  # Manually trigger update
        assert graph.node_cmap == "plasma", "node_cmap should be 'plasma'"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("size_value", [15, 20.5, {0: 10, 1: 15, 2: 20, 3: 25}, lambda node: node * 5])
def test_node_size(graph_2d, graph_3d, size_value):
    """Test `node_size` with int, float, dict, and function."""
    for graph in [graph_2d, graph_3d]:
        graph.node_size = size_value
        graph._set_node_size()
        graph._update_nodes_only()  # ✅ Force update

        trace = get_trace_by_name(graph, "Nodes")
        assert trace is not None, "Node trace should exist"

        if isinstance(size_value, (int, float)):
            assert all(size == size_value for size in trace.marker.size), f"Node size should be {size_value}"
        elif isinstance(size_value, dict):
            expected_sizes = [size_value.get(node, 10) for node in graph.node_list]
            assert list(trace.marker.size) == expected_sizes, "Node sizes should match dictionary mapping"
        elif callable(size_value):
            expected_sizes = [size_value(node) for node in graph.node_list]
            assert list(trace.marker.size) == expected_sizes, "Node sizes should match function output"


# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("color_value, cmap_value, expected_type", [
    ("red", None, str),  # ✅ Single color (no colormap)
    ("blue", None, str),
    ({0: "green", 1: "blue", 2: "red", 3: "yellow"}, None, dict),  # ✅ Dictionary-based colors
    (lambda node: "cyan" if node % 2 == 0 else "magenta", None, types.FunctionType),  # ✅ Function-based colors
    ({0: 0.1, 1: 0.5, 2: 0.9, 3: 1.0}, "Plasma", dict),  # ✅ Numeric values with colormap
])
def test_node_color(graph_2d, graph_3d, color_value, cmap_value, expected_type):
    """Test `node_color` with and without colormap (`node_cmap`)."""
    for graph in [graph_2d, graph_3d]:
        graph.node_color = color_value
        if cmap_value:
            graph.node_cmap = cmap_value  # ✅ Apply colormap if provided

        graph._set_node_color()  # ✅ Ensure colors update
        graph._update_nodes_only()  # ✅ Update traces

        traces = [get_trace_by_name(graph, "Nodes")]
        assert traces, "At least one node trace should exist"

        for trace in traces:
            assert isinstance(trace.marker.color, str), f"Expected a single color, but got {type(trace.marker.color)}"
            actual_color = convert_to_rgb(trace.marker.color)

            if isinstance(color_value, str):
                expected_color = convert_to_rgb(color_value)
                assert actual_color == expected_color, f"Expected {expected_color}, got {actual_color}"

            elif isinstance(color_value, dict):
                with warnings.catch_warnings(record=True) as caught_warnings:
                    warnings.simplefilter("always")  # Ensure all warnings are caught

                    expected_batch_colors = assign_colors(color_value, cmap_value)  # ✅ Use assign_colors()

                    assert actual_color in expected_batch_colors.values(), f"Unexpected color {actual_color}, expected one of {expected_batch_colors.values()}"

            elif callable(color_value):
                expected_batch_colors = {convert_to_rgb(color_value(node)) for node in graph.node_list}
                assert actual_color in expected_batch_colors, f"Unexpected color {actual_color}, expected one of {expected_batch_colors}"
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("opacity_value", [0.3, 0.9, {0: 0.2, 1: 0.5, 2: 0.7, 3: 1.0}, lambda node: 0.5 if node % 2 == 0 else 0.8])
def test_node_opacity(graph_2d, graph_3d, opacity_value):
    """Test `node_opacity` with float, dict, and function."""
    for graph in [graph_2d, graph_3d]:
        graph.node_opacity = opacity_value
        graph._update_node_traces()  # ✅ Correct update function
        trace = get_trace_by_name(graph, "Nodes")

        if isinstance(opacity_value, float):
            assert trace.marker.opacity == opacity_value, f"Node opacity should be {opacity_value}"
        elif isinstance(opacity_value, dict):
            expected_opacity = [opacity_value.get(node, 1.0) for node in graph.node_list]
            assert list(trace.marker.opacity) == expected_opacity, "Node opacity should match dictionary mapping"
        elif callable(opacity_value):
            expected_opacity = [opacity_value(node) for node in graph.node_list]
            assert list(trace.marker.opacity) == expected_opacity, "Node opacity should match function output"

@pytest.mark.parametrize("label_value", [True, False])
def test_node_labels(graph_2d, graph_3d, label_value):
    """Test that `node_labels` toggles label visibility."""
    for graph in [graph_2d, graph_3d]:
        graph.node_labels = label_value
        graph._update_node_labels()  # ✅ Correct update function
        graph.create_figure()

        if label_value:
            assert any("Node" in annotation.text for annotation in graph.fig.layout.annotations), "Node labels should be visible"
        else:
            assert not graph.fig.layout.annotations, "Node labels should be hidden"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("show_nodes", [True, False])
@pytest.mark.parametrize("show_labels", [True, False])
@pytest.mark.parametrize("text_position", ["top right", "middle center", "bottom left"])
@pytest.mark.parametrize("text_font", [
    {"color": "black", "size": 12, "family": "Arial"}, 
    {"color": "red", "size": 16, "family": "Courier New"}
])
@pytest.mark.parametrize("node_text", [
    None, 
    "Fixed Label", 
    {0: "Node 0", 1: "Node 1", 2: "Node 2", 3: "Node 3"},
    lambda node: f"Node {node}"
])
def test_node_display_settings(graph_2d, graph_3d, show_nodes, show_labels, text_position, text_font, node_text):
    """Test `show_nodes` and `show_node_labels` settings independently."""
    for graph in [graph_2d, graph_3d]:
        graph.show_nodes = show_nodes
        graph.show_node_labels = show_labels
        graph.node_textposition = text_position
        graph.node_textfont = text_font
        graph.node_text = node_text  # ✅ Ensure custom labels are set

        graph.create_figure()
        graph._create_node_traces()  # ✅ Ensure traces are created
        graph._update_nodes_only()  # ✅ Ensure parameter updates take effect

        # 🔎 **Extract traces**
        node_traces = [trace for trace in graph.fig.data if trace.name == "Nodes"]

        # ✅ Case 1: If both `show_nodes=False` and `show_node_labels=False`, traces should be empty
        if not show_nodes and not show_labels:
            assert not node_traces, "❌ No nodes or labels should be created when both are disabled."
            continue  # Skip remaining checks

        # ✅ Case 2: If `show_nodes=True`, nodes should exist
        if show_nodes:
            assert node_traces, "❌ `show_nodes=True`, but no nodes were found."
            for trace in node_traces:
                assert any(size > 0 for size in trace.marker.size), \
                    f"❌ `show_nodes=True`, but nodes have zero size: {trace.marker.size}"
                assert trace.marker.opacity > 0, \
                    f"❌ `show_nodes=True`, but nodes have zero opacity: {trace.marker.opacity}"
        else:
            # ✅ Case 3: If `show_nodes=False`, nodes should be invisible (size 0, opacity 0)
            for trace in node_traces:
                assert all(size == 0 for size in trace.marker.size), \
                    f"❌ `show_nodes=False`, but nodes have nonzero size: {trace.marker.size}"
                assert trace.marker.opacity == 0, \
                    f"❌ `show_nodes=False`, but nodes are not fully transparent: {trace.marker.opacity}"

        # ✅ Case 4: If `show_labels=True`, labels should be present
        if show_labels:
            assert node_traces, "❌ `show_node_labels=True`, but no label traces found."
            label_trace = node_traces[0]  # Assuming one "Nodes" trace
            assert label_trace.text, "❌ No labels found in `fig.data`! Labels should be visible."
        else:
            # ✅ Case 5: If `show_labels=False`, labels should be empty but nodes may exist
            for trace in node_traces:
                assert not trace.text, "❌ `show_node_labels=False`, but labels were found."

        # ✅ Case 6: Verify node text content
        if show_labels:
            label_trace = node_traces[0]  # Assuming one "Nodes" trace

            # 🔎 **Fix: Check how `node_text` is retrieved**
            retrieved_labels = [
                graph._get_attribute_value("node_text", node, "") for node in range(len(graph.node_list))
            ]
            print(f"🔍 DEBUG: Retrieved labels: {retrieved_labels}")

            if node_text is None:
                expected_labels = [""] * len(graph.node_list)
            elif isinstance(node_text, str):
                expected_labels = [node_text] * len(graph.node_list)
            elif isinstance(node_text, dict):
                expected_labels = [node_text.get(node, "") for node in range(len(graph.node_list))]
            elif callable(node_text):
                expected_labels = [node_text(node) for node in range(len(graph.node_list))]
            else:
                expected_labels = [""] * len(graph.node_list)

            actual_labels = list(label_trace.text)
            print("EGB ############################################# ", actual_labels)
            print("EGB ########################################>>>>> ", expected_labels)

            assert actual_labels == expected_labels, \
                f"❌ Expected node labels {expected_labels}, got {actual_labels}"

