# R41: measured viewer preparation and publication costs

The candidate preserves exact data, rendering and public APIs. It does not impose
node/edge cutoffs, decimation, extra global caches or relaxed validation. The
1,000-node/2,000-edge, eight-style workload remains supported with an explicit
interactive-latency exception to the 100 ms p95 target.

## Profile-driven changes

Mounted 3D profiles attributed substantial time to repeated Plotly property-parent
traversal in unchanged-layout equality and, especially on Param 2.1, complete
widget Parameter snapshots made for an unused param.update restoration context.

The warm layout gate reads one stored Plotly tree. This read-only private boundary
is localized in render_commit.py; it stores no new references beyond the call.
A miss uses the original public-property comparison, preserving implicit-default
no-op identity. Every elided patch still passes public Plotly validation; changed
layouts retain full preparation, ordering and atomic commitment. A first draft
unnecessarily rebuilt implicit-default layouts; a reproducer and two regressions
caught it before the final measurements. Those draft reports are retained as
initial/layout-only observations, not results for the final candidate.

Style projection uses public Param batch_call_watchers and ordinary assignments
for its fixed presentation properties, rather than constructing an unused
restoration context. Observers still see coherent complete batches and unchanged
assignments when onlychanged=False. Owned feedback remains scoped per widget;
external observer errors propagate and suppression restores as in R40. No
Plotly validation is disabled, and no new private browser-view wrapper is added.

## Matched measurement method

Baseline: 9053af3 preparation/projection files. Candidate: the two bounded changes
above. Identical new opt-in measurement/provenance code runs on both sides. Each
actual server report records its Python/dependency versions, workload, source
fingerprints (including render_commit.py and gui_styles.py), browser visibility,
frontend Plotly version, hardware renderer and phase/echo observations.

For each pinned stack, run A1, B1, B2, A2 sequentially in fresh server processes.
Each phase executes viewer_r41_performance.ipynb in a fresh stack kernel (30 warm
mounted Python/model edits plus a separate first edit), then samples the native
browser (30 edits/echoes per dimension after two excluded warmups). These notebook
numbers are kernel/model work, **not Jupyter comm/paint latency**. Native browser
numbers are actual Panel/WebSocket/Plotly roundtrips. The running course separately
executes the notebook in its project kernel as a functional check.

The same visible Edge/Adreno browser measures both Linux ARM64 stacks through a
temporary loopback-only TCP bridge; its overhead is included in both edit and
echo measurements. The bridge and benchmark servers are stopped after use. Edge
159, Windows ARM64, Qualcomm Adreno X1-85 / ANGLE D3D11, 1280x900. Balanced power
scheme was observed before/after; power settings were not changed. AC power was
observed after the runs; there is no controlled temperature/power-frequency
experiment. Agent-launched tests, CPU sampling and forced-GC memory passes are
excluded from the matched timing sequence. Browser CPU profiles and server
cProfile runs are separate diagnostics, not timing samples.

Two repetitions are evidence for this workload on this system, not a statistical
latency guarantee. Retain slower runs and variability. Echo/renderer/publication
phases overlap; do not subtract them to invent one-way transport or GPU time.

## Final paired results

Each value is before / after; rows retain both repetitions, including regressions.
Measured palette edits use seed 42, random positions, numeric colors, eight styles,
no labels/arrows, and exact geometry. Other workflows retain functional coverage
but are not covered by these latency numbers.

### Native browser (milliseconds)

| Stack | Pair | Dimension | RTT p50 | RTT p95 | Python callback p50 |
| --- | ---: | --- | ---: | ---: | ---: |
| minimum | 1 | 2D | 180.60 / 189.80 | 259.05 / 267.13 | 25.01 / 25.27 |
| minimum | 1 | 3D | 151.60 / 150.00 | 213.12 / 168.12 | 53.73 / 45.28 |
| minimum | 2 | 2D | 167.35 / 182.90 | 249.94 / 276.58 | 22.63 / 28.55 |
| minimum | 2 | 3D | 162.90 / 150.25 | 200.26 / 197.65 | 55.05 / 45.94 |
| current | 1 | 2D | 151.30 / 145.70 | 226.34 / 218.71 | 20.43 / 23.03 |
| current | 1 | 3D | 132.60 / 116.75 | 182.98 / 150.25 | 51.88 / 51.04 |
| current | 2 | 2D | 116.90 / 133.60 | 157.32 / 199.30 | 15.88 / 17.77 |
| current | 2 | 3D | 115.85 / 116.60 | 141.43 / 150.71 | 19.95 / 16.94 |

### Notebook mounted Python/model edits (milliseconds)

| Stack | Pair | Dimension | Warm p50 | Warm p95 |
| --- | ---: | --- | ---: | ---: |
| minimum | 1 | 2D | 12.13 / 10.10 | 17.19 / 14.20 |
| minimum | 1 | 3D | 14.73 / 11.13 | 17.66 / 14.80 |
| minimum | 2 | 2D | 11.30 / 10.22 | 16.37 / 16.08 |
| minimum | 2 | 3D | 15.34 / 12.45 | 25.20 / 15.53 |
| current | 1 | 2D | 11.14 / 14.04 | 14.51 / 22.86 |
| current | 1 | 3D | 14.02 / 12.64 | 19.25 / 15.41 |
| current | 2 | 2D | 11.21 / 11.45 | 13.37 / 17.69 |
| current | 2 | 3D | 13.53 / 13.02 | 15.52 / 16.17 |

### Separate deterministic cProfile diagnostic

| Stack | Before, 50 instrumented callbacks (s) | After (s) | Reduction |
| --- | ---: | ---: | ---: |
| minimum | 9.042 | 5.989 | 33.8% |
| current | 6.483 | 4.955 | 23.6% |

Instrumented totals include profiler overhead and are not an independent estimate
of unprofiled CPU speedup. The unprofiled 3D notebook medians improve in all four
pairs, approximately 4–24%. Browser 3D p95 improves in three pairs and worsens in
one. Several 2D candidate observations are slower, including notebook observations
on the current stack. Two repetitions do not establish a universal browser win.
The candidate's native browser p95 remains above 100 ms in every measured case.
Do not compare these cross-container/proxied observations as speedups over older
Windows-server or SwiftShader reports.

Separate browser CPU profiles retain Plotly/native DOM style work in 2D and
WebGL buffer/readPixels, Bokeh reference traversal and framework dispatch in 3D.
They do not measure GPU execution/allocation directly. Remaining work should
isolate publication/serialization, observation overhead and browser rendering
with passive tracing, then repeat balanced blocks with power/temperature/CPU
scheduling observations before choosing another change. No timing assertion,
stride approximation or mandatory job was relaxed to obtain these results.

The 100 ms acceptance goal remains open. This implements the measured preparation/
publication optimization and adds reproducible endpoint tooling; it does not
certify classroom latency for labels, arrows, signals, layout rebuilds, larger
graphs or other platforms. Explicit approximations remain opt-in.

## Verification

Windows Python 3.14 and both pinned stacks pass all **1,525 Python tests**.
All **50 shipped JavaScript tests** pass. Both pinned stacks pass **145 Chromium
browser cases**, including the new borrowed-server/provenance regression and
existing exact-data, camera, settings, keyboard/axe, observer, remount and teardown
coverage. Both execute all **36 notebook/template checks** and pass fresh source/
wheel builds plus isolated editable/wheel imports/assets/2D/3D models/settings/
cleanup smoke. The final notebook also executes in a fresh running-course project
kernel; existing user kernels are preserved.

Two hot-layout budget cases fail against the baseline. Two further regressions
preserve implicit-default no-op semantics, and a projection budget/observer case
checks both unnecessary restoration work and coherent onlychanged=False events.
No existing budgets, assertions, required jobs, timeouts or session lifetimes were
relaxed. Temporary native bridge containers were removed; compatibility/proxy
containers were returned to their initial stopped state. Hosted/deployed R42
checks remain separate release gates. No star-rating increase is claimed.

## Reproduction

Execute the cleared notebook in the selected installed stack; keep execution
outputs under build/executed. Run a stack-local benchmark server, then point the
same native browser driver at its published loopback endpoint:

```text
python -m panel serve scripts/viewer_benchmark_app.py --address 127.0.0.1 --port 5006
python scripts/benchmark_viewer_browser.py --server-url http://127.0.0.1:5006/viewer_benchmark_app --visible --rendering hardware --executable-path <installed-Chromium-executable> --nodes 1000 --styles 8 --samples 30 --memory-cycles 0 --revision <source> --output build/benchmarks/run.json
```

Publish container ports explicitly when reproducing across Docker/host; allow only
the exact local WebSocket origin when proxying. The driver owns its browser, but
an explicitly supplied server remains caller-owned. Default local/software mode
is unchanged. For diagnostic profiles add --profile in a separate run; for forced
GC/native observations use a separate memory-cycles run. Do not mix their timings
with unsampled timing results. In remote mode the top-level environment describes
the driver; timings[].browser.server_environment is authoritative for the server.

Native raw reports, sampled profiles and draft measurements remain ignored under
build/quality; notebook raw results also remain in each endpoint's /work/build.
