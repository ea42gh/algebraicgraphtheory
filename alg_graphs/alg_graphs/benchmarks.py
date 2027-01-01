"""Opt-in, seeded viewer benchmarks. Timings are observations, never CI thresholds."""

import argparse
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from hashlib import sha256
from importlib.metadata import version
import gc
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter
import tracemalloc
import weakref

import networkx as nx
import numpy as np
import panel as pn
import param
from bokeh.document import Document
from bokeh.document.events import ColumnDataChangedEvent
from bokeh.model import Model

from .color_scales import ColorScale, palette_cache_info, resolve_channel, resolve_values
from .graphvisualization import GraphVisualization
from .graphvisualization_gui import GraphVisualizationGUI
from .lifecycle import parameter_watchers


@dataclass(frozen=True)
class Workload:
    nodes: int = 1000
    edges_per_node: int = 2
    dimension: int = 2
    styles: int = 8
    color_mode: str = "numeric"
    labels: bool = False
    arrows: bool = False
    seed: int = 42
    layout: str = "random"

    def __post_init__(self):
        if self.nodes < 2 or self.dimension not in (2, 3) or self.styles < 1:
            raise ValueError("Require nodes >= 2, dimension 2/3 and positive styles")
        if self.edges_per_node < 1 or self.layout not in ("random", "spring"):
            raise ValueError("Require positive edge density and random/spring layout")
        if self.color_mode not in ("numeric", "literal", "categorical"):
            raise ValueError("Unknown color mode")
        if self.color_mode == "categorical" and self.styles > 256:
            raise ValueError("Categorical styles must fit the 256-stop palette")
        maximum = self.nodes * (self.nodes - 1) // (1 if self.arrows else 2)
        if self.nodes * self.edges_per_node > maximum:
            raise ValueError("Requested edge count exceeds a simple graph's capacity")


def environment():
    source = Path(__file__)
    return dict(python=platform.python_version(), platform=platform.platform(),
                processor=platform.processor(), logical_cpus=os.cpu_count(),
                versions={name: version(name) for name in
                          ("numpy", "scipy", "networkx", "plotly", "panel", "param", "bokeh")},
                source_sha256=sha256(source.read_bytes()).hexdigest(),
                browser_source_sha256=sha256(source.with_name("benchmark_browser.js").read_bytes()).hexdigest(),
                viewer_source_sha256={name: sha256(source.with_name(name).read_bytes()).hexdigest()
                    for name in ("camera_pane.py", "camera_pane.js", "graphvisualization.py",
                                 "graphvisualization_gui.py", "graphvisualization_helpers.py", "render_commit.py", "gui_styles.py",
                                 "color_scales.py",
                                 "accessibility.py", "accessibility.js", "lifecycle.py", "gui_signals.py")})


def summary(samples):
    values = np.asarray(samples, dtype=float)
    if values.ndim != 1 or not values.size or not np.isfinite(values).all():
        raise ValueError("Expected nonempty finite samples")
    return dict(samples_ms=values.tolist(), p50_ms=float(np.percentile(values, 50)),
                p95_ms=float(np.percentile(values, 95)), count=len(values))


def timed(function):
    start = perf_counter()
    result = function()
    return result, (perf_counter() - start) * 1000


def measure(function, repetitions):
    _, first = timed(function)
    samples = [timed(function)[1] for _ in range(repetitions)]
    return dict(first_ms=first, **summary(samples))


def make_graph(workload):
    return nx.gnm_random_graph(workload.nodes, workload.nodes * workload.edges_per_node,
                               seed=workload.seed, directed=workload.arrows)


def make_positions(graph, workload):
    if workload.layout == "spring":
        return nx.spring_layout(graph, seed=workload.seed, dim=workload.dimension, iterations=20)
    return nx.random_layout(graph, seed=workload.seed, dim=workload.dimension)


def color_values(count, workload):
    groups = np.arange(count) % workload.styles
    if workload.color_mode == "numeric":
        return groups.astype(float)
    if workload.color_mode == "categorical":
        return [f"category-{i}" for i in groups]
    return [f"rgb({(i * 43) % 256},{(i * 97) % 256},{(i * 151) % 256})" for i in groups]


def renderer_settings(graph, workload):
    return dict(node_color=color_values(len(graph), workload),
                edge_color=color_values(graph.number_of_edges(), workload),
                node_color_mode=workload.color_mode, edge_color_mode=workload.color_mode,
                node_cmap="viridis", edge_cmap="viridis", show_node_labels=workload.labels,
                show_arrows=workload.arrows)


def make_gui(graph, positions, workload):
    gui = GraphVisualizationGUI(graph, pos=positions, force_3d=workload.dimension == 3,
                                width=480, height=400)
    with param.parameterized.discard_events(gui.vis):
        gui.vis.param.update(**renderer_settings(graph, workload))
    gui.update(rebuild=True)
    return gui


class CountedEdgeWidth:
    """Deterministic exact styles with optional synthetic CPU work for profiling."""

    def __init__(self, styles=8, work=0):
        if styles < 1 or work < 0:
            raise ValueError("Require positive styles and nonnegative callback work")
        self.styles, self.work, self.calls = styles, work, 0

    def __call__(self, edge):
        self.calls += 1
        value = int(edge[0]) + int(edge[1])
        for _ in range(self.work):
            value = (value * 1664525 + 1013904223) & 0xffffffff
        return 1.0 + value % self.styles


def benchmark_rebuild(workload, repetitions=7, callback_work=0):
    """Time complete GUI rebuilds with a linked Bokeh model and counted widths.

    Imports, graph/layout construction and GUI initialization are excluded.
    One first rebuild precedes the measured samples. No browser/GPU time is claimed.
    """
    if repetitions < 1 or tracemalloc.is_tracing():
        raise ValueError("Require positive repetitions and disabled tracemalloc")
    graph = make_graph(workload)
    positions = make_positions(graph, workload)
    widths = CountedEdgeWidth(workload.styles, callback_work)
    gui = make_gui(graph, positions, workload)
    publications, calls = [], []
    watcher = None
    try:
        with param.parameterized.discard_events(gui.vis):
            gui.vis.edge_width = lambda edge: widths(edge)
        doc = Document()
        doc.add_root(gui.view().get_root(doc))
        watcher = gui._pane.param.watch(lambda event: publications.append(1), "object")
        def rebuild():
            widths.calls = 0
            gui.update(rebuild=True)
            calls.append(widths.calls)
        timings = measure(rebuild, repetitions)
        inputs = repr((list(graph.edges()), [(n, positions[n].tolist()) for n in graph]))
        return dict(workload=asdict(workload), workload_sha256=sha256(inputs.encode()).hexdigest(),
                    callback_work=callback_work, edges=graph.number_of_edges(),
                    edge_width_calls=calls, publications=len(publications), timings=timings,
                    layer_traces=dict(Counter(t.meta["alg_graphs"]["layer"] for t in gui.vis.fig.data)))
    finally:
        if watcher is not None:
            gui._pane.param.unwatch(watcher)
        gui.close()


def rss_bytes():
    """Current RSS/working set, not a retained-object or allocator-release claim."""
    if sys.platform.startswith("linux"):
        return int(Path("/proc/self/statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in
                ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                 "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
        counters = Counters(); counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        api = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
        api.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if api(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            return int(counters.WorkingSetSize)
    return None


def memory_probe(workload, cycles=5, updates_per_cycle=8):
    """Separate retained allocations/RSS from timing; stress mounted edits and close.

    Reports include their own small observation containers, not just viewer state.
    RSS includes native allocators and does not imply live-object or GPU retention.
    """
    if cycles < 1 or updates_per_cycle < 1 or tracemalloc.is_tracing():
        raise ValueError("Require positive cycles/updates and an inactive tracemalloc tracer")
    graph = make_graph(workload); positions = make_positions(graph, workload)
    def cycle():
        gui = make_gui(graph, positions, workload)
        doc = Document()
        layout = gui.view()
        root = layout.get_root(doc)
        doc.add_root(root)
        widgets = gui.controls.select(pn.widgets.Widget)
        owned = {id(item): item for item in (gui, gui.vis, gui._pane, *widgets)}
        def counts():
            return dict(traces=len(gui.vis.fig.data), models=len(doc.models),
                        watchers=sum(len(parameter_watchers(item)) for item in owned.values()),
                        categories=sum(len(v) for v in gui.vis._category_indices.values()),
                        session_callbacks=len(doc.session_destroyed_callbacks),
                        pending=len(gui._gui_pending), render_depth=gui.vis._render_depth)
        before = counts()
        for index in range(updates_per_cycle):
            gui._node_cmap_widget.value = "hot" if index % 2 == 0 else "viridis"
            if index % 4 == 0:
                gui._node_size_widget.value = 20 + index % 7
            if index % 8 == 0:
                gui.update(rebuild=True)
        after = counts()
        initializers = [*layout._accessibility_initializers.values(),
                        *gui._pane._camera_initializers.values()]
        refs = [weakref.ref(item) for item in (gui, gui.vis, gui._pane, gui.vis.node_x,
                gui.vis.fig, gui.vis.fig.data[0], root, *initializers, *widgets)]
        gui.close()
        assert gui.closed and not gui._gui_pending and not root.children
        closed = dict(root_children=len(root.children), models=len(doc.models),
                      session_callbacks=len(doc.session_destroyed_callbacks),
                      accessibility_initializers=len(layout._accessibility_initializers))
        # The harness owns its Document. A viewer must not destroy a caller's
        # shared document; detach this root explicitly when the harness ends.
        doc.remove_root(root)
        closed["models_after_document_detach"] = len(doc.models)
        return refs, dict(before=before, after=after, closed=closed)
    for _ in range(2):
        cycle(); gc.collect()
    gc.collect()
    rss_before = rss_bytes()
    tracemalloc.start()
    try:
        baseline, _ = tracemalloc.get_traced_memory()
        retained = []; survivors = []; survivor_types = []; ownership = []; rss_samples = []
        start_snapshot = tracemalloc.take_snapshot()
        for _ in range(cycles):
            refs, counts = cycle(); gc.collect()
            survivors.append(sum(item() is not None for item in refs))
            survivor_types.append([type(item()).__name__ for item in refs if item() is not None])
            ownership.append(counts)
            retained.append(tracemalloc.get_traced_memory()[0] - baseline)
            rss_samples.append(rss_bytes())
        current, peak = tracemalloc.get_traced_memory()
        allocations = [dict(location=str(row.traceback), bytes=row.size_diff, count=row.count_diff)
                       for row in tracemalloc.take_snapshot().compare_to(start_snapshot, "lineno")[:10]]
    finally:
        tracemalloc.stop()
    rss_after = rss_bytes()
    return dict(cycles=cycles, updates_per_cycle=updates_per_cycle, ownership=ownership,
                surviving_owned_types=survivor_types,
                rss_samples_bytes=rss_samples, allocation_deltas=allocations,
                traced_retained_bytes=retained, traced_peak_extra_bytes=peak - baseline,
                traced_final_delta_bytes=current - baseline, surviving_owned_objects=survivors,
                rss_before_bytes=rss_before, rss_after_bytes=rss_after,
                rss_growth_bytes=None if rss_before is None or rss_after is None else rss_after - rss_before,
                palette_cache_entries=palette_cache_info().currsize)



def update_memory_probe(workload, updates=30):
    """Measure warm palette-edit allocations independently of timing and creation."""
    if updates < 1 or tracemalloc.is_tracing():
        raise ValueError("Require positive updates and an inactive tracemalloc tracer")
    graph = make_graph(workload)
    gui = make_gui(graph, make_positions(graph, workload), workload)
    doc = Document()
    root = gui.view().get_root(doc)
    doc.add_root(root)
    def edit():
        gui._node_cmap_widget.value = "hot" if gui._node_cmap_widget.value != "hot" else "viridis"
    try:
        for _ in range(3): edit()
        arrays = gui.vis.node_x, gui.vis.edge_x
        gc.collect()
        rss_before = rss_bytes()
        tracemalloc.start()
        try:
            baseline, _ = tracemalloc.get_traced_memory()
            for _ in range(updates): edit()
            end_before_gc, _ = tracemalloc.get_traced_memory()
            gc.collect()
            retained, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        return dict(updates=updates, traced_end_before_gc_bytes=end_before_gc-baseline,
                    traced_retained_bytes=retained-baseline,
                    traced_peak_extra_bytes=peak-baseline, rss_before_bytes=rss_before,
                    rss_after_bytes=rss_bytes(), traces=len(gui.vis.fig.data),
                    geometry_reused=gui.vis.node_x is arrays[0] and gui.vis.edge_x is arrays[1])
    finally:
        gui.close()
        doc.remove_root(root)

def benchmark(workload, repetitions=7, memory_cycles=5):
    if repetitions < 1:
        raise ValueError("Require positive repetitions")
    if tracemalloc.is_tracing():
        raise ValueError("Timing benchmarks must run without tracemalloc")
    graph, graph_ms = timed(lambda: make_graph(workload))
    positions, layout_ms = timed(lambda: make_positions(graph, workload))
    nodes = tuple(graph.nodes())
    settings = renderer_settings(graph, workload)
    source = settings["node_color"]
    resolve = lambda: resolve_values(source, nodes, default="blue", mode=workload.color_mode)
    timings = {"resolve_values": measure(resolve, repetitions)}
    values = resolve()
    channel = lambda: resolve_channel(values, ColorScale("viridis"))
    timings["resolve_channel"] = measure(channel, repetitions)
    # Each fresh channel materializes numeric CSS once; native marker arrays do not need it.
    css = []
    for _ in range(repetitions + 1):
        fresh = channel()
        css.append(timed(lambda: fresh.colors)[1])
    timings["css_materialization"] = dict(first_ms=css[0], **summary(css[1:]))
    viewer, init_ms = timed(lambda: GraphVisualization(graph, pos=positions, **settings))
    gui = None
    try:
        timings["figure_build"] = measure(viewer.create_figure, repetitions)
        geometry = (viewer.node_x, viewer.node_y, viewer.edge_x, viewer.edge_y)
        channel_values = viewer._color_channels["node_color"].values
        def node_update():
            viewer.node_cmap = "hot" if viewer.node_cmap == "viridis" else "viridis"
            viewer.update(nodes=True, edges=False, arrows=False, signal=False)
        timings["node_palette_update"] = measure(node_update, repetitions)
        unchanged = all(a is b for a, b in zip(geometry,
                        (viewer.node_x, viewer.node_y, viewer.edge_x, viewer.edge_y)))
        values_reused = viewer._color_channels["node_color"].values is channel_values
        def edge_update():
            viewer.edge_cmap = "hot" if viewer.edge_cmap == "viridis" else "viridis"
            viewer.update(nodes=False, edges=True, arrows=True, signal=False)
        timings["edge_palette_update"] = measure(edge_update, repetitions)
        phase = [0]
        def signal_update():
            phase[0] += 1
            viewer.set_signal(np.sin(np.arange(len(nodes)) * .01 + phase[0] * .1))
        timings["signal_update"] = measure(signal_update, repetitions)
        timings["figure_json"] = measure(lambda: viewer.fig.to_json(remove_uids=False), repetitions)
        json_bytes = len(viewer.fig.to_json(remove_uids=False).encode())
        layers = Counter(t.meta["alg_graphs"]["layer"] for t in viewer.fig.data)
        gui, gui_ms = timed(lambda: make_gui(graph, positions, workload))
        doc = Document(); root = gui.view().get_root(doc); doc.add_root(root)
        publications = [0]
        watcher = gui._pane.param.watch(lambda e: publications.__setitem__(0, publications[0] + 1), "object")
        def gui_update():
            gui._node_cmap_widget.value = "hot" if gui._node_cmap_widget.value != "hot" else "viridis"
        source_metrics = dict(events=0, numeric_column_bytes=0)
        def source_event(event):
            if not isinstance(event, ColumnDataChangedEvent):
                return
            source_metrics["events"] += 1
            for key in event.cols if event.cols is not None else event.model.data:
                for array in event.model.data.get(key, []):
                    if isinstance(array, np.ndarray) and array.dtype.kind in "biufc":
                        source_metrics["numeric_column_bytes"] += array.nbytes
        doc.on_change(source_event)
        try:
            timings["gui_python_update_and_model_patch"] = measure(gui_update, repetitions)
        finally:
            doc.remove_on_change(source_event)
        source_metrics["updates"] = repetitions + 1
        one_publish = publications[0] == repetitions + 1
        gui._pane.param.unwatch(watcher)
        timings["bokeh_document_json"] = measure(lambda: doc.to_json(deferred=False), repetitions)
        document_bytes = len(json.dumps(doc.to_json(deferred=False)).encode())
        _, close_ms = timed(gui.close)
        workload_hash = sha256(repr((list(graph.edges()), [(n, positions[n].tolist()) for n in nodes])).encode()).hexdigest()
        result = dict(workload=asdict(workload), workload_sha256=workload_hash,
                      nodes=len(nodes), edges=graph.number_of_edges(), layer_traces=dict(layers),
                      annotations=len(viewer.fig.layout.annotations), figure_json_bytes=json_bytes,
                      bokeh_document_json_bytes=document_bytes, graph_generation_ms=graph_ms,
                      layout_ms=layout_ms, renderer_init_ms=init_ms, gui_init_and_configure_ms=gui_ms,
                      gui_close_ms=close_ms, timings=timings, gui_publication_sources=source_metrics,
                      checks=dict(one_node_trace=layers["nodes"] == 1, geometry_reused=unchanged,
                                  node_values_reused=values_reused, one_gui_publication=one_publish,
                                  no_unchanged_source_updates=source_metrics["events"] == 0,
                                  node_size_array=all(isinstance(t.marker.size, np.ndarray) for t in viewer.fig.data if viewer._owns_trace(t, "nodes")),
                                  edge_coordinate_arrays=all(isinstance(getattr(t, axis), np.ndarray) and getattr(t, axis).dtype == np.dtype("float64")
                                      for t in viewer.fig.data if viewer._owns_trace(t, "edges") and t.mode == "lines"
                                      for axis in "xyz"[:workload.dimension])))
    finally:
        viewer.close()
        if gui is not None:
            gui.close()
    if memory_cycles:
        result["memory"] = memory_probe(workload, memory_cycles)
    return result


@contextmanager
def _profile_gui_callback(gui):
    """Opt-in inclusive phase timings with no persistent monkey patches."""
    stages = dict(renderer_ms=0., camera_ms=0., publication_ms=0.)
    saved = []
    try:
        for owner, name, key in [(gui.vis, "update", "renderer_ms"),
                                 (gui.vis, "_update_node_palette", "renderer_ms"),
                                 (gui, "_set_camera_on_figure", "camera_ms"),
                                 (gui, "_publish_figure", "publication_ms")]:
            previous = owner.__dict__.get(name)
            saved.append((owner, name, name in owner.__dict__, previous))
            original = getattr(owner, name)
            def measured(*args, original=original, key=key, **kwargs):
                start = perf_counter()
                try:
                    return original(*args, **kwargs)
                finally:
                    stages[key] += (perf_counter() - start) * 1000
            setattr(owner, name, measured)
        yield stages
    finally:
        for owner, name, existed, previous in reversed(saved):
            if existed:
                setattr(owner, name, previous)
            else:
                delattr(owner, name)


class BrowserProbe(pn.reactive.ReactiveHTML):
    target = param.ClassSelector(class_=Model, allow_None=True)
    request = param.Dict(default={})
    ack = param.Integer(default=0)
    python_ms = param.Number(default=0)
    python_stages_ms = param.Dict(default={})
    result = param.Dict(default={})
    server_environment = param.Dict(default={})
    workload = param.Dict(default={})
    disposed = param.Boolean(default=False)
    samples = param.Integer(default=12)
    _template = """<div id="box">
<button id="edits" onclick="${script('edits')}">Run measured edits</button>
<button id="edge" onclick="${script('edge')}">Run measured edge edits</button>
<button id="rebuild" onclick="${script('rebuild')}">Measure full node rebuild</button>
<button id="baseline" onclick="${script('baseline')}">Measure Panel comparison</button>
<button id="echo" onclick="${script('echo')}">Measure transport echoes</button>
<button id="close" onclick="${script('close')}">Close measured viewer</button>
<pre id="report" style="white-space:pre-wrap;max-height:190px;overflow:auto">Waiting for plot view.</pre>
</div>"""
    _scripts = {name: Path(__file__).with_name("benchmark_browser.js").read_text(encoding="utf-8") +
                f"\nstate.benchmark?.('{name}');" for name in ("after_layout", "edits", "edge", "rebuild", "baseline", "echo", "close", "ack", "disposed", "remove")}

    def __init__(self, pane, **params):
        self._pane = pane
        super().__init__(**params)

    def _get_model(self, doc, root=None, parent=None, comm=None):
        if root is None:
            raise RuntimeError("Place the benchmark probe after its GUI in a Panel layout")
        with param.parameterized.discard_events(self):
            self.target = self._pane._plot_models[root.ref["id"]][0]
        return super()._get_model(doc, root, parent, comm)


class BrowserBenchmark(pn.viewable.Viewer):
    """Opt-in live instrumentation; no instrumentation is installed in normal viewers."""
    def __init__(self, workload=None, samples=12):
        super().__init__()
        self.workload = workload or Workload()
        if samples < 1:
            raise ValueError("Require positive browser samples")
        graph = make_graph(self.workload)
        self.gui = make_gui(graph, make_positions(graph, self.workload), self.workload)
        self.closed = False
        self.probe = BrowserProbe(self.gui._pane, samples=samples, height=230,
                                  server_environment=environment(), workload=asdict(self.workload))
        self._watcher = self.probe.param.watch(self._request, "request")
        self.layout = pn.Column(self.gui.view(), self.probe)

    def _request(self, event):
        if self.closed:
            return
        payload = event.new
        operation = payload["operation"]
        if operation == "close":
            self.probe.result = payload.get("result", self.probe.result)
            self.close()
            return
        start = perf_counter()
        stages = {}
        if operation == "edge_edit":
            with _profile_gui_callback(self.gui) as stages:
                widget = self.gui._edge_cmap_widget
                widget.value = "hot" if widget.value != "hot" else "viridis"
        elif operation in ("edit", "panel_edit", "rebuild_edit"):
            with _profile_gui_callback(self.gui) as stages:
                owner, name = (self.gui.vis, "_update_node_palette") if operation == "rebuild_edit" else (self.gui._pane, "_update_data_sources")
                had_override = name in owner.__dict__
                original = owner.__dict__.get(name)
                if operation == "panel_edit":
                    owner._update_data_sources = pn.pane.Plotly._update_data_sources.__get__(owner)
                elif operation == "rebuild_edit":
                    owner._update_node_palette = lambda: False
                try:
                    self.gui._node_cmap_widget.value = "hot" if self.gui._node_cmap_widget.value != "hot" else "viridis"
                finally:
                    if operation != "edit":
                        if had_override:
                            setattr(owner, name, original)
                        else:
                            delattr(owner, name)
        self.probe.param.update(python_ms=(perf_counter() - start) * 1000,
                                python_stages_ms=stages, ack=payload["token"])

    def report(self):
        return dict(environment=environment(), workload=asdict(self.workload),
                    python_closed=self.closed, browser=self.probe.result)

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.probe.param.unwatch(self._watcher)
        self.probe.disposed = True
        self.gui.close()
        self.probe.target = None
        self.probe._pane = None

    def __panel__(self):
        return self.layout


def native_browser_memory(processes, *, proc_root=Path("/proc"), page_size=None):
    """Read RSS for this browser's CDP-reported processes; this is not GPU VRAM.

    This is opt-in observation outside timing samples. Exited/unreadable processes
    stay unknown; missing coverage must never be reported as zero retained memory.
    RSS includes shared pages and is not an allocation or leak attribution metric.
    """
    if page_size is None and hasattr(os, "sysconf"):
        page_size = os.sysconf("SC_PAGE_SIZE")
    rows, seen = [], set()
    for process in processes:
        kind = str(process["type"]).lower()
        if kind not in {"renderer", "gpu"}:
            continue
        pid = int(process["id"])
        if pid <= 0:
            raise ValueError("CDP process IDs must be positive")
        if pid in seen:
            continue
        seen.add(pid)
        rss = None
        if page_size is not None:
            try:
                pages = int((Path(proc_root) / str(pid) / "statm").read_text().split()[1])
                if pages >= 0:
                    rss = pages * page_size
            except (OSError, ValueError, IndexError):
                pass  # A process can exit between CDP enumeration and /proc observation.
        rows.append(dict(pid=pid, kind=kind, rss_bytes=rss,
                         status="observed" if rss is not None else "unavailable"))
    def total(kind):
        selected = [row["rss_bytes"] for row in rows if row["kind"] == kind]
        return sum(selected) if selected and all(value is not None for value in selected) else None
    return dict(native_processes=rows, native_renderer_rss_bytes=total("renderer"),
                native_gpu_process_rss_bytes=total("gpu"), gpu_memory_bytes=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", help=argparse.SUPPRESS)
    parser.add_argument("--nodes", nargs="+", type=int, default=[100, 1000, 10000])
    parser.add_argument("--dimensions", nargs="+", type=int, default=[2, 3])
    parser.add_argument("--styles", nargs="+", type=int, default=[1, 8])
    parser.add_argument("--colors", nargs="+", default=["numeric"])
    parser.add_argument("--edges-per-node", nargs="+", type=int, default=[2])
    parser.add_argument("--labels", action="store_true")
    parser.add_argument("--arrows", action="store_true")
    parser.add_argument("--layout", default="random", choices=["random", "spring"])
    parser.add_argument("--repetitions", type=int, default=7)
    parser.add_argument("--memory-cycles", type=int, default=5)
    parser.add_argument("--revision", default="unspecified")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.worker:
        options = json.loads(args.worker)
        print(json.dumps(benchmark(Workload(**options["workload"]), options["repetitions"], options["memory_cycles"])))
        return
    if args.repetitions < 1 or args.memory_cycles < 0:
        parser.error("Require positive repetitions and nonnegative memory cycles")
    from itertools import product
    cases = [Workload(n, density, dim, styles, mode, args.labels, args.arrows, layout=args.layout)
             for n, density, dim, styles, mode in product(args.nodes, args.edges_per_node,
                 args.dimensions, args.styles, args.colors)]
    measurements = []
    for i, workload in enumerate(cases):
        print(f"Benchmark {i+1}/{len(cases)}: {workload}", file=sys.stderr, flush=True)
        options = dict(workload=asdict(workload), repetitions=args.repetitions, memory_cycles=args.memory_cycles)
        output = subprocess.check_output([sys.executable, "-m", "alg_graphs.benchmarks", "--worker", json.dumps(options)], text=True)
        measurements.append(json.loads(output))
    report = dict(schema_version=1, revision=args.revision, environment=environment(),
                  isolation="fresh process per case; imports excluded; memory pass after timing", measurements=measurements)
    output = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
