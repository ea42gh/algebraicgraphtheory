"""Probe signal construction with fixed positions and uniform exact styles.

Measures Python trace/figure construction and JSON only; excludes layout, Panel
transport, and browser rendering. The per-node reference omits identity customdata.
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


def benchmark(count, repetitions):
    graph = nx.path_graph(count)
    viewer = GraphVisualization(graph, pos={i: (float(i), float(i % 7)) for i in graph})
    viewer.set_signal(np.ones(count))

    def per_node():
        traces = []
        for i, node in enumerate(viewer.node_list):
            end_y = viewer.node_y[i] + viewer.signal_height_scalefactor
            traces.append(go.Scatter(x=[viewer.node_x[i], viewer.node_x[i], None],
                y=[viewer.node_y[i], end_y, None], mode="lines",
                line=dict(color=viewer._signal_edge_color_cache[node], width=viewer.signal_edge_scalefactor),
                hoverinfo="skip", name=f"Signal Edge {node}"))
            traces.append(go.Scatter(x=[viewer.node_x[i]], y=[end_y], mode="markers",
                marker=dict(color=viewer._signal_node_color_cache[node], size=viewer.signal_node_scalefactor,
                            opacity=viewer.node_opacity),
                hoverinfo="text", text=f"Node: {node}<br>Signal: 1", name=f"Signal Node {node}"))
        return go.Figure(traces)

    rows = []
    for label, factory in (("per-node reference", per_node),
                           ("exact batches", lambda: go.Figure(viewer._create_signal_traces()))):
        factory()
        durations = []
        for _ in range(repetitions):
            start = time.perf_counter()
            figure = factory()
            durations.append((time.perf_counter() - start) * 1000)
        start = time.perf_counter()
        payload = figure.to_json()
        rows.append(dict(nodes=count, representation=label, traces=len(figure.data),
            median_build_ms=round(statistics.median(durations), 3),
            serialize_ms=round((time.perf_counter() - start) * 1000, 3),
            json_bytes=len(payload.encode("utf-8"))))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nodes", type=int, nargs="+", default=[100, 1000])
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if min(args.nodes) < 1 or args.repetitions < 1:
        parser.error("Require positive node counts and repetitions")
    report = dict(python=platform.python_version(), platform=platform.system(), machine=platform.machine(),
        versions={name: version(name) for name in ("numpy", "plotly", "panel", "param")},
        repetitions=args.repetitions,
        measurements=[row for count in args.nodes for row in benchmark(count, args.repetitions)])
    output = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
