"""Benchmark correctness and structural budgets; no machine-dependent time gates."""

import json
import tracemalloc
import numpy as np
import pytest
from alg_graphs.benchmarks import (Workload, benchmark, color_values, make_graph,
                                  make_positions, memory_probe, summary)


@pytest.mark.parametrize("options", [{"nodes": 1}, {"dimension": 4}, {"styles": 0},
    {"nodes": 4, "edges_per_node": 4}, {"color_mode": "unknown"},
    {"styles": 257, "color_mode": "categorical"}])
def test_invalid_benchmark_workloads_fail_before_allocating(options):
    """Invalid workload dimensions, capacity and category limits are explicit errors."""
    with pytest.raises(ValueError):
        Workload(**options)


def test_seeded_workload_preserves_order_edges_positions_and_style_cardinality():
    """The same configuration must describe the same data, independent of timing."""
    cfg = Workload(nodes=25, styles=4, dimension=3)
    a, b = make_graph(cfg), make_graph(cfg)
    assert list(a) == list(range(25)) and list(a.edges) == list(b.edges)
    assert a.number_of_edges() == 50
    pa, pb = make_positions(a, cfg), make_positions(b, cfg)
    np.testing.assert_array_equal(list(pa.values()), list(pb.values()))
    assert len(set(color_values(25, cfg))) == 4


def test_percentiles_keep_raw_samples_and_use_linear_interpolation():
    """Reports retain reproducible raw observations and define p95 for small samples."""
    result = summary([1., 2., 3., 4.])
    assert result["samples_ms"] == [1., 2., 3., 4.]
    assert result["p50_ms"] == 2.5 and result["p95_ms"] == pytest.approx(3.85)
    with pytest.raises(ValueError): summary([])


@pytest.mark.parametrize("mode, dimension", [("numeric", 2), ("literal", 3), ("categorical", 2)])
def test_benchmark_structural_budgets_and_serializable_observations(mode, dimension):
    """Each mode retains one marker layer, reuses geometry and publishes once."""
    result = benchmark(Workload(nodes=12, styles=3, color_mode=mode, dimension=dimension),
                       repetitions=2, memory_cycles=0)
    assert all(result["checks"].values())
    assert result["gui_publication_sources"] == dict(events=0, numeric_column_bytes=0, updates=3)
    assert result["checks"]["node_size_array"] and result["checks"]["edge_coordinate_arrays"]
    assert result["layer_traces"]["nodes"] == result["layer_traces"]["signal_nodes"] == 1
    assert result["layer_traces"]["edges"] <= 3
    assert result["figure_json_bytes"] > 0 and result["bokeh_document_json_bytes"] > 0
    assert all(t["count"] == 2 and t["p95_ms"] >= t["p50_ms"] >= 0 for t in result["timings"].values())
    json.dumps(result, allow_nan=False)


def test_separate_memory_pass_releases_objects_and_does_not_leave_tracing_enabled():
    """Memory probing must measure repeated mounted lifecycle release independently."""
    result = memory_probe(Workload(nodes=12, styles=2), cycles=2)
    assert result["surviving_owned_objects"] == [0, 0]
    assert len(result["traced_retained_bytes"]) == 2
    assert result["traced_peak_extra_bytes"] >= result["traced_final_delta_bytes"]
    assert result["palette_cache_entries"] <= 64
    assert not tracemalloc.is_tracing()
    tracemalloc.start()
    try:
        with pytest.raises(ValueError, match="tracemalloc"):
            benchmark(Workload(nodes=12), repetitions=1, memory_cycles=0)
        with pytest.raises(ValueError, match="tracemalloc"):
            memory_probe(Workload(nodes=12), cycles=1)
    finally:
        tracemalloc.stop()



def test_browser_close_request_preserves_terminal_client_observation():
    """Export must retain the final client state even if post-close patch echoes stop."""
    from alg_graphs.benchmarks import BrowserBenchmark
    bench = BrowserBenchmark(Workload(nodes=12), samples=2)
    observed = {"closed": True, "instrumentation_attached": False, "operations": {}}
    bench._request(type("Event", (), {"new": {"operation": "close", "token": 1, "result": observed}})())
    report = bench.report()
    assert report["python_closed"] and report["browser"] == observed
    bench.close()


@pytest.mark.parametrize("fail", [False, True])
@pytest.mark.parametrize("existing_override", [False, True])
def test_panel_comparison_restores_view_method_even_on_callback_failure(fail, existing_override):
    """The opt-in control must not leave the measured viewer on the baseline path."""
    import panel as pn
    from alg_graphs.benchmarks import BrowserBenchmark
    bench = BrowserBenchmark(Workload(nodes=12), samples=2)
    pane = bench.gui._pane
    sentinel = lambda *args: False
    if existing_override:
        pane._update_data_sources = sentinel
    observed = []
    def observe(event):
        observed.append(pane._update_data_sources.__func__)
        if fail:
            raise RuntimeError("comparison callback failed")
    widget = bench.gui._node_cmap_widget
    watcher = widget.param.watch(observe, "value")
    event = type("Event", (), {"new": {"operation": "panel_edit", "token": 1}})()
    try:
        if fail:
            with pytest.raises(RuntimeError, match="comparison callback"):
                bench._request(event)
        else:
            bench._request(event)
        assert observed == [pn.pane.Plotly._update_data_sources]
        if existing_override:
            assert pane._update_data_sources is sentinel
        else:
            assert "_update_data_sources" not in pane.__dict__
            assert pane._update_data_sources.__func__ is type(pane)._update_data_sources
    finally:
        widget.param.unwatch(watcher)
        bench.close()


@pytest.mark.parametrize("fail", [False, True])
def test_rebuild_comparison_restores_phase_wrappers_and_native_method(fail):
    """Profiling and forced rebuilds must not leave method overrides on a live viewer."""
    from alg_graphs.benchmarks import BrowserBenchmark
    bench = BrowserBenchmark(Workload(nodes=12), samples=2)
    observed = []
    def observe(event):
        observed.append(bench.gui.vis._update_node_palette())
        if fail:
            raise RuntimeError("rebuild callback failed")
    widget = bench.gui._node_cmap_widget
    watcher = widget.param.watch(observe, "value")
    event = type("Event", (), {"new": {"operation": "rebuild_edit", "token": 1}})()
    try:
        if fail:
            with pytest.raises(RuntimeError, match="rebuild callback"):
                bench._request(event)
        else:
            bench._request(event)
            phases = bench.probe.python_stages_ms
            assert set(phases) == {"renderer_ms", "camera_ms", "publication_ms"}
            assert all(value >= 0 for value in phases.values())
            assert sum(phases.values()) <= bench.probe.python_ms
        assert observed == [False]
        for owner, names in [(bench.gui.vis, ["update", "_update_node_palette"]),
                             (bench.gui, ["_set_camera_on_figure", "_publish_figure"])]:
            assert all(name not in owner.__dict__ for name in names)
    finally:
        widget.param.unwatch(watcher)
        bench.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_full_gui_benchmark_counts_one_width_snapshot_per_publication(dimension):
    """The full-build benchmark reports actual callable work and one linked-model publication."""
    from alg_graphs.benchmarks import benchmark_rebuild
    result = benchmark_rebuild(Workload(nodes=12, dimension=dimension), repetitions=2)
    assert result["edge_width_calls"] == [24, 24, 24]
    assert result["publications"] == 3
    assert result["timings"]["count"] == 2
    assert result["layer_traces"]["nodes"] == 1
    json.dumps(result)


@pytest.mark.parametrize("dimension", [2, 3])
def test_memory_stress_covers_updates_rebuilds_and_all_owned_objects(dimension):
    """Live edits and remounts retain bounded ownership and release widgets/figures/initializers."""
    report = memory_probe(Workload(nodes=12, styles=2, dimension=dimension),
                          cycles=3, updates_per_cycle=9)
    assert report["surviving_owned_objects"] == [0, 0, 0]
    for cycle in report["ownership"]:
        assert cycle["before"] == cycle["after"]
        assert cycle["closed"]["root_children"] == 0
        assert cycle["closed"]["session_callbacks"] == 0
        assert cycle["closed"]["accessibility_initializers"] == 0
        assert 1 <= cycle["closed"]["models"] < cycle["before"]["models"]
        assert cycle["closed"]["models_after_document_detach"] == 0
        assert cycle["after"]["pending"] == cycle["after"]["render_depth"] == 0
    assert len(report["rss_samples_bytes"]) == 3
    assert report["allocation_deltas"] and report["updates_per_cycle"] == 9
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize("dimension", [2, 3])
def test_gui_palette_noop_layout_preserves_template_after_camera_normalization(dimension):
    """Real GUI palette commits must skip template rebuilding despite int/float camera normalization."""
    from alg_graphs.benchmarks import make_gui
    cfg = Workload(nodes=12, dimension=dimension)
    graph = make_graph(cfg)
    gui = make_gui(graph, make_positions(graph, cfg), cfg)
    try:
        layout, template = gui.vis.fig.layout, gui.vis.fig.layout.template
        for cmap in ["hot", "viridis", "hot"]:
            gui._node_cmap_widget.value = cmap
            assert gui.vis.fig.layout is layout
            assert gui.vis.fig.layout.template is template
    finally:
        gui.close()


@pytest.mark.parametrize("dimension", [2, 3])
def test_update_allocation_probe_is_separate_and_retains_geometry(dimension):
    """Allocation profiling excludes construction and releases its tracer and document."""
    from alg_graphs.benchmarks import update_memory_probe
    report = update_memory_probe(Workload(nodes=12, styles=2, dimension=dimension), updates=3)
    assert report["geometry_reused"] and report["updates"] == 3
    assert report["traced_peak_extra_bytes"] >= report["traced_retained_bytes"]
    assert not tracemalloc.is_tracing()
    with pytest.raises(ValueError):
        update_memory_probe(Workload(nodes=12), updates=0)


def test_native_browser_memory_tracks_only_owned_cdp_processes(tmp_path):
    """Renderer and GPU-process RSS are distinct observations, never claimed as GPU allocation."""
    from alg_graphs.benchmarks import native_browser_memory
    for pid,pages in [(71,4),(72,9),(73,100)]:
        path=tmp_path/str(pid);path.mkdir();(path/'statm').write_text(f'99 {pages} 0')
    result=native_browser_memory([{'id':71,'type':'renderer'},{'id':72,'type':'GPU'},
        {'id':73,'type':'browser'},{'id':71,'type':'renderer'}],proc_root=tmp_path,page_size=4096)
    assert result['native_renderer_rss_bytes']==4*4096
    assert result['native_gpu_process_rss_bytes']==9*4096
    assert len(result['native_processes'])==2
    assert result['gpu_memory_bytes'] is None


@pytest.mark.parametrize('processes',[[],[{'id':71,'type':'renderer'}]])
def test_native_browser_memory_unavailable_is_not_zero(tmp_path,processes):
    """An absent/exited process cannot falsely prove native or driver-memory reclamation."""
    from alg_graphs.benchmarks import native_browser_memory
    result=native_browser_memory(processes,proc_root=tmp_path,page_size=4096)
    assert result['native_renderer_rss_bytes'] is None
    assert result['native_gpu_process_rss_bytes'] is None
    assert result['gpu_memory_bytes'] is None



def test_serialization_benchmark_preserves_payload_buffers_and_reports_raw_samples():
    """R155: both dimensions retain the committed figure/buffers and expose reproducible paired sample counts."""
    from alg_graphs.serialization_benchmark import run_serialization_benchmark
    report = run_serialization_benchmark(nodes=8,edges=10,repetitions=3,warmups=1,peak_samples=1)
    assert [row['dimension'] for row in report['records']] == [2,3]
    assert report['graph_seed']==19 and report['layout_seed']==23
    assert report['baseline_revision'].startswith('85dbbdd')
    for row in report['records']:
        assert row['wire_and_source_buffer_identity_equal'] and row['original_figure_preserved']
        assert row['source_columns_complete'] and row['expected_source_columns'] > 0
        assert all(len(samples)==3 and all(value>=0 for value in samples) for samples in row['timing_samples_us'].values())
        assert all(len(samples)==1 and samples[0]>=0 for samples in row['peak_samples_bytes'].values())
    import json
    json.dumps(report,allow_nan=False)


@pytest.mark.parametrize('kwargs', [dict(nodes=0),dict(nodes=True),dict(edges=-1),dict(nodes=2,edges=2),
    dict(repetitions=0),dict(warmups=-1),dict(peak_samples=0),dict(dimensions=[]),
    dict(dimensions=[2,2]),dict(dimensions=[True]),dict(graph_seed=-1),dict(layout_seed=2**32)])
def test_serialization_benchmark_rejects_invalid_experiment(kwargs):
    """R155: invalid workload/sampling definitions fail rather than producing misleading reports."""
    from alg_graphs.serialization_benchmark import run_serialization_benchmark
    with pytest.raises(ValueError): run_serialization_benchmark(**kwargs)


def test_serialization_benchmark_preserves_caller_tracemalloc_session():
    """R155: the measurement cannot stop or reuse a caller-owned tracing session."""
    import tracemalloc
    from alg_graphs.serialization_benchmark import run_serialization_benchmark
    tracemalloc.start()
    try:
        with pytest.raises(RuntimeError,match='existing tracemalloc'):
            run_serialization_benchmark(nodes=8,edges=10,repetitions=1,warmups=0,peak_samples=1)
        assert tracemalloc.is_tracing()
    finally: tracemalloc.stop()


def test_serialization_benchmark_detects_buffer_copy_and_closes_viewer(monkeypatch):
    """R155: a buffer-copying provider must fail preflight and still dispose the created viewer."""
    import panel as pn
    import alg_graphs.serialization_benchmark as benchmark
    native = pn.pane.Plotly._get_sources_for_trace
    close = benchmark.GraphVisualization.close
    closed = []
    def copied(trace, data, **kwargs):
        native(trace,data,**kwargs)
        for values in data.values(): values[0] = values[0].copy()
    def cleanup(viewer):
        close(viewer)
        closed.append(viewer.closed)
    monkeypatch.setattr(pn.pane.Plotly,'_get_sources_for_trace',staticmethod(copied))
    monkeypatch.setattr(benchmark.GraphVisualization,'close',cleanup)
    with pytest.raises(RuntimeError,match='source buffer identity'):
        benchmark.run_serialization_benchmark(nodes=8,edges=10,repetitions=1,warmups=0,peak_samples=1)
    assert closed == [True]


def test_serialization_benchmark_cli_works_outside_checkout(tmp_path):
    """R155: the committed command uses installed imports and writes portable strict JSON outside the repository."""
    import subprocess,sys,json
    from pathlib import Path
    script = Path(__file__).resolve().parents[2]/'scripts/benchmark_serialization.py'
    output = tmp_path/'result.json'
    result = subprocess.run([sys.executable,str(script),'--nodes','8','--edges','10','--dimensions','2',
        '--repetitions','2','--warmups','0','--peak-samples','1','--output',str(output)],cwd=tmp_path,capture_output=True,text=True)
    assert result.returncode==0,result.stderr
    report=json.loads(output.read_text())
    assert report['records'][0]['original_figure_preserved']
    assert len(report['records'])==1 and report['repetitions']==2



def test_serialization_benchmark_releases_tracing_on_measurement_failure(monkeypatch):
    """R155: a provider failure during peak sampling stops only the benchmark tracer and closes its viewer."""
    import tracemalloc
    import alg_graphs.serialization_benchmark as benchmark
    prepare = benchmark._prepare
    close = benchmark.GraphVisualization.close
    closed = []
    def fail(figure, reference):
        if tracemalloc.is_tracing(): raise OSError('sampling provider failed')
        return prepare(figure,reference)
    def cleanup(viewer):
        close(viewer)
        closed.append(viewer.closed)
    monkeypatch.setattr(benchmark,'_prepare',fail)
    monkeypatch.setattr(benchmark.GraphVisualization,'close',cleanup)
    with pytest.raises(OSError,match='sampling provider failed'):
        benchmark.run_serialization_benchmark(nodes=8,edges=10,repetitions=1,warmups=0,peak_samples=1)
    assert not tracemalloc.is_tracing() and closed==[True]


def test_serialization_benchmark_import_preserves_default_plotly_pane_selection():
    """R155: the historical reference cannot register a Pane subclass and change ordinary application rendering."""
    import importlib
    import panel as pn
    import plotly.graph_objects as go
    import alg_graphs.serialization_benchmark as benchmark
    figure=go.Figure(go.Scatter(x=[0,1],y=[1,0]))
    original=type(pn.panel(figure))
    importlib.reload(benchmark)
    assert type(pn.panel(figure)) is original


@pytest.mark.parametrize('fault', ['all','one','swap','extra','duplicate'])
def test_r159_benchmark_rejects_symmetric_source_column_faults(monkeypatch,fault):
    """Both paths agreeing cannot certify missing, misrouted, extra or malformed source columns."""
    import panel as pn
    import alg_graphs.serialization_benchmark as benchmark
    native=pn.pane.Plotly._get_sources_for_trace
    def corrupt(trace,data,**kwargs):
        native(trace,data,**kwargs)
        if kwargs.get('parent_path') or not data:return
        keys=list(data)
        if fault=='all':data.clear()
        elif fault=='one':data.pop(keys[0])
        elif fault=='swap' and len(keys)>1:data[keys[0]],data[keys[1]]=data[keys[1]],data[keys[0]]
        elif fault=='extra':data['__unexpected_source__']=data[keys[0]]
        elif fault=='duplicate':data[keys[0]]=data[keys[0]]*2
    monkeypatch.setattr(pn.pane.Plotly,'_get_sources_for_trace',staticmethod(corrupt))
    with pytest.raises(RuntimeError,match='source|column'):
        benchmark.run_serialization_benchmark(nodes=8,edges=10,repetitions=1,warmups=0,peak_samples=1)


def test_r159_benchmark_rejects_symmetric_missing_trace_columns(monkeypatch):
    """Dropping the same trace's entire column group in both paths cannot pass parity."""
    import alg_graphs.serialization_benchmark as benchmark
    native=benchmark._prepare
    def corrupt(figure,reference):
        payload,columns=native(figure,reference)
        return payload,columns[:-1]
    monkeypatch.setattr(benchmark,'_prepare',corrupt)
    with pytest.raises(RuntimeError,match='source|column'):
        benchmark.run_serialization_benchmark(nodes=8,edges=10,repetitions=1,warmups=0,peak_samples=1)


@pytest.mark.parametrize('dimension',[2,3])
def test_r159_inventory_keeps_nested_repeated_buffer_paths_and_empty_traces(dimension):
    """An independent per-path oracle preserves aliasing, metadata arrays and a trace without extracted columns."""
    import numpy as np
    import plotly.graph_objects as go
    from alg_graphs.serialization_benchmark import _expected_columns,_check_pair
    trace_type=go.Scatter3d if dimension==3 else go.Scatter
    figure=go.Figure(trace_type(x=[0,1],y=[1,0]))
    shared=np.arange(6,dtype=np.float32).reshape(2,3)
    figure._data[0]['x']=np.array([0.,1.])
    figure._data[0]['y']=np.array([1.,0.])
    if dimension==3:figure._data[0]['z']=np.array([0.,0.])
    figure._data[0]['meta']=[dict(first=shared),dict(second=shared)]
    figure.add_trace(trace_type(x=[1,2],y=[2,3]))
    expected=_expected_columns(figure._data)
    keys={'x','y','meta.0.first','meta.1.second'}|({'z'} if dimension==3 else set())
    assert expected[0].keys()==keys and not expected[1]
    for key in ('meta.0.first','meta.1.second'):
        array,shape,dtype=expected[0][key]
        assert array is shared and shape==(2,3) and dtype==np.dtype('float32')
    _check_pair(figure,figure.to_json(),expected)


def test_r159_inventory_rejects_ambiguous_wire_paths():
    """Distinct source paths that collapse to the provider's same wire key must not hide an array."""
    import numpy as np
    from alg_graphs.serialization_benchmark import _expected_columns
    with pytest.raises(RuntimeError,match='Ambiguous'):
        _expected_columns([dict(meta={'a.b':np.array([1]),'a':dict(b=np.array([2]))})])


@pytest.mark.parametrize('mutation',['shape','dtype'])
def test_r159_inventory_snapshots_shape_and_dtype_before_provider_effect(mutation):
    """Metadata snapshots cannot change along with a provider-mutated source buffer."""
    import numpy as np
    from alg_graphs.serialization_benchmark import _expected_columns,_check_columns
    array=np.arange(4,dtype=np.int64)
    expected=_expected_columns([dict(x=array)])
    if mutation=='shape':array.shape=(2,2)
    else:array.dtype=np.float64
    with pytest.raises(RuntimeError,match='shape or dtype'):
        _check_columns([dict(x=[array])],expected)


@pytest.mark.parametrize("dimension", [2, 3])
def test_browser_edge_edit_measures_real_control_and_preserves_node_layer(dimension):
    """The edge timing operation changes the edge control and publishes exactly once."""
    from alg_graphs.benchmarks import BrowserBenchmark
    bench = BrowserBenchmark(Workload(nodes=12, styles=3, dimension=dimension), samples=2)
    try:
        nodes = [t for t in bench.gui.vis.fig.data if bench.gui.vis._owns_trace(t, "nodes")]
        publications = []
        watcher = bench.gui._pane.param.watch(lambda e: publications.append(e), "object")
        old = bench.gui.vis.edge_cmap
        bench._request(type("Event", (), {"new": {"operation": "edge_edit", "token": 7}})())
        assert bench.gui.vis.edge_cmap != old
        assert bench.gui._edge_cmap_widget.value == bench.gui.vis.edge_cmap
        assert len(publications) == 1
        assert [t for t in bench.gui.vis.fig.data if bench.gui.vis._owns_trace(t, "nodes")] == nodes
        assert bench.probe.ack == 7 and bench.probe.python_stages_ms["renderer_ms"] > 0
        bench.gui._pane.param.unwatch(watcher)
    finally:
        bench.close()


def test_benchmark_receipt_identifies_the_measured_color_implementation():
    """Color timings must identify the installed module that actually quantizes colors."""
    from hashlib import sha256
    from pathlib import Path
    from alg_graphs import color_scales
    from alg_graphs.benchmarks import environment
    assert environment()["viewer_source_sha256"]["color_scales.py"] == sha256(
        Path(color_scales.__file__).read_bytes()).hexdigest()
