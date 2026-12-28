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
    graph = GraphVisualization(G, pos={node: (float(node), 0.0) for node in G})
    return graph

@pytest.fixture
def graph_3d():
    """Fixture to initialize a 3D GraphVisualization object."""
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2), (2, 3)])
    graph = GraphVisualization(G, pos={node: (float(node), 0.0, 0.0) for node in G})
    return graph

def get_trace_by_name(graph, name):
    """Helper function to retrieve a trace by its name."""
    #graph.create_figure()
    return next((trace for trace in graph.fig.data if trace.name == name), None)

def get_annotation_by_name(graph, name):
    """Retrieve all annotations labeled as `name` (e.g., `"2D Arrow"`)."""
    return [annotation for annotation in graph.fig.layout.annotations
            if annotation.name == name]
################################################################################################
@pytest.mark.parametrize("attribute, values, entity_type, default", [
    ("node_color", [
        "red", {0: "blue", 1: "green"}, lambda n: "cyan" if n % 2 == 0 else "magenta"
    ], "node", "black"),

    ("edge_width", [
        2.5, {(0, 1): 3.0, (1, 2): 4.0}, lambda e: e[0] + 0.5
    ], "edge", 1.0),

    ("edge_color", [
        "blue", {(0, 1): "red"}, lambda e: "green" if e[1] % 2 == 0 else "orange"
    ], "edge", "gray"),

    ("signal_node_size", [
        15, {0: 5, 1: 10}, lambda n: n + 2, np.array([6, 12, 18, 24])
    ], "node", 3),

    ("signal_node_color", [
        "green", {0: "red", 1: "blue"}, lambda n: "gold" if n % 2 == 0 else "silver"
    ], "node", "gray"),

    ("signal_edge_width", [
        1.5, {0: 2.5, 1: 3.0}, lambda n: 1.2 * n, np.array([1.0, 1.5, 2.0, 2.5])
    ], "node", 1.0),  # ✅ ✅ signal_edge_width is node-indexed!

    ("signal_edge_color", [
        "purple", {0: "orange"}, lambda n: "teal" if n < 2 else "pink"
    ], "node", "black"),
])
def test_graph_parameter_formats(graph_2d, graph_3d, attribute, values, entity_type, default):
    """Universal test for GraphVisualization format-flexible parameters."""
    for graph in [graph_2d, graph_3d]:
        for val in values:
            setattr(graph, attribute, val)
            graph.create_figure()

            # Only required for signal attributes
            if attribute.startswith("signal_"):
                graph.set_signal({n: n + 1 for n in graph.node_list})

            # Ensure correct indexing source
            entity_list = graph.node_list if entity_type == "node" else graph.edge_list

            for entity in entity_list:
                result = graph._get_attribute_value(attribute, entity, default)
                print(f"🧪 {attribute} | entity={entity} | result={result}")
                assert result is not None, f"❌ {attribute} failed for entity {entity} with {val}"

# ---------------------------------------------------------------------------------------------------------------------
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
    """Assert per-node colors and numeric scale data, independently of batching."""
    for graph in [graph_2d, graph_3d]:
        if cmap_value:
            graph.node_cmap = cmap_value
        graph.node_color = color_value
        graph.create_figure()
        graph._set_node_color()
        graph._update_nodes_only()
        traces = [t for t in graph.fig.data if t.name == "Nodes"]
        assert len(traces) == 1
        trace = traces[0]
        if isinstance(color_value, dict) and all(isinstance(v, (int, float)) for v in color_value.values()):
            expected = [color_value[node] for node in graph.node_list]
            np.testing.assert_array_equal(trace.marker.color, expected)
            assert (trace.marker.cmin, trace.marker.cmax) == (min(expected), max(expected))
        else:
            if isinstance(color_value, str):
                expected = [color_value] * len(graph.node_list)
            elif isinstance(color_value, dict):
                expected = [color_value[node] for node in graph.node_list]
            else:
                expected = [color_value(node) for node in graph.node_list]
            actual = trace.marker.color
            if isinstance(actual, str):
                actual = [actual] * len(graph.node_list)
            assert [convert_to_rgb(v) for v in actual] == [convert_to_rgb(v) for v in expected]
        assert list(trace.text) == [str(node) for node in graph.node_list]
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

            if node_text is None:
                expected_labels = [str(node) for node in graph.node_list]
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

        graph.edge_width = edge_width
        graph.create_figure()
        graph._set_edge_width()
        graph._update_edges_only()

        # ✅ Retrieve all edge traces
        traces = [trace for trace in graph.fig.data if trace.name == "Edges"]
        assert traces, "❌ At least one edge trace should exist"

        for trace in traces:
            actual_width = trace.line.width

            if isinstance(edge_width, (int, float)):
                expected_width = edge_width
                assert actual_width == expected_width, f"❌ Expected {expected_width}, got {actual_width}"

            elif isinstance(edge_width, dict):
                expected_batch_widths = {edge: edge_width.get(edge, 2) for edge in graph.edge_list}

                if isinstance(actual_width, list):
                    assert actual_width == list(expected_batch_widths.values()), \
                        f"❌ Expected {list(expected_batch_widths.values())}, got {actual_width}"
                else:
                    # ✅ Fix: Allow all edges to have different widths instead of forcing uniform width
                    assert actual_width in expected_batch_widths.values(), \
                        f"❌ Expected one of {expected_batch_widths.values()}, got {actual_width}"

            elif callable(edge_width):
                expected_batch_widths = {edge: edge_width(edge) for edge in graph.edge_list}

                if isinstance(actual_width, list):
                    assert actual_width == list(expected_batch_widths.values()), \
                        f"❌ Expected {list(expected_batch_widths.values())}, got {actual_width}"
                else:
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
        if cmap_value:
            graph.edge_cmap = cmap_value  # ✅ Apply colormap if provided
        graph.edge_color = edge_color

        graph.create_figure()

        graph._set_edge_color()  # ✅ Ensure colors update
        graph._update_edges_only()  # ✅ Update traces

        trace = get_trace_by_name(graph, "Edges")
        assert trace is not None, "❌ Edge trace should exist"

        actual_color = convert_to_rgb(trace.line.color)

        if isinstance(edge_color, str):
            expected_color = convert_to_rgb(edge_color)
            assert actual_color == expected_color, f"❌ Expected {expected_color}, got {actual_color}"

        elif isinstance(edge_color, dict):
            with warnings.catch_warnings(record=True) as caught_warnings:
                warnings.simplefilter("always")  # Ensure all warnings are caught

                expected_batch_colors = assign_colors(edge_color, cmap_value)  # ✅ Use assign_colors()

                # ✅ Normalize actual and expected colors before comparing
                actual_color = convert_to_rgb(actual_color)
                expected_batch_colors = {convert_to_rgb(v) for v in expected_batch_colors.values()}

                assert actual_color in expected_batch_colors, \
                    f"❌ Unexpected color {actual_color}, expected one of {expected_batch_colors}"

        elif callable(edge_color):
            expected_batch_colors = {convert_to_rgb(edge_color(edge)) for edge in graph.edge_list}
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

def test_dense_graph_mode_hides_arrows_by_default(graph_2d):
    graph_2d.show_edges = True
    graph_2d.show_arrows = True
    graph_2d.dense_graph_mode = True
    graph_2d.dense_graph_hide_arrows = True
    graph_2d.create_figure()

    graph_2d._update_edges_only()
    graph_2d._update_arrows_only()

    arrow_trace = get_annotation_by_name(graph_2d, "2D Arrow")
    assert arrow_trace is None or not arrow_trace, "❌ Arrows should be hidden in dense mode."

def test_dense_graph_mode_reduces_node_size(graph_2d):
    graph_2d.dense_graph_mode = True
    graph_2d.dense_graph_reduce_node_size = True
    graph_2d.dense_graph_node_size = 4
    graph_2d.create_figure()
    graph_2d._update_nodes_only()

    trace = get_trace_by_name(graph_2d, "Nodes")
    assert trace is not None
    assert all(size == 4 for size in trace.marker.size)

def test_dense_graph_mode_hides_signal(graph_2d):
    graph_2d.dense_graph_mode = True
    graph_2d.dense_graph_hide_signal = True
    graph_2d.create_figure()
    graph_2d.set_signal({n: 1.0 for n in graph_2d.node_list})
    graph_2d._update_signal_only()

    signal_traces = [t for t in graph_2d.fig.data if t.name.startswith("Signal Node ")]
    assert not signal_traces
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("signal_node_size", [
    10,  # ✅ Single integer size
    20.5,  # ✅ Single float size
    {(0, 1): 12, (1, 2): 15, (2, 3): 18, (3, 4): 22},  # ✅ Dictionary mapping nodes to sizes
    lambda node: 10 + node  # ✅ Function-based size assignment
])
def test_signal_node_size(graph_2d, graph_3d, signal_node_size):
    """Test `signal_node_size` with various formats."""
    for graph in [graph_2d, graph_3d]:

        # Ensure graph has nodes, otherwise, no signals can exist
        assert graph.node_list, "❌ The graph must contain nodes for signal testing!"

        graph.show_signal = True
        graph.signal_node_size = signal_node_size
        graph.create_figure()

        test_signal = {node: (node + 1) * 0.1 for node in graph.node_list}  # Arbitrary test values
        graph.set_signal(test_signal)

        graph._update_signal_only()  # ✅ Ensure updates take effect

        # ✅ Print debug info

        # ✅ Retrieve all signal node traces correctly
        traces = [trace for trace in graph.fig.data if trace.name.startswith("Signal ")]
        assert traces, f"❌ Expected at least one signal trace, but found: {[trace.name for trace in graph.fig.data]}"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("signal_node_color, cmap_value, expected_type", [
    ("blue", None, str),  # ✅ Single color
    ({0: "red", 1: "green", 2: "blue", 3: "coral"}, None, dict),  # ✅ Dictionary-based colors
    (lambda node: "cyan" if node % 2 == 0 else "magenta", None, types.FunctionType),  # ✅ Function-based colors
    ({0: 0.1, 1: 0.5, 2: 0.9, 3: 0.3}, "plasma", dict),  # ✅ Numeric values with colormap
])
def test_signal_node_color(graph_2d, graph_3d, signal_node_color, cmap_value, expected_type):
    """Test `signal_node_color` with various formats."""
    for graph in [graph_2d, graph_3d]:

        # Ensure graph has nodes, otherwise, no signals can exist
        assert graph.node_list, "❌ The graph must contain nodes for signal testing!"

        graph.show_signal = True
        if cmap_value:
            graph.signal_cmap = cmap_value  # ✅ Apply colormap if provided
        graph.signal_node_color = signal_node_color

        graph.create_figure()

        test_signal = {node: (node + 1) * 0.1 for node in graph.node_list}  # Arbitrary test values
        graph.set_signal(test_signal)

        graph._set_signal_node_color()  # ✅ Ensure colors are correctly set
        graph._update_signal_only()  # ✅ Ensure updates take effect

        # ✅ Print debug info

        # ✅ Retrieve signal node traces
        traces = [trace for trace in graph.fig.data if trace.name.startswith("Signal Node")]
        assert traces, f"❌ Expected at least one signal trace, but found: {[trace.name for trace in graph.fig.data]}"

        assert len(traces) == 1
        trace = traces[0]
        if isinstance(signal_node_color, dict) and all(isinstance(v, (int, float)) for v in signal_node_color.values()):
            np.testing.assert_array_equal(trace.marker.color, [signal_node_color[n] for n in graph.node_list])
            assert (trace.marker.cmin, trace.marker.cmax) == (min(signal_node_color.values()), max(signal_node_color.values()))
        else:
            actual = ([trace.marker.color] * len(graph.node_list) if isinstance(trace.marker.color, str)
                      else list(trace.marker.color))
            expected = ([signal_node_color] * len(graph.node_list) if isinstance(signal_node_color, str)
                        else [signal_node_color[n] if isinstance(signal_node_color, dict) else signal_node_color(n)
                              for n in graph.node_list])
            assert [convert_to_rgb(c) for c in actual] == [convert_to_rgb(c) for c in expected]
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("signal_edge_color, cmap_value, expected_type", [
    ("red", None, str),  # ✅ Single color
    ({0: "blue", 1: "green", 2: "red", 3: "purple"}, None, dict),  # ✅ Node-indexed color dict
    (lambda node: "cyan" if node % 2 == 0 else "magenta", None, types.FunctionType),  # ✅ Function over nodes
    ({0: 0.1, 1: 0.5, 2: 0.9, 3: 0.3}, "plasma", dict),  # ✅ Numeric dict + colormap
])
def test_signal_edge_color(graph_2d, graph_3d, signal_edge_color, cmap_value, expected_type):
    """Test `signal_edge_color` with various formats."""
    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 **DEBUG:** Testing Graph {graph}")

        assert graph.node_list, "❌ The graph must contain nodes for signal testing!"

        graph.show_signal = True
        if cmap_value:
            graph.signal_cmap = cmap_value

        graph.signal_edge_color = signal_edge_color
        print(f"\n🔎 TEST **DEBUG:** setting signal_edge_color {graph.signal_edge_color}")

        graph.create_figure()
        test_signal = {node: (node + 1) * 0.1 for node in graph.node_list}
        graph.set_signal(test_signal)

        graph._set_signal_edge_color()
        graph._update_signal_only()

        print("TEST Setting signal edge colors: ", signal_edge_color)
        print("TEST Cached signal edge colors: ", graph._signal_edge_color_cache)

        # 🧪 Optional debug assign_colors only if signal_edge_color is dict
        if isinstance(signal_edge_color, dict):
            print("TEST assign_colors: ", assign_colors(signal_edge_color, cmap_value))

        # ✅ Retrieve signal edge traces
        traces = [trace for trace in graph.fig.data if trace.name.startswith("Signal Edge")]
        assert traces, f"❌ Expected at least one signal edge trace, found: {[trace.name for trace in graph.fig.data]}"

        for trace in traces:
            actual_color = convert_to_rgb(trace.line.color)
            print(f"📊 Trace: {trace.name}, 🎨 Color: {actual_color}")

            if isinstance(signal_edge_color, str):
                expected_color = convert_to_rgb(signal_edge_color)
                assert actual_color == expected_color, f"❌ Expected {expected_color}, got {actual_color}"

            elif isinstance(signal_edge_color, dict):
                expected_batch = assign_colors(signal_edge_color, cmap_value)
                expected_colors = {convert_to_rgb(c) for c in expected_batch.values()}
                assert actual_color in expected_colors, f"❌ Unexpected color {actual_color}, expected one of {expected_colors}"

            elif callable(signal_edge_color):
                expected_dict = {
                    node: signal_edge_color(node) for node in graph.node_list
                }
                expected_colors = convert_to_rgb_batch(expected_dict)
                rgb_set = {convert_to_rgb(c) for c in expected_colors.values()}
                assert actual_color in rgb_set, f"❌ Unexpected color {actual_color}, expected from function output"

# ---------------------------------------------------------------------------------------------------------------------
import numpy as np
import pytest

@pytest.mark.parametrize("fixed, scalefactor", [
    (False, 2.0),  # ✅ Scale with normalized signal
    (True, 3.0),   # ✅ Fixed edge width
    (True, 0.0),   # ✅ Width = 0, still render edges
])
def test_signal_edge_scalefactor_behavior(graph_2d, graph_3d, fixed, scalefactor):
    """Test signal edge widths for fixed and scaled signal modes."""

    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 Testing Graph {graph} | fixed={fixed} | scale={scalefactor}")

        assert graph.node_list, "❌ Graph must contain nodes to test edge widths!"

        graph.show_signal = True
        graph.fixed_signal_edge_width = fixed
        graph.signal_edge_scalefactor = scalefactor

        graph.signal_node_color = "red"
        graph.signal_node_size = 10

        graph.create_figure()

        test_signal = {node: (node + 1) * 0.1 for node in graph.node_list}
        graph.set_signal(test_signal)

        traces = [trace for trace in graph.fig.data if trace.name.startswith("Signal Edge")]
        assert traces, f"❌ No signal edge traces found in {graph.fig.data}"

        if fixed:
            expected_widths = [scalefactor] * len(graph.node_list)
        else:
            signal_values = np.array([test_signal[n] for n in graph.node_list], dtype=np.float64)
            max_signal = np.max(np.abs(signal_values)) or 1.0
            normalized_signal = signal_values / max_signal
            expected_widths = (normalized_signal * scalefactor).tolist()

        actual_widths = _signal_widths_in_node_order(graph, traces)

        print(f"📏 Rendered widths: {actual_widths}")
        print(f"✅ Expected widths: {expected_widths}")

        assert np.allclose(actual_widths, expected_widths), \
            f"❌ Width mismatch: {actual_widths} vs expected {expected_widths}"

# ---------------------------------------------------------------------------------------------------------------------
def test_signal_values_dict_vs_array(graph_2d, graph_3d):
    """Ensure setting signal values via dict or ndarray yields identical visual results."""

    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 Testing Graph {graph}")

        graph.show_signal = True
        graph.signal_node_size = 15
        graph.signal_edge_width = 3.0

        # --- Generate a dict of test signal values
        signal_dict = {node: (node + 1) * 0.1 for node in graph.node_list}
        signal_array = np.array([signal_dict[node] for node in graph.node_list], dtype=np.float64)
        graph.signal_node_color = signal_dict
        graph.signal_edge_color = signal_dict
        graph.signal_cmap = "plasma"            # ✅ apply colormap to signal values

        # --- Assign signal from dict
        fig = graph.create_figure()
        graph.set_signal(signal_dict)
        graph._set_signal_node_color()
        dict_node_colors = list(graph._signal_node_color_cache.values())
        dict_signal_array = graph.signal_values.copy()

        # --- Assign signal from array
        graph.set_signal(signal_array)
        graph._set_signal_node_color()
        array_node_colors = list(graph._signal_node_color_cache.values())
        array_signal_array = graph.signal_values.copy()

        print(f"📊 Dict colors:  {dict_node_colors}")
        print(f"📊 Array colors: {array_node_colors}")

        assert np.allclose(dict_signal_array, array_signal_array), \
            f"❌ signal_values mismatch: {dict_signal_array} vs {array_signal_array}"

        assert dict_node_colors == array_node_colors, \
            f"❌ signal_node_color cache mismatch from dict vs array"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("fixed, scalefactor", [
    (False, 2.0),  # ✅ Scale normalized signal
    (True, 5.0),   # ✅ Fixed size
    (True, 0.0),   # 🚫 Skip signal node traces
])
def test_signal_node_scalefactor(graph_2d, graph_3d, fixed, scalefactor):
    """Ensure `signal_node_scalefactor` behaves correctly in both dynamic and fixed modes."""

    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 Testing Graph {graph} | fixed={fixed} | scale={scalefactor}")

        graph.show_signal = True
        graph.fixed_signal_node_size = fixed
        graph.signal_node_scalefactor = scalefactor
        graph.signal_node_color = "red"

        graph.create_figure()

        test_signal = {node: (node + 1) * 0.1 for node in graph.node_list}
        graph.set_signal(test_signal)

        traces = [trace for trace in graph.fig.data if trace.name.startswith("Signal Node")]

        if fixed and scalefactor == 0:
            # 🚫 No traces expected
            assert not traces, "❌ Expected no signal node traces when fixed=True and scale=0"
            print("✅ Correctly omitted node traces")
        else:
            assert traces, "❌ No signal node traces found when expected"
            rendered_sizes = [size for trace in traces for size in trace.marker.size]

            if fixed:
                expected_sizes = [scalefactor] * len(graph.node_list)
            else:
                signal_values = np.array([test_signal[n] for n in graph.node_list], dtype=np.float64)
                max_signal    = np.max(np.abs(signal_values)) or 1.0
                normalized_signal = signal_values / max_signal
                expected_sizes    = (normalized_signal * scalefactor).tolist()

            print(f"📏 Rendered sizes: {rendered_sizes}")
            print(f"✅ Expected sizes: {expected_sizes}")
            assert np.allclose(rendered_sizes, expected_sizes), \
                f"❌ Node size mismatch: {rendered_sizes} vs {expected_sizes}"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("fixed, scalefactor", [
    (False, 2.0),  # ✅ Scale normalized signal
    (True, 4.0),   # ✅ Fixed width = 4
    (True, 0.0),   # 🚫 No edge trace if width is zero (optional: can still draw)
])
def test_signal_edge_scalefactor(graph_2d, graph_3d, fixed, scalefactor):
    """Ensure `signal_edge_scalefactor` behaves correctly in both dynamic and fixed width modes."""

    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 Testing Graph {graph} | fixed={fixed} | scale={scalefactor}")

        graph.show_signal = True
        graph.fixed_signal_edge_width = fixed
        graph.signal_edge_scalefactor = scalefactor
        graph.signal_node_color = "red"
        graph.signal_node_size = 10

        graph.create_figure()

        test_signal = {node: (node + 1) * 0.1 for node in graph.node_list}
        graph.set_signal(test_signal)

        traces = [trace for trace in graph.fig.data if trace.name.startswith("Signal Edge")]

        if fixed and scalefactor == 0:
            # Optionally assert edge traces should still exist but be invisible (depending on renderer)
            print("ℹ️ Fixed edge width is 0 — traces may still exist but width should be 0")
            assert traces, "❌ Expected edge traces even if width is zero"
            rendered_widths = _signal_widths_in_node_order(graph, traces)
            expected_widths = [0.0] * len(graph.node_list)
        else:
            assert traces, "❌ No signal edge traces found when expected"
            rendered_widths = _signal_widths_in_node_order(graph, traces)

            if fixed:
                expected_widths = [scalefactor] * len(graph.node_list)
            else:
                signal_values = np.array([test_signal[n] for n in graph.node_list], dtype=np.float64)
                max_signal = np.max(np.abs(signal_values)) or 1.0
                normalized_signal = signal_values / max_signal
                expected_widths = (normalized_signal * scalefactor).tolist()

        print(f"📏 Rendered widths: {rendered_widths}")
        print(f"✅ Expected widths: {expected_widths}")
        assert np.allclose(rendered_widths, expected_widths), \
            f"❌ Edge width mismatch: {rendered_widths} vs {expected_widths}"

# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("scalefactor", [0.0, 1.0, 2.0])
def test_signal_height_scalefactor(graph_2d, graph_3d, scalefactor):
    """Test signal_height_scalefactor controls vertical signal lift in 2D and 3D."""
    for graph in [graph_2d, graph_3d]:
        print(f"\n🔎 Testing Graph {graph} with signal_height_scalefactor = {scalefactor}")

        graph.show_signal = True
        graph.signal_height_scalefactor = scalefactor
        graph.signal_node_color = "red"
        graph.signal_node_size = 10
        graph.signal_node_scalefactor = 1.0

        graph.create_figure()

        # Set test signal with increasing values
        test_signal = {node: (node + 1) * 0.1 for node in graph.node_list}
        graph.set_signal(test_signal)

        graph._update_signal_only()

        is_3d = graph._is_3d

        # Look at signal node traces (lifted)
        traces = [trace for trace in graph.fig.data if trace.name.startswith("Signal Node")]
        assert traces, "❌ No signal node traces found."

        assert len(traces) == 1
        trace = traces[0]
        for i in range(len(graph.node_list)):
            base_y = graph.node_y[i]
            base_z = graph.node_z[i] if is_3d else None

            # Determine expected lift
            signal_val = test_signal[graph.node_list[i]]
            max_signal = max(test_signal.values())
            normalized_height = (scalefactor * signal_val / max_signal) if max_signal > 0 else 0

            # Check signal node vertical position
            lifted = trace.y[i] if not is_3d else trace.z[i]
            expected = base_y + normalized_height if not is_3d else base_z + normalized_height

            print(f"🔍 Node {i} → Lifted: {lifted:.3f}, Expected: {expected:.3f}")
            assert np.isclose(lifted, expected), f"❌ Node {i} not lifted correctly: {lifted} vs {expected}"

# ---------------------------------------------------------------------------------------------------------------------
def _assert_array_with_nans(actual, expected):
    assert actual.shape == expected.shape, f"Shape mismatch: {actual.shape} vs {expected.shape}"
    nan_mask = np.isnan(expected)
    assert np.array_equal(np.isnan(actual), nan_mask), "NaN positions do not match"
    assert np.allclose(actual[~nan_mask], expected[~nan_mask])

def test_modify_pos_sets_node_and_edge_arrays():
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2)])
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0), 2: (1.0, 1.0)}

    gv = GraphVisualization(G, pos=pos)

    assert np.allclose(gv.node_x, np.array([0.0, 1.0, 1.0]))
    assert np.allclose(gv.node_y, np.array([0.0, 0.0, 1.0]))
    assert np.allclose(gv.node_z, np.array([0.0, 0.0, 0.0]))

    expected_edge_x = np.array([0.0, 1.0, np.nan, 1.0, 1.0, np.nan])
    expected_edge_y = np.array([0.0, 0.0, np.nan, 0.0, 1.0, np.nan])
    expected_edge_z = np.array([0.0, 0.0, np.nan, 0.0, 0.0, np.nan])

    _assert_array_with_nans(gv.edge_x, expected_edge_x)
    _assert_array_with_nans(gv.edge_y, expected_edge_y)
    _assert_array_with_nans(gv.edge_z, expected_edge_z)

def test_graph_bbox_and_avg_edge_length():
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2)])
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0), 2: (1.0, 1.0)}

    gv = GraphVisualization(G, pos=pos)

    assert gv.graph_bbox["min_x"] == 0.0
    assert gv.graph_bbox["max_x"] == 1.0
    assert gv.graph_bbox["min_y"] == 0.0
    assert gv.graph_bbox["max_y"] == 1.0
    assert gv.graph_bbox["min_z"] == 0.0
    assert gv.graph_bbox["max_z"] == 0.0
    assert np.isclose(gv.avg_edge_length, 1.0)

def test_modify_pos_preserves_visual_settings():
    G = nx.Graph()
    G.add_edges_from([(0, 1), (1, 2)])
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0), 2: (1.0, 1.0)}

    gv = GraphVisualization(G, pos=pos)
    gv.node_color = "red"
    gv.edge_color = "blue"
    gv.edge_width = 5.0
    gv.node_size = 11

    new_pos = {0: (0.0, 0.5), 1: (1.0, 0.5), 2: (1.0, 1.5)}
    gv.modify_pos(new_pos)

    assert gv.node_color == "red"
    assert gv.edge_color == "blue"
    assert gv.edge_width == 5.0
    assert gv.node_size == 11

def test_edge_trace_cache_invalidation_on_modify_pos():
    G = nx.Graph()
    G.add_edge(0, 1)
    pos = {0: (0.0, 0.0), 1: (1.0, 0.0)}
    gv = GraphVisualization(G, pos=pos, cache_edge_traces=True)

    gv.create_figure()
    traces_first = gv._create_edge_traces()
    traces_cached = gv._create_edge_traces()
    assert traces_cached is traces_first

    new_pos = {0: (0.0, 0.5), 1: (1.0, 0.5)}
    gv.modify_pos(new_pos)
    traces_after = gv._create_edge_traces()
    assert traces_after is not traces_first


@pytest.mark.parametrize("dimension", [2, 3])
def test_transaction_coalesces_layers_and_preserves_unaffected_state(monkeypatch, dimension):
    """Nested requests build each requested layer and publish the cached pane once."""
    graph = nx.path_graph(["b", "a", "c"])
    pos = {node: tuple(float(i + axis) for axis in range(dimension))
           for i, node in enumerate(graph)}
    viewer = GraphVisualization(graph, pos=pos)
    figure = viewer.create_figure()
    pane = viewer.view()
    edges = [t for t in figure.data if t.name.startswith("Edges")]
    camera = figure.layout.scene.camera.to_plotly_json()
    calls = []
    original = viewer._update_nodes_only
    def update_nodes():
        calls.append("nodes")
        return original()
    monkeypatch.setattr(viewer, "_update_nodes_only", update_nodes)
    monkeypatch.setattr(viewer, "refresh_display", lambda: calls.append("publish"))
    before = figure.to_json()
    with viewer.transaction(refresh=True):
        viewer.node_color = "red"
        viewer.update(nodes=True, edges=False, arrows=False, signal=False)
        with viewer.transaction():
            viewer.node_size = 27
            viewer.update(nodes=True, edges=False, arrows=False, signal=False, refresh=True)
        assert figure.to_json() == before
        assert calls == []
    assert calls == ["nodes", "publish"]
    assert viewer.fig is figure
    assert viewer._plotly_pane is pane
    assert figure.layout.scene.camera.to_plotly_json() == camera
    assert all(any(t is edge for t in figure.data) for edge in edges)
    np.testing.assert_array_equal(next(t for t in figure.data if t.name == "Nodes").marker.size, [27] * 3)


def test_transaction_unions_flags_once(monkeypatch):
    """Different nested layers share a single application and refresh request."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0, 0), 1: (1, 0)})
    calls = []
    monkeypatch.setattr(viewer, "_apply_update", lambda **flags: calls.append(flags))
    with viewer.transaction():
        viewer.update(nodes=True, edges=False, arrows=False, signal=False)
        with viewer.transaction(refresh=True):
            viewer.update(nodes=False, edges=True, arrows=True, signal=False)
        viewer.update(nodes=False, edges=False, arrows=False, signal=True)
    assert calls == [dict(nodes=True, edges=True, arrows=True, signal=True, refresh=True)]


def test_failed_transaction_discards_requests_and_can_retry(monkeypatch):
    """An aborted batch publishes nothing; assignments remain available for retry."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0, 0), 1: (1, 0)})
    calls = []
    monkeypatch.setattr(viewer, "_apply_update", lambda **flags: calls.append(flags))
    with pytest.raises(RuntimeError, match="abort"):
        with viewer.transaction(refresh=True):
            viewer.node_color = "red"
            viewer.update()
            raise RuntimeError("abort")
    assert calls == []
    assert viewer.node_color == "red"
    assert viewer._update_depth == 0
    assert viewer._pending_update is None
    viewer.update(nodes=True, edges=False, arrows=False, signal=False)
    assert len(calls) == 1


def test_caught_inner_failure_retains_only_outer_requests(monkeypatch):
    """A failed inner context cannot leak its invalidation flags into the outer one."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0, 0), 1: (1, 0)})
    calls = []
    monkeypatch.setattr(viewer, "_apply_update", lambda **flags: calls.append(flags))
    with viewer.transaction():
        viewer.update(nodes=True, edges=False, arrows=False, signal=False)
        with pytest.raises(ValueError):
            with viewer.transaction(refresh=True):
                viewer.update(nodes=False, edges=True, arrows=True, signal=True)
                raise ValueError("abort inner")
    assert calls == [dict(nodes=True, edges=False, arrows=False, signal=False, refresh=False)]


def test_empty_transaction_does_not_build_or_publish(monkeypatch):
    """A batching boundary alone performs no display work."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0, 0), 1: (1, 0)})
    monkeypatch.setattr(viewer, "_apply_update", lambda **flags: pytest.fail("unexpected update"))
    with viewer.transaction(refresh=True):
        pass


def test_selected_color_validation_precedes_all_trace_mutation():
    """A bad node domain must not leave the requested edge style partly applied."""
    viewer = GraphVisualization(nx.path_graph(3), pos={i: (i, 0) for i in range(3)})
    viewer.create_figure()
    before = viewer.fig.to_json()
    viewer.edge_color = "red"
    viewer.node_clim = (1, 1)
    viewer.node_color = [1, 2, 3]
    with pytest.raises(ValueError, match="node_clim"):
        with viewer.transaction(refresh=True):
            viewer.update(nodes=False, edges=True, arrows=False, signal=False)
            viewer.update(nodes=True, edges=False, arrows=False, signal=False)
    assert viewer.fig.to_json() == before
    assert viewer._pending_update is None
    viewer.node_clim = (0, 3)
    viewer.update(nodes=True, edges=True, arrows=False, signal=False)
    assert viewer.fig.to_json() != before


def test_transactions_belong_to_each_viewer(monkeypatch):
    """A deferred viewer cannot delay an independent viewer's immediate update."""
    graph = nx.path_graph(2)
    viewers = [GraphVisualization(graph, pos={0: (0, 0), 1: (1, 0)}) for _ in range(2)]
    calls = []
    for i, viewer in enumerate(viewers):
        monkeypatch.setattr(viewer, "_apply_update", lambda i=i, **flags: calls.append(i))
    with viewers[0].transaction():
        viewers[0].update()
        viewers[1].update()
        assert calls == [1]
    assert calls == [1, 0]


def _signal_widths_in_node_order(graph, traces):
    widths = np.empty(len(graph.node_list))
    for trace in traces:
        for index in trace.customdata[::3]:
            widths[int(index)] = trace.line.width
    return widths


@pytest.mark.parametrize("dimension", [2, 3])
def test_signal_batching_retains_signed_geometry_and_exact_styles(dimension):
    """Signed heights coexist with nonnegative magnitudes and exact stem styles."""
    nodes = ["c", ("a", "b"), "a", "d"]
    pos = {n: tuple(float(i + j) for j in range(dimension)) for i, n in enumerate(nodes)}
    viewer = GraphVisualization(nx.path_graph(nodes), pos=pos, fixed_signal_node_size=False,
        fixed_signal_edge_width=False, signal_node_scalefactor=12, signal_edge_scalefactor=4,
        signal_height_scalefactor=2, signal_node_color=[-2, 1, 0, -2],
        signal_edge_color=["red", "red", "blue", "red"], signal_clim=(-2, 2), signal_showscale=True)
    viewer.create_figure()
    viewer.set_signal([-2., 1., 0., -2.])
    marker = next(t for t in viewer.fig.data if t.name == "Signal Node markers")
    np.testing.assert_array_equal(marker.customdata, np.arange(4))
    np.testing.assert_array_equal(marker.marker.color, [-2, 1, 0, -2])
    np.testing.assert_allclose(marker.marker.size, [12, 6, 0, 12])
    np.testing.assert_allclose(marker.z if dimension == 3 else marker.y,
        (viewer.node_z if dimension == 3 else viewer.node_y) + np.array([-2, 1, 0, -2]))
    assert "Signal: -2" in marker.text[0]
    stems = [t for t in viewer.fig.data if t.mode == "lines" and t.name.startswith("Signal Edge ")]
    assert len(stems) == 3
    np.testing.assert_allclose(_signal_widths_in_node_order(viewer, stems), [4, 2, 0, 4])
    seen = []
    for trace in stems:
        for offset in range(0, len(trace.x), 3):
            i = int(trace.customdata[offset])
            seen.append(i)
            assert trace.x[offset + 2] is None
            assert trace.line.color == ("rgb(0,0,255)" if i == 2 else "rgb(255,0,0)")
    assert sorted(seen) == list(range(4))


def test_uniform_signal_uses_two_traces_for_many_nodes():
    """Constant styles should require one endpoint trace and one disconnected stem trace."""
    graph = nx.path_graph(1000)
    viewer = GraphVisualization(graph, pos={i: (float(i), 0.) for i in graph})
    viewer.create_figure()
    viewer.set_signal(np.ones(1000))
    traces = [t for t in viewer.fig.data if t.name.startswith("Signal ")]
    assert len(traces) == 2
    assert len(next(t for t in traces if t.mode == "markers").x) == 1000
    assert len(next(t for t in traces if t.mode == "lines").x) == 3000


@pytest.mark.parametrize("dimension", [2, 3])
def test_signal_batches_hide_show_and_transaction_preserve_other_layers(monkeypatch, dimension):
    """Repeated signal edits queue once and cannot replace graph layers or camera."""
    graph = nx.path_graph(3)
    viewer = GraphVisualization(graph, pos={i: tuple(float(i + j) for j in range(dimension)) for i in graph})
    figure = viewer.create_figure()
    graph_traces = list(figure.data)
    camera = figure.layout.scene.camera.to_plotly_json()
    calls = []
    original = viewer._update_signal_only
    def update_signal():
        calls.append(1)
        return original()
    monkeypatch.setattr(viewer, "_update_signal_only", update_signal)
    with viewer.transaction():
        viewer.set_signal([-1., 0., 1.])
        viewer.set_signal([1., 0., -1.])
        assert calls == []
    assert calls == [1]
    for hide in [True, False, True, False]:
        viewer.show_signal = not hide
        viewer.update(nodes=False, edges=False, arrows=False, signal=True)
        traces = [t for t in figure.data if t.name.startswith("Signal ")]
        assert len(traces) == (0 if hide else 2)
        assert all(any(current is trace for current in figure.data) for trace in graph_traces)
        assert figure.layout.scene.camera.to_plotly_json() == camera


@pytest.mark.parametrize("values", [[np.nan, 0], [np.inf, 0], [1j, 0], [[1], [2]]])
def test_invalid_signal_keeps_previous_data_and_display(values):
    """Reject nonfinite, complex, and nonvector signals before changing owned data."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    viewer.create_figure()
    viewer.set_signal([1., -1.])
    before = viewer.fig.to_json()
    owned = viewer.signal_values
    with pytest.raises(ValueError, match="finite real vector"):
        viewer.set_signal(values)
    assert viewer.signal_values is owned
    assert viewer.fig.to_json() == before


@pytest.mark.parametrize("count", [0, 1])
def test_signal_batch_empty_and_singleton(count):
    """Empty signals add no traces and zero singleton signals have finite geometry."""
    viewer = GraphVisualization(nx.empty_graph(count), pos={i: (float(i), 0.) for i in range(count)})
    viewer.create_figure()
    viewer.set_signal(np.zeros(count))
    signals = [t for t in viewer.fig.data if t.name.startswith("Signal ")]
    assert len(signals) == (2 if count else 0)


def test_numeric_stem_colorbar_survives_hidden_endpoints():
    """Suppressing endpoints must not lose the numeric stem scale with equal bounds."""
    viewer = GraphVisualization(nx.path_graph(3), pos={i: (float(i), 0.) for i in range(3)},
        signal_node_color=[-1., 0., 1.], signal_edge_color=[-1., 0., 1.],
        signal_node_scalefactor=0, signal_showscale=True, signal_clim=(-1, 1))
    viewer.create_figure()
    viewer.set_signal([-1., 0., 1.])
    carrier = next(t for t in viewer.fig.data if t.name == "Signal Edge color scale")
    assert carrier.marker.showscale
    assert (carrier.marker.cmin, carrier.marker.cmax) == (-1, 1)
    assert not any(t.name.startswith("Signal Node ") for t in viewer.fig.data)


def test_dense_signal_hide_show_does_not_reuse_removed_trace_cache():
    """The private signal refresh path must rebuild after dense-mode suppression."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    viewer.create_figure()
    viewer.set_signal([1., -1.])
    viewer.dense_graph_mode = True
    viewer.dense_graph_hide_signal = True
    viewer._update_signal_only()
    assert not any(t.name.startswith("Signal ") for t in viewer.fig.data)
    viewer.dense_graph_hide_signal = False
    viewer._update_signal_only()
    assert len([t for t in viewer.fig.data if t.name.startswith("Signal ")]) == 2


def test_locked_scene_includes_signed_signal_endpoints():
    """A locked 3D range must not clip stems above or below the graph plane."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0., 0.), 1: (1., 0., 0.)},
                                signal_height_scalefactor=3)
    viewer.create_figure()
    viewer.set_signal([-1., 1.])
    low, high = viewer.fig.layout.scene.zaxis.range
    assert low < -3 and high > 3


def test_renderer_camera_pane_installs_view_owned_callbacks():
    """A rendered lifecycle component installs the adapter before any interaction."""
    from bokeh.document import Document
    from alg_graphs.camera_pane import CameraPreservingPlotly

    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0., 0.), 1: (1., 0., 0.)})
    viewer.create_figure()
    pane = viewer.view()
    assert isinstance(pane, CameraPreservingPlotly)
    document = Document()
    root = pane.get_root(document)
    document.add_root(root)
    model, bootstrap = root.children
    definitions = document.to_json(deferred=False)["defs"]
    assert type(bootstrap.data).__name__ in {definition.get("name") for definition in definitions}
    assert bootstrap.data.target is model
    assert bootstrap.height == 0 and bootstrap.width == 0
    assert bootstrap.scripts["after_layout"]
    assert pane._plot_models[root.ref["id"]][0] is model
    pane._cleanup(root)
    assert not pane._camera_initializers


def test_camera_callback_ownership_is_separate_for_each_pane():
    """Independent roots own distinct initializers pointing at their own plot models."""
    from bokeh.document import Document
    from alg_graphs.camera_pane import CameraPreservingPlotly

    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0., 0.), 1: (1., 0., 0.)})
    figure = viewer.create_figure()
    panes = [CameraPreservingPlotly(figure) for _ in range(2)]
    roots = [pane.get_root(Document()) for pane in panes]
    models = [root.children[0] for root in roots]
    bootstrap = [root.children[1] for root in roots]
    assert bootstrap[0] is not bootstrap[1]
    assert all(child.data.target is model for child, model in zip(bootstrap, models))


def test_explicit_refresh_publishes_current_camera_even_for_the_same_figure():
    """An explicit refresh must sync the complete model layout after linked relayouts."""
    from bokeh.document import Document

    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0., 0.), 1: (1., 0., 0.)})
    figure = viewer.create_figure()
    pane = viewer.view()
    model = pane.get_root(Document()).children[0]
    events = []
    pane.param.watch(lambda event: events.append(event), "object")
    camera = dict(eye=dict(x=-2., y=1., z=2.))
    figure.update_layout(scene_camera=camera, scene_uirevision="explicit-reset")
    viewer.update(nodes=False, edges=False, arrows=False, signal=False, refresh=True)
    assert pane.object is figure
    assert len(events) == 1
    assert model.layout["scene"]["camera"]["eye"] == camera["eye"]
    assert model.layout["scene"]["uirevision"] == "explicit-reset"


def test_published_camera_snapshot_does_not_alias_the_mutable_figure():
    """Nested layout aliasing must not hide an explicit camera request from Panel."""
    from bokeh.document import Document

    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0., 0.), 1: (1., 0., 0.)})
    figure = viewer.create_figure()
    pane = viewer.view()
    model = pane.get_root(Document()).children[0]
    before = dict(model.layout["scene"]["camera"]["eye"])
    figure.update_layout(scene_camera_eye=dict(x=-3., y=2., z=1.))
    assert model.layout["scene"]["camera"]["eye"] == before
    viewer.refresh_display()
    assert model.layout["scene"]["camera"]["eye"] == dict(x=-3., y=2., z=1.)


@pytest.mark.parametrize("dimension", [2, 3])
def test_owned_layers_survive_renaming_reordering_and_name_collisions(dimension):
    """Layer refresh must preserve foreign traces, even when names collide."""
    import plotly.graph_objects as go
    graph = nx.DiGraph([(0, 1), (1, 0), (1, 2)])
    pos = {i: (float(i), float(i % 2)) + ((0.,) if dimension == 3 else ()) for i in graph}
    gv = GraphVisualization(graph, pos=pos, show_arrows=True)
    gv.create_figure()
    gv.set_signal([1., -2., 3.])
    ids = {t.uid for t in gv.fig.data}
    assert None not in ids and len(ids) == len(gv.fig.data)
    owned = list(gv.fig.data)
    for trace in owned:
        trace.name = "renamed by application"
    scatter = go.Scatter3d if dimension == 3 else go.Scatter
    for name in (None, "Nodes", "Edges", "Signal Node markers", "Signal Edge batch 0", "3D Arrow"):
        gv.fig.add_trace(scatter(x=[0], y=[0], name=name, meta={"application": True}))
    foreign = [t for t in gv.fig.data if t.meta == {"application": True}]
    gv.fig.data = tuple(reversed(gv.fig.data))
    gv.node_size = 27
    gv.edge_width = 4
    gv.update(refresh=False)
    assert all(any(t is other for other in gv.fig.data) for t in foreign)
    assert not any(t.name == "renamed by application" for t in gv.fig.data)
    assert {t.uid for t in gv.fig.data if t not in foreign} == ids
    gv.show_nodes = False
    gv.show_node_labels = False
    gv.show_edges = False
    gv.show_signal = False
    gv.update(refresh=False)
    assert len(gv.fig.data) == len(foreign)
    gv.show_nodes = gv.show_node_labels = gv.show_edges = gv.show_signal = True
    gv.update(refresh=False)
    assert {t.uid for t in gv.fig.data if t not in foreign} == ids
    assert list(next(t for t in gv.fig.data if gv._owns_trace(t, "nodes")).customdata) == [0, 1, 2]


def test_arrow_annotation_ownership_preserves_foreign_annotations():
    """Renamed owned arrows are replaced while colliding user annotations survive."""
    gv = GraphVisualization(nx.DiGraph([(0, 1)]), pos={0: (0., 0.), 1: (1., 1.)}, show_arrows=True)
    gv.create_figure()
    arrow_id = gv.fig.layout.annotations[0].templateitemname
    gv.fig.layout.annotations[0].name = "renamed"
    gv.fig.add_annotation(x=0, y=0, text="keep me", name="2D Arrow")
    gv.update(nodes=False, edges=False, arrows=True, signal=False, refresh=False)
    assert len(gv.fig.layout.annotations) == 2
    assert any(a.text == "keep me" for a in gv.fig.layout.annotations)
    assert any(a.templateitemname == arrow_id and a.visible for a in gv.fig.layout.annotations)
    gv.show_arrows = False
    gv.update(nodes=False, edges=False, arrows=True, signal=False, refresh=False)
    assert [a.text for a in gv.fig.layout.annotations] == ["keep me"]


def test_layer_ownership_is_local_to_renderer():
    """A trace from another renderer is an external overlay, not an owned layer."""
    a = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    b = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    a.create_figure(); b.create_figure()
    a.fig.add_trace(next(t for t in b.fig.data if b._owns_trace(t, "nodes")))
    foreign = a.fig.data[-1]
    a.node_size = 23
    a.update(nodes=True, edges=False, arrows=False, signal=False, refresh=False)
    assert any(t is foreign for t in a.fig.data)



def test_layer_ids_survive_figure_rebuild_and_json_serialization():
    """Logical layer slots retain identity across new figures in one renderer."""
    import json
    gv = GraphVisualization(nx.DiGraph([(0, 1)]), pos={0: (0., 0.), 1: (1., 1.)}, show_arrows=True)
    first = gv.create_figure()
    ids = [t.uid for t in first.data]
    annotations = [a.templateitemname for a in first.layout.annotations]
    second = gv.create_figure()
    assert first is not second
    assert [t.uid for t in second.data] == ids
    assert [a.templateitemname for a in second.layout.annotations] == annotations
    saved = json.loads(second.to_json(remove_uids=False))
    assert [t["uid"] for t in saved["data"]] == ids
    assert all(t["meta"]["alg_graphs"]["owner"] == gv._layer_owner for t in saved["data"])



def test_plotly_ids_are_css_safe_and_distinguish_2d_from_3d():
    """Plotly embeds UIDs in colorbar selectors and reuses matching trace modules."""
    import re
    gv = GraphVisualization(nx.DiGraph([(0, 1)]), pos={0: (0., 0.), 1: (1., 1.)}, show_arrows=True)
    gv.create_figure()
    ids_2d = {t.uid for t in gv.fig.data}
    gv.modify_pos({0: (0., 0., 0.), 1: (1., 1., 0.)})
    gv.create_figure()
    gv.set_signal([1., -1.])
    ids_3d = {t.uid for t in gv.fig.data}
    assert ids_2d.isdisjoint(ids_3d)
    assert all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", uid) for uid in ids_2d | ids_3d)
    assert all(t.meta["alg_graphs"]["owner"] == gv._layer_owner for t in gv.fig.data)


@pytest.mark.parametrize("mounted", [False, True])
def test_renderer_close_releases_buffers_and_preserves_caller_data(mounted):
    """Disposal releases graph/position/color/signal ownership without mutating inputs."""
    from bokeh.document import Document
    graph = nx.path_graph(3)
    pos = {i: (float(i), 0., 0.) for i in graph}
    signal = np.array([1., -2., 3.])
    gv = GraphVisualization(graph, pos=pos, node_color=signal)
    figure = gv.create_figure()
    gv.set_signal(signal)
    pane = gv.view()
    if mounted:
        pane.get_root(Document())
    external = []
    gv.param.watch(lambda e: external.append(e.new), "node_opacity")
    assert gv.close() is None
    assert gv.close() is None
    assert gv.closed and gv.fig is None and gv.signal_values is None
    assert gv._builder is None and gv._data_cache is None and gv._cache_state is None
    assert not gv._color_channels and not gv._color_inputs and not gv.node_list
    assert gv.node_x is None and gv.edge_x is None
    assert not pane._models and not pane._camera_initializers and not pane._mounts.roots
    assert pane.object is None and pane._figure is None
    assert list(graph.edges) == [(0, 1), (1, 2)] and len(pos) == 3
    np.testing.assert_array_equal(signal, [1., -2., 3.])
    gv.node_opacity = .5
    assert external == [.5]
    figure.update_layout(title="Caller still owns this figure")
    assert figure.layout.title.text == "Caller still owns this figure"


@pytest.mark.parametrize("entry", ["update", "create_figure", "set_signal", "modify_pos", "view", "refresh_display", "transaction"])
def test_renderer_public_rendering_entry_points_reject_use_after_close(entry):
    """A disposed renderer must never rebuild released graph buffers."""
    gv = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    gv.close()
    with pytest.raises(RuntimeError, match="closed"):
        if entry == "transaction":
            with gv.transaction(): pass
        elif entry == "set_signal": gv.set_signal([1., 2.])
        elif entry == "modify_pos": gv.modify_pos({0: (0., 0.), 1: (1., 0.)})
        else: getattr(gv, entry)()


def test_renderer_close_discards_pending_transaction():
    """Closing during a transaction, including an exception, must not resurrect work."""
    gv = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    with pytest.raises(ValueError):
        with gv.transaction():
            gv.update(refresh=True)
            gv.close()
            raise ValueError("aborted")
    assert gv.closed and gv._pending_update is None and gv.fig is None
    assert gv._update_depth == 0


def test_renderer_final_mount_cleanup_closes_and_preserves_other_mounts():
    """Only final view/session teardown closes a renderer with multiple roots."""
    from bokeh.document import Document
    import panel as pn
    gv = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    pane = gv.view()
    docs = [Document(), Document()]
    roots = [pane.get_root(doc) for doc in docs]
    pane._cleanup(roots[0])
    assert not gv.closed and len(pane._models) == 1
    assert roots[0].id not in pn.state._views
    callback = pane._mounts.roots[roots[1].id][2]
    callback(None)
    assert gv.closed and not pane._models
    assert roots[1].id not in pn.state._views
    assert all(not doc.session_destroyed_callbacks for doc in docs)


def test_closed_renderer_and_pane_are_collectible_with_retained_figure():
    """Panel's monkey-patched figure methods must not retain a closed pane/viewer."""
    import gc, weakref
    from bokeh.document import Document
    gv = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    figure = gv.create_figure()
    pane = gv.view()
    root = pane.get_root(Document())
    references = [weakref.ref(gv), weakref.ref(pane)]
    gv.close()
    del gv, pane
    gc.collect()
    assert all(reference() is None for reference in references)
    assert figure.data and not root.children


def test_pane_disposal_preserves_a_replaced_application_figure_hook():
    """Cleanup restores only figure hooks still installed by this pane."""
    gv = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    figure = gv.create_figure()
    gv.view()
    custom = lambda *args, **kwargs: None
    figure._send_relayout_msg = custom
    gv.close()
    assert figure._send_relayout_msg is custom



def test_renderer_close_empties_retained_plot_models_and_bootstrap_targets():
    """Closed Bokeh models cannot retain numerical buffers even when callers keep them."""
    from bokeh.document import Document
    gv = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    pane = gv.view()
    root = pane.get_root(Document())
    model, bootstrap = root.children
    sources = list(model.data_sources)
    gv.close()
    assert not root.children and not model.data and not model.data_sources
    assert all(not source.data for source in sources)
    assert bootstrap.data.target is None
    assert not pane._camera_wrappers


@pytest.mark.parametrize("dimension", [2, 3])
def test_node_updates_keep_array_payloads_and_ordered_selection_identity(dimension):
    """Avoid recursive list validation without losing hover/selection ordering."""
    nodes = ["last", ("tuple", 2), 17]
    graph = nx.path_graph(nodes)
    pos = {node: tuple(float(i + j) for j in range(dimension)) for i, node in enumerate(nodes)}
    viewer = GraphVisualization(graph, pos=pos, node_color=[0., 1., 2.],
                                node_size={node: 9 + i for i, node in enumerate(nodes)})
    try:
        viewer.create_figure()
        for cmap in ["hot", "viridis"]:
            viewer.node_cmap = cmap
            viewer.update(nodes=True, edges=False, arrows=False, signal=False)
            trace = next(t for t in viewer.fig.data if viewer._owns_trace(t, "nodes"))
            assert isinstance(trace.marker.size, np.ndarray)
            assert isinstance(trace.hovertext, np.ndarray)
            np.testing.assert_array_equal(trace.marker.size, [9, 10, 11])
            np.testing.assert_array_equal(trace.hovertext, [str(node) for node in nodes])
            np.testing.assert_array_equal(trace.customdata, [0, 1, 2])
            np.testing.assert_array_equal(trace.marker.color, [0., 1., 2.])
    finally:
        viewer.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("styles", [1, 4])
def test_edge_array_updates_preserve_curve_loop_gaps_and_panel_buffers(dimension, styles):
    """Numeric transport buffers preserve exact reciprocal curves and self-loop gaps."""
    from bokeh.document import Document
    graph = nx.DiGraph([("v", "v"), ("v", "u"), ("u", "v"), ("u", "u")])
    pos = {"v": (0.,) * dimension, "u": (1.,) * dimension}
    viewer = GraphVisualization(graph, pos=pos, edge_color=np.arange(4) % styles,
                                separate_reciprocal_edges=True, show_arrows=False)
    try:
        viewer.create_figure()
        before = [t for t in viewer.fig.data if viewer._owns_trace(t, "edges")]
        expected = [[np.asarray(getattr(t, axis), dtype=float) for axis in "xyz"[:dimension]] for t in before]
        viewer.edge_cmap = "hot"
        viewer.update(nodes=False, edges=True, arrows=False, signal=False)
        after = [t for t in viewer.fig.data if viewer._owns_trace(t, "edges")]
        assert len(after) == len(before)
        for trace, coordinates in zip(after, expected):
            for axis, original in zip("xyz"[:dimension], coordinates):
                values = getattr(trace, axis)
                assert isinstance(values, np.ndarray) and values.dtype == np.dtype("float64")
                np.testing.assert_array_equal(values, original)
                assert np.isnan(values[-1])
                assert np.isnan(values).sum() == (4 if styles == 1 else 1)
                assert np.isfinite(values[~np.isnan(values)]).all()
            assert not trace.connectgaps
        from alg_graphs.camera_pane import CameraPreservingPlotly
        pane = CameraPreservingPlotly(viewer.fig, link_figure=False)
        root = pane.get_root(Document())
        model = pane._plot_models[root.ref["id"]][0]
        for index, trace in enumerate(viewer.fig.data):
            if viewer._owns_trace(trace, "edges"):
                for axis in "xyz"[:dimension]:
                    np.testing.assert_array_equal(model.data_sources[index].data[axis][0], getattr(trace, axis))
        pane.close()
    finally:
        viewer.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_palette_publication_sends_no_unchanged_nan_separated_geometry(dimension):
    """NaN separators must not dirty unchanged edge buffers during palette publication."""
    from bokeh.document import Document
    from bokeh.models import ColumnDataSource
    from alg_graphs.benchmarks import Workload, make_graph, make_positions, make_gui
    cfg = Workload(nodes=25, dimension=dimension, styles=4)
    graph = make_graph(cfg)
    gui = make_gui(graph, make_positions(graph, cfg), cfg)
    doc = Document()
    root = gui.view().get_root(doc)
    doc.add_root(root)
    events = []
    doc.on_change(events.append)
    try:
        model = gui._pane._plot_models[root.ref["id"]][0]
        for cmap in ["hot", "viridis"]:
            events.clear()
            gui._node_cmap_widget.value = cmap
            assert not [e for e in events if isinstance(getattr(e, "model", None), ColumnDataSource)]
            nodes = next(i for i, t in enumerate(gui.vis.fig.data) if gui.vis._owns_trace(t, "nodes"))
            assert model.data[nodes]["marker"]["colorscale"] == [list(stop) for stop in gui.vis._color_channels["node_color"].palette.stops]
        # A true geometry change must still reach the model, including moved gaps.
        events.clear()
        moved = {n: tuple(np.asarray(p) + .25) for n, p in gui.pos.items()}
        gui.pos = moved
        gui.update(rebuild=True)
        assert [e for e in events if isinstance(getattr(e, "model", None), ColumnDataSource)]
        for i, trace in enumerate(gui.vis.fig.data):
            if gui.vis._owns_trace(trace, "edges"):
                for axis in "xyz"[:dimension]:
                    np.testing.assert_array_equal(model.data_sources[i].data[axis][0], getattr(trace, axis))
    finally:
        gui.close()


@pytest.mark.parametrize("before, after, changed", [
    ([1., np.nan, 2.], [1., np.nan, 2.], False),
    ([1., np.nan, 2.], [1., np.nan, 3.], True),
    ([1., np.nan, 2.], [1., 2., np.nan], True),
    ([1., np.nan, 2.], [1., 0., 2.], True),
    (np.array([1.], dtype="float32"), np.array([1.], dtype="float64"), True),
    ([], [], False),
    ([1., 2.], [[1., 2.]], True),
    ([1, 2], [1, 2], False),
    ([True, False], [True, True], True),
    (["a", "b"], ["a", "b"], False),
])
def test_pane_source_equality_preserves_real_edits_shapes_and_dtypes(before, after, changed):
    """Skip identical NaN gaps while forwarding changed points, shapes and wire dtypes."""
    from bokeh.models import ColumnDataSource
    from alg_graphs.camera_pane import CameraPreservingPlotly
    pane = CameraPreservingPlotly(None, link_figure=False)
    source = ColumnDataSource(data={"x": [np.asarray(before)]})
    trace = {"x": np.asarray(after)}
    try:
        assert pane._update_data_sources(source, trace) == changed
        np.testing.assert_array_equal(source.data["x"][0], np.asarray(after))
        assert source.data["x"][0].dtype == np.asarray(after).dtype
        assert "x" not in trace
    finally:
        pane.close()


def test_pane_source_equality_removes_stale_nested_columns():
    """Deleted array properties must not survive when marker styling changes shape."""
    from bokeh.models import ColumnDataSource
    from alg_graphs.camera_pane import CameraPreservingPlotly
    pane = CameraPreservingPlotly(None, link_figure=False)
    source = ColumnDataSource(data={"x": [np.array([1., np.nan])], "marker.color": [np.array([1., 2.])]})
    marker = {"color": "red"}
    trace = {"x": np.array([1., np.nan]), "marker": marker}
    try:
        assert pane._update_data_sources(source, trace)
        assert list(source.data) == ["x"]
        assert trace == {"marker": {"color": "red"}}
        assert marker == {"color": "red"}
    finally:
        pane.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("entry", ["update", "create"])
def test_arrow_parameters_reach_rendered_opacity_and_position(dimension, entry):
    """Explicit updates and create kwargs resolve fresh arrow specs before drawing."""
    graph = nx.DiGraph([("left", "right")])
    pos = {"left": (0., 0., 0.)[:dimension], "right": (2., 0., 0.)[:dimension]}
    viz = GraphVisualization(graph, pos=pos, show_arrows=True)
    try:
        viz.create_figure()
        base = {key: next(t for t in viz.fig.data if viz._owns_trace(t, key)) for key in ("nodes", "edges")}
        settings = {"arrow_opacity": 0.25, "offset_fraction": 0.3,
                    "head_size": 2.0, "shaft_length": 0.15, "arrow_width": 2.0, "style": 2}
        if entry == "create":
            viz.create_figure(arrow_params=settings)
        else:
            viz.arrow_params = settings
            viz.update(nodes=False, edges=False, arrows=True, signal=False)
            assert all(any(t is trace for t in viz.fig.data) for trace in base.values())
        if dimension == 2:
            arrow, = [a for a in viz.fig.layout.annotations if viz._owns_arrow_annotation(a)]
            assert arrow.opacity == 0.25
            assert arrow.x == pytest.approx(0.6)
            assert arrow.ax == pytest.approx(0.45)
            assert arrow.arrowsize == 2.0
            assert arrow.arrowwidth == 2.0
            assert arrow.arrowhead == 2
        else:
            arrow, = [t for t in viz.fig.data if viz._owns_trace(t, "arrows_3d")]
            assert arrow.opacity == 0.25
            assert list(arrow.x) == pytest.approx([0.6])
    finally:
        viz.close()


def test_3d_arrow_head_size_scales_rendered_cones():
    """The documented head-size parameter scales cones relative to its default 1.5."""
    viz = GraphVisualization(nx.DiGraph([(0, 1)]), pos={0: (0., 0., 0.), 1: (1., 0., 0.)}, show_arrows=True)
    try:
        viz.create_figure()
        original = next(t.sizeref for t in viz.fig.data if t.type == "cone")
        viz.arrow_params = {"head_size": 3.0}
        viz.update(nodes=False, edges=False, arrows=True, signal=False)
        assert next(t.sizeref for t in viz.fig.data if t.type == "cone") == pytest.approx(2 * original)
    finally:
        viz.close()


@pytest.mark.parametrize("option,value", [
    ("arrow_opacity", -0.1), ("arrow_opacity", 1.1), ("arrow_opacity", float("nan")),
    ("offset_fraction", 1.1), ("offset_fraction", float("inf")),
    ("head_size", 0.2), ("shaft_length", -0.1), ("arrow_width", 0.0),
    ("style", 1.5), ("style", 9), ("style", True), ("arrow_opacity", "0.5"),
])
@pytest.mark.parametrize("entry", ["construct", "update", "create"])
def test_invalid_arrow_options_fail_before_figure_changes(option, value, entry):
    """Known options have the same finite/domain validation at every public entry point."""
    graph = nx.DiGraph([(0, 1)])
    pos = {0: (0., 0., 0.), 1: (1., 0., 0.)}
    invalid = {"offset_fraction": 0.7, option: value}
    if entry == "construct":
        with pytest.raises(ValueError, match=option):
            GraphVisualization(graph, pos=pos, arrow_params=invalid)
        return
    viz = GraphVisualization(graph, pos=pos, show_arrows=True)
    try:
        viz.create_figure()
        figure, snapshot, spec = viz.fig, viz.fig.to_json(), viz.arrow_spec
        with pytest.raises(ValueError, match=option):
            if entry == "create":
                viz.create_figure(arrow_params=invalid)
            else:
                viz.arrow_params = invalid
                viz.update()
        assert viz.fig is figure and figure.to_json() == snapshot
        assert viz.arrow_spec == spec
        viz.arrow_params = {"arrow_opacity": 0.5}
        viz.update(nodes=False, edges=False, arrows=True, signal=False)
        assert next(t.opacity for t in viz.fig.data if t.type == "cone") == 0.5
    finally:
        viz.close()



def test_arrow_patch_retains_omitted_options_and_respects_plotly_minimums():
    """Patches keep prior options; low scales produce valid annotation sizes."""
    viz = GraphVisualization(nx.DiGraph([(0, 1)]), pos={0: (0., 0.), 1: (1., 0.)},
                             show_arrows=True, arrow_scale_factor=0.1,
                             arrow_params={"head_size": 0.3, "arrow_width": 0.1,
                                           "offset_fraction": 0.7})
    try:
        viz.create_figure()
        viz.arrow_params = {"arrow_opacity": 0.4}
        viz.update(nodes=False, edges=False, arrows=True, signal=False)
        arrow, = viz.fig.layout.annotations
        assert arrow.opacity == 0.4
        assert arrow.x == pytest.approx(0.7)
        assert arrow.arrowsize == 0.3 and arrow.arrowwidth == 0.1
    finally:
        viz.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("geometry", ["straight", "reciprocal", "loop"])
@pytest.mark.parametrize("cache", [False, True])
def test_edge_only_updates_preserve_excluded_arrow_identity_and_data(dimension, geometry, cache):
    """Edge color/width refreshes never remove or mutate an excluded arrow layer."""
    edges = [("left", 17)]
    if geometry == "reciprocal":
        edges.append((17, "left"))
    elif geometry == "loop":
        edges.append(("left", "left"))
    graph = nx.DiGraph(edges)
    pos = {"left": (0., 0., 0.)[:dimension], 17: (1., 0.2, 0.1)[:dimension]}
    viz = GraphVisualization(graph, pos=pos, show_arrows=True, cache_edge_traces=cache,
                             separate_reciprocal_edges=geometry == "reciprocal")
    try:
        viz.create_figure()
        def arrows():
            return ([t for t in viz.fig.data if viz._owns_trace(t, "arrows_3d")] if dimension == 3
                    else [a for a in viz.fig.layout.annotations if viz._owns_arrow_annotation(a)])
        original = arrows()
        snapshots = [a.to_plotly_json() for a in original]
        nodes = next(t for t in viz.fig.data if viz._owns_trace(t, "nodes"))
        camera = viz.fig.layout.scene.camera.to_plotly_json()
        viz.fig.add_annotation(x=0, y=0, text="external", name="2D Arrow")
        viz.fig.add_trace(go.Scatter(x=[0], y=[0], name="3D Arrow"))
        foreign = viz.fig.data[-1]
        original = arrows()
        snapshots = [a.to_plotly_json() for a in original]
        for width, color in [(3., "#224466"), (5., "#aa4400"), (3., "#224466")]:
            viz.edge_width, viz.edge_color = width, color
            viz.update(nodes=False, edges=True, arrows=False, signal=False)
            assert len(arrows()) == len(original)
            assert all(current is previous for current, previous in zip(arrows(), original))
            assert [a.to_plotly_json() for a in arrows()] == snapshots
            lines = [t.line for t in viz.fig.data if viz._owns_trace(t, "edges") and t.mode == "lines"]
            assert {line.width for line in lines} == {width}
            assert {line.color for line in lines} == ({"rgb(34,68,102)"} if color == "#224466" else {"rgb(170,68,0)"})
            assert any(t is nodes for t in viz.fig.data)
            assert any(t is foreign for t in viz.fig.data)
            assert any(a.text == "external" for a in viz.fig.layout.annotations)
            assert viz.fig.layout.scene.camera.to_plotly_json() == camera
    finally:
        viz.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_edge_visibility_and_arrow_refresh_respect_selected_layers(dimension):
    """Excluded arrows stay frozen on edge hide; selecting arrows enforces visibility."""
    viz = GraphVisualization(nx.DiGraph([(0, 1)]),
                             pos={0: (0., 0., 0.)[:dimension], 1: (1., 0., 0.)[:dimension]},
                             show_arrows=True)
    try:
        viz.create_figure()
        def arrows():
            return ([t for t in viz.fig.data if viz._owns_trace(t, "arrows_3d")] if dimension == 3
                    else [a for a in viz.fig.layout.annotations if viz._owns_arrow_annotation(a)])
        original = arrows()
        identities = [a.uid if dimension == 3 else a.templateitemname for a in original]
        for _ in range(2):
            viz.show_edges = False
            viz.update(nodes=False, edges=True, arrows=False, signal=False)
            assert not any(viz._owns_trace(t, "edges") for t in viz.fig.data)
            assert [a.to_plotly_json() for a in arrows()] == [a.to_plotly_json() for a in original]
            viz.update(nodes=False, edges=False, arrows=True, signal=False)
            assert arrows() == []
            viz.show_edges = True
            viz.edge_color = "#224466"
            viz.update(nodes=False, edges=True, arrows=True, signal=False)
            assert [a.uid if dimension == 3 else a.templateitemname for a in arrows()] == identities
            if dimension == 3:
                assert all(a.colorscale[0][1] == "rgb(34,68,102)" for a in arrows())
            else:
                assert all(a.arrowcolor == "rgb(34,68,102)" for a in arrows())
            original = arrows()
    finally:
        viz.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_geometry_changes_refresh_arrows_only_when_selected(dimension):
    """Custom geometry edits leave excluded arrows frozen until their explicit refresh."""
    graph = nx.DiGraph([(0, 1), (1, 0), (0, 0)])
    pos = {0: (0., 0., 0.)[:dimension], 1: (1., 0.3, 0.2)[:dimension]}
    viz = GraphVisualization(graph, pos=pos, show_arrows=True, separate_reciprocal_edges=True)
    try:
        viz.create_figure()
        def snapshot():
            arrows = ([t for t in viz.fig.data if viz._owns_trace(t, "arrows_3d")] if dimension == 3
                      else [a for a in viz.fig.layout.annotations if viz._owns_arrow_annotation(a)])
            return [a.to_plotly_json() for a in arrows]
        before = snapshot()
        viz.modify_pos({node: tuple(value + 2.0 for value in point) for node, point in pos.items()})
        viz.update(nodes=False, edges=True, arrows=False, signal=False)
        assert snapshot() == before
        viz.update(nodes=False, edges=False, arrows=True, signal=False)
        assert snapshot() != before
        key = "uid" if dimension == 3 else "templateitemname"
        assert [a[key] for a in snapshot()] == [a[key] for a in before]
    finally:
        viz.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("entry", ["kwargs", "params"])
@pytest.mark.parametrize("kind", ["scalar", "mapping", "array", "callable"])
def test_figure_construction_resolves_fresh_sizes_and_widths(dimension, entry, kind):
    """Construction consumes current scalar/ordered/mapped/callable inputs, not old caches."""
    nodes = ["right", 17, "left"]
    graph = nx.path_graph(nodes)
    pos = {node: (float(i), 0., 0.)[:dimension] for i, node in enumerate(nodes)}
    viz = GraphVisualization(graph, pos=pos)
    try:
        viz.create_figure()
        for iteration in (0, 1):
            sizes = [20. + iteration, 30. + iteration, 40. + iteration]
            widths = [3. + iteration, 7. + iteration]
            size_map = dict(reversed(list(zip(nodes, sizes))))
            width_map = dict(reversed(list(zip(graph.edges(), widths))))
            if kind == "scalar": node_size, edge_width = sizes[0], widths[0]
            elif kind == "mapping": node_size, edge_width = size_map, width_map
            elif kind == "array": node_size, edge_width = np.array(sizes), np.array(widths)
            else:
                node_size = lambda node: size_map[node]
                edge_width = lambda edge: width_map[edge]
            if entry == "kwargs":
                viz.create_figure(node_size=node_size, edge_width=edge_width)
            else:
                viz.param.update(node_size=node_size, edge_width=edge_width)
                viz.create_figure()
            marker = next(t.marker for t in viz.fig.data if viz._owns_trace(t, "nodes"))
            assert list(marker.size) == ([sizes[0]] * len(nodes) if kind == "scalar" else sizes)
            lines = [t.line for t in viz.fig.data if viz._owns_trace(t, "edges") and t.mode == "lines"]
            assert {line.width for line in lines} == (set(widths[:1]) if kind == "scalar" else set(widths))
    finally:
        viz.close()


@pytest.mark.parametrize("attribute", ["node_size", "edge_width"])
@pytest.mark.parametrize("value", [-1., float("nan"), float("inf"), np.array([1.]),
                                   np.array([[1., 2., 3.]]), {"right": "bad"}])
def test_invalid_construction_dimensions_preserve_last_valid_figure(attribute, value):
    """Bad dimensions fail before figure replacement and recover after correcting input."""
    graph = nx.path_graph(["right", 17, "left"])
    viz = GraphVisualization(graph, pos={node: (float(i), 0.) for i, node in enumerate(graph)})
    try:
        viz.create_figure()
        figure, snapshot = viz.fig, viz.fig.to_json()
        if isinstance(value, dict):
            value = {next(iter(graph.edges())) if attribute == "edge_width" else "right": "bad"}
        with pytest.raises(ValueError, match=attribute):
            viz.create_figure(**{attribute: value})
        assert viz.fig is figure and figure.to_json() == snapshot
        viz.create_figure(**{attribute: 4.})
        marker = next(t.marker for t in viz.fig.data if viz._owns_trace(t, "nodes"))
        if attribute == "node_size": assert list(marker.size) == [4.] * len(graph)
        else: assert {t.line.width for t in viz.fig.data if viz._owns_trace(t, "edges") and t.mode == "lines"} == {4.}
    finally:
        viz.close()


def test_size_mapping_respects_tuple_node_labels_and_directed_edge_order():
    """Tuple node labels are exact node keys; reversed directed edges remain independent."""
    nodes = [("right",), (17,)]
    graph = nx.DiGraph([(nodes[0], nodes[1]), (nodes[1], nodes[0])])
    viz = GraphVisualization(graph, pos={nodes[0]: (0., 0.), nodes[1]: (1., 0.)})
    try:
        viz.create_figure(node_size={nodes[0]: 30., nodes[1]: 40.},
                          edge_width={(nodes[0], nodes[1]): 7.})
        assert list(next(t.marker.size for t in viz.fig.data if viz._owns_trace(t, "nodes"))) == [30., 40.]
        assert viz._edge_width_cache == {(nodes[0], nodes[1]): 7., (nodes[1], nodes[0]): 2.}
    finally:
        viz.close()


def test_first_update_resolves_size_callables_once_per_entity():
    """Creating a figure through update must not evaluate user dimension functions twice."""
    graph = nx.path_graph(3)
    viz = GraphVisualization(graph, pos={n: (float(n), 0.) for n in graph})
    calls = {"nodes": [], "edges": []}
    def size(node):
        calls["nodes"].append(node)
        return 30.
    def width(edge):
        calls["edges"].append(edge)
        return 4.
    try:
        viz.param.update(node_size=size, edge_width=width)
        viz.update()
        assert calls == {"nodes": list(graph.nodes()), "edges": list(graph.edges())}
        assert list(next(t.marker.size for t in viz.fig.data if viz._owns_trace(t, "nodes"))) == [30.] * 3
    finally:
        viz.close()



def test_construction_dimension_defaults_zeros_and_callable_failure_remain_supported():
    """Missing mapping entries retain defaults, reversed undirected keys work, and zeros are valid."""
    graph = nx.path_graph(["right", 17, "left"])
    viz = GraphVisualization(graph, pos={node: (float(i), 0.) for i, node in enumerate(graph)})
    try:
        viz.create_figure(node_size={"right": 0.}, edge_width={(17, "right"): 0.})
        assert list(next(t.marker.size for t in viz.fig.data if viz._owns_trace(t, "nodes"))) == [0., 15., 15.]
        assert viz._edge_width_cache == {("right", 17): 0., (17, "left"): 2.}
        def failing(node): raise RuntimeError("sample failure")
        with pytest.warns(UserWarning, match="sample failure"):
            viz.create_figure(node_size=failing)
        assert list(next(t.marker.size for t in viz.fig.data if viz._owns_trace(t, "nodes"))) == [15.] * len(graph)
    finally:
        viz.close()



@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("stride", [2, 3])
def test_dense_stride_selects_matching_arrow_geometry(dimension, stride):
    """Dense edge selection applies to annotations and cones without renumbering source geometry."""
    graph = nx.DiGraph([(10, 20), (20, 30), (30, 40)])
    pos = {node: (float(i), 0., 0.)[:dimension] for i, node in enumerate(graph)}
    viewer = GraphVisualization(graph, pos=pos, show_arrows=True, dense_graph_mode=True,
                                dense_graph_hide_arrows=False, dense_graph_edge_stride=stride)
    try:
        viewer.create_figure()
        selected = list(graph.edges())[::stride]
        expected = [pos[start][0] + viewer.arrow_spec["offset_fraction"] * (pos[end][0] - pos[start][0])
                    for start, end in selected]
        if dimension == 2:
            actual = [a.x for a in viewer.fig.layout.annotations if viewer._owns_arrow_annotation(a)]
        else:
            actual = [x for t in viewer.fig.data if viewer._owns_trace(t, "arrows_3d") for x in t.x]
        assert actual == pytest.approx(expected)
    finally:
        viewer.close()



_POSITION_BAD_SCALARS = [float("nan"), float("inf"), -float("inf"), 1 + 0j, "1", None, True, [0.]]


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("bad", _POSITION_BAD_SCALARS)
@pytest.mark.parametrize("entry", ["constructor", "modify"])
def test_positions_reject_nonfinite_nonreal_scalars_before_geometry_commit(dimension, bad, entry):
    """Invalid coordinates cannot replace positions, geometry/cache state or the last valid figure."""
    graph = nx.path_graph(["left", 17])
    good = {"left": (0., 0., 0.)[:dimension], 17: (1., .2, .3)[:dimension]}
    invalid = dict(good)
    invalid[17] = (bad, .2, .3)[:dimension]
    if entry == "constructor":
        with pytest.raises(ValueError, match="pos"):
            GraphVisualization(graph, pos=invalid)
        return
    viewer = GraphVisualization(graph, pos=good)
    try:
        viewer.create_figure()
        figure, snapshot, positions = viewer.fig, viewer.fig.to_json(), dict(viewer.pos)
        arrays = [getattr(viewer, name) for name in ("node_x", "node_y", "node_z", "edge_x", "edge_y", "edge_z")]
        state = vars(viewer._cache_state).copy()
        edge_cache, indices, bounds = viewer._edge_traces_cache, viewer._data_cache._edge_indices, dict(viewer.graph_bbox)
        with pytest.raises(ValueError, match="pos"):
            viewer.modify_pos(invalid)
        assert viewer.fig is figure and viewer.fig.to_json() == snapshot and viewer.pos == positions
        assert all(getattr(viewer, name) is array for name, array in zip(("node_x", "node_y", "node_z", "edge_x", "edge_y", "edge_z"), arrays))
        assert vars(viewer._cache_state) == state and viewer.graph_bbox == bounds
        assert viewer._edge_traces_cache is edge_cache and viewer._data_cache._edge_indices is indices
        viewer.modify_pos({node: tuple(value + .2 for value in point) for node, point in good.items()})
        viewer.update()
        assert np.isfinite(viewer.node_x).all()
    finally: viewer.close()


@pytest.mark.parametrize("invalid", [[], {0: (0., 0.)}, {0: (0., 0.), 1: (1., 0.), 2: (2., 0.)},
    {0: (0., 0.), 1: (1., 0., 0.)}, {0: np.zeros((2, 1)), 1: (1., 0.)},
    {0: (0.,), 1: (1., 0.)}, {0: 0., 1: (1., 0.)}])
def test_position_mapping_and_dimension_validation_rejects_malformed_candidates(invalid):
    """Positions must exactly cover graph nodes with uniform one-dimensional coordinate vectors."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    try:
        before, token = dict(viewer.pos), viewer._cache_state.position_token
        with pytest.raises(ValueError, match="pos"): viewer.modify_pos(invalid)
        assert viewer.pos == before and viewer._cache_state.position_token == token
    finally: viewer.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_positions_are_owned_and_keep_explicit_node_order(dimension):
    """Accepted mutable coordinate inputs are copied so later caller edits cannot desynchronize geometry and positions."""
    graph = nx.Graph()
    graph.add_nodes_from([("tuple", 17), "left", 9])
    graph.add_edge(("tuple", 17), "left")
    arrays = {node: np.array((float(i), .2, .3)[:dimension]) for i, node in enumerate(graph)}
    viewer = GraphVisualization(graph, pos=arrays)
    try:
        original = dict(viewer.pos)
        arrays[("tuple", 17)][0] = 100.
        arrays["left"] = np.zeros(dimension)
        assert viewer.pos == original
        np.testing.assert_array_equal(viewer.node_x, [0., 1., 2.])
        assert all(isinstance(point, tuple) for point in viewer.pos.values())
    finally: viewer.close()


@pytest.mark.parametrize("pos,dimension,expected", [({}, None, 2), (None, None, 3), ({}, 2, 2), ({}, 3, 3)])
def test_empty_renderer_has_explicit_initial_dimension_policy(pos, dimension, expected):
    """Empty explicit positions default to 2D; default layout is 3D; an explicit position_dimension overrides ambiguity."""
    options = {} if dimension is None else {"position_dimension": dimension}
    viewer = GraphVisualization(nx.Graph(), pos=pos, **options)
    try:
        viewer.create_figure()
        assert viewer._is_3d == (expected == 3)
        assert viewer.pos == {} and viewer.node_x.shape == viewer.edge_x.shape == (0,)
        assert viewer.fig.layout.xaxis.visible is False and viewer.fig.layout.yaxis.visible is False
        assert bool(viewer.fig.layout.scene.to_plotly_json()) == (expected == 3)
        assert all(np.isfinite(value) for value in viewer.graph_bbox.values())
    finally: viewer.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_empty_renderer_modify_retains_or_explicitly_changes_dimension(dimension):
    """An empty update retains renderer dimension unless the caller explicitly requests a dimensional transition."""
    viewer = GraphVisualization(nx.Graph(), pos={}, position_dimension=dimension)
    try:
        viewer.modify_pos({})
        assert viewer._is_3d == (dimension == 3)
        other = 2 if dimension == 3 else 3
        viewer.modify_pos({}, dimension=other)
        viewer.create_figure()
        assert viewer._is_3d == (other == 3)
        with pytest.raises(ValueError, match="dimension"): viewer.modify_pos({}, dimension=4)
        assert viewer._is_3d == (other == 3)
    finally: viewer.close()


def test_position_overflow_rejects_candidate_before_committing_geometry():
    """Finite coordinates with an unrepresentable edge displacement cannot poison active geometry with infinities."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    try:
        before, token = dict(viewer.pos), viewer._cache_state.position_token
        with pytest.raises(ValueError, match="pos"):
            viewer.modify_pos({0: (-1e308, 0.), 1: (1e308, 0.)})
        assert viewer.pos == before and viewer._cache_state.position_token == token
    finally: viewer.close()



@pytest.mark.parametrize("dimension", [True, 2., "3", 4])
@pytest.mark.parametrize("pos", [None, {}])
def test_invalid_position_dimension_metadata_fails_clearly_before_layout(dimension, pos):
    """Explicit dimension metadata must be an integer 2 or 3, including default-layout construction."""
    with pytest.raises(ValueError, match="dimension"):
        GraphVisualization(nx.Graph(), pos=pos, position_dimension=dimension)


@pytest.mark.parametrize("dimension", [2, 3])
def test_position_dimension_metadata_rejects_nonempty_mismatch(dimension):
    """Explicit metadata cannot disagree with coordinate lengths or alter the active renderer after rejection."""
    viewer = GraphVisualization(nx.path_graph(2), pos={0: (0., 0.), 1: (1., 0.)})
    try:
        positions = dict(viewer.pos)
        with pytest.raises(ValueError, match="dimension"):
            viewer.modify_pos({0: (0., 0., 0.)[:dimension], 1: (1., 0., 0.)[:dimension]},
                              dimension=3 if dimension == 2 else 2)
        assert viewer.pos == positions and not viewer._is_3d
    finally: viewer.close()



def _atomic_viewer(dimension):
    graph = nx.DiGraph([("left", 17), (17, "right")])
    pos = {node: (float(i), .2 * i, .1 * i)[:dimension] for i, node in enumerate(graph)}
    view = GraphVisualization(graph, pos=pos, show_arrows=True)
    view.create_figure()
    view.set_signal([1., -2., 0.])
    return view


def _atomic_state(view):
    return dict(figure=view.fig, json=view.fig.to_json(), traces=list(view.fig.data),
        colors={key: dict(getattr(view, key)) for key in ("_color_inputs", "_color_channels", "_color_scales")},
        categories={key: dict(value) for key, value in view._category_indices.items()},
        cache=vars(view._cache_state).copy(), registry={key: list(value) for key, value in view._trace_registry.items()},
        arrow=view.arrow_spec, pos=dict(view.pos))


def _assert_atomic_state(view, before):
    assert view.fig is before["figure"] and view.fig.to_json() == before["json"]
    assert all(a is b for a, b in zip(view.fig.data, before["traces"])) and len(view.fig.data) == len(before["traces"])
    for key, value in before["colors"].items():
        assert getattr(view, key).keys() == value.keys()
        assert all(getattr(view, key)[name] is old for name, old in value.items())
    assert view._category_indices == before["categories"]
    assert vars(view._cache_state) == before["cache"]
    assert view._trace_registry == before["registry"] and view.arrow_spec == before["arrow"]
    assert view.pos == before["pos"]


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("route", ["create", "update"])
@pytest.mark.parametrize("attribute,bad,good", [("node_textfont", {"size": -1}, {"size": 14}),
    ("node_textfont", {"size": [14, -1, 14]}, {"size": 14}), ("node_textfont", {"color": "bad-color"}, {"color": "black"}), ("node_textposition", "bad-position", "top center")])
def test_render_validation_failure_preserves_figure_caches_and_retries(dimension, route, attribute, bad, good):
    """Late Plotly validation cannot replace a figure or commit partially prepared cache/category/arrow state."""
    view = _atomic_viewer(dimension)
    try:
        before = _atomic_state(view)
        with param.parameterized.discard_events(view):
            view.node_color_mode, view.node_color = "categorical", ["new-a", "new-b", "new-a"]
            view.arrow_params = {"head_size": 2.4}
            setattr(view, attribute, bad)
        with pytest.raises(ValueError):
            view.create_figure() if route == "create" else view.update()
        _assert_atomic_state(view, before)
        assert getattr(view, attribute) == bad
        pane = view.refresh_display(return_pane=True)
        assert pane.object is before["figure"]
        assert view.fig.to_json() == before["json"]
        with param.parameterized.discard_events(view): setattr(view, attribute, good)
        view.update()
        assert view._category_indices["node_color"] == {"new-a": 0, "new-b": 1}
        assert view.arrow_spec["head_size"] == 2.4
        assert view.fig.to_json() != before["json"]
    finally: view.close()


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("stage", ["nodes", "edges", "arrows", "signal", "layout"])
def test_render_builder_failures_commit_no_partial_layers_or_registry(dimension, stage, monkeypatch):
    """Failures at each construction stage retain prior figure/layers/cache state and permit a normal retry."""
    view = _atomic_viewer(dimension)
    try:
        before = _atomic_state(view)
        name = {"nodes": "_create_node_traces", "edges": "_create_edge_traces", "arrows": "_create_3d_arrows" if dimension == 3 else "_create_2d_arrows",
                "signal": "_create_signal_traces", "layout": "_lock_3d_scene"}[stage]
        original = getattr(view, name)
        def fail(*args, **kwargs): raise ValueError("injected rendering failure")
        monkeypatch.setattr(view, name, fail)
        with pytest.raises(ValueError, match="injected"):
            view.update()
        _assert_atomic_state(view, before)
        monkeypatch.setattr(view, name, original)
        view.update()
        assert view.fig.data and view._trace_registry["nodes"]
    finally: view.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_first_construction_failure_keeps_figure_absent_and_retries(dimension):
    """A first failed construction leaves no partial figure that refresh_display could expose."""
    graph = nx.path_graph(2)
    view = GraphVisualization(graph, pos={i: (float(i), .1, .2)[:dimension] for i in graph})
    try:
        view.node_textfont = {"size": -1}
        with pytest.raises(ValueError): view.create_figure()
        assert getattr(view, "fig", None) is None
        view.node_textfont = {"size": 14}
        assert view.refresh_display(return_pane=True).object is view.fig
    finally: view.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_bad_layout_does_not_replace_valid_figure_or_render_metadata(dimension):
    """Invalid figure dimensions fail after trace preparation without committing the candidate figure."""
    view = _atomic_viewer(dimension)
    try:
        before = _atomic_state(view)
        with pytest.raises(ValueError): view.create_figure(fig_size=(-1, 400))
        _assert_atomic_state(view, before)
        view.create_figure(fig_size=(400, 400))
    finally: view.close()



@pytest.mark.parametrize("dimension", [2, 3])
def test_linked_pane_only_observes_committed_partial_updates(dimension):
    """The owned linked pane receives one complete update and no failed candidate or intermediate layer states."""
    view = _atomic_viewer(dimension)
    try:
        pane = view.refresh_display(return_pane=True)
        seen = []
        pane.param.watch(lambda event: seen.append((view.fig.to_json(), dict(view._trace_registry))), "object")
        before = view.fig.to_json()
        view.node_textfont = {"size": -1}
        with pytest.raises(ValueError): view.update()
        assert not seen and view.fig.to_json() == before
        view.node_textfont = {"size": 14}
        view.update()
        assert len(seen) == 1 and seen[0][0] == view.fig.to_json() and seen[0][1] == view._trace_registry
        seen.clear()
        view.update(refresh=True)
        assert len(seen) == 1
    finally: view.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_signal_color_validation_failure_restores_derived_state(dimension):
    """Signal input assignments remain visible to the caller but failed style preparation commits no derived state."""
    view = _atomic_viewer(dimension)
    try:
        before = _atomic_state(view)
        view.signal_color_mode = "categorical"
        view.signal_node_color = ["new-a", "new-b", "new-a"]
        view.signal_edge_color = [[1.], [2.], [3.]]
        with pytest.raises(ValueError): view.set_signal([2., -1., 0.])
        _assert_atomic_state(view, before)
        np.testing.assert_array_equal(view.signal_values, [2., -1., 0.])
        view.signal_edge_color = "blue"
        view.update()
        assert view._category_indices["signal_node_color"] == {"new-a": 0, "new-b": 1}
    finally: view.close()



def test_atomic_render_failure_cannot_restore_disposed_state():
    """An explicit close takes precedence over rollback of a pending renderer candidate."""
    view = _atomic_viewer(3)
    with pytest.raises(ValueError, match="closed inside"):
        with view._atomic_render():
            view.close()
            raise ValueError("closed inside")
    assert view.closed and view.fig is None and view._cache_state is None and view.pos is None
    assert view.node_list == [] and view._category_indices == {}



def test_render_commit_restores_owned_and_class_plotly_hook_boundaries():
    """Transient hook suppression must restore instance callbacks and class fallback without adding self-reference shadows."""
    view = _atomic_viewer(3)
    names = ("_send_addTraces_msg", "_send_deleteTraces_msg", "_send_moveTraces_msg",
             "_send_relayout_msg", "_send_restyle_msg", "_send_update_msg")
    try:
        initial = {name: vars(view.fig).get(name) for name in names}
        view.update()
        assert all(vars(view.fig).get(name) is original for name, original in initial.items())
        view.refresh_display(return_pane=True)
        linked = {name: vars(view.fig).get(name) for name in names}
        view.update()
        assert all(vars(view.fig).get(name) is original for name, original in linked.items())
    finally: view.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_constructor_and_position_updates_resolve_dimensions_once(dimension):
    """Construction and standalone geometry updates consume one ordered edge snapshot."""
    nodes = ["left", 17, ("tuple", 0)]
    graph = nx.path_graph(nodes)
    positions = {node: (float(i), float(i % 2), .2 * i)[:dimension]
                 for i, node in enumerate(nodes)}
    widths, sizes = [], []
    def width(edge):
        widths.append(edge)
        return float(len(widths))
    def size(node):
        sizes.append(node)
        return 12.
    viewer = GraphVisualization(graph, pos=positions, edge_width=width, node_size=size)
    try:
        assert widths == list(graph.edges())
        assert sizes == nodes
        assert list(viewer._edge_width_cache.values()) == [1., 2.]
        widths.clear(); sizes.clear()
        viewer.create_figure()
        assert widths == list(graph.edges()) and sizes == nodes
        widths.clear(); sizes.clear()
        changed = {n: tuple(v + .25 for v in point) for n, point in positions.items()}
        viewer.modify_pos(changed)
        assert widths == list(graph.edges()) and sizes == []
        assert list(viewer._edge_width_cache.values()) == [1., 2.]
        np.testing.assert_allclose(viewer.node_x, [p[0] for p in changed.values()])
    finally:
        viewer.close()



def test_two_linked_panes_keep_numeric_marker_arrays_on_value_refresh():
    """An external Panel pane must not remove figure arrays during a committed layer replacement."""
    from bokeh.document import Document
    graph = nx.path_graph(["left", 17, ("tuple", 0)])
    values = np.array([-2., 0., 3.])
    viewer = GraphVisualization(graph, pos={n: (float(i), 0.) for i, n in enumerate(graph)},
                                node_color=values, node_clim=(-3., 3.))
    extra = root = None
    try:
        viewer.create_figure()
        viewer.view().get_root(Document())
        extra = pn.pane.Plotly(viewer.fig)
        root = extra.get_root(Document())
        values[:] = 7.
        viewer.refresh_color_values("node_color")
        viewer.update(nodes=True, edges=False, arrows=False, signal=False)
        trace = next(t for t in viewer.fig.data if viewer._owns_trace(t, "nodes"))
        np.testing.assert_array_equal(trace.marker.color, [7., 7., 7.])
    finally:
        if extra is not None and root is not None:
            extra._cleanup(root)
        viewer.close()



def test_owned_pane_extraction_preserves_figure_layout_and_numeric_buffers():
    """R150: supported extraction preserves source arrays while the owned layout snapshot stays independent."""
    from alg_graphs.camera_pane import CameraPreservingPlotly
    graph = nx.path_graph(3)
    viewer = GraphVisualization(graph, pos={n: (float(n), 0.) for n in graph},
                                node_color=np.array([-2., 0., 3.]))
    try:
        viewer.create_figure()
        viewer.fig.update_layout(meta={'owner': {'state': 'original'}})
        index = next(i for i, t in enumerate(viewer.fig.data) if viewer._owns_trace(t, "nodes"))
        marker = viewer.fig._data[index]["marker"]
        colors = marker["color"]
        snapshot = CameraPreservingPlotly._plotly_json_wrapper(viewer.fig)
        assert snapshot["data"][index]["marker"]["color"] is colors
        snapshot['layout']['meta']['owner']['state']='snapshot'
        assert viewer.fig.layout.meta['owner']['state']=='original'
        arrays = {}
        CameraPreservingPlotly._get_sources_for_trace(snapshot["data"][index], arrays)
        assert arrays["marker.color"][0] is colors
        assert marker["color"] is colors
        np.testing.assert_array_equal(viewer.fig.data[index].marker.color, [-2., 0., 3.])
    finally:
        viewer.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_unchanged_layout_patches_retain_layout_and_template_identity(dimension):
    """No-op commitment must not reconstruct unrelated layout/template trees or buffers."""
    view = _atomic_viewer(dimension)
    try:
        layout, template = view.fig.layout, view.fig.layout.template
        arrays = view.node_x, view.edge_x
        with view._atomic_render():
            view._update_render_layout(height=layout.height)
            if dimension == 3:
                view._update_render_layout(scene={"camera": layout.scene.camera.to_plotly_json()})
                view._lock_3d_scene()
        assert view.fig.layout is layout
        assert view.fig.layout.template is template
        assert (view.node_x is arrays[0]) and (view.edge_x is arrays[1])
    finally:
        view.close()


@pytest.mark.parametrize("patch", [{"unknown_property": None}, {"height": True},
    {"scene": {"camera": {"eye": {"unknown_axis": None}}}}])
def test_noop_layout_gate_never_skips_invalid_properties_or_boolean_numbers(patch):
    """Equivalent-looking invalid patches must still validate before any live changes."""
    view = _atomic_viewer(3)
    try:
        original = view.fig.to_json()
        with pytest.raises(ValueError):
            with view._atomic_render():
                view._update_render_layout(**patch)
        assert view.fig.to_json() == original
    finally:
        view.close()


def test_layout_patch_order_and_clear_values_remain_atomic():
    """A later patch matching the original must override an earlier change, and None clears."""
    view = _atomic_viewer(3)
    try:
        height = view.fig.layout.height
        with view._atomic_render():
            view._update_render_layout(height=height + 20)
            view._update_render_layout(height=height)
            view._update_render_layout(scene={"camera": {"eye": {"x": 4.}}})
        assert view.fig.layout.height == height and view.fig.layout.scene.camera.eye.x == 4.
        with view._atomic_render():
            view._update_render_layout(height=None)
        assert view.fig.layout.height is None
    finally:
        view.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_noop_layout_gate_matches_full_commit_exports_and_linked_models(dimension, monkeypatch):
    """Eliding layout reconstruction must preserve figure/export/pane semantics exactly."""
    import json
    import alg_graphs.render_commit as commit
    from bokeh.document import Document
    view = _atomic_viewer(dimension)
    try:
        pane = view.refresh_display(return_pane=True)
        pane.get_root(Document())
        matching = commit._layout_patch_matches
        monkeypatch.setattr(commit, "_layout_patch_matches", lambda *args: False)
        view.update()
        full = json.loads(view.fig.to_json(remove_uids=False))
        monkeypatch.setattr(commit, "_layout_patch_matches", matching)
        view.update()
        assert json.loads(view.fig.to_json(remove_uids=False)) == full
        assert pane.object is view.fig
        wire = pane._plotly_json_wrapper(view.fig)
        assert len(wire["data"]) == len(full["data"])
    finally:
        view.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_legacy_private_signal_entry_delegates_to_owned_batched_signed_builder(dimension):
    """The historical method name must no longer maintain a separate invalid negative-size implementation."""
    view = _atomic_viewer(dimension)
    try:
        view.set_signal([-2., 0., 3.])
        figure = view.fig
        reference = view._create_signal_traces()
        legacy = view._old_create_signal_traces()
        go = view._plotly_go()
        assert go.Figure(data=legacy).to_json() == go.Figure(data=reference).to_json()
        assert view.fig is figure
        view.show_signal = False
        assert view._old_create_signal_traces() == []
    finally:
        view.close()



def test_plotly_import_failure_keeps_original_cause_instead_of_deleted_exception_name(monkeypatch):
    """The lazy dependency error must preserve its import cause after leaving the except block."""
    import builtins
    from pathlib import Path
    import alg_graphs
    real_import = builtins.__import__
    missing = ImportError("simulated missing Plotly")
    def without_plotly(name, *args, **kwargs):
        if name == "plotly.graph_objects":
            raise missing
        return real_import(name, *args, **kwargs)
    with monkeypatch.context() as patch:
        patch.setattr(builtins, "__import__", without_plotly)
        source = Path(alg_graphs.__file__).with_name("graphvisualization.py")
        probe = {"__package__": "alg_graphs", "__name__": "alg_graphs.graphvisualization"}
        exec(compile(source.read_text(encoding="utf-8"), str(source), "exec"), probe)
    with pytest.raises(ImportError) as error:
        probe["GraphVisualization"]._plotly_go(None)
    assert error.value.__cause__ is missing


@pytest.mark.parametrize("dimension", [2, 3])
def test_legacy_signal_rescale_uses_atomic_update_and_one_linked_publication(dimension, monkeypatch):
    """The old rescale name must use current staging/ownership instead of stale synthetic position caches."""
    view = _atomic_viewer(dimension)
    pane = view.refresh_display(return_pane=True)
    calls, published = [], []
    original = view.update
    def update(**flags):
        calls.append(flags)
        return original(**flags)
    watcher = pane.param.watch(lambda e: published.append(1), "object")
    try:
        monkeypatch.setattr(view, "update", update)
        view._rescale_signal_positions()
        assert calls == [dict(nodes=False, edges=False, arrows=False, signal=True)]
        assert published == [1]
        assert len([t for t in view.fig.data if view._owns_trace(t, 'signal_nodes')]) == 1
    finally:
        pane.param.unwatch(watcher)
        view.close()


def test_3d_initial_scene_has_explicit_orbit_interaction():
    """Initial 3D interaction must not depend on version-specific Plotly drag defaults."""
    viewer=GraphVisualization(nx.path_graph(2),pos={0:(0.,0.,0.),1:(1.,0.,0.)})
    try:
        viewer.create_figure()
        assert viewer.fig.layout.scene.dragmode == 'orbit'
    finally: viewer.close()


@pytest.mark.parametrize('dimension', [2,3])
@pytest.mark.parametrize('dtype', [np.float64, np.longdouble])
def test_signal_float64_representability_precedes_commit(dimension, dtype):
    """R23: reject source or conversion overflow without mutation on every platform."""
    graph = nx.path_graph(3)
    viz = GraphVisualization(graph, pos={i:(float(i),0.,.2)[:dimension] for i in graph})
    try:
        viz.create_figure()
        viz.set_signal([1.,2.,3.])
        previous = viz.signal_values
        maximum = viz.signal_max_value
        figure = viz.fig.to_json()
        with np.errstate(over='ignore'):
            bad = np.array(['1e400']*3, dtype=dtype)
        with warnings.catch_warnings():
            warnings.simplefilter('error', RuntimeWarning)
            with pytest.raises(ValueError, match='finite real'):
                viz.set_signal(bad)
        assert viz.signal_values is previous and viz.signal_max_value == maximum
        assert viz.fig.to_json() == figure
        valid = np.array([3.,2.,1.], dtype=dtype)
        viz.set_signal(valid)
        valid[0] = 99.
        assert viz.signal_values.dtype == np.dtype(float)
        np.testing.assert_array_equal(viz.signal_values, [3.,2.,1.])
    finally:
        viz.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_camera_pane_reusable_wrapper_survives_parent_composition(dimension):
    """R27: the cached pane model is its owned reusable wrapper through parent edits."""
    from bokeh.document import Document
    graph=nx.path_graph(3)
    viz=GraphVisualization(graph,pos={i:(float(i),0.,.2)[:dimension] for i in graph})
    pane=viz.view();parent=pn.Column(pane);root=parent.get_root(Document())
    wrapper=parent._models[root.id][0].children[0]
    try:
        assert pane._models[root.id][0] is wrapper
        for i in range(3):
            parent.append(pn.pane.Markdown('Application legend'))
            assert root.children[0] is wrapper
            assert pane._camera_initializers[root.id]._models[root.id][0] in root.references()
            parent[-1]=pn.pane.Markdown('Replacement legend')
            parent.pop(-1)
        viz.node_size=24.;viz.update(refresh=True)
        viz.close();viz.close()
        assert wrapper.children == []
        assert parent.objects[0] is pane
    finally:viz.close()


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('owner_kind',['renderer','gui'])
def test_closed_mutable_inputs_cannot_change_defaults_or_future_viewers(dimension,owner_kind):
    """R28: reset dictionaries remain instance-owned after terminal disposal."""
    from copy import deepcopy
    from alg_graphs import GraphVisualizationGUI
    graph=nx.path_graph(3);pos={i:(float(i),0.,.2)[:dimension] for i in graph}
    defaults={name:GraphVisualization.param[name].default for name in ['node_textfont','arrow_params']}
    before=deepcopy(defaults)
    owner=GraphVisualization(graph,pos=pos) if owner_kind=='renderer' else GraphVisualizationGUI(graph,pos=pos,force_3d=dimension==3)
    viz=owner if owner_kind=='renderer' else owner.vis
    fresh=None
    try:
        owner.close();owner.close()
        assert viz.node_textfont is not defaults['node_textfont']
        assert viz.arrow_params is not defaults['arrow_params']
        viz.node_textfont['size']=77
        viz.arrow_params['style']=5
        fresh=GraphVisualizationGUI(graph,pos=pos,force_3d=dimension==3)
        assert fresh.vis.node_textfont == before['node_textfont']
        assert fresh.vis.arrow_params == before['arrow_params']
        assert fresh.vis.arrow_spec['style']==3
        assert fresh._node_textfont_size_widget.value==14
        assert defaults==before
    finally:
        owner.close()
        if fresh is not None:fresh.close()
        for name,value in defaults.items():value.clear();value.update(before[name])


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('kind',['conversion','product'])
def test_arrow_conversion_and_derived_overflow_preserve_committed_state(dimension,kind):
    """R31: no Inf arrow spec/sizes or null exports may commit; recovery remains usable."""
    graph=nx.DiGraph([(0,1),(1,2)])
    viz=GraphVisualization(graph,pos={i:(float(i),0.,.2)[:dimension] for i in graph},show_arrows=True)
    try:
        viz.create_figure()
        before=viz.fig.to_json();spec=viz.arrow_spec
        sizing=getattr(viz,'_last_3d_arrow_sizing',None)
        with np.errstate(over='ignore'):
            value=np.longdouble('1e400') if kind=='conversion' else 1e308
        viz.arrow_params={'head_size':value}
        viz.arrow_scale_factor=200. if kind=='product' else 1.
        with pytest.raises(ValueError,match='finite'):
            viz.update()
        assert viz.fig.to_json()==before and viz.arrow_spec==spec
        assert getattr(viz,'_last_3d_arrow_sizing',None)==sizing
        viz.arrow_params={'head_size':1.5};viz.arrow_scale_factor=1.
        viz.update()
        assert viz.arrow_spec['head_size']==1.5
        if dimension==3:assert np.isfinite(viz._last_3d_arrow_sizing['cone_sizeref'])
        else:assert all(np.isfinite(a.arrowsize) for a in viz.fig.layout.annotations)
    finally:viz.close()


@pytest.mark.parametrize('kind',['straight','reciprocal','loop','offset'])
def test_large_finite_3d_geometry_retains_unit_arrow_directions(kind):
    """R38: representable finite directions/tangents must not collapse through squared norms."""
    import math
    edges=[(0,1),(1,0)] if kind in ('reciprocal','offset') else [(0,0),(0,1)] if kind=='loop' else [(0,1)]
    pos={0:(1.6e308,0.,0.),1:(1.7e308,0.,0.)} if kind=='offset' else {0:(0.,0.,0.),1:(1e160,0.,0.)}
    v=GraphVisualization(nx.DiGraph(edges),pos=pos,show_arrows=True,separate_reciprocal_edges=True)
    try:
        v.create_figure();cones=[t for t in v.fig.data if t.type=='cone']
        vectors=[(u,w,z) for t in cones for u,w,z in zip(t.u,t.v,t.w)]
        assert len(vectors)==len(edges)
        scale=v._last_3d_arrow_sizing['vector_scale']
        for vector in vectors:assert math.hypot(*vector)/scale==pytest.approx(1.,rel=1e-12)
        assert all(math.isfinite(value) for t in cones for axis in (t.x,t.y,t.z) for value in axis)
    finally:v.close()


@pytest.mark.parametrize('kind',['reciprocal','loop'])
def test_unrepresentable_generated_geometry_rejects_atomically_and_recovers(kind):
    """R38: finite control inputs that overflow geometry retain the last derived figure/state."""
    edges=[(0,1),(1,0)] if kind=='reciprocal' else [(0,0),(0,1)]
    v=GraphVisualization(nx.DiGraph(edges),pos={0:(0.,0.,0.),1:(1e100,0.,0.)},show_arrows=True,separate_reciprocal_edges=True)
    try:
        v.create_figure();before=v.fig.to_json();spec=v.arrow_spec;sizing=dict(v._last_3d_arrow_sizing)
        field='reciprocal_edge_curve_strength' if kind=='reciprocal' else 'self_loop_scale'
        setattr(v,field,1e308)
        with pytest.raises(ValueError,match='finite.*geometry|geometry.*finite'):
            v.update(nodes=False,edges=True,arrows=True,signal=False)
        assert v.fig.to_json()==before and v.arrow_spec==spec and v._last_3d_arrow_sizing==sizing
        setattr(v,field,.2 if kind=='reciprocal' else 1.5)
        v.update(nodes=False,edges=True,arrows=True,signal=False)
        assert any(t.type=='cone' for t in v.fig.data)
    finally:v.close()


def test_unrepresentable_padded_scene_range_rejects_before_figure_commit():
    """R38: finite points do not authorize an infinite locked display range."""
    v=GraphVisualization(nx.empty_graph(1),pos={0:(1.79e308,0.,0.)})
    try:
        with pytest.raises(ValueError,match='finite.*geometry|geometry.*finite'):v.create_figure()
        assert getattr(v,'fig',None) is None
    finally:v.close()


def test_finite_2d_arrow_sizes_cannot_commit_infinite_tail_coordinates():
    """R38: annotation geometry is validated independently of canonical finite shaft sizing."""
    v=GraphVisualization(nx.DiGraph([(0,1)]),pos={0:(1.7e308,0.),1:(1.6e308,0.)},show_arrows=True)
    try:
        v.create_figure();before=v.fig.to_json();spec=v.arrow_spec
        v.arrow_params={'shaft_length':1e308}
        with pytest.raises(ValueError,match='finite.*geometry|geometry.*finite'):
            v.update(nodes=False,edges=False,arrows=True,signal=False)
        assert v.fig.to_json()==before and v.arrow_spec==spec
    finally:v.close()


@pytest.mark.parametrize('cached',[False,True])
def test_palette_preflight_failure_keeps_previous_layers_and_recovers(cached):
    """Q3: invalid immutable or explicit tables fail before any staged layer mutation."""
    from alg_graphs.color_scales import Palette
    view=_atomic_viewer(3)
    before=view.fig.to_json();trace=view.fig.data[0]
    bad=((0.,'red'),(1.,'invalid-color'))
    try:
        with pytest.raises(ValueError):
            with view._atomic_render():
                edits=view._figure_edits()
                edits.layers['nodes']=[]
                edits.palettes.append((trace,Palette(bad,()) if cached else bad))
        assert view.fig.to_json()==before
        view.update()
    finally:view.close()


@pytest.mark.parametrize('dimension',[2,3])
def test_unchanged_layout_gate_reads_one_stored_snapshot_without_plotly_branch_traversal(dimension,monkeypatch):
    """R41: warm layout equality must not repeatedly traverse Plotly property objects."""
    from plotly.basedatatypes import BasePlotlyType
    from alg_graphs.render_commit import _layout_patch_matches
    viewer=_atomic_viewer(dimension);reads=[]
    original=BasePlotlyType.__getitem__
    def counted(self,key):
        reads.append(key);return original(self,key)
    try:
        patch={'scene':{'camera':{'eye':{'x':1.,'y':2.,'z':3.}}},'width':700}
        viewer.fig.update_layout(patch)
        monkeypatch.setattr(BasePlotlyType,'__getitem__',counted)
        assert _layout_patch_matches(viewer.fig.layout,patch)
        assert reads==[]
    finally:viewer.close()


@pytest.mark.parametrize('patch',[
    {'hoverlabel':{'font':{'color':None}}},
    {'scene':{'xaxis':{'title':{'text':None}}}},
])
def test_implicit_default_layout_comparison_retains_original_noop_identity(patch):
    """R41: stored-tree misses must retain public default-property comparison semantics."""
    view=_atomic_viewer(3)
    layout,template=view.fig.layout,view.fig.layout.template
    try:
        with view._atomic_render():view._update_render_layout(**patch)
        assert view.fig.layout is layout
        assert view.fig.layout.template is template
    finally:view.close()


def test_renderer_releases_buffers_even_when_owned_pane_close_raises(monkeypatch):
    """R45: rendering resources are cleared before a pane failure propagates."""
    from alg_graphs import GraphVisualization
    renderer = GraphVisualization(nx.path_graph(3), pos={i:(float(i),0.) for i in range(3)})
    pane = renderer.view()
    original = pane.close
    def fail():
        original()
        raise RuntimeError("pane cleanup observer")
    monkeypatch.setattr(pane, "close", fail)
    with pytest.raises(RuntimeError, match="pane cleanup observer"):
        renderer.close()
    renderer.close()
    assert renderer.closed and renderer.fig is None
    assert renderer._builder is None and renderer._plotly_pane is None


@pytest.mark.parametrize('dimension',[2,3])
@pytest.mark.parametrize('route',['array','list','mapping'])
def test_masked_signal_rejection_preserves_accepted_data_and_allows_recovery(dimension,route):
    """R50: masked storage must never leak into a rendered/normalized signal."""
    from alg_graphs import GraphVisualization
    viewer = GraphVisualization(nx.path_graph(3),pos={i:(float(i),0.,0.)[:dimension] for i in range(3)})
    try:
        viewer.set_signal([1.,2.,3.])
        viewer.create_figure()
        accepted = viewer.signal_values
        figure = viewer.fig.to_json()
        hidden = np.ma.array(999.,mask=True)
        bad = (np.ma.array([1.,999.,3.],mask=[False,True,False]) if route=='array' else
               [1.,hidden,3.] if route=='list' else {0:1.,1:hidden,2:3.})
        with pytest.raises(ValueError,match='masked'):
            viewer.set_signal(bad)
        assert viewer.signal_values is accepted and viewer.signal_max_value == 3.
        assert viewer.fig.to_json() == figure
        valid = np.ma.array([2.,4.,6.],mask=False)
        viewer.set_signal(valid)
        np.testing.assert_array_equal(viewer.signal_values,[2.,4.,6.])
        valid[0] = 100.
        assert viewer.signal_values[0] == 2.
    finally:
        viewer.close()


@pytest.mark.parametrize('gui_mode', [False, True])
@pytest.mark.parametrize('mounted', [False, True])
@pytest.mark.parametrize('action', ['error', 'cancel', 'close'])
@pytest.mark.parametrize('after', [False, True])
def test_pane_acquisition_drains_partial_resources_and_preserves_prior_roots(monkeypatch, gui_mode, mounted, action, after):
    """R83: bootstrap failure/close cannot strand a pane or publish a disposed view."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    from alg_graphs.camera_pane import CameraInitializer
    graph = nx.path_graph(3); pos = {i:(float(i),float(i%2),.2*i) for i in graph}
    owner = (GraphVisualizationGUI if gui_mode else GraphVisualization)(graph,pos=pos)
    surface = owner.view(); pane = owner._pane if gui_mode else surface
    prior = surface.get_root(Document()) if mounted else None
    doc = Document(); caller = pn.widgets.TextInput(value='caller'); host = pn.Column(caller)
    caller_root = host.get_root(doc); doc.add_root(caller_root)
    callback = lambda context: None; doc.on_session_destroyed(callback)
    before_callbacks = set(doc.session_destroyed_callbacks)
    build = CameraInitializer._get_model; captured = []; bootstraps = []
    original = KeyboardInterrupt('bootstrap cancelled') if action == 'cancel' else ValueError('bootstrap failed')
    def interrupted(self,*args,**kwargs):
        captured.append(self)
        model = build(self,*args,**kwargs) if after else None
        if model is not None: bootstraps.append(model)
        if action == 'close': owner.close()
        else: raise original
        return model if after else build(self,*args,**kwargs)
    monkeypatch.setattr(CameraInitializer,'_get_model',interrupted)
    try:
        with pytest.raises(RuntimeError if action == 'close' else type(original)) as result: surface.get_root(doc)
        if action != 'close': assert result.value is original
        expected = {prior.id} if mounted and action != 'close' else set()
        assert set(pane._models) == set(pane._plot_models) == set(pane._camera_wrappers) == set(pane._camera_initializers) == set(pane._mounts.roots) == expected
        assert not pane._mounts.pending and all(not item._models and item.disposed for item in captured)
        assert all(model.data.target is None for model in bootstraps)
        assert doc.session_destroyed_callbacks == before_callbacks
        caller.value = 'caller after bootstrap'; assert caller._models[caller_root.id][0].value == caller.value
        assert all(view[0] is not surface or key in expected for key,view in pn.state._views.items())
        monkeypatch.setattr(CameraInitializer,'_get_model',build)
        if action != 'close':
            retry = surface.get_root(doc); assert retry.id in pane._models
            if gui_mode: owner._node_size_widget.value = 29
            else: owner.node_size = 29; owner.update()
            assert all(model.data for model,_ in pane._plot_models.values())
        owner.close();owner.close()
        assert not pane._models and not pane._mounts.roots and not pane._mounts.pending
        assert not pane._camera_initializers and not pane._plot_models
        assert doc.session_destroyed_callbacks == before_callbacks
        assert list(graph) == list(pos)
    finally:
        monkeypatch.setattr(CameraInitializer,'_get_model',build)
        owner.close();host._cleanup(caller_root);doc.remove_root(caller_root)


@pytest.mark.parametrize('action', ['error', 'cancel', 'close'])
@pytest.mark.parametrize('mounted', [False, True])
def test_pane_acquisition_covers_public_preprocessing(monkeypatch, action, mounted):
    """R83: standalone root preprocessing cannot retain failed or post-close ownership."""
    from bokeh.document import Document
    owner = GraphVisualization(nx.path_graph(3),pos={i:(float(i),0.) for i in range(3)})
    pane = owner.view(); prior = pane.get_root(Document()) if mounted else None
    doc = Document(); preprocess = pane._preprocess
    original = KeyboardInterrupt('pane preprocessing cancelled') if action == 'cancel' else ValueError('pane preprocessing failed')
    def finalize(*args,**kwargs):
        preprocess(*args,**kwargs)
        if action == 'close': owner.close()
        else: raise original
    monkeypatch.setattr(pane,'_preprocess',finalize)
    try:
        with pytest.raises(RuntimeError if action == 'close' else type(original)) as result: pane.get_root(doc)
        if action != 'close': assert result.value is original
        expected = {prior.id} if mounted and action != 'close' else set()
        assert set(pane._models) == set(pane._mounts.roots) == expected
        assert not doc.session_destroyed_callbacks
        assert all(view[0] is not pane or key in expected for key,view in pn.state._views.items())
    finally:
        monkeypatch.setattr(pane,'_preprocess',preprocess);owner.close()


@pytest.mark.parametrize('interrupt_type', [ValueError, KeyboardInterrupt])
def test_pane_acquisition_preserves_original_and_independent_cleanup_errors(monkeypatch, interrupt_type):
    """R83: a failed source observer must not prevent independent bootstrap/model rollback."""
    from bokeh.document import Document
    from alg_graphs.camera_pane import CameraInitializer
    owner = GraphVisualization(nx.path_graph(3),pos={i:(float(i),0.) for i in range(3)})
    pane = owner.view(); build = CameraInitializer._get_model; captured = []
    original = interrupt_type('bootstrap interrupted'); cleanup_error = RuntimeError('source cleanup observer')
    def interrupted(self,*args,**kwargs):
        model = build(self,*args,**kwargs); inner = self.target
        source = inner.data_sources[0]
        def fail(attr,old,new): raise cleanup_error
        source.on_change('data',fail)
        captured.append((self,model,inner,source))
        raise original
    monkeypatch.setattr(CameraInitializer,'_get_model',interrupted)
    def leaves(error):
        return [leaf for item in error.exceptions for leaf in leaves(item)] if isinstance(error,BaseExceptionGroup) else [error]
    try:
        with pytest.raises(BaseException) as result: pane.get_root(Document())
        assert isinstance(result.value, BaseExceptionGroup)
        assert original in leaves(result.value) and cleanup_error in leaves(result.value)
        assert not pane._models and not pane._mounts.pending and not pane._mounts.roots
        for initializer,bootstrap,inner,source in captured:
            assert initializer.disposed and not initializer._models
            assert bootstrap.data.target is None and not inner.data_sources and not source.data
    finally:
        monkeypatch.setattr(CameraInitializer,'_get_model',build);owner.close()


@pytest.mark.parametrize('gui_mode', [False, True])
@pytest.mark.parametrize('action', ['cancel_after_registration','close_before_registration'])
def test_pane_acquisition_tracks_observable_mount_registration(monkeypatch, gui_mode, action):
    """R83: mount callback ownership precedes registration and survives late registration."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    owner=(GraphVisualizationGUI if gui_mode else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),0.) for i in range(3)})
    surface=owner.view();pane=owner._pane if gui_mode else surface
    doc=Document();caller=lambda context:None;doc.on_session_destroyed(caller)
    register=doc.on_session_destroyed;original=KeyboardInterrupt('registration cancelled')
    def interrupted(callback):
        if action=='close_before_registration':owner.close()
        register(callback)
        if action=='cancel_after_registration':raise original
    monkeypatch.setattr(doc,'on_session_destroyed',interrupted)
    try:
        with pytest.raises(KeyboardInterrupt if action=='cancel_after_registration' else RuntimeError) as result:surface.get_root(doc)
        if action=='cancel_after_registration':assert result.value is original
        assert doc.session_destroyed_callbacks=={caller}
        assert not pane._models and not pane._mounts.pending and not pane._mounts.roots
        monkeypatch.setattr(doc,'on_session_destroyed',register)
        if not owner.closed:surface.get_root(doc)
    finally:
        monkeypatch.setattr(doc,'on_session_destroyed',register);owner.close()


@pytest.mark.parametrize('gui_mode',[False,True])
@pytest.mark.parametrize('phase',['preprocess','registration'])
@pytest.mark.parametrize('mounted',[False,True])
@pytest.mark.parametrize('action',['error','cancel','close'])
def test_primary_root_acquisition_preserves_indirect_parent_mount(monkeypatch,gui_mode,phase,mounted,action):
    """R86: indirect caller mounts cannot adopt another public invocation's rollback record."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    owner=(GraphVisualizationGUI if gui_mode else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2)) for i in range(3)})
    surface=owner.view();pane=owner._pane if gui_mode else surface
    prior=surface.get_root(Document()) if mounted else None
    doc=Document();inner_doc=Document();caller=lambda context:None
    doc.on_session_destroyed(caller);inner_doc.on_session_destroyed(caller)
    caller_input=pn.widgets.TextInput(value='caller');host=pn.Column(caller_input,surface)
    preprocess=surface._preprocess;register=doc.on_session_destroyed;inner=[];fired=False
    original=KeyboardInterrupt('primary cancelled') if action=='cancel' else ValueError('primary failed')
    def nested():
        nonlocal fired
        if fired:return
        fired=True;inner.append(host.get_root(inner_doc))
        if action=='close':owner.close()
        else:raise original
    if phase=='preprocess':
        def finalize(*args,**kwargs):preprocess(*args,**kwargs);nested()
        monkeypatch.setattr(surface,'_preprocess',finalize)
    else:
        def registration(callback):register(callback);nested()
        monkeypatch.setattr(doc,'on_session_destroyed',registration)
    try:
        with pytest.raises(RuntimeError if action=='close' else type(original)) as result:surface.get_root(doc)
        if action!='close':assert result.value is original
        expected=set() if action=='close' else {inner[0].id}|({prior.id} if prior is not None else set())
        assert set(surface._models)==set(surface._mounts.roots)==set(pane._models)==expected
        assert not surface._root_acquisitions and not surface._mounts.pending and not pane._mounts.pending
        assert doc.session_destroyed_callbacks=={caller}
        caller_input.value='caller after rollback'
        assert caller_input._models[inner[0].id][0].value==caller_input.value
        assert pn.state._views[inner[0].id][0] is host
        monkeypatch.setattr(surface,'_preprocess',preprocess);monkeypatch.setattr(doc,'on_session_destroyed',register)
        if action!='close':
            assert inner_doc.session_destroyed_callbacks>{caller}
            if gui_mode:
                owner._node_size_widget.value=29
                assert owner._node_size_widget._models[inner[0].id][0].value==29
            else:owner.node_size=29;owner.update()
            assert pane._plot_models[inner[0].id][0].data
            retry=surface.get_root(doc);assert retry.id in surface._models
        owner.close();owner.close()
        assert not pane._models and not surface._mounts.roots
    finally:
        monkeypatch.setattr(surface,'_preprocess',preprocess);monkeypatch.setattr(doc,'on_session_destroyed',register)
        owner.close()
        for root in inner:host._cleanup(root);pn.state._views.pop(root.id,None)


def test_primary_root_acquisition_preserves_independent_rollback_errors(monkeypatch):
    """R86: rollback errors stay visible without destroying a successful indirect mount."""
    from bokeh.document import Document
    owner=GraphVisualization(nx.path_graph(3),pos={i:(float(i),0.) for i in range(3)})
    pane=owner.view();doc=Document();inner_doc=Document();host=pn.Column(pane);inner=[]
    preprocess=pane._preprocess;original=ValueError('preprocessing failed');cleanup=RuntimeError('source cleanup failed')
    def finalize(root,*args,**kwargs):
        preprocess(root,*args,**kwargs);inner.append(host.get_root(inner_doc))
        source=pane._plot_models[root.id][0].data_sources[0]
        def fail(attr,old,new):raise cleanup
        source.on_change('data',fail);raise original
    monkeypatch.setattr(pane,'_preprocess',finalize)
    def leaves(error):return [leaf for child in error.exceptions for leaf in leaves(child)] if isinstance(error,BaseExceptionGroup) else [error]
    try:
        with pytest.raises(BaseException) as result:pane.get_root(doc)
        assert isinstance(result.value,BaseExceptionGroup)
        assert original in leaves(result.value) and cleanup in leaves(result.value)
        assert set(pane._models)=={inner[0].id} and pane._plot_models[inner[0].id][0].data
        assert not doc.session_destroyed_callbacks
    finally:
        monkeypatch.setattr(pane,'_preprocess',preprocess);owner.close()
        for root in inner:host._cleanup(root);pn.state._views.pop(root.id,None)


@pytest.mark.parametrize('gui_mode',[False,True])
@pytest.mark.parametrize('mounted',[False,True])
@pytest.mark.parametrize('outcome',['recover','error','cancel','remove'])
def test_pending_same_root_reuse_rejects_without_parent_leaks(monkeypatch,gui_mode,mounted,outcome):
    """R87: rejected pending reuse and its removal cannot acquire or release the primary model."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    from alg_graphs.camera_pane import CameraInitializer
    owner=(GraphVisualizationGUI if gui_mode else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2)) for i in range(3)})
    surface=owner.view();pane=owner._pane if gui_mode else surface
    prior=surface.get_root(Document()) if mounted else None
    caller=pn.widgets.TextInput(value='caller');left=pn.Column();right=pn.Column();host=pn.Row(caller,left,right)
    doc=Document();root=host.get_root(doc);doc.add_root(root)
    build=CameraInitializer._get_model;fired=False
    original=KeyboardInterrupt('primary cancelled') if outcome=='cancel' else ValueError('primary failed')
    def bootstrap(initializer,*args,**kwargs):
        nonlocal fired
        model=build(initializer,*args,**kwargs)
        if fired:return model
        fired=True
        with pytest.raises(RuntimeError,match='already being constructed'):
            right.append(surface)
        right.clear()
        if outcome=='remove':left.clear()
        elif outcome in ('error','cancel'):raise original
        return model
    monkeypatch.setattr(CameraInitializer,'_get_model',bootstrap)
    try:
        if outcome=='recover':left.append(surface)
        else:
            with pytest.raises(BaseException) as result:left.append(surface)
            if outcome=='remove':assert isinstance(result.value,RuntimeError) and 'released' in str(result.value)
            else:assert result.value is original
        assert fired and not owner.closed
        assert not surface._mounts.pending and not pane._mounts.pending
        if gui_mode:assert not surface._accessibility_service.disposed
        monkeypatch.setattr(CameraInitializer,'_get_model',build)
        if outcome!='recover':
            left.clear();right.clear()
            expected={prior.id} if prior is not None else set()
            assert set(surface._models)==set(pane._models)==expected
            if gui_mode:assert not surface._accessibility_service.disposed
            left.append(surface)
        right.append(surface)
        model=surface._models[root.id][0]
        assert left._models[root.id][0].children[0] is model
        assert right._models[root.id][0].children[0] is model
        assert len(surface._model_parents[root.id])==2
        left.clear();assert not owner.closed and root.id in surface._models
        if gui_mode:owner._node_size_widget.value=29
        else:owner.node_size=29;owner.update()
        assert pane._plot_models[root.id][0].data
        caller.value='caller after shared removal';assert caller._models[root.id][0].value==caller.value
        right.clear()
        if prior is None:
            assert owner.closed and not surface._models and not pane._models
        else:
            assert not owner.closed and set(surface._models)=={prior.id}
            surface._cleanup(prior);assert owner.closed
        assert not surface._mounts.roots and not pane._mounts.roots
        owner.close();owner.close()
    finally:
        monkeypatch.setattr(CameraInitializer,'_get_model',build)
        owner.close();host._cleanup(root);doc.remove_root(root);pn.state._views.pop(root.id,None)


@pytest.mark.parametrize(('gui_mode','producer'),[(False,'main'),(True,'main'),(True,'prewarm')])
@pytest.mark.parametrize('mounted',[False,True])
@pytest.mark.parametrize('phase',['linking','bootstrap'])
@pytest.mark.parametrize('outcome',['success','error','cancel'])
def test_parent_publication_reconciles_reentrant_caller_contents(monkeypatch,gui_mode,producer,mounted,phase,outcome):
    """R89: a primary parent edit cannot expose an inner model or lose a caller control."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    from alg_graphs.camera_pane import CameraInitializer
    owner=(GraphVisualizationGUI if gui_mode else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2)) for i in range(3)})
    surface=owner.view();pane=owner._pane if gui_mode else surface
    probe_pane=owner._prewarm_pane if producer=='prewarm' else pane
    prior=surface.get_root(Document()) if mounted else None
    caller=pn.widgets.TextInput(value='caller');left=pn.Column();host=pn.Row(left)
    doc=Document();root=host.get_root(doc);doc.add_root(root);parent=left._models[root.id][0]
    callbacks=list(parent._callbacks.get('children',[]));fired=False
    original=KeyboardInterrupt('primary cancelled') if outcome=='cancel' else ValueError('primary failed')
    def mutate():
        nonlocal fired
        if fired:return
        fired=True;left.append(caller)
        assert parent.children[0] is surface._models[root.id][0]
        assert parent.children[0] is not probe_pane._plot_models[root.id][0]
        assert caller._models[root.id][0] in parent.children
        if outcome!='success':raise original
    build=CameraInitializer._get_model;link=pn.pane.Plotly._link_props
    def bootstrap(initializer,*args,**kwargs):
        model=build(initializer,*args,**kwargs)
        if phase=='bootstrap' and any(item[0] is initializer.target for item in probe_pane._plot_models.values()):mutate()
        return model
    def linking(instance,*args,**kwargs):
        result=link(instance,*args,**kwargs)
        if instance is probe_pane and phase=='linking':mutate()
        return result
    monkeypatch.setattr(CameraInitializer,'_get_model',bootstrap)
    monkeypatch.setattr(pn.pane.Plotly,'_link_props',linking)
    try:
        if outcome=='success':left.append(surface)
        else:
            with pytest.raises(BaseException) as failure:left.append(surface)
            assert failure.value is original
            left.remove(surface)
        assert fired and not owner.closed and caller in left.objects
        assert not surface._mounts.pending and not pane._mounts.pending
        assert list(parent._callbacks.get('children',[]))==callbacks
        monkeypatch.setattr(CameraInitializer,'_get_model',build)
        monkeypatch.setattr(pn.pane.Plotly,'_link_props',link)
        if outcome!='success':left.append(surface)
        expected=[item._models[root.id][0] for item in left.objects]
        assert parent.children==expected and len(expected)==2
        assert len(surface._model_parents[root.id])==1
        caller.value='caller after reconciliation';assert caller._models[root.id][0].value==caller.value
        if gui_mode:owner._node_size_widget.value=29
        else:owner.node_size=29;owner.update()
        assert pane._plot_models[root.id][0].data
        left.clear()
        assert not owner.closed if mounted else owner.closed
        owner.close();owner.close()
    finally:
        monkeypatch.setattr(CameraInitializer,'_get_model',build);monkeypatch.setattr(pn.pane.Plotly,'_link_props',link)
        owner.close();host._cleanup(root);doc.remove_root(root);pn.state._views.pop(root.id,None)
        if prior is not None:pn.state._views.pop(prior.id,None)


@pytest.mark.parametrize('phase',['linking','bootstrap'])
def test_root_owned_relayout_requests_survive_construction_and_repeated_delivery(monkeypatch,phase):
    """R91: immutable per-root camera messages reach every view, including pending roots."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    from alg_graphs.camera_pane import CameraInitializer
    owner=GraphVisualizationGUI(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i) for i in range(3)},force_3d=True)
    owner.view();pane=owner._pane;prior=pane.get_root(Document());fired=False
    payload={'scene.camera.eye.x':3.5,'scene.uirevision':'test-camera'}
    link=pn.pane.Plotly._link_props;build=CameraInitializer._get_model
    def send():
        nonlocal fired
        if fired:return
        fired=True;pane._send_relayout_msg(payload)
    def linking(instance,*args,**kwargs):
        value=link(instance,*args,**kwargs)
        if instance is pane and phase=='linking':send()
        return value
    def bootstrap(initializer,*args,**kwargs):
        model=build(initializer,*args,**kwargs)
        if phase=='bootstrap':send()
        return model
    monkeypatch.setattr(pn.pane.Plotly,'_link_props',linking);monkeypatch.setattr(CameraInitializer,'_get_model',bootstrap)
    root=None
    try:
        root=pane.get_root(Document());assert fired
        initializers=[pane._camera_initializers[key] for key in (prior.id,root.id)]
        assert all(item.relayout_request['payload']==payload for item in initializers)
        sequences=[item.relayout_request['sequence'] for item in initializers]
        pane._send_relayout_msg(payload)
        assert [item.relayout_request['sequence'] for item in initializers]==[value+1 for value in sequences]
        payload['scene.camera.eye.x']=999
        assert all(item.relayout_request['payload']['scene.camera.eye.x']==3.5 for item in initializers)
        assert initializers[0].relayout_request is not initializers[1].relayout_request
        owner.close();assert all(item.relayout_request is None and item.target is None for item in initializers)
    finally:
        owner.close();pn.state._views.pop(prior.id,None)
        if root is not None:pn.state._views.pop(root.id,None)


def test_relayout_broadcast_preserves_reentrant_latest_request_for_all_roots():
    """R91: a nested camera request cannot be overwritten by an older broadcast's remaining roots."""
    from bokeh.document import Document
    owner=GraphVisualization(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i) for i in range(3)})
    pane=owner.view();pane.link_figure=False;roots=[pane.get_root(Document()) for _ in range(2)]
    initializers=[pane._camera_initializers[root.id] for root in roots];fired=False
    def nested(event):
        nonlocal fired
        if fired:return
        fired=True;pane._send_relayout_msg({'scene.camera.eye.x':4.5})
    watcher=initializers[0].param.watch(nested,'relayout_request')
    try:
        pane._send_relayout_msg({'scene.camera.eye.x':3.5})
        assert fired and all(item.relayout_request['payload']['scene.camera.eye.x']==4.5 for item in initializers)
        assert len({item.relayout_request['sequence'] for item in initializers})==1
    finally:
        initializers[0].param.unwatch(watcher);owner.close()
        for root in roots:pn.state._views.pop(root.id,None)


@pytest.mark.parametrize('gui_mode',[False,True])
@pytest.mark.parametrize('container',['Column','Row','Tabs','GridBox','GridSpec'])
@pytest.mark.parametrize('outcome',['success','error','cancel'])
def test_primary_container_publication_uses_native_retry(monkeypatch,gui_mode,container,outcome):
    """R94: native-retry containers preserve primary reentrant caller edits, leases and recovery."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    from alg_graphs.camera_pane import CameraInitializer
    owner=(GraphVisualizationGUI if gui_mode else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2)) for i in range(3)})
    surface=owner.view();pane=owner._pane if gui_mode else surface
    holder=getattr(pn,container)();host=pn.Column(holder);caller=pn.widgets.TextInput(value='caller')
    doc=Document();root=host.get_root(doc);doc.add_root(root);build=CameraInitializer._get_model;fired=False
    original=KeyboardInterrupt('container cancelled') if outcome=='cancel' else ValueError('container failed')
    def add(item):
        if container in ('Tabs','Accordion'):holder.append(('Graph' if item is surface else 'Caller',item))
        elif container=='GridSpec':holder[0 if item is surface else 1,0]=item
        else:holder.append(item)
    def bootstrap(initializer,*args,**kwargs):
        nonlocal fired
        model=build(initializer,*args,**kwargs)
        if not fired:
            fired=True;add(caller)
            if outcome!='success':raise original
        return model
    monkeypatch.setattr(CameraInitializer,'_get_model',bootstrap)
    try:
        if outcome=='success':add(surface)
        else:
            with pytest.raises(BaseException) as failure:add(surface)
            assert failure.value is original
            monkeypatch.setattr(CameraInitializer,'_get_model',build)
            if container=='Tabs':
                holder.remove(surface);add(surface)
            else:holder.param.trigger('objects')
        assert fired and not surface._mounts.pending and not pane._mounts.pending
        assert len(surface._model_parents[root.id])==1
        parent=holder._models[root.id][0]
        assert surface._models[root.id][0] in parent.references()
        assert caller._models[root.id][0] in parent.references()
        caller.value='caller after publication';assert caller._models[root.id][0].value==caller.value
        if gui_mode:owner._node_size_widget.value=29
        else:owner.node_size=29;owner.update()
        assert pane._plot_models[root.id][0].data
        owner.close();owner.close();assert not pane._models
    finally:
        monkeypatch.setattr(CameraInitializer,'_get_model',build);owner.close();host._cleanup(root)
        doc.remove_root(root);pn.state._views.pop(root.id,None)


@pytest.mark.parametrize('gui_mode',[False,True])
@pytest.mark.parametrize('swallow',[False,True])
def test_primary_container_reactive_reentry_rejects_and_retries_without_stale_children(monkeypatch,gui_mode,swallow):
    """R94: unsupported ReactiveHTML reentry is explicit, failure-safe and retriable outside construction."""
    from bokeh.document import Document
    from alg_graphs import GraphVisualizationGUI
    from alg_graphs.camera_pane import CameraInitializer
    owner=(GraphVisualizationGUI if gui_mode else GraphVisualization)(nx.path_graph(3),pos={i:(float(i),float(i%2)) for i in range(3)})
    surface=owner.view();pane=owner._pane if gui_mode else surface
    caller=pn.widgets.TextInput(value='caller');holder=pn.FlexBox();host=pn.Column(holder)
    doc=Document();root=host.get_root(doc);doc.add_root(root);build=CameraInitializer._get_model;fired=False
    def bootstrap(initializer,*args,**kwargs):
        nonlocal fired
        model=build(initializer,*args,**kwargs)
        if not fired:
            fired=True
            try:holder.append(caller)
            except RuntimeError:
                if not swallow:raise
        return model
    monkeypatch.setattr(CameraInitializer,'_get_model',bootstrap)
    try:
        with pytest.raises(RuntimeError,match='ReactiveHTML.*retry'):holder.append(surface)
        assert not surface._mounts.pending and not pane._mounts.pending and not owner.closed
        assert root.id not in surface._models and root.id not in pane._models
        assert holder.objects==[surface,caller]
        monkeypatch.setattr(CameraInitializer,'_get_model',build);holder.param.trigger('objects')
        parent=holder._models[root.id][0]
        assert surface._models[root.id][0] in parent.references() and caller._models[root.id][0] in parent.references()
        assert len(surface._model_parents[root.id])==1
        holder.remove(caller);assert root.id not in caller._models
        holder.append(caller);caller.value='caller after retry'
        assert caller._models[root.id][0].value==caller.value
        owner.close();owner.close()
    finally:
        monkeypatch.setattr(CameraInitializer,'_get_model',build);owner.close();host._cleanup(root)
        doc.remove_root(root);pn.state._views.pop(root.id,None)


@pytest.mark.parametrize('kind',['marker','object-list'])
def test_supported_panel_extraction_preserves_nested_arrays_and_buffer_identity(kind):
    """R150: the supported Panel floor owns safe nested extraction, including object lists, without a local recursive copy."""
    import panel as pn
    import plotly.graph_objects as go
    from alg_graphs.camera_pane import CameraPreservingPlotly
    values=np.array([1.,2.,3.])
    trace=(go.Scatter(x=values,y=values,marker=dict(size=values)) if kind=='marker'
           else go.Splom(dimensions=[dict(label='a',values=values),dict(label='b',values=values+1)]))
    figure=go.Figure(trace)
    exported=figure.to_json()
    original=figure._data[0]
    path=('marker','size') if kind=='marker' else ('dimensions',0,'values')
    def lookup(root):
        for part in path:root=root[part]
        return root
    buffer=lookup(original)
    for pane_type in [pn.pane.Plotly,CameraPreservingPlotly]:
        snapshot=pane_type._plotly_json_wrapper(figure)
        arrays={};pane_type._get_sources_for_trace(snapshot['data'][0],arrays)
        assert lookup(original) is buffer
        assert arrays['marker.size' if kind=='marker' else 'dimensions.0.values'][0] is buffer
        np.testing.assert_array_equal(lookup(original),values)
    assert figure.to_json()==exported
