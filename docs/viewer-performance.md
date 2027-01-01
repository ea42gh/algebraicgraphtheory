# Reproducible viewer performance and memory

For the latest matched numeric-color optimization, camera investigation and explicitly unmet browser latency goal, see [performance and camera results](viewer-performance-camera-results.md) and the [verification notebook](../notebooks/viewer_performance_camera.ipynb).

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

## Browser latency optimization: unchanged NaN buffers

The next profile starts from `4f88273`. The opt-in browser probe now records
request-to-ack elapsed time, render start/completion relative to the request,
and the wait after both acknowledgement and render completion. These use one
browser clock. They locate time before Plotly and time in its promise; they do
not isolate one-way transport, physical paint or GPU execution. The original
roundtrip protocol, two warmups and two animation frames remain unchanged.

Inspection of the installed Panel source and document events found a redundant
publication: its elementwise array comparison treats every NaN line-gap separator
as changed. Node palette edits therefore retransmit all unchanged edge coordinate
columns. A 1,000-node/eight-style sparse graph produces 16 column-change events
in 2D and 24 in 3D, referencing 96/144 KB of numeric column buffers per edit.
At 10,000 nodes that becomes 0.96/1.44 MB. These are numeric-column byte counts,
not total network or notebook message sizes.

`CameraPreservingPlotly` now localizes an equal-NaN float comparison at the Panel
source-update compatibility boundary. Equal buffers stay in the mounted model;
true coordinate or separator changes, dtype/shape changes, additions and removals
still update it. It introduces no retained cache or frontend listeners and does
not patch Panel globally. Upgrades must revalidate Panel's trace-array extraction
and source-removal contract, which the integration tests exercise. Camera,
selection identity, exact styles and the publication owner remain unchanged.

The Python benchmark counts Bokeh `ColumnDataChangedEvent` notifications and
touched numeric-column bytes across its first and warm GUI edits. This is now a
structural gate: a palette-only edit must send zero unchanged source buffers.
Environment reports also fingerprint the viewer/pane sources, rather than only
the harness. Raw reports are local ignored files named `latency-before.json`,
`latency-after.json`, `latency-browser-before.json` and `latency-browser-after.json`.


### Controlling browser run variance

The first restart-based comparison still showed variable CPU, render and echo
costs. To distinguish an optimization effect from those shifts, the notebook now
also offers an opt-in **Measure Panel comparison** control. It runs the upstream
source comparison for each benchmark edit in the same mounted viewer, then
restores our override in `finally`. It never changes Panel globally. The normal
**Run measured edits** uses the optimized path. `panel_edit` and `edit` share the
same request, acknowledgement, Plotly-promise and frame protocol; the final
comparison uses 30 samples after two warmups per batch. The benchmark reports
both operations instead of discarding an unfavorable restart-based observation.
Tests cover restoration with/without an existing instance override, including
callback failure, and both possible ack/render completion orderings.

### Measured publication and browser results

The Windows focused rerun uses the same seeded 1,000/10,000-node, 2D/3D,
eight-style sparse cases as the previous optimization: 11 warm samples per
stage in fresh case processes. It disables the long memory pass; the notebook
still checks two repeated lifetimes, and the ownership regression suite runs.
Counter collection is enabled in both runs. The CPU functions are unchanged by
the subsequent opt-in same-view comparison addition.

| Nodes | Dimension | Source events per edit before/after | Numeric column bytes per edit before/after | GUI Python p50 before/after ms | GUI Python p95 before/after ms |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1,000 | 2D | 16/0 | 96,000/0 | 23.1/34.2 | 27.0/46.7 |
| 1,000 | 3D | 24/0 | 144,000/0 | 27.2/47.5 | 31.2/79.1 |
| 10,000 | 2D | 16/0 | 960,000/0 | 78.7/76.7 | 112.6/136.7 |
| 10,000 | 3D | 24/0 | 1,440,000/0 | 82.1/78.9 | 110.9/95.0 |

All four optimized cases pass the zero-source-change gate and preserve matching
graph/position hashes. Python timing is mixed, especially at 1,000 nodes, so this
change should not be presented as a general Python CPU speedup. It removes an
observable wire/source publication defect. The strongest 10,000-node 3D CPU p95
observation is 110.9 to 95.0 ms; other tails are not consistently better.

The first 12-sample restart-based browser run is retained:

| Dimension | RTT p50 before/after ms | RTT p95 before/after ms |
| --- | ---: | ---: |
| 2D | 159.8/202.4 | 209.0/220.7 |
| 3D | 167.0/144.0 | 187.5/184.8 |

The final 30-sample same-view comparison used the shown Chrome/WSL2 notebook,
1,000 nodes/2,000 edges/eight styles, 1280x720 viewport and approximately 1.0
reported pixel ratio. Versions/hardware match the earlier reports. Panel
comparison ran first, optimized edits second, followed by echo, in each dimension.
Two warmups are excluded from each batch. This controls restart/view differences
but is not a randomized or multi-machine experiment.

| Dimension | RTT p50 Panel/optimized ms | RTT p95 Panel/optimized ms | Python p50 Panel/optimized ms | Plot promise p50 Panel/optimized ms |
| --- | ---: | ---: | ---: | ---: |
| 2D | 208.1/184.8 | 246.0/199.4 | 38.8/26.8 | 70.0/67.8 |
| 3D | 164.1/148.0 | 199.9/188.9 | 47.4/42.4 | 18.7/20.2 |

That comparison shows a 19% 2D and 6% 3D p95 reduction, with a 10% 3D median
reduction. The effect is useful but modest in 3D; neither dimension reaches the
provisional 100 ms p95 target. Echo and frame costs still vary, and independent
percentiles must not be subtracted as if they were additive stage costs.

| Dimension | Optimized ack elapsed p50 ms | Render start p50 ms | Render completion p50 ms | Post-ack/render wait p50 ms | Echo p50/p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2D | 171.8 | 92.9 | 160.8 | 13.5 | 51.2/68.8 |
| 3D | 128.5 | 105.6 | 125.6 | 17.0 | 50.2/71.3 |

The remaining 3D latency is concentrated before rendering/ack completion; the
Plotly promise itself is a smaller component. Next work should profile kernel
callback/comm scheduling and narrower style publication before replacing the
renderer or changing displayed graph semantics. Same-view raw reports are saved
locally as `latency-browser-paired.json`, including all three operations.

All edit batches produced one Plotly call per sample; echoes produced none.
Exports confirm Python closure and client hook removal. Manual 3D rotation
survived node palette changes, and explicit camera reset still worked. A late
notification-resource error (`Notyf` undefined) was observed during notebook
inspection. The notebook now requests notifications with Plotly in its initial
extension call; a fresh execution passed the structural budgets with no new
console errors. The viewport override was reset after sampling.

### Publication optimization validation

All 627 Python tests pass on Windows and Linux, including source-transfer
integration, changed geometry/gap masks, dtype/shape/column removal and temporary
comparison-method restoration. The NaN-transfer and dtype regression cases failed
before the fix. All 25 JavaScript tests pass, including ack-before/after-render
profiling and the same-view comparison protocol. All nine notebooks execute on
both platforms; the sdist/wheel build succeeds and source outputs remain cleared.
Existing Panel widget and Windows event-loop deprecation warnings remain
compatibility work. Live browser checks
cover 2D/3D batches, rotation, recoloring, explicit reset, closure and hook cleanup.

## Guarded palette callback optimization

The next profile starts from `8c0beca`. In a mounted 1,000-node 3D numeric-palette
edit, cProfile attributed about 52 ms of a 108 ms profiled callback to node trace
construction/reinsertion and another 22 ms to requested camera assignment.
Publication was about 24 ms. Profiling inflates elapsed time, but this supported
a smaller callback change before introducing a second transport protocol.

A palette-only GUI request can now validate the existing native numeric marker
and replace only its colorscale. It keeps node/edge trace objects, coordinates,
raw values and selection IDs. The gate requires visible unlabelled nodes, default
text, uniform scalar size, matching geometry, identities, values, domain and
marker styles. Labels, custom text, nonuniform sizes, other pending changes or
unsupported state use the existing generic update. Transactions merge the new
request with other layer work and still publish once. Direct renderer `update()`
retains its behavior. Identical requested cameras skip Plotly layout validation;
changed cameras still apply normally. Publication also assigns the final GUI
scene revision directly when it changes, avoiding a transient revision toggle
and redundant Plotly layout validation.

This narrows renderer mutation, not the wire format: the existing complete pane
publication and camera adapter remain in use. No new retained cache, subscriptions
or frontend update protocol is added. Further wire-level restyle work requires its
own evidence and model/snapshot consistency tests.

The opt-in probe now times inclusive Python renderer, camera and publication
phases during the callback, then restores its temporary wrappers even on error.
Publication includes synchronous model patch/push work, not delivery latency.
The acknowledgement sends total/phase timings together. Browser-clock RTT and
render/frame gates remain unchanged, but absolute probe results should not be
compared blindly with earlier two-message acknowledgements. **Measure full node
rebuild** provides a same-view `rebuild_edit` reference with the palette fast path
disabled, preserving NaN-aware source comparison and identical-camera skipping.
Use it before **Run measured edits** to isolate palette trace reuse. The earlier
**Measure Panel comparison** remains a separate source-equality experiment.


The first same-view callback run is retained as `callback-browser-first.json`:
2D RTT p95 was 219.5/203.1 ms (full rebuild/guarded) and 3D was 162.2/171.5 ms.
Renderer time fell, but the 3D roundtrip was not improved. Phase inspection then
identified two layout-validation calls per publication that temporarily replaced
the final GUI revision with `gv-camera` and immediately restored it. The final
implementation removes that transient work, with a regression that fails on
the two redundant `update_layout` calls. Final results below are a separate run;
the first observation is not discarded.

### Focused callback results

The Windows CLI rerun uses 1,000 nodes, 2,000 edges and eight numeric styles in
each dimension, with 11 warm samples and no long memory pass. Graph/position
hashes match the `8c0beca` baseline, all structural checks pass, and palette edits
still produce zero numeric source changes. The node renderer-only benchmark
retains its generic `update()` path; the GUI control timing exercises the new gate.

| Dimension | GUI Python p50 before/after ms | GUI Python p95 before/after ms |
| --- | ---: | ---: |
| 2D | 32.8/19.5 | 41.3/26.6 |
| 3D | 40.3/19.5 | 47.9/25.4 |

The final browser run uses the same shown Chrome/WSL2 notebook environment,
1280x720 viewport and approximately 1.0 reported pixel ratio. Each batch has
30 measured samples after two warmups: full-node-rebuild reference first, guarded
edits second, then echo, in each dimension. Both paths use the final camera and
revision behavior, NaN-aware source equality, phase timers and atomic ack. It
isolates node trace reuse but does not independently measure the revision change.

| Dimension | RTT p50 rebuild/guarded ms | RTT p95 rebuild/guarded ms | Python p50 rebuild/guarded ms |
| --- | ---: | ---: | ---: |
| 2D | 187.7/180.9 | 217.0/203.6 | 29.5/20.9 |
| 3D | 145.6/116.8 | 161.9/160.0 | 46.2/20.8 |

The 3D median improves about 20%, but its p95 changes by only about 1%. The 2D
p95 improves about 6%. These are short sequential workstation observations, not
randomized multi-machine evidence. The 100 ms p95 target remains unmet. The
earlier mixed browser result above remains part of the evidence.

| Dimension | Renderer p50 rebuild/guarded ms | Camera p50 rebuild/guarded ms | Publication p50 rebuild/guarded ms | Guarded render-start p50 ms | Echo p50/p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2D | 21.79/6.87 | 0.00/0.00 | 6.80/11.35 | 85.8 | 51.7/76.9 |
| 3D | 38.18/6.38 | 0.06/0.08 | 7.56/10.85 | 81.8 | 51.3/84.0 |

The profile confirms a renderer-work reduction; it does not establish a general
comm-delivery speedup. Publication, kernel/browser scheduling and frontend paint
opportunities remain material, especially in the tail. A future narrow wire
restyle path must keep Bokeh snapshots, source arrays, exports and browser state
consistent across fallback updates; it is deliberately not introduced here.

The notebook passed its array/publication budgets and two-cycle weak-reference
cleanup check. After sampling, live checks rotated the 3D camera, changed the
palette without resetting it, exercised a generic node-size edit, changed the
palette again and explicitly reset the camera. Both measured viewers closed and
detached their hooks; the browser console reported no errors. The viewport was
reset afterward. Raw CLI and final browser reports remain under ignored build
output as `callback-before.json`, `callback-after.json` and
`callback-browser-final.json`.

### Callback optimization validation

All 644 Python tests pass on Windows/Linux. New regressions cover unchanged trace
identity, camera/revision no-ops, ten pending-state fallback cases, transactions,
and restoration of phase/reference wrappers on failure. The trace/camera tests
and redundant-revision regression failed before their respective changes. All
26 JavaScript tests pass, including the full-rebuild protocol and phase payload.
All nine notebooks execute on both platforms and the sdist/wheel build succeeds.
Source notebooks remain cleared. Existing Panel widget and Windows event-loop
deprecation warnings remain compatibility work.


## Review step 9: one presentation pass per full GUI build (2026-12-16)

Full GUI builds previously prepared edge colors and widths in `modify_pos`, then
prepared them again in `create_figure`. Renderer initialization did the same.
The private geometry preparation helper now validates and stages positions,
bounds and edge geometry without resolving presentation. The following build
resolves the effective widths once. Standalone `modify_pos` deliberately retains
its single edge-style pass and atomic rollback. No public prepare/skip flags,
persistent callable cache, approximate styles or global subscriptions were added.
Signal width overrides bypass the base width callable; removing the override
resolves the current base source once. Failed rendering retains committed geometry
and figure state; retry evaluates a fresh presentation snapshot.

### Reproduce the affected Python workload

```text
python scripts/benchmark_viewer_rebuild.py --nodes 1000 --dimensions 2 3 --callback-work 0 32 --repetitions 7 --revision <commit> --output build/benchmarks/rebuild.json
```

This opt-in benchmark excludes imports, graph/layout generation and initial GUI
construction. It times `gui.update(rebuild=True)` with a linked Bokeh document,
records every width callback and pane publication, and closes each viewer.
Each case has one first rebuild reported separately, then seven warm samples.
Cases run sequentially in one process, with identical ordering before/after;
this focused script does not use the core CLI's fresh-process isolation.
Run without concurrent heavy work or memory tracing. The default workload is
seed-42 `gnm_random_graph`: 1,000 nodes, 2,000 edges, eight exact width styles,
numeric node/edge colors, fixed random positions, no arrows/labels or GUI signal.
The zero-work callback computes a deterministic endpoint-based width; work 32
adds 32 integer recurrence steps per call, a synthetic CPU sensitivity check.
It is not a representative application workload or a GPU measurement.

Matched Windows ARM64 runs used Python 3.14.2, NumPy 2.5.5, NetworkX 3.7,
Plotly 6.9.0, Panel 1.11.2, Param 2.5.0 and Bokeh 3.10.2. The baseline uses
`10f6181` renderer/GUI sources with the new benchmark harness copied in; the
candidate differs in the geometry/presentation split. Reports retain dependency
versions and source/input hashes. Reproduce the baseline in a separate checkout
of that commit, copying only the benchmark function/class and CLI shim from this
revision. Raw observations are `build/benchmarks/step9-before.json` and
`step9-after.json` in the validation workspace, intentionally untracked.

| Dimension | Callback work | Before p50/p95 ms | After p50/p95 ms | Width calls per rebuild |
| --- | ---: | ---: | ---: | ---: |
| 2D | 0 | 136.96 / 193.00 | 129.48 / 142.77 | 4,000 → 2,000 |
| 2D | 32 | 162.26 / 175.33 | 138.36 / 186.50 | 4,000 → 2,000 |
| 3D | 0 | 175.17 / 280.97 | 166.78 / 205.87 | 4,000 → 2,000 |
| 3D | 32 | 181.84 / 196.40 | 180.30 / 239.86 | 4,000 → 2,000 |

Every first/warm rebuild has one publication in both runs and identical exact
layer counts and input hashes. Width callback work is halved. Observed medians
improve 5.5%/14.7% in 2D and 4.8%/0.8% in 3D. Seven samples provide limited tail
precision: both 32-work p95 values worsen. These results establish redundant work
removal, not a universal latency improvement or a <100 ms p95 result. Most full
construction cost remains outside this callback; further profiling belongs to
step 12. No retained-memory improvement is claimed.

### Notebook and browser checks

[The full-rebuild notebook](../notebooks/viewer_review_step9_rebuild.ipynb)
checks exact prepared/rendered widths in both dimensions, signal override/base
restoration and callback counts. Its 24-edge examples show 24 calls for base
widths and zero base calls during effective signal overrides. Both controls and
2D → 3D → 2D recovery were exercised live. Fresh kernel execution passes on
Windows and Linux. Explicit notification resources and re-executing the live
outputs resolved an initial notebook frontend `Notyf is not defined` error;
static initial output was not treated as proof of working controls.

The existing performance notebook was restarted against the candidate and run
with the browser visible, no concurrent heavy checks, 1,000 nodes/2,000 edges,
eight styles and 30 samples after two excluded warmups per operation. These
palette/full-node-reference operations check existing frontend behavior; neither
is a complete GUI geometry rebuild, so they are not before/after evidence for
this optimization. Inclusive round-trip p50/p95 values were:

| Dimension | Full node reference ms | Guarded palette ms | Panel comparison ms | Echo ms |
| --- | ---: | ---: | ---: | ---: |
| 2D | 188.70 / 208.76 | 180.95 / 210.50 | 199.65 / 249.37 | 51.95 / 67.37 |
| 3D | 173.65 / 204.91 | 166.00 / 194.87 | 182.90 / 220.73 | 50.75 / 68.24 |

Chrome 159, Windows ARM64, Adreno X1-85 WebGL via ANGLE; browser Plotly 3.1.0.
Both measured viewers closed with `instrumentation_attached=false` and
`python_closed=true`; the saved export is `build/benchmarks/step9-browser.json`.
This confirms functioning updates/acknowledgements and cleanup, while the
end-to-end p95 target remains unmet on these workloads.


## Review step 12: atomic layout cost and extended memory accounting (2026-12-16)

### Profile and implementation

Baseline `4eeb5b7` includes the correctness, accessibility and lifecycle changes.
A cProfile run of ten linked 3D GUI palette edits attributed 1.61 of 1.94 profiled
seconds to `FigureEdits.commit`. Rebuilding and assigning the full Plotly layout
revalidated its template twice per commit despite an unchanged camera patch.
The final equivalent profile records 0.44 of 0.77 seconds in commitment,
with about 0.85 million total calls versus 1.97 million before. These are
profiler-attributed costs, not uninstrumented latency measurements.
Full rebuilds separately remain dominated by geometry, exact edge CSS/style
preparation and Plotly construction; this change does not bypass those costs.

Commitment now compares only the supplied layout branches. A matching patch
still constructs a small `go.Layout(patch)` for validation before skipping the
full existing layout/template reconstruction. Integer/float camera normalization
is recognized; booleans cannot masquerade as real coordinates. Once any patch
changes state, a complete candidate layout validates all following patches in
order, including later restoration of the original value and explicit `None`
clearing. Annotations retain the complete validation path. Trace/array, palette,
linked-pane notification, camera and export ownership remain unchanged.

The first identity gate was too strict about integer/float coordinate types:
its GUI timings showed no improvement. That run remains in
`step12-after.json`; it was corrected rather than reported as a successful
optimization. Tests now exercise the real GUI normalization as well as direct
renderer updates. No approximation, palette cache expansion, new render watcher,
wire-only restyle path or public performance switch was added.

### Matched Python workload

```text
python scripts/benchmark_viewer.py --nodes 1000 --dimensions 2 3 --styles 8 --repetitions 21 --memory-cycles 0 --revision <commit> --output build/benchmarks/core.json
```

Windows ARM64, Python 3.14.2, Plotly 6.9.0, Panel 1.11.2, Param 2.5.0,
Bokeh 3.10.2, NumPy 2.5.5 and NetworkX 3.7. Each dimension runs in a fresh
process, with imports and graph/layout generation excluded. One first call is
separate from 21 warm samples; no tracing or concurrent heavy checks run during
timing. Seed-42 inputs are 1,000 nodes, 2,000 edges and eight exact styles, numeric
colors, random positions, no arrows/labels. Input hashes match before/after;
all structural/source-publication checks pass. No unchanged numeric buffers are
published on palette edits. Raw reports are `step12-before.json` and
`step12-after-final.json` under ignored `build/benchmarks/`.

| Dimension | GUI palette Python p50/p95 before ms | After ms | Renderer signal p50/p95 before ms | After ms |
| --- | ---: | ---: | ---: | ---: |
| 2D | 25.78 / 30.49 | 16.21 / 18.28 | 35.90 / 45.31 | 21.25 / 24.88 |
| 3D | 51.63 / 61.23 | 18.92 / 32.12 | 68.31 / 100.98 | 44.60 / 50.73 |

These sequential workstation observations have limited tail precision. The
ordinary 2D GUI palette path has no scene-camera patch, so its faster observation
is a control showing run-to-run variation, not evidence that the scene change
caused a 2D GUI speedup. The structural reduction and independent allocation
probe support the 3D optimization; these rows do not establish universal
percentage improvements or transport/GPU speedups.

### Actual Jupyter and hardware browser observations

The existing performance notebook was restarted against each implementation in
the project Linux kernel, using the same visible Chrome 159 tab, 668 x 648 CSS
viewport, reported pixel ratio 1.68 and Adreno X1-85 via ANGLE/D3D11. Plotly.js
reports 3.1.0. This viewport differs from step 9; do not compare absolute timings
across those sections. Both runs use 30 samples after two excluded warmups per
operation, 2D then 3D, no concurrent heavy work. Each request waits for kernel
acknowledgement, Plotly completion and two animation frames. Echo excludes the
render/frame waits. Source/kernel and browser clocks are not subtracted.

| Dimension | Browser edit RTT p50/p95 before ms | After ms | Python p50 before/after ms | Echo p50/p95 before ms | After ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2D | 187.95 / 217.02 | 174.50 / 195.82 | 22.19 / 21.38 | 50.30 / 58.39 | 58.55 / 76.44 |
| 3D | 162.15 / 194.80 | 146.15 / 237.05 | 54.23 / 38.32 | 47.35 / 64.95 | 53.70 / 66.56 |

The 3D median falls about 10%, while its p95 worsens about 22%. The slower tail
is retained as a result, not omitted. Scheduling, Plotly/GPU work and transport
remain material; the **100 ms p95 target is not met**. Both viewers closed with
`python_closed=true`, browser `closed=true`, and `instrumentation_attached=false`.
Raw results are `step12-browser-before.json` and `step12-browser-after.json`.

### Allocation and lifecycle memory domains

`update_memory_probe` excludes graph/GUI creation, links a Bokeh document,
warms three edits, then traces 30 palette edits. It reports end-of-batch bytes
before GC, retained traced bytes after GC, peak traced bytes and process RSS.
The reference loads only baseline `FigureEdits.commit` from `4eeb5b7`; the same
installed viewer/harness then measures the candidate, restoring the method in
`finally`. This isolates the commitment change, not the entire historical app.
No timings are taken under tracing. Repeat in an isolated process; never install
this temporary reference instrumentation in a live teaching viewer.

| Dimension | Peak traced before/after MiB | Post-GC retained before/after KiB |
| --- | ---: | ---: |
| 2D | 2.15 / 2.15 | 64.24 / 64.14 |
| 3D | 11.50 / 2.51 | 175.55 / 67.50 |

The 3D peak drops about 78%; geometry remains shared and nine exact traces remain.
This is reduced transient allocation, not proof of an owned-object leak in the
baseline. Its larger pre-GC end value includes uncollected temporary layout
cycles. Raw post-GC results are `step12-update-memory.json`; the earlier probe
without final GC is retained in `step12-memory.json` for provenance.

The expanded `memory_probe` uses two excluded warm cycles, then **20 cycles per
dimension**, each mounting a fresh 100-node/200-edge/eight-style GUI, applying
32 palette edits, size edits every fourth step and full rebuilds every eighth
step, then closing and collecting. It records allocation deltas, per-cycle RSS,
all tracked owned weak references and before/after ownership counts. The
harness explicitly detaches its Document root: a viewer must preserve a caller's
shared document. Six root/stylesheet models remain while that root is deliberately
attached; zero remain after the harness removes it.

Both dimensions keep nine traces, 194 live models, 495 Param watcher handles,
two session callbacks, zero category-history entries and zero pending render work
across every cycle. After close, children, owned session callbacks and initializer
registries are empty; all tracked viewers, renderers, panes, geometry, figures,
traces, widgets, roots and initializers collect. Palette-cache cardinality stays
at two, within its existing 64-entry bound.

| Dimension | Traced retained first/last cycle KiB | Native RSS before/after MiB |
| --- | ---: | ---: |
| 2D | 21.32 / 242.49 | 224.29 / 232.10 |
| 3D | 67.24 / 339.86 | 224.72 / 237.21 |

Retained totals include accumulating report rows and framework caches; bytes do
not reach zero even when every tracked owned object is gone. RSS includes native
allocators, loaded libraries and allocator residency. It grows in this run and
is not presented as an OS-memory-release improvement or proof of a universal
plateau. Twenty cycles establish observed ownership budgets, not unlimited-run
or every-environment guarantees. Raw vectors and allocation sites are retained
under ignored `build/benchmarks/step12-memory.json`.

### Separate Chromium driver

Install the optional browser tooling as described in
[browser coverage](viewer-browser-accessibility.md), then run from the root:

```text
python scripts/benchmark_viewer_browser.py --nodes 1000 --styles 8 --samples 30 --memory-cycles 10 --revision <commit> --output build/benchmarks/browser-memory.json
```

The driver starts an independent loopback Panel server, records seeded 2D/3D
edit/echo timings, then runs a separate memory pass in the same Chromium page and
context. Each dimension excludes two warm cycles and records ten measured
mount/edit/close cycles. Each cycle navigates a fresh app in that same page;
DOM/heap observations therefore include browser navigation/cache behavior.
Forced renderer GC occurs only in that memory pass.
CDP `Runtime.getHeapUsage` and `Memory.getDOMCounters` expose renderer JS heap,
backing storage when supported, documents, nodes and listeners; Linux additionally
records server-process RSS. The driver requires actual browser close state,
detached hooks and no visible canvases. It closes the browser and server on
failure. A required browser regression executes a small real version of this
protocol; normal Python/course tests require no browser download.

This driver uses 1280 x 900 Chromium with SwiftShader, so its latency observations
are separate from the hardware notebook comparison above. **GPU allocation bytes
and native renderer RSS are unavailable** and explicitly recorded as null.
Removing canvases and releasing hooks do not prove GPU-driver memory release.
A dedicated native/GPU profiler on supported hardware remains a release-audit
limitation, not a zero-byte measurement.

The current Linux ARM64 image's Chromium 160.0.8195.19 / SwiftShader run reports
edit RTT p50/p95 of 123.15/195.66 ms in 2D and 164.95/224.77 ms in 3D; echo is
48.20/53.56 and 45.00/56.21 ms respectively. These 30-sample observations still
miss the 100 ms p95 target and are not compared as hardware before/after results.

| Dimension | Post-close forced-GC JS heap first/last MiB | Post-close DOM nodes range | Listener range | Server RSS first/last MiB |
| --- | ---: | ---: | ---: | ---: |
| 2D | 20.78 / 20.83 | 878–1,088 | 204–266 | 225.62 / 232.87 |
| 3D | 21.05 / 21.03 | 878 | 204 | 234.24 / 239.12 |

All 20 measured closes report detached instrumentation and zero visible canvases;
CDP documents remain four. 2D's extra DOM/listener observations are transient,
not monotonic growth; the last cycle returns to 878/204. The single server is
shared across dimensions, so its RSS includes earlier sessions/framework caches.
Browser backing storage remains approximately 12.56 MiB in 2D and 19.22 MiB in
3D after close; this is global renderer storage, not a viewer-specific GPU byte
measurement. No browser script errors occur. Raw data and the server log are
`build/benchmarks/step12-chromium.json` and its `.server.log` sibling.

### Regression and verification evidence

Six direct renderer cases cover layout/template identity, unknown/invalid numeric
patches, ordered restoration and explicit clearing; two further cases compare
full-reference and optimized figure JSON and linked-pane snapshots. Six benchmark
cases cover normalized GUI camera no-ops, mounted edit/close ownership and the
separate update-allocation probe. The two original layout-identity cases fail
against the old commit path. The new browser case executes the actual driver
and checks both dimensions' heap/DOM observations, canvas removal and hook
cleanup. It runs in both required UI jobs, not as a timing assertion.

Both pinned endpoints pass **1,323 Python tests**, **41 browser cases** (including
all axe scans), all **28 source-notebook executions**, fresh source/wheel builds
and isolated core-only import/model/settings/cleanup smoke. All **33 shipped
JavaScript tests** pass. The updated performance notebook retains cleared source
outputs and checks mounted ownership/RSS alongside existing array/publication
budgets. The live hardware notebook exercises actual palette updates, echoes,
close and export. The final source also executes in the running course's project
kernel. Existing dependency/kernel warnings remain visible; no thresholds or
skips were changed to obtain these results.

### Supported performance envelope and remaining limits

The exact-style 1,000-node/2,000-edge workload is functionally supported, with an
explicit interactive-latency exception to the 100 ms p95 target on these systems.
No node-count cutoff or hidden decimation is imposed: larger graphs, labels,
arrows, many exact edge styles and complete geometry rebuilds can cost more.
Dense/stride approximations remain explicit opt-ins. Use small teaching graphs
when low latency matters and measure the actual target browser/hardware before
making a classroom responsiveness guarantee. Styling, exports, raw numeric data,
camera and fallback rebuild behavior remain exact.

The overall recorded rating remains 3/5 pending hosted gates and step 13's release
review. This step reduces a measured CPU/allocation cost and extends ownership
and memory-domain evidence; it does not claim that all performance, native or
GPU memory targets have been achieved.


Implementation commit `cbb7ffd` was pushed. GitLab accepted its configuration
(`yaml_errors=null`) and expanded all five required jobs in
[pipeline 3209802041](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209802041).
All five failed before a runner started with `ci_quota_exceeded`; no hosted tests,
benchmarks or artifacts were produced. Local results above remain the evidence.
Restore quota or an eligible runner, then retry; no skips, allowed failures or
pipeline suppression were added to hide the external gate.


## R41 matched follow-up

The [R41 profile and paired results](viewer-r41-performance.md) records fresh
notebook/kernel and native Edge/Adreno comparisons on both pinned stacks. It
reduces measured layout/property and widget-projection costs with exact fallback
and observer semantics preserved. 3D kernel medians improve in the measured
pairs; native browser results remain mixed and the 100 ms p95 goal is unmet.
The report retains slower 2D outcomes, source fingerprints, methodology and
remaining limits; do not compare unrelated historical setups as speedups.


## R95: bounded camera snapshots (2026-12-19)

Viewer-owned scalar camera snapshots now explicitly opt into pending-segment
coalescing. Generic relayout commands remain ordered. The shipped structural
regressions submit 100 snapshots behind one blocked render: retained result
promise identities fall from 100 to one, and one final relayout replaces 100.
This is a bounded pending-work/payload result, not a measured byte-memory result;
total input processing/allocation still scales with submissions. Mixed native
renders, viewport work and generic annotation commands remain ordering barriers.

A matched local browser experiment uses five sequential before/after pairs per
stack/engine, fresh contexts, a three-node real 3D GUI and actual camera-widget
edits at the native 0.1 step. The native Plotly.react completes rendering but its
promise is held. Ten paced widget edits arrive before release; timing begins at
release and ends when the native work chain settles. Both policies finish at
radius 3.9 with revision gui-camera-10. The pre-R95 viewport asset from cb49d48
(identical to e6dba45) and the changed asset run on the same Python/dependency
endpoint; this isolates the frontend queue policy. Bokeh is 3.10.2 on both stacks.
No concurrent validation/benchmark workload was run. All 40 samples report ten
before / one after relayout and correct final state; owned servers acknowledge
shutdown with zero connections.

| Stack / engine | Before drain median ms | After drain median ms | Median reduction |
| --- | --- | --- | --- |
| minimum / chromium | 40.90 | 7.20 | 82.4% |
| minimum / webkit | 53.00 | 9.00 | 83.0% |
| current / chromium | 31.20 | 5.90 | 81.1% |
| current / webkit | 39.00 | 9.00 | 76.9% |

These five-pair workstation observations use software-backed local rendering.
They are not a randomized/hardware study, full input-to-paint RTT, a p95 result,
or evidence that the existing 100 ms p95 release target is met. The submitted
burst is intentionally stalled; ordinary already-active camera work can finish.
Generic-command producers and streams separated by semantic barriers remain
ordered and are not promised a globally bounded queue.

Reproduction and raw samples: build/quality/benchmark_r95_burst.py, its isolated
r95-native-burst app/server fixture, r95-baseline-viewport.js and
r95-burst-{minimum,current}-{chromium,webkit}.log. The committed regression
source in viewport.test.cjs and test_controls.py provides portable structural /
real-GUI coverage; the timing helper and raw reports are retained local artifacts.


## Matched serialization preparation (R155)

The committed installed-package harness replaces the ignored R150 comparison
script. From the checkout run:

```text
python scripts/benchmark_serialization.py --revision YOUR_COMMIT --output build/benchmarks/serialization.json
```

A wheel-only installation can use `python -m alg_graphs.serialization_benchmark`
with the same options. Defaults are 1,000 nodes, 2,000 edges, dimensions 2/3,
graph/layout seeds 19/23, ten warmups, 101 alternating paired repetitions and five
separate peak traced-allocation samples. Run while other heavy work is idle.
The report includes raw samples, medians, versions, platform, source label and
harness hash. There is no machine-time or byte threshold in CI.

The historical recursion is an ordinary function confined to the benchmark,
not a registered Pane subclass or a production fallback. Both paths use the same
figure and supported nested array extraction; their wire payloads, original source
buffers and unchanged figure export are checked before and after timing. Layout
copying remains in both paths. The benchmark closes its viewer on failure, stops
only its own tracer, and rejects an already-active caller tracemalloc session.
This measures wrapper preparation and extraction, excluding Bokeh publication,
transport, end-to-end rendering and retained browser/GPU memory. Fresh pinned
results and remaining limits are in [R152–R155 verification](viewer-r152-r155-results.md).


R159 inventories every committed trace array path independently before either
extractor runs. Each path is checked for complete trace/column keys, one exact
buffer, original shape and dtype. Repeated buffers retain distinct paths and
ambiguous wire keys are rejected. Validation runs outside timings and traced
samples. Additive report fields source_columns_complete and
expected_source_columns describe that preflight/postflight gate; they do not
extend the measurement to transport or rendering. See the latest
[R156–R159 results](viewer-r156-r159-results.md) for matched samples and limits.
