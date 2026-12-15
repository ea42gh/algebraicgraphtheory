# Reproducible viewer performance and memory

This opt-in harness measures the current exact renderer. Normal viewers install
no benchmark hooks. Raw reports are generated under ignored `build/benchmarks/`;
this document records selected observations, commands and limitations rather than
committing machine-generated outputs. Performance values are not CI thresholds.

## Reproduction

Install from the repository root with the documented dev/notebook extras. Run
one benchmark runner at a time, without concurrent tests or other heavy work:

```text
python scripts/benchmark_viewer.py --revision <commit> --output build/benchmarks/core.json
python scripts/benchmark_viewer.py --nodes 1000 --edges-per-node 4 --styles 1 8 64 --colors literal categorical --output build/benchmarks/styles.json
python scripts/benchmark_viewer.py --nodes 100 1000 --styles 8 --labels --arrows --output build/benchmarks/arrows.json
```

Defaults: seed 42, simple `gnm_random_graph`, node order `list(G.nodes())`, random
2D/3D positions, 100/1,000/10,000 nodes, `m=2*n` edges, one/eight styles, numeric
colors, seven warm repetitions after one first invocation, and five memory cycles.
`--layout spring` selects a separately identified 20-iteration seeded spring
layout workload; the default layout time is random-position generation, not a
force-layout cost estimate. Arrow cases are explicitly directed. Labels/arrows
are opt-in workload switches, never automatically hidden to improve timings.

Each CLI case runs in a fresh Python process. Import/startup time is excluded.
Reports preserve configuration, data hash, source hashes, platform/processor and
dependency versions, all raw samples, and linearly interpolated p50/p95. A `first`
value is the first invocation at that stage after preceding stages have run;
it does not mean every library/cache is cold. For example, color resolution
precedes renderer initialization. Seven samples provide a local observation,
not a stable statistical tail estimate or a universal supported graph size.

## What the stages mean

- Graph generation and layout: input preparation, timed separately.
- `resolve_values`: validation/ordering of the input channel, excluding palette
  compilation. `resolve_channel`: normalization and palette resolution.
- `css_materialization`: first CSS access on a fresh resolved channel. Native
  numeric graph markers do not need this eager per-point mapping; exact line
  styles do. Repeated access to the same channel would measure its cache instead.
- Renderer initialization and figure construction/reconstruction: geometry,
  selected color/size caches, traces and Plotly validation, without a browser.
- Node/edge palette edits and repeated signed signals: fixed geometry and
  explicit renderer updates. Signal stems use uniform exact color/width, so
  changing height does not silently increase style cardinality.
- Figure JSON and Bokeh document JSON: serialization of complete snapshots.
  The byte counts are full-snapshot proxies, not actual network patch sizes.
- GUI Python update/model patch: a mounted control edit through the publication
  owner, without comm transport or frontend rendering. It overlaps the renderer
  stages and must not be added to them. GUI initialization includes configuration.
- GUI close: synchronous cleanup of the mounted owned resources.

Every report checks one graph marker trace, reused geometry and ordered color
values on palette edits, and one complete GUI publication per control change.
Literal-color palette edits are semantic no-ops and must not be interpreted as
recoloring performance. Trace counts and annotation counts expose exact line/arrow costs. No approximate
line mode or renderer backend switch is introduced by this harness.

## Memory methodology

The memory pass runs separately, after timing. It primes framework/palette caches
with two mount/update/close cycles, then uses `tracemalloc` across repeated mounted
GUI lifetimes and explicit garbage collection. It reports retained allocation
deltas after each cycle, traced peak/final bytes, surviving weak references to the
GUI/renderer/pane/position buffer, and bounded palette entries. Tracing includes
harness/framework allocations and supported NumPy allocations; it is not complete
native/GPU accounting. Existing input graph/positions are outside this baseline.

Current Linux RSS (`/proc/self/statm`) and Windows working set
(`GetProcessMemoryInfo`) are sampled before/after. Other platforms report null.
RSS may remain high because allocators retain freed pages; positive RSS growth
alone does not demonstrate a live viewer leak. Likewise, zero surviving tracked
objects is not proof of a process-wide memory bound. No byte threshold is used
in CI; structural/ownership regressions are deterministic gates.

## Browser and notebook protocol

Open [the performance notebook](../notebooks/viewer_step7_performance.ipynb), run
all cells, and measure each tab while keeping the notebook visible. The small
Python example is safe for normal notebook execution; the full matrix is opt-in.

The `BrowserBenchmark` probe wraps only the measured Panel Plotly view's async
`plot` method and restores it on close/view removal. Each edit is serialized:
request token → kernel control change → matching acknowledgement → Plotly promise
completion → two animation frames. Two warmups are excluded. The browser clock
measures the roundtrip; Python reports only its own elapsed duration. The Plotly
window includes Panel trace/layout preparation and completion, not just GPU work.
Two animation frames provide a paint opportunity, not a physical display fence.
Each sample also records the number of Plotly calls, exposing extra redraws.

Echo RTT is measured without plot/frame waits. It includes comm delivery,
notebook/kernel scheduling and response overhead; it is not one-way network
latency. Subtracting independent echo/renderer percentiles would not yield an
accurate transport or paint cost. The 100 ms warm interaction target must be
assessed with browser roundtrips, not Python-only timings.

Reports include user agent, Plotly.js version, viewport, logical processors,
pixel ratio and WebGL renderer when exposed. Optional Chromium heap observations
are unforced snapshots, can include other page/process activity, and omit native
WebGL/GPU memory. Closing restores instrumented methods and releases view
references. Timeouts become explicit failed reports, not partial percentiles.
`Save browser report` writes raw observations under ignored build output.

## Recorded results

Measured 2026-12-15 from base revision `2ff6307` plus this harness. Python source
SHA-256: `299055c0f6226df83cc00be5a5de1f57a33dac508fa76a3b1dd1b2093e8c9e24`.
The CPU measurement snapshot is retained locally as
`build/benchmarks/measured-benchmarks.py`. Subsequent changes only fix live browser
telemetry/cleanup export; the CPU functions are unchanged (AST comparison).
File hashes are raw byte hashes and can differ with checkout line endings. OS power management was left at its
normal settings; these are workstation observations, not pinned-frequency lab runs.

Windows core: Windows 11 build 26300, ARM64 Qualcomm processor, 12 logical CPUs,
Python 3.14.2. NumPy 2.5.5, SciPy 1.18.1, NetworkX 3.7, Plotly.py 6.9.0,
Panel 1.11.2, Param 2.5.0 and Bokeh 3.10.2. Seven warm samples per stage and five
measured memory cycles per case. The table selects eight-style numeric cases:

| Nodes | Dimension | Build p50/p95 ms | Node palette p95 ms | Edge palette p95 ms | GUI Python p95 ms | Figure MiB with signal |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 2D | 39.0/50.3 | 26.3 | 14.3 | 19.1 | 0.06 |
| 100 | 3D | 31.6/37.8 | 13.5 | 10.1 | 25.7 | 0.07 |
| 1,000 | 2D | 63.1/64.0 | 18.8 | 69.6 | 66.0 | 0.40 |
| 1,000 | 3D | 91.9/96.7 | 25.3 | 70.7 | 109.5 | 0.55 |
| 10,000 | 2D | 908.3/978.4 | 144.8 | 881.9 | 428.4 | 3.90 |
| 10,000 | 3D | 1085.8/1276.1 | 77.0 | 659.0 | 390.6 | 5.39 |

Build timings precede signal insertion; figure byte counts and layer counts are
taken after the repeated signed-signal experiment. The GUI document snapshot is
graph-only. These sizes therefore describe different states, not a head-to-head
encoding comparison. Bokeh document conversion times exclude final `json.dumps`
string encoding, which is used only for the byte count.

Across all 12 Windows core cases, every structural check passed. All five close
cycles per case had zero surviving tracked GUI/renderer/pane/position objects.
Traced peak extra allocation ranged from 6.4 to 34.0 MiB; final traced deltas were
11.7–158.2 KiB. RSS growth was 2.6–35.6 MiB, consistent with retained allocator
pages and framework allocations rather than proof of a live viewer leak. Palette
cache entries stayed bounded. This memory pass constructs/registers Panel roots;
it does not attach them as document roots or include a browser process.

Color mapping remains a meaningful design choice. At 1,000 nodes (2D, eight
numeric styles), warm p50 value resolution was 0.335 ms and channel resolution
0.040 ms; eager CSS materialization cost 11.0 ms. At 10,000 nodes those values
were 5.82 ms, 0.053 ms and 160.8 ms. Keeping numeric markers native avoids that
per-point CSS work. Exact edge styling still incurs CSS/grouping and trace work;
its p95 reached 882 ms in that 10,000-node case. These initial observations motivated profiling the construction/model-update
paths rather than assuming palette lookup itself dominates; the array-payload
optimization below records that investigation.

### Live browser observations

The notebook kernel ran Linux/WSL2 aarch64, Python 3.13.15, with the same listed
library versions. The browser reported Chrome 159 on Windows, Plotly.js 3.1.0,
Qualcomm Adreno X1-85 via ANGLE/D3D11, 12 logical processors, device-memory value
32 GiB, viewport 1280×720 and reported pixel ratio approximately 1.0. Both final batches used the shown browser with a controlled 1280×720 viewport;
the temporary viewport override was reset afterward. Each used 1,000 nodes, 2,000 edges and eight numeric styles, no arrows or
labels, 12 measured samples after two warmups:

| Dimension | Edit RTT p50/p95 ms | Python p50 ms | Plotly window p95 ms | Echo RTT p50/p95 ms | Frame gap p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2D | 231.3/270.1 | 52.9 | 87.7 | 54.7/73.7 | 83.3 |
| 3D | 223.9/242.1 | 105.8 | 27.7 | 48.2/56.3 | 17.2 |

Every measured edit invoked Plotly once; echo samples invoked it zero times.
Comm/kernel scheduling and frame delivery were variable, so subtracting echo p95
from edit p95 would be meaningless. Exploratory occluded-window runs showed
approximately one-second frame gaps despite `visibilityState=visible`; those runs
are not used in this foreground table. Frame cadence is now recorded explicitly.
The 2D foreground frame gap still reached 83 ms in this embedded browser, so these
observations should not be treated as full-screen native-display paint latency. Both edit batches
exceed the provisional 100 ms probe target. The probe includes an explicit ack
and frame waits; it is a reproducible browser-initiated update proxy, not a claim
to have timed physical pointer release on every native control.

Heap observations rose and fell between batches without forced GC. They are
reported as raw observations rather than retained-memory estimates. Both measured
viewers closed successfully; the UI reported `instrumentation_attached: false`,
controls were disabled and the graphs disappeared. The browser console contained
no errors. Raw reports are available locally under `build/benchmarks/`.


The terminal client heap observation is sampled when hooks detach, before the
kernel completes scene disposal; it is not a post-GC heap measurement. The close
request now carries that terminal client report, avoiding dependence on derived
property echoes during teardown. Exported JSON confirms both `python_closed=true`
and client `closed=true, instrumentation_attached=false`.

### Linux density/style and labelled-arrow profiles

Linux/WSL2 aarch64/Python 3.13.15 used seven warm samples and three memory cycles.
Reference 1,000-node numeric/eight-style GUI Python p95 was 45.5 ms in 2D and
58.3 ms in 3D. Input graph/position hashes match the corresponding Windows cases;
platform timings are observations rather than a platform ranking.

At 1,000 nodes/4,000 edges in 2D, literal and categorical profiles produced:

| Mode | Requested styles | Edge traces | Build p50/p95 ms |
| --- | ---: | ---: | ---: |
| literal | 1 | 1 | 64.3/78.9 |
| categorical | 1 | 1 | 63.0/68.6 |
| literal | 8 | 8 | 86.1/96.2 |
| categorical | 8 | 8 | 89.6/103.1 |
| literal | 64 | 64 | 107.5/125.0 |
| categorical | 64 | 64 | 86.4/100.4 |

One graph marker trace remains sufficient in every case. Literal palette edits
are no-ops; their small update timings must not be interpreted as recoloring
speed. The tested literal/categorical profiles use at most 64 styles. The literal
RGB generator has period 256; for larger experiments inspect actual trace counts
rather than assuming requested groups imply distinct display colors.

The directed, labelled arrow profiles show the separate annotation/cone costs:

| Nodes | Dimension | Arrow representation | Build p50/p95 ms |
| ---: | --- | --- | ---: |
| 100 | 2D | 200 annotations | 44.9/53.3 |
| 100 | 3D | 8 cone traces | 35.8/39.4 |
| 1,000 | 2D | 2,000 annotations | 396.1/429.9 |
| 1,000 | 3D | 8 cone traces | 126.9/150.9 |

These are complete labelled/directed workloads, not isolated causal estimates
of arrow overhead relative to the undirected reference. Across all 12 Linux
cases, all structural checks passed and all 36 measured close cycles had zero
surviving tracked objects. Across both platforms the matrix covers 24 cases and
96 measured close cycles. Longer runs, native/GPU accounting and measurements
outside this workstation/embedded browser remain release-gate work.

## Validation

All 604 library/course Python tests pass on Windows and Linux, including seeded
input, raw percentile, structural budget, memory-tracer ownership and terminal
browser-export regressions. All 23 Node tests pass (18 camera and five benchmark
protocol cases). All nine course notebooks and the lesson template execute on
both platforms; source outputs remain cleared. The live container notebook
verified both 2D/3D edit and echo batches, one Plotly call per edit, zero per echo,
terminal cleanup and JSON export. Existing Panel widget and Windows event-loop
deprecation warnings remain compatibility work. Package build includes the
opt-in Python harness and its JavaScript probe.

## Update optimization: array payloads

The next investigation profiles the exact mounted update path from benchmark
revision `62511d0`, using the same 10,000-node/eight-style sparse graph. Under
cProfile, the node control made about 1.01 million calls and the edge control
4.48 million calls. In the edge edit, Plotly's `to_scalar_or_list` made about
240,000 recursive calls and took 1.71 s cumulatively of a 2.80 s profiled update.
Trace construction and figure insertion both validate the same Python lists.
Profiling overhead inflates these durations; the unprofiled benchmark below is
the speed comparison. This identifies repeated payload validation as the main
measured edge-update cost, rather than palette lookup.

The builder now supplies node size/hover arrays and float64 edge coordinate
arrays. Plotly validates arrays without recursively visiting every Python list
item; Panel can transport numeric edge coordinates through its existing data
sources. Polyline separators become NaN rather than `None`, which Plotly treats
as gaps with `connectgaps` disabled. Curves, loops, exact style groups, node order
and UID ownership remain the same. Code inspecting trace coordinates should use
`np.isfinite` to distinguish points from gaps. Plotly JSON may use its typed-array
encoding; snapshot sizes remain proxies rather than measured network traffic.
No sampling approximation or automatic backend change is involved.

The harness now checks numeric edge coordinate arrays and node size arrays as
structural budgets. Regression tests also inspect mounted Panel source buffers,
repeated palette edits, mixed node identities and line-gap masks in 2D and 3D.
Raw before/after reports remain under ignored `build/benchmarks/`.

### Matched CPU and memory rerun

Windows hardware/dependencies and workload generation are unchanged from the
recorded environment above. Each case uses 11 warm samples and three separate
memory cycles. Baseline is `62511d0`; the optimized run is that commit plus this
array-payload change. Graph/position hashes match in all four cases. Runs are
sequential; these short workstation tails remain observations, not CI gates.

| Nodes | Dimension | Node palette p95 before/after ms | Edge palette p95 before/after ms | Mounted GUI node palette p95 before/after ms |
| ---: | --- | ---: | ---: | ---: |
| 1,000 | 2D | 69.7/50.2 | 99.9/50.0 | 80.9/43.3 |
| 1,000 | 3D | 48.9/29.7 | 179.0/61.4 | 62.5/43.2 |
| 10,000 | 2D | 171.1/146.7 | 988.4/454.1 | 435.7/102.9 |
| 10,000 | 3D | 167.2/104.5 | 1209.7/491.1 | 672.7/128.8 |

At 10,000 nodes, edge p95 drops by 54% in 2D and 59% in 3D; mounted GUI
node-palette p95 drops by 76% and 81%. The after-profile confirms recursive
`to_scalar_or_list` calls fall from about 240,000 to nine on the 2D edge edit;
the profiled edit falls from 2.80 to 0.89 s. The profiled node edit falls from
0.61 to 0.17 s. This supports the diagnosis rather than relying only on a noisy
end-to-end timing difference.

All structural checks passed. Both runs had zero tracked survivors across 12
measured close cycles each. Traced peak extra allocation at 10,000 nodes fell
from 31.7 to 27.0 MiB (2D) and 34.0 to 27.2 MiB (3D). Full figure JSON snapshots
with signed signals fell from 3.90 to 3.66 MiB and 5.38 to 5.03 MiB. These are
format/allocation observations, not total browser/native/GPU memory accounting.

Reproduce the focused matrix with:

```text
python scripts/benchmark_viewer.py --nodes 1000 10000 --styles 8 --repetitions 11 --memory-cycles 3 --revision <commit> --output build/benchmarks/update.json
```

### Fresh browser comparison

A fresh baseline and optimized run use the unchanged node-edit/echo probe:
1,000 nodes, 2,000 edges, eight numeric styles, 12 samples after two warmups.
Both use the same shown Chrome/WSL2 notebook environment, 1280x720 viewport and
reported pixel ratio approximately 1.0. Temporary viewport override is reset
after verification. The probe still waits for the ack, Plotly promise and two
frames. No tests or CPU benchmark run during browser sampling.

| Dimension | Edit RTT p50 before/after ms | Edit RTT p95 before/after ms | Python p50 before/after ms | Echo p95 before/after ms | Frame gap p95 before/after ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2D | 224.8/209.6 | 262.5/249.6 | 53.4/40.8 | 73.1/101.0 | 83.3/83.2 |
| 3D | 183.7/177.1 | 218.9/231.0 | 79.9/59.9 | 117.9/65.1 | 16.8/16.7 |

Python p50 improves in both browser batches, but browser effects are smaller:
2D RTT p95 improves about 5%, while 3D RTT p95 is about 6% worse despite a lower
p50. This short run does not establish a 3D tail-latency improvement. Echo and
frame cadence vary; the provisional 100 ms target is still unmet. Further
work should separate Python CSS/grouping, complete snapshot publication, frontend
rendering and scheduling costs. The largest verified improvement is the Python
update path, especially on the larger graphs.

Every measured edit invoked Plotly once; echoes invoked it zero times. Both
viewers closed with detached client hooks and matching Python closure reports.
The live notebook passed its array/ownership budgets. Manual 2D/3D edge palette
changes to hot and back to viridis recolored the graph successfully; 2D edges
also hid and reappeared correctly. No browser
console errors were reported. The tested browser edit protocol remains a node
palette edit; the edge timing comparison above is explicitly Python-side.

### Optimization validation

All 610 Python tests pass on Windows and Linux, including six new regression
cases for ordered node arrays and exact edge buffers/gaps. The new cases failed
on the baseline representation before implementation. Existing curve tests now
exclude non-finite gap separators when checking finite geometry. All 23 Node
tests pass, all nine course notebooks execute on both platforms, and sdist/wheel
packaging succeeds. Existing Panel/Windows event-loop deprecation warnings remain.
Source notebooks are cleared; generated measurements/profiles stay ignored.
