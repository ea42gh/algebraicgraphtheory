# Current setup validation

Development now uses an isolated checkout of remote `current` at `47a006f`, with
root packaging/course scaffolding retained from the earlier snapshot. Library and
GUI source is the newer implementation; no older renderer or state-machine files
were substituted.

On Windows ARM64/Python 3.14.2, editable root installation with development and
notebook extras succeeded. The pre-change library/course baseline was 448 passing
tests. After guarded palette callbacks, all 644 library/course tests pass on Windows
and Linux, and all nine course notebooks execute successfully on both platforms,
including the performance harness.
Live Jupyter browser checks exercised numeric scales, GUI palette controls and
foreground 2D/3D benchmark edits, echoes and disposal.
See [milestone 2 evidence](viewer-milestone2.md) for verification details
and the [quality roadmap](viewer-quality-roadmap.md) for remaining release gates.

New course notebooks use installed imports, generated data, explicit node order,
fixed or seeded positions, cleared source outputs, and Python kernel metadata.
The notebook runner executes copies under ignored `build/executed/`. Legacy
mixed-language notebooks remain outside that runner.

The nbconvert 7.16 constraint retains the recorded Windows ARM64 build workaround.
The Windows selector-loop compatibility policy emits Python 3.14 deprecation
notices; revisit it before Python 3.16. Existing GUI widgets also emit Panel
deprecation warnings for `name`/`button_type`; these are tracked compatibility work.

Local checks do not establish remote CI success or compatibility with every
version permitted by dependency ranges. Interactive verification requires a live
kernel/server and is reported separately from headless notebook execution.

The signal notebook camera reset is fixed, including first drag and deliberate
reset. See [camera refresh verification](viewer-camera-refresh.md). The shipped
JavaScript adapter has 18 passing Node regression tests; the benchmark protocol
adds eight more, for 26 passing JavaScript tests.

The [GUI ownership notebook](../notebooks/viewer_step4_gui_updates.ipynb) verifies
counted publications, signal/settings routes and live camera-preserving controls.

The [layer/subscription notebook](../notebooks/viewer_step5_layers_subscriptions.ipynb)
checks renamed layers, colliding overlays, reconnects and signed bars. See the
[ownership contract and browser evidence](viewer-layers-subscriptions.md).

The [lifecycle notebook](../notebooks/viewer_step6_lifecycle.ipynb) verifies
terminal `close()`, shared-parent isolation and collection with retained caller
objects. See the [API/cleanup contract](viewer-lifecycle.md).

The [performance notebook](../notebooks/viewer_step7_performance.ipynb) and
[benchmark report](viewer-performance.md) cover seeded stage timings, foreground
browser p50/p95 and repeated mounted close cycles. The 24-workload Windows/Linux
matrix had zero surviving tracked objects across 96 measured close cycles.
Browser edit p95 was 270 ms (2D) and 242 ms (3D), above the provisional 100 ms
target. These measurements do not establish native/GPU memory bounds or a universal
supported workload. Raw generated reports remain under ignored build output.

The first [benchmark-driven update optimization](viewer-performance.md#update-optimization-array-payloads)
removes repeated Plotly list validation using NumPy payloads. Six regression cases
cover ordered node identity and mounted edge buffers for exact curves/loops in
2D/3D. At 10,000 nodes, edge-update p95 improves 54%/59%, with lower traced peak
allocation. Fresh browser node-edit p95 is 250 ms/231 ms; the 3D p95 comparison is
mixed and the 100 ms target remains open. All 610 Python tests pass on Windows and
Linux, all 23 JavaScript tests pass, nine notebooks execute on both platforms,
and the sdist/wheel build succeeds. Source notebook outputs remain cleared.

The [browser latency optimization](viewer-performance.md#browser-latency-optimization-unchanged-nan-buffers)
keeps unchanged NaN-separated edge coordinates out of Bokeh patches. A palette
edit now emits zero coordinate source updates (previously 16 in 2D and 24 in 3D
for eight styles). The 30-sample same-view comparison measured p95 246 to 199 ms
in 2D and 200 to 189 ms in 3D. Restart-based runs and CPU timings were mixed and
remain documented. The 100 ms p95 target is still open. All 627 Python tests pass
on Windows/Linux, 25 JavaScript tests pass, and nine notebooks execute on both.
The performance notebook explicitly initializes its notification assets; fresh
browser execution passed without new console errors after that correction.

The [guarded palette callback](viewer-performance.md#guarded-palette-callback-optimization)
retains existing numeric node traces and skips identical camera/revision layout
assignments. Generic updates handle unsupported states and combined edits. In the
same-view 3D comparison, median RTT fell 146 to 117 ms and Python callback median
46 to 21 ms; p95 changed only 162 to 160 ms. All 644 Python tests pass on both
platforms, all 26 JavaScript tests pass, and notebook/package checks succeed.
The 100 ms p95 target and narrower wire publication remain open.
