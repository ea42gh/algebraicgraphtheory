"""Exercise installed imports, bundled assets and viewer integration outside the checkout."""
import argparse
import importlib
from importlib.metadata import version
from importlib.resources import files
import json
from pathlib import Path
import pkgutil
import platform


def smoke(expected_root):
    import alg_graphs
    origin = Path(alg_graphs.__file__).resolve()
    if not origin.is_relative_to(Path(expected_root).resolve()):
        raise RuntimeError(f"Unexpected import origin: {origin}; expected {expected_root}")
    modules = [module.name for module in pkgutil.walk_packages(alg_graphs.__path__, "alg_graphs.")]
    for module in modules:
        importlib.import_module(module)
    exports = list(alg_graphs.__all__)
    assert len(exports) == len(set(exports))
    assert {"GraphVisualization", "GraphVisualizationGUI"} <= set(exports)
    assert all(hasattr(alg_graphs, name) for name in exports)
    assets = ["camera_pane.js", "benchmark_browser.js", "accessibility.js", "tab_headers.js", "viewport.js"]
    for asset in assets:
        if not files("alg_graphs").joinpath(asset).read_text(encoding="utf-8").strip():
            raise RuntimeError(f"Empty packaged JavaScript: {asset}")

    import networkx as nx
    import numpy as np
    from bokeh.document import Document
    from alg_graphs import GraphVisualization, GraphVisualizationGUI
    nodes = ["left", 17, ("tuple", 0)]
    graph = nx.path_graph(nodes)
    publications = []
    for dimension in (2, 3):
        positions = {node: (float(i), float(i % 2), .2 * i)[:dimension]
                     for i, node in enumerate(nodes)}
        viewer = GraphVisualization(graph, pos=positions)
        gui = None
        try:
            viewer.create_figure()
            viewer.set_signal(np.array([-2., 0., 3.]))
            assert viewer.node_list == nodes and viewer._is_3d == (dimension == 3)
            json.loads(viewer.fig.to_json())
            gui = GraphVisualizationGUI(graph, pos=positions, force_3d=dimension == 3)
            with gui.transaction():
                gui.vis.node_color = np.array([-2., 0., 3.])
            doc = Document()
            doc.add_root(gui.view().get_root(doc))
            count = []
            watcher = gui._pane.param.watch(lambda event: count.append(1), "object")
            try:
                gui._node_size_widget.value = 19.
                assert gui.vis.node_size == 19. and len(count) == 1
                trace = next(t for t in gui.vis.fig.data if gui.vis._owns_trace(t, "nodes"))
                np.testing.assert_array_equal(trace.marker.color, [-2., 0., 3.])
                publications.append(len(count))
            finally:
                gui._pane.param.unwatch(watcher)
            settings = json.loads(json.dumps(gui.save_settings()))
            gui.load_settings(settings)
            assert gui.vis.node_size == 19.
            json.dumps(doc.to_json(deferred=False))
        finally:
            viewer.close(); viewer.close()
            if gui is not None:
                pane = gui._pane
                gui.close(); gui.close()
                assert pane._disposed and not pane._models
    return dict(python=platform.python_version(), origin=str(origin), modules=modules,
                javascript=assets, public_exports=exports, dimensions=[2, 3], gui_publications=publications,
                versions={name: version(name) for name in
                          ("alg-graphs", "numpy", "scipy", "networkx", "panel", "param", "plotly", "bokeh")})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-root", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    report = smoke(args.expected_root)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
