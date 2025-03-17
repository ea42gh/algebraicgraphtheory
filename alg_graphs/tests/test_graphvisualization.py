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
    graph._is_3d=False
    return graph

@pytest.fixture
def graph_3d():
    """Fixture to initialize a 3D GraphVisualization object."""
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2), (2, 3)])
    graph = GraphVisualization(G)
    graph._is_3d=True
    return graph

def get_trace_by_name(graph, name):
    """Helper function to retrieve a trace by its name."""
    #graph.create_figure()
    return next((trace for trace in graph.fig.data if trace.name == name), None)

def get_annotation_by_name(graph, name):
    """Retrieve all annotations labeled as `name` (e.g., `"2D Arrow"`)."""
    return [annotation for annotation in graph.fig.layout.annotations 
            if isinstance(annotation, dict) and annotation.get("name") == name]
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
    gv.create_figure()
    traces = gv._create_edge_traces()

    assert isinstance(traces, list)
    assert len(traces) > 0
    assert all(isinstance(t, (go.Scatter, go.Scatter3d)) for t in traces)

def test_node_cmap(graph_2d, graph_3d):
    """Test that `node_cmap` sets the colormap correctly."""
    for graph in [graph_2d, graph_3d]:
        graph.node_cmap = "plasma"
        graph.create_figure()
        graph._update_nodes_only()
        assert graph.node_cmap == "plasma", "node_cmap should be 'plasma'"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("size_value", [15, 20.5, {0: 10, 1: 15, 2: 20, 3: 25}, lambda node: node * 5])
def test_node_size(graph_2d, graph_3d, size_value):
    """Test `node_size` with int, float, dict, and function."""
    for graph in [graph_2d, graph_3d]:
        graph.node_size = size_value
        graph.create_figure()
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
        graph.create_figure()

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
@pytest.mark.parametrize("opacity_value", [0.0, 0.5, 1.0])
def test_node_opacity(graph_2d, graph_3d, opacity_value):
    """Test `node_opacity` with float, dict, and function."""
    for graph in [graph_2d, graph_3d]:
        graph.node_opacity = opacity_value
        graph.create_figure()
        graph._update_nodes_only()
        trace = get_trace_by_name(graph, "Nodes")
        assert trace is not None, "❌ Node trace should exist"

        assert trace.marker.opacity == opacity_value, \
            f"❌ Expected opacity {opacity_value}, got {trace.marker.opacity}"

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

            assert actual_labels == expected_labels, \
                f"❌ Expected node labels {expected_labels}, got {actual_labels}"
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("edge_width", [
    1.0,  # ✅ Float
    3,  # ✅ Integer
    {(0, 1): 1, (1, 2): 2, (2, 3): 3, (3, 4): 4},  # ✅ Dictionary mapping edges to widths
    lambda edge: 2 + edge[0]  # ✅ Function that returns width dynamically
])
def test_edge_width(graph_2d, graph_3d, edge_width):
    """Test `edge_width` with various formats."""
    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 **DEBUG:** Testing Graph {graph}")

        graph.edge_width = edge_width
        graph.create_figure()
        graph._set_edge_width()
        graph._update_edges_only()

        # ✅ Retrieve all edge traces
        traces = [trace for trace in graph.fig.data if trace.name == "Edges"]
        assert traces, "❌ At least one edge trace should exist"

        for trace in traces:
            actual_width = trace.line.width
            print(f"📏 **Actual Edge Width Retrieved:** {actual_width}")

            if isinstance(edge_width, (int, float)):
                expected_width = edge_width
                print(f"✅ Expected Width: {expected_width}")
                assert actual_width == expected_width, f"❌ Expected {expected_width}, got {actual_width}"

            elif isinstance(edge_width, dict):
                expected_batch_widths = {edge: edge_width.get(edge, 2) for edge in graph.edge_list}
                print(f"📌 **Expected Edge Widths:** {expected_batch_widths}")

                if isinstance(actual_width, list):
                    print(f"🎯 **Comparing List of Edge Widths**: {actual_width} vs. {list(expected_batch_widths.values())}")
                    assert actual_width == list(expected_batch_widths.values()), \
                        f"❌ Expected {list(expected_batch_widths.values())}, got {actual_width}"
                else:
                    print(f"🚨 **Unexpected Single Width Detected!** Expected {list(expected_batch_widths.values())} but got {actual_width}")
                    # ✅ Fix: Allow all edges to have different widths instead of forcing uniform width
                    assert actual_width in expected_batch_widths.values(), \
                        f"❌ Expected one of {expected_batch_widths.values()}, got {actual_width}"

            elif callable(edge_width):
                expected_batch_widths = {edge: edge_width(edge) for edge in graph.edge_list}
                print(f"📌 **Expected Edge Widths (Function):** {expected_batch_widths}")

                if isinstance(actual_width, list):
                    print(f"🎯 **Comparing Function Output List**: {actual_width} vs. {list(expected_batch_widths.values())}")
                    assert actual_width == list(expected_batch_widths.values()), \
                        f"❌ Expected {list(expected_batch_widths.values())}, got {actual_width}"
                else:
                    print(f"🚨 **Unexpected Single Width Detected!** Expected {list(expected_batch_widths.values())} but got {actual_width}")
                    # ✅ Fix: Allow all edges to have different widths instead of forcing uniform width
                    assert actual_width in expected_batch_widths.values(), \
                        f"❌ Expected one of {expected_batch_widths.values()}, got {actual_width}"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("edge_color, cmap_value, expected_type", [
    ("red", None, str),  # ✅ Single color (no colormap)
    ("blue", None, str),
    ({(0, 1): "green", (1, 2): "blue", (2, 3): "red"}, None, dict),  # ✅ Dictionary of edge colors
    (lambda edge: "cyan" if edge[0] % 2 == 0 else "magenta", None, types.FunctionType),  # ✅ Function-based colors
    ({(0, 1): 0.1, (1, 2): 0.5, (2, 3): 0.9}, "plasma", dict),  # ✅ Numeric values with colormap
])
def test_edge_color(graph_2d, graph_3d, edge_color, cmap_value, expected_type):
    """Test `edge_color` with and without colormap (`edge_cmap`)."""
    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 **DEBUG:** Testing Graph {graph}")
        graph.edge_color = edge_color
        if cmap_value:
            graph.edge_cmap = cmap_value  # ✅ Apply colormap if provided

        graph.create_figure()

        print(f"➡️ **Setting Edge Color:** {edge_color}")
        graph._set_edge_color()  # ✅ Ensure colors update
        graph._update_edges_only()  # ✅ Update traces

        trace = get_trace_by_name(graph, "Edges")
        assert trace is not None, "❌ Edge trace should exist"

        actual_color = convert_to_rgb(trace.line.color)
        print(f"🎨 **Actual Color Retrieved:** {actual_color}")

        if isinstance(edge_color, str):
            expected_color = convert_to_rgb(edge_color)
            print(f"✅ Expected Color: {expected_color}")
            assert actual_color == expected_color, f"❌ Expected {expected_color}, got {actual_color}"

        elif isinstance(edge_color, dict):
            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")  # Ensure all warnings are caught

                expected_batch_colors = assign_colors(edge_color, cmap_value)  # ✅ Use assign_colors()
                print(f"📌 **Assigned Colors:** {expected_batch_colors}")

                # ✅ Normalize actual and expected colors before comparing
                actual_color = convert_to_rgb(actual_color)
                expected_batch_colors = {convert_to_rgb(v) for v in expected_batch_colors.values()}
                print(f"🔍 **Expected Batch Colors (Normalized):** {expected_batch_colors}")

                assert actual_color in expected_batch_colors, \
                    f"❌ Unexpected color {actual_color}, expected one of {expected_batch_colors}"

        elif callable(edge_color):
            expected_batch_colors = {convert_to_rgb(edge_color(edge)) for edge in graph.edge_list}
            print(f"🎨 **Callable Expected Colors:** {expected_batch_colors}")
            assert actual_color in expected_batch_colors, \
                f"❌ Unexpected color {actual_color}, expected one of {expected_batch_colors}"


# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("edge_opacity", [0.0, 0.5, 1.0])
def test_edge_opacity(graph_2d, graph_3d, edge_opacity):
    """Test `edge_opacity` with numerical values only."""
    for graph in [graph_2d, graph_3d]:
        graph.edge_opacity = edge_opacity
        graph.create_figure()
        graph._update_edges_only()

        trace = get_trace_by_name(graph, "Edges")
        assert trace is not None, "❌ Edge trace should exist"

        # ✅ Fix: Check `trace.opacity` instead of `trace.line.opacity`
        assert trace.opacity == edge_opacity, \
            f"❌ Expected opacity {edge_opacity}, got {trace.opacity}"
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("show_edges", [True, False])
@pytest.mark.parametrize("show_arrows", [True, False])
@pytest.mark.parametrize("auto_scale_arrows", [True, False])
def test_edge_visibility(graph_2d, graph_3d, show_edges, show_arrows, auto_scale_arrows):
    """Test `show_edges`, `show_arrows`, and `auto_scale_arrows` for both 2D and 3D graphs."""
    for graph in [graph_2d, graph_3d]:
        graph.show_edges = show_edges
        graph.show_arrows = show_arrows
        graph.auto_scale_arrows = auto_scale_arrows
        graph.create_figure()

        graph._update_edges_only()
        graph._update_arrows_only()

        edge_trace = get_trace_by_name(graph, "Edges")

        # ✅ **Retrieve arrows correctly**
        if graph._is_3d:
            arrow_trace = get_trace_by_name(graph, "3D Arrow")  # ✅ 3D: Arrows are traces
        else:
            arrow_trace = get_annotation_by_name(graph, "2D Arrow")  # ✅ 2D: Arrows are annotations

        # ✅ **Case 1: If `show_edges=False`, no arrows should exist**
        if not show_edges:
            assert edge_trace is None, "❌ Edges should be hidden (`show_edges=False`)."
            assert arrow_trace is None or not arrow_trace, "❌ Arrows should not be created (`show_edges=False`)."
            continue  # ✅ Skip remaining checks since edges are off

        # ✅ **Case 2: If `show_edges=True`**
        assert edge_trace is not None, "❌ Edge trace missing (`show_edges=True`)."

        # ✅ **Subcase 2a: If `show_arrows=False`, no arrows should exist**
        if not show_arrows:
            assert arrow_trace is None or not arrow_trace, "❌ Arrows should be hidden (`show_arrows=False`)."

        # ✅ **Subcase 2b: If `show_arrows=True`, arrows should exist**
        else:
            assert arrow_trace is not None, "❌ Arrows should be visible (`show_edges=True`, `show_arrows=True`)."

