"""Loopback-only app for the opt-in browser benchmark driver."""
import panel as pn
from alg_graphs.benchmarks import BrowserBenchmark, Workload

pn.extension("plotly", notifications=True)
def option(name, default):
    return int(pn.state.session_args.get(name, [str(default).encode()])[0])
bench = BrowserBenchmark(Workload(nodes=option("nodes", 1000),
    dimension=option("dimension", 3), styles=option("styles", 8)), samples=option("samples", 30))
pn.state.curdoc.on_session_destroyed(lambda context, bench=bench: bench.close())
pn.Column(pn.pane.Markdown("# Viewer performance experiment"), bench).servable()
