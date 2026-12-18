"""Numerical, cache-boundary and renderer regressions for milestone 2."""

from dataclasses import FrozenInstanceError
import networkx as nx
import numpy as np
import pytest

from alg_graphs import GraphVisualization
from alg_graphs.color_scales import (
    ColorScale, clear_palette_cache, get_palette, palette_cache_info,
    resolve_channel, resolve_values,
)


@pytest.mark.parametrize("name", ["Viridis", "matplotlib:blues_r", "colorcet:fire", "plotly:Viridis", "plotly:Safe"])
def test_palette_providers_are_shared_and_immutable(name):
    clear_palette_cache()
    palette = get_palette(name)
    assert get_palette(name) is palette
    assert get_palette(name.upper()) is palette
    assert palette_cache_info().misses == 1
    with pytest.raises(FrozenInstanceError):
        palette.stops = ()
    with pytest.raises(TypeError):
        palette.stops[0] = (0, "red")


def test_palette_cache_is_bounded_and_custom_input_is_copied():
    clear_palette_cache()
    custom = [[0, "black"], [1, "white"]]
    palette = get_palette(custom)
    custom[1][1] = "red"
    assert palette.sample([0., 0.5, 1.]) == ("rgb(0,0,0)", "rgb(127,127,127)", "rgb(255,255,255)")
    for i in range(80):
        get_palette([[0, "black"], [1, f"rgb({i},0,255)"]])
    assert palette_cache_info().currsize == 64
    clear_palette_cache()
    assert palette_cache_info().currsize == 0


@pytest.mark.parametrize("bad", ["missing:name", "not-a-palette", [], [[0.1, "red"], [1, "blue"]], [[0, "red"], [1, "invalid"]]])
def test_palette_validation(bad):
    with pytest.raises(ValueError):
        get_palette(bad)


def test_reversed_palette_and_rgba_stops():
    spec = [[0, "rgba(255,0,0,0.5)"], [1, "rgba(0,0,255,1)"]]
    palette = get_palette(spec, reverse=True)
    assert palette.sample([0., 1.]) == ("rgb(0,0,255)", "rgba(255,0,0,0.5)")
    forward = get_palette("matplotlib:viridis")
    reverse = get_palette("matplotlib:viridis_r")
    assert forward.sample([0, 1]) == reverse.sample([1, 0])


@pytest.mark.parametrize("values,limits,center,expected", [
    ([-2, 1, 4], None, None, (-2, 4)),
    ([0, 0], None, None, (-1, 1)),
    ([5, 5], None, None, (4, 6)),
    ([-2, 1, 4], None, 0, (-4, 4)),
    ([1, 2], (-10, 10), 0, (-10, 10)),
    ([], None, None, (0, 1)),
])
def test_numeric_domains(values, limits, center, expected):
    assert ColorScale(limits=limits, center=center).domain(values) == expected


@pytest.mark.parametrize("limits", [(1, 1), (2, 1), (0, np.inf), (0, np.nan), (0, 1, 2)])
def test_bad_limits(limits):
    with pytest.raises(ValueError, match="limits"):
        ColorScale(limits=limits).domain([0, 1])


@pytest.mark.parametrize("values", [[np.nan], [np.inf], [1j], [[1, 2]]])
def test_bad_numeric_domains(values):
    with pytest.raises(ValueError):
        ColorScale().domain(values)


def test_fixed_scale_clips_colors_but_preserves_raw_hover_values():
    values = resolve_values(np.array([-10., 0., 20.]), ["c", "a", "b"], default="black")
    channel = resolve_channel(values, ColorScale([[0, "black"], [1, "white"]], (-1, 1)))
    assert channel.colors == ("rgb(0,0,0)", "rgb(127,127,127)", "rgb(255,255,255)")
    np.testing.assert_array_equal(channel.marker()["color"], [-10, 0, 20])
    assert channel.marker()["cmin"] == -1
    assert channel.marker()["cmax"] == 1


def test_palette_edit_reuses_raw_and_normalized_buffers(monkeypatch):
    values = resolve_values(np.arange(20.), list(range(20)), default="black")
    scale = ColorScale("viridis")
    first = resolve_channel(values, scale)
    def forbidden(*args, **kwargs):
        raise AssertionError("Palette edit recomputed the color domain")
    monkeypatch.setattr(ColorScale, "domain", forbidden)
    second = resolve_channel(values, ColorScale("plasma"), previous=first, previous_scale=scale)
    assert second.values is first.values
    assert second.normalized is first.normalized
    assert second.marker()["color"] is first.marker()["color"]
    assert "colors" not in second.__dict__  # No numeric-to-CSS expansion for markers.


def test_categories_keep_colors_across_reordering_and_append():
    registry = {}
    first = resolve_values(["motor", "sensor"], [0, 1], default="black", mode="categorical")
    channel = resolve_channel(first, ColorScale("plotly:Safe"), categories=registry)
    second = resolve_values(["sensor", "actuator", "motor"], [0, 1, 2], default="black", mode="categorical")
    updated = resolve_channel(second, ColorScale("plotly:Safe"), categories=registry)
    assert updated.colors[0] == channel.colors[1]
    assert updated.colors[2] == channel.colors[0]
    assert updated.marker(showscale=True)["showscale"] is False
    assert len(registry) == 3


def test_category_capacity_rejection_does_not_mutate_registry():
    registry = {"old": 0}
    values = resolve_values(["a", "b", "c"], [0, 1, 2], default="black", mode="categorical")
    with pytest.raises(ValueError, match="at most 2"):
        resolve_channel(values, ColorScale([[0, "black"], [1, "white"]]), categories=registry)
    assert registry == {"old": 0}


@pytest.mark.parametrize("dimension", [2, 3])
@pytest.mark.parametrize("mode", ["numeric", "literal", "categorical"])
def test_one_node_trace_preserves_order_and_raw_values(dimension, mode):
    nodes = ["z", 17, ("sensor", 2)]
    graph = nx.path_graph(nodes)
    pos = {node: tuple([float(i), 0., 0.][:dimension]) for i, node in enumerate(nodes)}
    source = {"numeric": np.array([-1., 0., 1.]),
              "literal": np.array(["red", "green", "blue"]),
              "categorical": np.array(["motor", "sensor", "motor"])}[mode]
    viewer = GraphVisualization(graph, pos=pos, node_color=source, node_color_mode=mode,
                                node_cmap="plotly:Safe" if mode == "categorical" else "viridis")
    figure = viewer.create_figure()
    traces = [t for t in figure.data if t.name == "Nodes"]
    assert len(traces) == 1
    trace = traces[0]
    assert list(trace.text) == [str(node) for node in nodes]
    np.testing.assert_array_equal(trace.x, [0, 1, 2])
    if mode == "numeric":
        np.testing.assert_array_equal(trace.marker.color, source)
        assert (trace.marker.cmin, trace.marker.cmax) == (-1, 1)
        assert "colors" not in viewer._color_channels["node_color"].__dict__
    else:
        assert len(trace.marker.color) == 3


def test_palette_changes_never_reevaluate_callable_or_move_camera():
    calls = []
    nodes = ["z", "a", "b"]
    def color(node):
        calls.append(node)
        return nodes.index(node)
    viewer = GraphVisualization(nx.path_graph(nodes), node_color=color)
    viewer.create_figure()
    original = list(calls)
    coordinates = viewer.node_x.copy()
    camera = viewer.fig.layout.scene.camera.to_plotly_json()
    values = viewer._color_channels["node_color"].values
    normalized = viewer._color_channels["node_color"].normalized
    for cmap in ["plasma", "fire", "viridis"]:
        viewer.node_cmap = cmap
        viewer.update(nodes=True, edges=False, arrows=False, signal=False)
        assert calls == original
        assert viewer._color_channels["node_color"].values is values
        assert viewer._color_channels["node_color"].normalized is normalized
        assert viewer.fig.layout.scene.camera.to_plotly_json() == camera
        np.testing.assert_array_equal(viewer.node_x, coordinates)
        assert len([t for t in viewer.fig.data if t.name == "Nodes"]) == 1


def test_explicit_refresh_resolves_mutated_input():
    data = np.array([0., 1., 2.])
    viewer = GraphVisualization(nx.path_graph(3), node_color=data)
    viewer.create_figure()
    data[:] = 7
    viewer.node_cmap = "plasma"
    viewer.update(nodes=True, edges=False, arrows=False, signal=False)
    np.testing.assert_array_equal(viewer.fig.data[-1].marker.color, [0, 1, 2])
    viewer.refresh_color_values("node_color")
    viewer.update(nodes=True, edges=False, arrows=False, signal=False)
    np.testing.assert_array_equal(viewer.fig.data[-1].marker.color, [7, 7, 7])


def test_node_and_edge_scales_are_independent():
    viewer = GraphVisualization(nx.path_graph(3), node_color=np.array([-2., 0., 2.]),
                                edge_color=np.array([0., 100.]), node_clim=(-5, 5), edge_clim=(0, 100),
                                node_showscale=True, edge_showscale=True)
    figure = viewer.create_figure()
    node = next(t for t in figure.data if t.name == "Nodes")
    edge_scale = next(t for t in figure.data if t.name == "Edges color scale")
    assert (node.marker.cmin, node.marker.cmax) == (-5, 5)
    assert (edge_scale.marker.cmin, edge_scale.marker.cmax) == (0, 100)
    assert node.marker.showscale and edge_scale.marker.showscale
    assert node.marker.colorbar.title.text == "Node value"
    assert edge_scale.marker.colorbar.title.text == "Edge value"


def test_invalid_scale_update_preserves_previous_figure():
    viewer = GraphVisualization(nx.path_graph(3), node_color=np.arange(3.))
    viewer.create_figure()
    before = viewer.fig.to_json()
    viewer.node_clim = (1, 1)
    with pytest.raises(ValueError, match="node_clim.*limits"):
        viewer.update(nodes=True, edges=False, arrows=False, signal=False)
    assert viewer.fig.to_json() == before


@pytest.mark.parametrize("dimension", [2, 3])
def test_signal_scale_is_shared_by_endpoints_and_independent_of_topology(dimension):
    pos = {i: tuple([float(i), 0., 0.][:dimension]) for i in range(3)}
    viewer = GraphVisualization(nx.path_graph(3), pos=pos, node_color="green",
                                signal_node_color=np.array([-2., 0., 2.]),
                                signal_clim=(-5, 5), signal_showscale=True)
    viewer.create_figure()
    viewer.set_signal([-1., 0., 1.])
    nodes = [t for t in viewer.fig.data if t.name.startswith("Signal Node ")]
    assert len(nodes) == 1
    assert sum(bool(t.marker.showscale) for t in nodes) == 1
    assert all((t.marker.cmin, t.marker.cmax) == (-5, 5) for t in nodes)
    np.testing.assert_array_equal(nodes[0].marker.color, [-2, 0, 2])
    graph_node = next(t for t in viewer.fig.data if t.name == "Nodes")
    assert graph_node.marker.color == "rgb(0,128,0)"
    viewer.show_signal = False
    viewer._update_signal_only()
    assert not any(t.name.startswith("Signal Node ") for t in viewer.fig.data)


def test_gui_numeric_palette_change_preserves_pane_camera_and_partial_update(monkeypatch):
    from alg_graphs import GraphVisualizationGUI

    pos = {i: (float(i), 0., float(i % 2)) for i in range(3)}
    gui = GraphVisualizationGUI(nx.path_graph(3), pos=pos)
    gui.vis.node_color = np.array([-1., 0., 1.])
    gui.vis.update(nodes=True, edges=False, arrows=False, signal=False)
    pane = gui._pane
    camera = gui.vis.fig.layout.scene.camera.to_plotly_json()
    def forbidden(*args, **kwargs):
        raise AssertionError("Palette update forced a full GUI render")
    monkeypatch.setattr(gui, "_render", forbidden)
    gui._on_node_cmap_change(type("Event", (), {"new": "Viridis"}))
    assert gui._node_traces_match_vis_state()
    assert gui._pane is pane
    assert gui.vis.fig.layout.scene.camera.to_plotly_json() == camera


def test_literal_rgba_and_rgb_arrays_keep_alpha_in_one_trace():
    viewer = GraphVisualization(nx.path_graph(2), node_color=np.array([[1., 0., 0., 0.25], [0., 0., 1., 1.]]))
    figure = viewer.create_figure()
    nodes = [t for t in figure.data if t.name == "Nodes"]
    assert len(nodes) == 1
    assert list(nodes[0].marker.color) == ["rgba(255,0,0,0.25)", "rgb(0,0,255)"]


def test_tuple_node_label_cannot_reverse_a_directed_color_lookup():
    graph = nx.DiGraph()
    graph.add_nodes_from([("a", "b"), "a", "b"])
    graph.add_edge("a", "b")
    viewer = GraphVisualization(graph, node_color={("a", "b"): "red", "a": "green", "b": "blue"},
                                edge_color={("b", "a"): "orange"})
    assert viewer._get_node_color(("a", "b")) == "rgb(255,0,0)"
    assert viewer._get_edge_color(("a", "b")) == "rgb(10,10,10)"


def test_gui_settings_roundtrip_preserves_new_scale_options():
    import json
    from alg_graphs import GraphVisualizationGUI

    graph = nx.path_graph(3)
    pos = {i: (float(i), 0.) for i in graph}
    source = GraphVisualizationGUI(graph, pos=pos)
    source.vis.param.update(node_cmap=[[0, "black"], [1, "white"]], node_clim=(-2, 2),
                            node_showscale=True, node_color_center=0, node_colorbar_title="Voltage (V)",
                            edge_clim=(0, 100), edge_showscale=True, signal_clim=(-5, 5))
    saved = json.loads(json.dumps(source.save_settings()))
    target = GraphVisualizationGUI(graph, pos=pos)
    target.load_settings(saved)
    for key in ("node_cmap", "node_clim", "node_showscale", "node_color_center", "node_colorbar_title", "edge_clim", "signal_clim"):
        assert getattr(target.vis, key) == getattr(source.vis, key)


@pytest.mark.parametrize("values", [np.array([np.nan, 1, 2]), np.array([np.inf, 1, 2]), np.ones((3, 1)), np.array([1j, 2, 3])])
def test_bad_renderer_colors_report_the_channel(values):
    with pytest.raises(ValueError, match="node_color"):
        GraphVisualization(nx.path_graph(3), node_color=values)


@pytest.mark.parametrize("container", [list, tuple, lambda values: np.array(values, dtype=object)], ids=["list", "tuple", "object-array"])
def test_mixed_category_sequences_preserve_scalar_identity(container):
    """Numeric and string categories must remain distinct through ordered sequence resolution."""
    from alg_graphs.color_scales import resolve_values
    values = resolve_values(container([12, 3.5, "12"]), ["right", 17, "zero"], default="missing", mode="categorical")
    assert values.values == (12, 3.5, "12")
    assert isinstance(values.values[0], (int, np.integer))

@pytest.mark.parametrize('limits', [None, (-1e308, 1e308), (-1., 1.)])
def test_finite_extreme_color_normalization(limits):
    """Finite arithmetic extremes clip and interpolate without overflow or NaN."""
    values = resolve_values(np.array([-1e308, 0., 1e308]), range(3), default='black')
    with np.errstate(all='raise'):
        channel = resolve_channel(values, ColorScale([[0, 'black'], [1, 'white']], limits))
    np.testing.assert_array_equal(channel.normalized, [0., .5, 1.])
    assert channel.colors == ('rgb(0,0,0)', 'rgb(127,127,127)', 'rgb(255,255,255)')
    assert np.isfinite(channel.limits).all()
    np.testing.assert_array_equal(channel.marker()['color'], channel.normalized if channel.uses_normalized_markers else values.numeric)


@pytest.mark.parametrize('values,center', [([np.finfo(float).max]*3, None),
    ([0., 1., 2.], np.finfo(float).max), ([-1e308, 1e308], 1e308)])
def test_unrepresentable_auto_color_domains_fail_before_commit(values, center):
    """Finite inputs cannot silently introduce infinite automatic color limits."""
    with pytest.raises(ValueError, match='representable'):
        ColorScale(center=center).domain(values)

@pytest.mark.parametrize('dimension', [2, 3])
def test_extreme_numeric_markers_preserve_raw_export_and_recovery(dimension):
    """Browser-safe coordinates keep raw values/labels and validation failures retain the committed figure."""
    from alg_graphs.graphvisualization_gui import GraphVisualizationGUI
    graph = nx.path_graph(3)
    gui = GraphVisualizationGUI(graph, pos={i:(float(i),0.,0.)[:dimension] for i in graph}, force_3d=dimension==3)
    try:
        gui.vis.node_color = np.array([-1e308, 0., 1e308])
        gui.update(rebuild=True)
        node = next(t for t in gui.vis.fig.data if t.meta['alg_graphs']['layer']=='nodes')
        np.testing.assert_array_equal(node.marker.color,[0., .5, 1.])
        assert node.meta['raw_color_values'] == [-1e308, 0., 1e308]
        assert tuple(node.marker.colorbar.ticktext)==('-1e+308','0','1e+308')
        assert '1e+308' in node.hovertext[2]
        np.testing.assert_array_equal(node.customdata, [0,1,2])
        committed = gui.vis.fig.to_json()
        gui.vis.node_color = np.full(3,np.finfo(float).max)
        with pytest.raises(ValueError,match='representable'):
            gui.update(rebuild=True)
        assert gui.vis.fig.to_json() == committed
        gui.vis.node_color = np.array([0.,1.,2.])
        gui.update(rebuild=True)
        assert not gui.vis._color_channels['node_color'].uses_normalized_markers
    finally:
        gui.close()

@pytest.mark.parametrize('dimension',[2,3])
def test_extreme_edge_colorbar_uses_same_bounded_render_domain(dimension):
    """Hidden numeric scale carriers use bounded coordinates with truthful raw-domain ticks."""
    graph=nx.path_graph(3)
    viewer=GraphVisualization(graph,pos={i:(float(i),0.,0.)[:dimension] for i in graph},
        edge_color=np.array([-1e308,1e308]),edge_showscale=True)
    try:
        viewer.create_figure()
        scale=next(t for t in viewer.fig.data if t.name=='Edges color scale')
        assert tuple(scale.marker.color)==(0.,1.)
        assert tuple(scale.marker.colorbar.ticktext)==('-1e+308','0','1e+308')
    finally: viewer.close()


@pytest.mark.parametrize('provider', ['matplotlib', 'colorcet', 'plotly'])
@pytest.mark.parametrize('late_registration', [False, True])
def test_runtime_palette_registry_mutations_are_visible_without_cache_clear(provider, late_registration):
    """R49: live discovery and immutable cache keys track add/replace/remove."""
    from matplotlib import colormaps
    from matplotlib.colors import LinearSegmentedColormap
    import colorcet
    from plotly.colors import qualitative
    name = 'review_runtime_registry'
    def remove():
        if provider == 'matplotlib':
            if name in colormaps: colormaps.unregister(name)
        elif provider == 'colorcet': colorcet.cm.pop(name, None)
        elif hasattr(qualitative, name): delattr(qualitative, name)
    def install(colors):
        remove()
        if provider == 'plotly': setattr(qualitative, name, list(colors))
        else:
            cmap = LinearSegmentedColormap.from_list(name, colors)
            if provider == 'matplotlib': colormaps.register(cmap)
            else: colorcet.cm[name] = cmap
    clear_palette_cache()
    try:
        if late_registration:
            get_palette(provider + (':fire' if provider == 'colorcet' else ':Viridis'))
        install(['red', 'blue'])
        before = get_palette(f'{provider}:{name}')
        assert before.sample([0.,1.]) == ('rgb(255,0,0)', 'rgb(0,0,255)')
        assert get_palette(f'{provider}:{name}') is before
        install(['green', 'yellow'])
        after = get_palette(f'{provider}:{name}')
        assert after is not before
        assert after.sample([0.,1.]) == ('rgb(0,128,0)', 'rgb(255,255,0)')
        assert before.sample([0.,1.]) == ('rgb(255,0,0)', 'rgb(0,0,255)')
        assert get_palette(f'{provider}:{name}', reverse=True).sample([0.,1.]) == after.sample([1.,0.])
        remove()
        with pytest.raises(ValueError, match='not found'):
            get_palette(f'{provider}:{name}')
    finally:
        remove()
        clear_palette_cache()


def test_runtime_palette_replacement_updates_existing_renderer_atomically():
    """R49: replacing a provider map changes a live figure without stale palettes."""
    from matplotlib import colormaps
    from matplotlib.colors import LinearSegmentedColormap
    name = 'review_renderer_palette'
    renderer = None
    try:
        colormaps.register(LinearSegmentedColormap.from_list(name, ['red','blue']))
        renderer = GraphVisualization(nx.path_graph(3),pos={i:(float(i),0.) for i in range(3)},
                                      node_color=np.array([0.,.5,1.]),node_color_mode='numeric',
                                      node_cmap='matplotlib:'+name)
        before = renderer._color_channels['node_color'].palette
        colormaps.unregister(name)
        colormaps.register(LinearSegmentedColormap.from_list(name, ['green','yellow']))
        renderer.update(nodes=True,edges=False,arrows=False,signal=False)
        assert renderer._color_channels['node_color'].palette is not before
        np.testing.assert_array_equal(renderer._color_channels['node_color'].values.numeric,[0.,.5,1.])
        committed = renderer.fig.to_json()
        colormaps.unregister(name)
        with pytest.raises(ValueError, match='not found'):
            renderer.update(nodes=True,edges=False,arrows=False,signal=False)
        assert renderer.fig.to_json() == committed
    finally:
        if renderer is not None: renderer.close()
        if name in colormaps: colormaps.unregister(name)
        clear_palette_cache()


def test_runtime_plotly_numeric_color_lists_are_snapshotted(monkeypatch):
    """R49: mutable RGB entries remain supported and cannot enter cache keys."""
    from plotly.colors import qualitative
    colors = [[1.,0.,0.], [0.,0.,1.]]
    monkeypatch.setattr(qualitative, 'review_numeric_palette', colors, raising=False)
    before = get_palette('plotly:review_numeric_palette')
    colors[0][:] = [0.,1.,0.]
    after = get_palette('plotly:review_numeric_palette')
    assert before.sample([0.])[0] == 'rgb(255,0,0)'
    assert after.sample([0.])[0] == 'rgb(0,255,0)'
    assert after is not before


@pytest.mark.parametrize('name',['viridis','matplotlib:viridis','colorcet:fire','plotly:Viridis'])
@pytest.mark.parametrize('reverse',[False,True])
@pytest.mark.parametrize('suffix',['_r','_R'])
def test_reversal_suffix_case_uses_canonical_palette(name,reverse,suffix):
    """R55: case folding covers the suffix and explicit reverse still toggles it."""
    canonical=get_palette(name+'_r',reverse=reverse)
    palette=get_palette(name.upper()+suffix,reverse=reverse)
    assert palette is canonical
    forward=get_palette(name)
    assert palette.sample([0.,1.]) == forward.sample([0.,1.] if reverse else [1.,0.])


@pytest.mark.parametrize('provider',['matplotlib','colorcet','plotly'])
def test_reversal_case_fallback_for_live_registry_without_reversed_entry(provider,monkeypatch):
    """R55: synthetic reversal also works for newly registered provider maps."""
    from matplotlib import colormaps
    from matplotlib.colors import LinearSegmentedColormap
    import colorcet
    from plotly.colors import qualitative
    name='review_suffix_case'
    cmap=LinearSegmentedColormap.from_list(name,['red','blue'])
    if provider=='matplotlib':colormaps.register(cmap)
    elif provider=='colorcet':monkeypatch.setitem(colorcet.cm,name,cmap)
    else:monkeypatch.setattr(qualitative,name,['red','blue'],raising=False)
    try:
        for reverse in (False,True):
            canonical=get_palette(f'{provider}:{name}_r',reverse=reverse)
            result=get_palette(f'{provider.upper()}:{name.upper()}_R',reverse=reverse)
            assert result is canonical
            assert result.sample([0.,1.]) == (('rgb(255,0,0)','rgb(0,0,255)') if reverse else ('rgb(0,0,255)','rgb(255,0,0)'))
    finally:
        if provider=='matplotlib':colormaps.unregister(name)
        clear_palette_cache()


@pytest.mark.parametrize('dimension',[2,3])
def test_reversal_case_updates_live_renderer_without_resolving_data_or_camera(dimension):
    """R55: a palette-only update preserves numeric data, layers and camera."""
    renderer=GraphVisualization(nx.path_graph(3),pos={i:(float(i),float(i%2),.2*i)[:dimension] for i in range(3)},
                                node_color=np.array([0.,.5,1.]),node_color_mode='numeric',node_cmap='plotly:Viridis')
    try:
        renderer.create_figure()
        values=renderer._color_channels['node_color'].values
        uids=tuple(t.uid for t in renderer.fig.data)
        camera=renderer.fig.layout.scene.camera.to_plotly_json()
        renderer.node_cmap='PLOTLY:VIRIDIS_R'
        renderer.update(nodes=True,edges=False,arrows=False,signal=False)
        node=next(t for t in renderer.fig.data if t.name=='Nodes')
        assert node.marker.colorscale[0][1]=='rgb(253,231,37)'
        np.testing.assert_array_equal(node.marker.color,[0.,.5,1.])
        assert renderer._color_channels['node_color'].values is values
        assert tuple(t.uid for t in renderer.fig.data)==uids
        assert renderer.fig.layout.scene.camera.to_plotly_json()==camera
    finally:renderer.close()
