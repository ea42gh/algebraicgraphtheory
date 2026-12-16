"""Local, seeded integration fixture using the production viewer and controls."""
import json
from html import escape
import networkx as nx
import numpy as np
import panel as pn
from alg_graphs import GraphVisualizationGUI

pn.extension("plotly", notifications=True)
dimension = int(pn.state.session_args.get("dimension", [b"2"])[0])
graph = nx.DiGraph()
nodes = ["left", 17, ("tuple", 0)]
graph.add_nodes_from(nodes)
graph.add_edges_from([(nodes[0], nodes[1]), (nodes[1], nodes[2]), (nodes[2], nodes[0])])
positions = {node: (float(i), float(i % 2), .2 * i)[:dimension] for i, node in enumerate(nodes)}
gui = GraphVisualizationGUI(graph, pos=positions, force_3d=dimension == 3,
                            width=620, height=500, allow_signal=True,
                            node_signal_colorize=True)
gui.show_signal(dict(zip(nodes, [-2., 0., 3.])))
with gui.transaction():
    gui.vis.set_signal([-2., 0., 3.])
    gui.vis.node_showscale = True
    gui.vis.node_clim = (-3., 3.)
    gui.vis.node_colorbar_title = "Node signal (V)"
    gui.update(rebuild=True)
# Test-only seeded backend alerts exercise identity routing where native inputs clamp.
error_field = pn.state.session_args.get("error_field", [b""])[0].decode()
if error_field in {"node_opacity", "node_line_width", "node_textfont.size", "node_textfont.family"}:
    gui._notify_help("Rejected test value for " + error_field, error=True, field=error_field)
state = pn.pane.HTML("")
publications = [0]
def report(event=None):
    if event is not None:
        publications[0] += 1
    payload = dict(global_throttled=pn.config.throttled, dimension=3 if gui.force_3d else 2, publications=publications[0],
                   layout=getattr(gui.layout, "__name__", str(gui.layout)), node_signal_cmap=gui.node_signal_cmap,
                   node_size=gui.vis.node_size, edge_width=gui.vis.edge_width,
                   node_cmap=gui.vis.node_cmap, show_nodes=gui.vis.show_nodes,
                   show_signal=gui.vis.show_signal, show_arrows=gui.vis.show_arrows,
                   dense_graph_mode=gui.vis.dense_graph_mode,
                   dense_graph_edge_stride=gui.vis.dense_graph_edge_stride)
    state.object = '<details><summary>Test diagnostics</summary><pre data-viewer-state>' + escape(json.dumps(payload)) + '</pre></details>'
report()
watcher = gui._pane.param.watch(report, "object")
def cleanup(context, gui=gui, watcher=watcher):
    gui._pane.param.unwatch(watcher) if gui._pane is not None else None
    gui.close()
pn.state.curdoc.on_session_destroyed(cleanup)
pn.Column(pn.pane.Markdown("# Graph viewer verification"), gui.view(), state,
          sizing_mode="stretch_width").servable(title="Graph viewer verification")
