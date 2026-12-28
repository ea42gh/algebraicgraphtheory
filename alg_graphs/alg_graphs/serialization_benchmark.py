"""Matched Plotly preparation benchmark; historical copying is a reference only."""

import argparse
from copy import deepcopy
import gc
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import statistics
import time
import tracemalloc

import networkx as nx
import numpy as np
import panel as pn
from plotly.utils import PlotlyJSONEncoder

from .camera_pane import CameraPreservingPlotly
from .graphvisualization import GraphVisualization

BASELINE_REVISION = "85dbbdddc733d1c6df2b278f01c10283347b97c0"
SCOPE = "wrapper and nested array extraction; excludes Bokeh publication, transport and browser/GPU rendering"


def _copy_containers(value):
    # The exact historical dict/list recursion, confined to this benchmark.
    if isinstance(value, dict):
        return {key: _copy_containers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_copy_containers(item) for item in value]
    return value


def _prepare(figure, reference):
    if reference:
        payload = pn.pane.Plotly._plotly_json_wrapper(figure)
        payload['data'] = _copy_containers(payload['data'])
        payload['layout'] = deepcopy(payload['layout'])
        extract = pn.pane.Plotly._get_sources_for_trace
    else:
        payload = CameraPreservingPlotly._plotly_json_wrapper(figure)
        extract = CameraPreservingPlotly._get_sources_for_trace
    columns = []
    for trace in payload['data']:
        arrays = {}
        extract(trace, arrays)
        columns.append(arrays)
    return payload, columns


def _expected_columns(traces):
    """Inventory committed array paths without invoking either preparation path."""
    inventory = []
    for trace in traces:
        columns = {}
        pending = [((), trace)]
        while pending:
            path, value = pending.pop()
            if isinstance(value, np.ndarray):
                key = '.'.join(path)
                if key in columns:
                    raise RuntimeError('Ambiguous expected source column path')
                columns[key] = (value, tuple(value.shape), value.dtype)
            elif isinstance(value, dict):
                pending.extend(((*path, str(key)), item) for key, item in value.items())
            elif isinstance(value, (list, tuple)):
                pending.extend(((*path, str(index)), item) for index, item in enumerate(value))
        inventory.append(columns)
    return inventory


def _check_columns(columns, expected):
    if len(columns) != len(expected):
        raise RuntimeError('Preparation trace columns differ from expected source inventory')
    for actual, source in zip(columns, expected):
        if actual.keys() != source.keys():
            raise RuntimeError('Preparation columns differ from expected source inventory')
        for key, (buffer, shape, dtype) in source.items():
            values = actual[key]
            if not isinstance(values, (list, tuple)) or len(values) != 1:
                raise RuntimeError('Preparation source column must contain exactly one buffer')
            array = values[0]
            if array is not buffer or array.shape != shape or array.dtype != dtype:
                raise RuntimeError('Preparation did not preserve source buffer identity, shape or dtype')


def _check_pair(figure, source_json, expected):
    before, a = _prepare(figure, True)
    retired, b = _prepare(figure, False)
    # Compare each result with the committed source, then compare the paths.
    # Symmetric omission/misrouting must fail before any timings are reported.
    _check_columns(a, expected)
    _check_columns(b, expected)
    encode = lambda payload: json.dumps(payload, cls=PlotlyJSONEncoder, sort_keys=True, allow_nan=False)
    if encode(before) != encode(retired):
        raise RuntimeError('Preparation payloads differ')
    if figure.to_json() != source_json:
        raise RuntimeError('Preparation mutated the original figure')


def _integer(name, value, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError(f'{name} must be an integer >= {minimum}')


def run_serialization_benchmark(*, nodes=1000, edges=2000, dimensions=(2, 3),
                                graph_seed=19, layout_seed=23, repetitions=101,
                                warmups=10, peak_samples=5, revision='unspecified'):
    """Measure paired preparation with correctness checks outside timed regions.

    Call while other heavy work is idle. No latency/allocation threshold is a
    correctness criterion. Existing tracemalloc ownership is never replaced.
    """
    for name, value, minimum in [('nodes', nodes, 1), ('edges', edges, 0),
                                  ('repetitions', repetitions, 1), ('warmups', warmups, 0),
                                  ('peak_samples', peak_samples, 1), ('graph_seed', graph_seed, 0),
                                  ('layout_seed', layout_seed, 0)]:
        _integer(name, value, minimum)
    dimensions = tuple(dimensions)
    if not dimensions or len(set(dimensions)) != len(dimensions) or any(type(d) is not int or d not in (2, 3) for d in dimensions):
        raise ValueError('dimensions must contain distinct 2 and/or 3')
    if edges > nodes * (nodes - 1) // 2:
        raise ValueError('edges exceed the finite simple undirected graph limit')
    if max(graph_seed, layout_seed) >= 2**32:
        raise ValueError('seeds must fit an unsigned 32-bit integer')
    if tracemalloc.is_tracing():
        raise RuntimeError('Run the benchmark without an existing tracemalloc session')
    records = []
    for dimension in dimensions:
        graph = nx.gnm_random_graph(nodes, edges, seed=graph_seed)
        positions = nx.random_layout(graph, dim=dimension, seed=layout_seed)
        viewer = GraphVisualization(graph, pos=positions, node_color=np.linspace(-1., 1., nodes))
        try:
            viewer.create_figure()
            figure = viewer.fig
            exported = figure.to_json()
            # Source paths, shape/dtype snapshots and exact arrays are acquired
            # before either provider runs; repeated buffers keep distinct paths.
            expected = _expected_columns(figure._data)
            _check_pair(figure, exported, expected)
            for _ in range(warmups):
                _prepare(figure, True)
                _prepare(figure, False)
            timings = {'before': [], 'retired': []}
            gc.collect()
            for repeat in range(repetitions):
                order = (True, False) if repeat % 2 == 0 else (False, True)
                for reference in order:
                    start = time.perf_counter_ns()
                    _prepare(figure, reference)
                    timings['before' if reference else 'retired'].append((time.perf_counter_ns() - start) / 1000.)
            peaks = {'before': [], 'retired': []}
            for reference in (True, False):
                for _ in range(peak_samples):
                    gc.collect()
                    tracemalloc.start()
                    try:
                        prepared = _prepare(figure, reference)
                        peaks['before' if reference else 'retired'].append(tracemalloc.get_traced_memory()[1])
                    finally:
                        tracemalloc.stop()
                    del prepared
            _check_pair(figure, exported, expected)
            before = statistics.median(timings['before'])
            retired = statistics.median(timings['retired'])
            records.append(dict(dimension=dimension, nodes=nodes, edges=edges,
                before_us=before, retired_us=retired,
                before_peak_bytes=statistics.median(peaks['before']),
                retired_peak_bytes=statistics.median(peaks['retired']),
                timing_samples_us=timings, peak_samples_bytes=peaks,
                wire_and_source_buffer_identity_equal=True, original_figure_preserved=True,
                source_columns_complete=True, expected_source_columns=sum(map(len, expected)),
                observed_reduction_percent=(100. * (1. - retired / before)) if before else None))
        finally:
            viewer.close()
    return dict(schema_version=1, revision=revision, baseline_revision=BASELINE_REVISION,
        scope=SCOPE, python=platform.python_version(), platform=platform.platform(),
        machine=platform.machine(), versions={name:version(name) for name in ('alg-graphs','panel','param','plotly','bokeh','numpy','networkx')},
        graph_seed=graph_seed, layout_seed=layout_seed, repetitions=repetitions,
        warmups=warmups, peak_samples=peak_samples,
        harness_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), records=records)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nodes', type=int, default=1000)
    parser.add_argument('--edges', type=int, default=2000)
    parser.add_argument('--dimensions', nargs='+', type=int, choices=[2, 3], default=[2, 3])
    parser.add_argument('--graph-seed', type=int, default=19)
    parser.add_argument('--layout-seed', type=int, default=23)
    parser.add_argument('--repetitions', type=int, default=101)
    parser.add_argument('--warmups', type=int, default=10)
    parser.add_argument('--peak-samples', type=int, default=5)
    parser.add_argument('--revision', default='unspecified')
    parser.add_argument('--output', type=Path)
    args = vars(parser.parse_args(argv))
    output = args.pop('output')
    try:
        result = run_serialization_benchmark(**args)
    except ValueError as error:
        parser.error(str(error))
    payload = json.dumps(result, indent=2, allow_nan=False)
    if output is not None:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(payload + '\n', encoding='utf-8')
    print(payload)


if __name__ == '__main__':
    main()
