"""Behavioral regressions for milestone 1; no GUI server is needed here."""

from functools import partial
import subprocess
import sys

import networkx as nx
import numpy as np
import panel as pn
import plotly.graph_objects as go
import pytest

from alg_graphs import GraphVisualization


def node_points(figure):
    """Recover labels and coordinates without assuming one trace per color."""
    result = {}
    for trace in figure.data:
        if trace.name != "Nodes":
            continue
        for i, label in enumerate(trace.text):
            point = [trace.x[i], trace.y[i]]
            if trace.type == "scatter3d":
                point.append(trace.z[i])
            result[label] = point
    return result


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("container", [tuple, list, np.array])
def test_first_view_preserves_node_identity_and_coordinates(dimension, container):
    nodes = ["sensor-z", 17, ("sensor", 2), "isolate"]
    graph = nx.Graph()
    graph.add_nodes_from(nodes)
    graph.add_edges_from([(nodes[0], nodes[1]), (nodes[1], nodes[2])])
    positions = {
        node: container([float(i), float(i * i), 0.5 * i][:dimension])
        for i, node in enumerate(nodes)
    }
    viewer = GraphVisualization(graph, pos=positions)
    pane = viewer.view()
    assert isinstance(pane, pn.pane.Plotly)
    assert viewer.graph is graph
    assert viewer.node_list == nodes
    assert viewer.view() is pane
    assert viewer.__panel__() is pane
    assert viewer._is_3d == (dimension == 3)
    points = node_points(viewer.fig)
    assert set(points) == {str(node) for node in nodes}
    for node in nodes:
        np.testing.assert_allclose(points[str(node)], positions[node])


@pytest.mark.parametrize("dimension", [2, 3])
def test_position_inputs_are_owned_and_layout_change_reaches_existing_pane(dimension):
    graph = nx.path_graph(["b", "a"])
    positions = {"b": np.zeros(dimension), "a": np.ones(dimension)}
    viewer = GraphVisualization(graph, pos=positions)
    pane = viewer.view()
    positions["a"][:] = 99
    np.testing.assert_allclose(node_points(viewer.fig)["a"], np.ones(dimension))
    assert tuple(viewer.pos["a"]) == (1.0,) * dimension
    new_dimension = 5 - dimension
    viewer.modify_pos({"b": [0] * new_dimension, "a": [2] * new_dimension})
    assert viewer.view() is pane
    assert pane.object is viewer.fig
    np.testing.assert_allclose(node_points(viewer.fig)["a"], [2] * new_dimension)


@pytest.mark.parametrize("positions", [
    {0: (0, 0)},
    {0: (0, 0), 1: (1, 0), 2: (2, 0)},
    {0: (0, 0), 1: (1, 0, 0)},
    {0: (0, 0), 1: (1, np.nan)},
    {0: (0, 0), 1: (np.inf, 0)},
    {0: (0, 0), 1: (1, 1j)},
    {0: (0, 0), 1: ((1, 2), (3, 4))},
    {0: (0, 0), 1: ("invalid", 0)},
    [(0, 0), (1, 0)],
])
def test_invalid_positions_fail_before_state_changes(positions):
    graph = nx.path_graph(2)
    with pytest.raises(ValueError, match="position"):
        GraphVisualization(graph, pos=positions)
    viewer = GraphVisualization(graph, pos={0: (0, 0), 1: (1, 0)})
    pane = viewer.view()
    before = viewer.fig.to_json()
    old_pos = viewer.pos.copy()
    with pytest.raises(ValueError, match="position"):
        viewer.modify_pos(positions)
    assert viewer.fig.to_json() == before
    assert viewer.pos == old_pos
    assert viewer.view() is pane


@pytest.mark.parametrize("graph", [nx.Graph(), nx.empty_graph(1), nx.empty_graph(3)])
def test_empty_and_edgeless_graphs_render_without_nonfinite_bounds(graph):
    viewer = GraphVisualization(graph)
    figure = viewer.create_figure()
    assert isinstance(figure, go.Figure)
    assert np.isfinite(list(viewer.graph_bbox.values())).all()
    assert np.isfinite(viewer.avg_edge_length)
    assert len(node_points(figure)) == len(graph)
    assert not any(trace.name == "Edges" for trace in figure.data)
    assert viewer.edge_x.shape == (0,)


def test_default_layout_is_reproducible_and_accepts_seed_override():
    graph = nx.path_graph(7)
    first = GraphVisualization(graph)
    second = GraphVisualization(graph)
    third = GraphVisualization(graph, layout_seed=9)
    np.testing.assert_array_equal(first.node_x, second.node_x)
    assert not np.allclose(first.node_x, third.node_x)


@pytest.mark.parametrize("graph", [nx.MultiGraph([(0, 1)]), nx.Graph([(0, 0)])])
def test_unsupported_geometry_has_explicit_error(graph):
    with pytest.raises(ValueError, match="[Mm]ulti|loop"):
        GraphVisualization(graph)


@pytest.mark.parametrize("domain", ["node", "edge", "signal_edge"])
def test_cache_domain_is_explicit_for_tuple_nodes(domain):
    # A tuple is BOTH a node label and an edge identity in this graph.
    graph = nx.DiGraph()
    graph.add_nodes_from([("a", "b"), "a", "b"])
    graph.add_edge("a", "b")
    viewer = GraphVisualization(graph)
    if domain == "node":
        viewer.node_size = np.array([4., 7., 9.])
        viewer._set_node_size()
        actual = viewer._get_node_size(("a", "b"))
        expected = 4.
    elif domain == "edge":
        viewer.edge_width = np.array([6.])
        viewer._set_edge_width()
        actual = viewer._get_edge_width(("a", "b"))
        expected = 6.
    else:
        viewer.signal_edge_color = {("a", "b"): "red", "a": "blue", "b": "green"}
        viewer._set_signal_edge_color()
        actual = viewer._get_signal_edge_color(("a", "b"))
        expected = "rgb(255,0,0)"
    assert actual == expected


@pytest.mark.parametrize("directed", [False, True])
def test_reversed_edge_keys_only_apply_to_undirected_graphs(directed):
    graph = nx.DiGraph() if directed else nx.Graph()
    graph.add_edge("left", "right")
    viewer = GraphVisualization(graph, edge_width={("right", "left"): 7})
    figure = viewer.create_figure()
    edges = [trace for trace in figure.data if trace.name == "Edges"]
    assert len(edges) == 1
    assert edges[0].line.width == (2 if directed else 7)


@pytest.mark.parametrize("style_format", ["mapping", "array", "callable"])
def test_sizes_and_colors_follow_insertion_order(style_format):
    nodes = [30, 2, 17]
    graph = nx.path_graph(nodes)
    positions = {node: (float(i), 0.) for i, node in enumerate(nodes)}
    sizes = [8., 13., 21.]
    colors = ["red", "green", "blue"]
    def as_style(values):
        if style_format == "mapping":
            return dict(zip(reversed(nodes), reversed(values)))
        if style_format == "array":
            return np.array(values)
        return lambda node: values[nodes.index(node)]
    viewer = GraphVisualization(graph, pos=positions,
                                node_size=as_style(sizes), node_color=as_style(colors))
    figure = viewer.create_figure()
    rendered = {}
    for trace in figure.data:
        if trace.name == "Nodes":
            for label, size in zip(trace.text, trace.marker.size):
                rendered[label] = (size, trace.marker.color)
    assert rendered == {
        "30": (8., "rgb(255,0,0)"),
        "2": (13., "rgb(0,128,0)"),
        "17": (21., "rgb(0,0,255)"),
    }


@pytest.mark.parametrize("attribute", ["node_size", "edge_width", "node_color", "edge_color"])
@pytest.mark.parametrize("bad_value", [np.array([1.]), np.ones((3, 2))])
def test_style_arrays_reject_invalid_shapes(attribute, bad_value):
    with pytest.raises(ValueError, match="shape"):
        GraphVisualization(nx.path_graph(4), **{attribute: bad_value})


@pytest.mark.parametrize("attribute", ["node_size", "edge_width"])
@pytest.mark.parametrize("value", [-1, np.nan, np.inf])
def test_sizes_and_widths_are_finite_nonnegative(attribute, value):
    with pytest.raises(ValueError, match="finite|nonnegative"):
        GraphVisualization(nx.path_graph(3), **{attribute: value})


@pytest.mark.parametrize("dimension", [2, 3])
def test_trace_builders_are_pure_and_arrows_are_owned_once(dimension):
    graph = nx.DiGraph([("source", "target")])
    positions = {"source": [0.] * dimension, "target": [1.] * dimension}
    viewer = GraphVisualization(graph, pos=positions, show_arrows=True)
    # Builders must also work before a figure exists.
    assert len(viewer._create_edge_traces()) == 1
    assert viewer.fig is None
    figure = viewer.create_figure()
    before = figure.to_json()
    viewer._create_edge_traces()
    viewer._create_node_traces()
    assert figure.to_json() == before
    for _ in range(3):
        figure = viewer.create_figure()
        if dimension == 2:
            assert len(figure.layout.annotations) == 1
            arrow = figure.layout.annotations[0]
            assert arrow.x > arrow.ax and arrow.y > arrow.ay
        else:
            cones = [trace for trace in figure.data if trace.type == "cone"]
            assert len(cones) == 1
            assert len(cones[0].x) == 1
            assert cones[0].u[0] > 0
    viewer.show_edges = False
    figure = viewer.create_figure()
    assert not figure.layout.annotations
    assert not any(trace.type == "cone" for trace in figure.data)


def test_position_update_does_not_resolve_style_callables_again():
    calls = []
    viewer = GraphVisualization(nx.path_graph(3), edge_color=lambda edge: calls.append(edge) or "red")
    viewer.view()
    before = len(calls)
    viewer.modify_pos({0: (0, 0), 1: (1, 0), 2: (2, 0)})
    assert len(calls) == before


def test_general_callable_and_mapping_styles_are_supported():
    from types import MappingProxyType

    def size(offset, node):
        return offset + node

    viewer = GraphVisualization(nx.path_graph(3), node_size=partial(size, 10),
                                edge_width=MappingProxyType({(0, 1): 3, (1, 2): 5}))
    viewer.create_figure()
    np.testing.assert_array_equal(viewer._node_size_cache, [10, 11, 12])
    np.testing.assert_array_equal(viewer._edge_width_cache, [3, 5])


def test_create_figure_honors_new_styles_and_reuses_display_pane():
    viewer = GraphVisualization(nx.path_graph(3))
    pane = viewer.view()
    viewer.create_figure(node_color="red", node_size=23)
    assert viewer.view() is pane
    assert pane.object is viewer.fig
    nodes = [trace for trace in viewer.fig.data if trace.name == "Nodes"]
    assert nodes[0].marker.color == "rgb(255,0,0)"
    np.testing.assert_array_equal(nodes[0].marker.size, [23, 23, 23])


@pytest.mark.parametrize("style_format", ["mapping", "array", "callable"])
def test_numeric_color_channel_is_mapped_once_in_node_order(style_format, monkeypatch):
    import alg_graphs.graphvisualization as module

    nodes = ["last", "first", "middle"]
    values = [0., 5., 10.]
    calls = []
    original = module.assign_colors

    def counted(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(module, "assign_colors", counted)
    if style_format == "mapping":
        colors = dict(zip(nodes, values))
    elif style_format == "array":
        colors = np.array(values)
    else:
        colors = lambda node: values[nodes.index(node)]
    viewer = GraphVisualization(nx.path_graph(nodes), node_color=colors, node_cmap="Viridis")
    assert len(calls) == 1
    # Known Viridis endpoint and midpoint RGB values, independent of our helper.
    assert [viewer._get_node_color(node) for node in nodes] == [
        "rgb(68,1,84)", "rgb(32,144,140)", "rgb(253,231,36)",
    ]
    assert len(calls) == 1  # Entity lookups never recompute the colormap.


@pytest.mark.parametrize("palette", ["Plasma", "fire"])
def test_constant_numeric_colors_resolve_palette_and_use_midpoint(palette):
    from matplotlib import colormaps
    import colorcet

    reference = colorcet.cm[palette] if palette in colorcet.cm else colormaps[palette.lower()]
    expected = "rgb({},{},{})".format(*(int(c * 255) for c in reference(0.5)[:3]))
    viewer = GraphVisualization(nx.path_graph(3), node_color=np.ones(3), node_cmap=palette)
    assert list(viewer._node_color_cache) == [expected] * 3


@pytest.mark.parametrize("values", [{"a": 1., "b": 1.}, {"a": 1., "b": 2.}])
def test_invalid_palette_fallback_matches_for_constant_and_varying_fields(values):
    from alg_graphs import assign_colors

    with pytest.warns(UserWarning, match="not found"):
        colors = assign_colors(values, cmap="not-a-palette")
    assert colors == {key: "rgb(128,128,128)" for key in values}


def test_public_color_helper_handles_numpy_numeric_scalars():
    from alg_graphs import assign_colors

    colors = assign_colors({"low": np.int64(0), "high": np.int64(10)})
    assert colors == {"low": "rgb(68,1,84)", "high": "rgb(253,231,36)"}


@pytest.mark.parametrize("dimension", [2, 3])
def test_coincident_endpoints_do_not_create_invalid_arrows(dimension):
    viewer = GraphVisualization(nx.DiGraph([(0, 1)]),
                                pos={0: [0.] * dimension, 1: [0.] * dimension},
                                show_arrows=True)
    figure = viewer.create_figure()
    assert not figure.layout.annotations
    assert not any(trace.type == "cone" for trace in figure.data)


def test_import_does_not_create_files_or_configure_application_logging(tmp_path):
    # A fresh interpreter detects import-time side effects hidden by pytest's imports.
    code = (
        "import logging; before = tuple(logging.getLogger().handlers); "
        "import alg_graphs; "
        "assert tuple(logging.getLogger().handlers) == before; "
        "assert not any(isinstance(h, logging.FileHandler) for h in "
        "logging.getLogger('ParamStateMachine').handlers); "
        "assert alg_graphs.ParamStateMachine is not None"
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path,
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert not (tmp_path / "state_machine.log").exists()
