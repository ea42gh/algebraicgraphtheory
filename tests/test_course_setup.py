"""Check the package/viewer integration used by the introductory notebooks."""

import networkx as nx
import numpy as np

from alg_graphs import GraphVisualization


def test_labeled_graph_signal_and_viewer_construction():
    graph = nx.path_graph(["sensor-c", "sensor-a", "sensor-b"])
    nodes = list(graph.nodes())
    signal = np.array([1.0, 0.0, -1.0])
    adjacency = nx.to_numpy_array(graph, nodelist=nodes)
    laplacian = np.diag(adjacency.sum(axis=1)) - adjacency
    np.testing.assert_allclose(signal @ laplacian @ signal, 2.0)
    positions = {node: (float(i), 0.0) for i, node in enumerate(nodes)}
    viewer = GraphVisualization(graph, pos=positions, node_color=dict(zip(nodes, signal)))
    assert viewer.node_list == nodes
    assert viewer.graph is graph
