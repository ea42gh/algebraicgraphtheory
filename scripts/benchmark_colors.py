"""Compare graph marker representations with fixed geometry, excluding layout.

The grouped reference models the previous one-trace-per-color representation;
its CSS mapping is prepared outside the timer. Results measure Python figure
construction/JSON, not Panel transport or browser interaction latency.
"""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import platform
import statistics
import time

import networkx as nx
import numpy as np
import plotly.graph_objects as go

from alg_graphs import GraphVisualization


def benchmark(n, repetitions):
    graph = nx.path_graph(n)
    positions = {i: (float(i), float(i % 7)) for i in graph}
    viewer = GraphVisualization(graph, pos=positions, node_color=np.linspace(-1, 1, n),
                                node_cmap="viridis", show_node_labels=False, show_edges=False)
    groups = {}
    for i, color in enumerate(viewer._color_channels["node_color"].colors):
        groups.setdefault(color, []).append(i)

    def grouped():
        return go.Figure([go.Scatter(x=viewer.node_x[indices], y=viewer.node_y[indices],
                                    mode="markers", marker=dict(color=color, size=15))
                          for color, indices in groups.items()])

    def numeric():
        return go.Figure(viewer._create_node_traces())

    rows = []
    for label, factory in (("grouped reference", grouped), ("numeric marker array", numeric)):
        factory()  # Warm Plotly validators independently for each representation.
        times = []
        for _ in range(repetitions):
            start = time.perf_counter()
            figure = factory()
            times.append((time.perf_counter() - start) * 1000)
        start = time.perf_counter()
        payload = figure.to_json()
        rows.append(dict(nodes=n, representation=label, traces=len(figure.data),
                         median_build_ms=round(statistics.median(times), 3),
                         serialize_ms=round((time.perf_counter() - start) * 1000, 3),
                         json_bytes=len(payload.encode("utf-8"))))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nodes", nargs="+", type=int, default=[100, 1000, 10000])
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if any(n < 2 for n in args.nodes) or args.repetitions < 1:
        parser.error("Require at least two nodes and one repetition")
    report = dict(python=platform.python_version(), platform=platform.system(),
                  machine=platform.machine(), versions={name: version(name) for name in ("numpy", "plotly", "panel", "param")},
                  repetitions=args.repetitions,
                  measurements=[row for n in args.nodes for row in benchmark(n, args.repetitions)])
    text = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
