# Milestone 3b: batched signal traces

The active renderer builds one `Signal Node markers` trace in explicit node order,
with per-point colors/sizes, raw signed hover values and ordered integer customdata.
Numeric markers use the shared scale directly. Disconnected stems are grouped by
exact `(CSS color, width)` styles into `Signal Edge batch <number>` traces. Each
segment has two endpoints and a missing-coordinate separator. Stem customdata
repeats its node index at the two endpoints, then uses a missing separator.
Trace names still begin with the existing signal-layer prefixes, so removal and
registry classification remain compatible. Consumers must read per-point arrays
instead of assuming one trace per node. A later layer-identity contract will
replace name-prefix ownership. The separate GUI `graph_signal` helper is unchanged.

For a signal `s`, signed displacement is `H*s/max(abs(s))`. Variable marker sizes
and stem widths use the absolute normalized magnitude; negative signals formerly
produced invalid negative dimensions. An all-zero field uses denominator 1.
Zero-width stems are retained, and zero endpoint scale suppresses endpoint traces.
Input vectors must be finite and real; invalid shape/nonfinite/complex data raises
before replacing the existing signal data or display. Existing warnings for wrong
length/missing dictionary nodes/unsupported input containers remain available.
Empty and singleton signals are supported, including explicit empty graph positions.

With uniform styles, n endpoints and n stems now require two traces instead of
2n. Exact heterogeneous stems can still require n line traces; no quantization,
approximation or data sampling is introduced. Numeric stems retain a colorbar when
endpoints are hidden. Dense-mode suppression clears its trace cache so signals
return when re-enabled. Locked 3D ranges include signed stem endpoints.

`set_signal()` now requests the signal layer through `update()` so multiple calls
inside a transaction build once at the outer exit. Setting data before figure
construction retains the previous lazy behavior; the normal explicit signal
update is still needed after constructing the figure. Graph nodes/edges and camera
are preserved by signal-only edits. This does not consolidate all GUI callbacks
or establish browser transport, latency or memory guarantees.

Verification notebook: [batched signed signals](../notebooks/viewer_step3_signals.ipynb).
Tests check signed 2D/3D geometry, nonnegative dimensions, exact per-node styles,
1000-node uniform trace count, raw values/identities, invalid inputs, empty and
singleton graphs, transaction coalescing, repeated hide/show, dense-mode cache
recovery, hidden-endpoint colorbars and locked 3D bounds.


## Verification and browser limitation

All **521** library/course tests pass on Windows ARM64 and Linux, including 14
new signal cases. Against the preceding committed renderer, 13 of these cases
fail and the singleton case already passes. All five notebooks and the template pass structural checks;
the five notebooks execute on both platforms. Existing Panel deprecation warnings
remain. Python tests preserve the figure's camera state during signal-only edits.

The live Jupyter check verified signed 2D/3D displays, the numeric scale, reversal,
endpoint suppression, and signal hide/show. It also exposed a release blocker:
a dragged 3D view resets during signal refresh. In this environment the pane's
`relayout_data` remains `None` after a drag, so Python lacks the live camera.
A proposed Python handoff did not fix the visible behavior and was removed.
Do not treat passing camera-state unit tests as browser camera preservation.
Camera-event synchronization and GUI publication ownership are the next priority.

## Measured construction probe

Run `python scripts/benchmark_signals.py --output build/signals-benchmark.json`.
Fixed 2D path positions and uniform styles, three repetitions after warmup:

| Nodes | Representation | Traces | Median build ms | JSON ms | JSON bytes |
| ---: | --- | ---: | ---: | ---: | ---: |
| 100 | Per-node reference | 200 | 62.369 | 10.712 | 43,494 |
| 100 | Exact batches | 2 | 5.443 | 2.330 | 17,929 |
| 1,000 | Per-node reference | 2,000 | 610.626 | 74.372 | 380,994 |
| 1,000 | Exact batches | 2 | 51.173 | 6.634 | 121,246 |

Windows ARM64/Python 3.14.2, NumPy 2.5.5, Plotly 6.9.0, Panel 1.11.2, Param 2.5.0.
The reference omits endpoint/stem identity customdata. These timings measure Python
construction and JSON, excluding layout, Panel transport, browser rendering and
memory retention. Heterogeneous exact styles can erase the stem trace-count gain.
