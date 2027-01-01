# Viewer performance and camera results

## Scope and follow-up Actions

The follow-up [41f8376 documentation run](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53163266535) and [340c9eb documentation run](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53162287012) succeeded. The preceding [3e40b27 full qualification](https://github.com/ea42gh/algebraicgraphtheory/actions/runs/53157565727) completed all 15 jobs. Those predecessor results do not qualify the new runtime change.

This implements the [recorded plan](viewer-performance-camera-plan.md): measure first, preserve exact rendering and camera semantics, optimize one measured library cost, and investigate the retained camera timeout within a fixed budget. The new [verification notebook](../notebooks/viewer_performance_camera.ipynb) contains installed-package core benchmarks, explicit ordering, committed-camera/cleanup checks and live 2D/3D probes. Its committed outputs are cleared.

## Method and environments

Run stacks serially without concurrent heavy work. The core baseline is 41f8376: seed 42, simple undirected graph, 100/1,000 nodes, two edges per node, eight numeric styles, random seeded positions, both dimensions. Each case uses a fresh process, one first invocation and 15 warm samples. Before/after graph-position hashes match within each stack. The final source-pinned timing comparison below uses the 1,000-node cases. The separate five-cycle memory pass used the same optimized color implementation before the metadata-only provenance addition and LF normalization; do not combine traced timing with untraced timing.

The browser protocol uses 30 warm samples after two excluded warmups, matching request/acknowledgement, Plotly completion and two animation frames. Its new edge operation changes the real edge palette widget; it does not bypass rendering. Baseline and final runs use the same added edge probe. The node operation remains the unchanged-render comparison. Allocation/forced-GC passes and 15-sample CPU profiles run separately from timing comparisons. Anonymous profile sources are saved after sampling through CDP, without production observer hooks.

| Stack | Python | Panel / Param | Python Plotly | NumPy / SciPy / NetworkX |
| --- | --- | --- | --- | --- |
| Minimum | 3.12.16 | 1.11.0 / 2.1.0 | 5.24.0 | 1.26.0 / 1.12.0 / 3.2 |
| Current | 3.15.3 | 1.12.0 / 2.6.0 | 7.3.0 | 2.5.5 / 1.18.1 / 3.7 |

Both use Bokeh 3.10.2. These are root-project pip environments in the pinned Docker Python images, rather than a base-image scientific stack. The observed browser is Chromium 160 with Panel-bundled Plotly.js 3.1.0, 1× pixel ratio, visible 1280×900 viewport, and ANGLE/SwiftShader software WebGL. Python Plotly's package version is distinct from the JavaScript renderer version. Results do not establish native hardware performance.

## Bounded optimization

The callback profile identifies ordinary public Plotly colorscale validation and pane publication as substantial node-edit costs. Preserve validation and transport behavior. A separately measured avoidable cost is numeric CSS materialization: the old path dispatches three scalar NumPy clipping calls per entity.

Palette sampling now clips and quantizes the RGB array in one batch, retaining the existing interpolation, integer floor adjustment, alpha formatting, order and every palette stop. It changes no node/edge identities, geometry, camera intent, publication ownership or label/arrow policy. No new private Panel/Plotly override or dependency is introduced.

Regression tests compare exact strings against the independent scalar reference for transparent/custom palettes, empty/end/out-of-domain samples, strided arrays and values adjacent to every 8-bit boundary; nonfinite positions still fail. A deterministic dispatch budget prevents the per-entity clipping regression without a machine-time assertion. Real browser coverage checks custom alpha palette reselection and camera retention in both dimensions. The edge probe's unit and JS tests require real control change, one publication, matching acknowledgement, Plotly/frame completion and cleanup. Benchmark receipts now identify the installed color implementation itself.

Before implementation, the clipping budget and both edge-control cases failed (three failures, 11 passing controls). The separate provenance test failed with the missing color-module hash. These failures and subsequent passing checks are retained in the ignored evidence directory.

## Core timing observations

All entries are baseline → final, milliseconds; 15 raw warm samples per cell. These are measurements of this host, not CI timing gates.

| Stack / dimension | CSS p50 | CSS p95 | Complete edge update p50 | Complete edge update p95 |
| --- | --- | --- | --- | --- |
| Minimum / 2D | 8.41 → 0.99 | 9.74 → 2.41 | 37.98 → 22.30 | 40.79 → 24.53 |
| Minimum / 3D | 8.79 → 1.09 | 12.00 → 2.02 | 39.16 → 23.07 | 43.92 → 26.09 |
| Current / 2D | 7.96 → 1.00 | 10.60 → 1.63 | 35.77 → 24.20 | 40.49 → 29.38 |
| Current / 3D | 7.68 → 0.99 | 9.66 → 1.80 | 40.06 → 26.28 | 44.88 → 36.52 |

The final 1,000-node medians reduce CSS materialization by about 87–88% and complete edge updates by about 32–41%. The smaller preliminary 100-node cases also improved; they do not establish a universal graph-size bound. Structural checks retain one node trace, geometry and resolved values, one GUI publication, and no unchanged numeric source updates.

## Browser timing observations

Real edge-palette edits, baseline → final, milliseconds; 30 raw warm samples. The predeclared p95 roundtrip goal remains 100 ms.

| Stack / dimension | Python p50 | Roundtrip p50 | Roundtrip p95 | Goal met? |
| --- | --- | --- | --- | --- |
| Minimum / 2D | 50.94 → 35.67 | 138.30 → 127.40 | 167.69 → 159.34 | No |
| Minimum / 3D | 53.91 → 39.07 | 196.15 → 185.00 | 233.68 → 217.75 | No |
| Current / 2D | 48.92 → 38.95 | 143.90 → 134.70 | 206.22 → 199.15 | No |
| Current / 3D | 54.04 → 41.65 | 203.20 → 183.45 | 233.05 → 206.65 | No |

Final browser Python medians improve by about 20–30%. The final roundtrips are lower, but the preliminary optimized runs showed p95 increases in several cells (including minimum 2D and both 3D cells). This small, non-interleaved experiment does not establish a consistent tail-latency improvement. All final p95 cells still miss 100 ms. Keep that goal open.

The original node-palette baseline p95 was minimum 142.80/184.06 ms and current 157.59/232.71 ms for 2D/3D. Current 3D's frame-gap p95 was 125.83 ms versus a 22.31 ms Plotly completion-window p95. These independent percentiles cannot be added or subtracted as a latency decomposition.

## Live Jupyter notebook measurements

The same cleared notebook was also executed in a real JupyterLab 4.7.0 browser with jupyter-bokeh 4.1.0, using the exact core interpreter for each stack. All four cells executed as 1–4. The temporary copy changes only kernel metadata; its code matches the committed notebook. Each dimension measured 30 warm node edits, 30 warm edge edits and 30 echoes after two excluded warmups per operation. These are final measurements, not a notebook before/after comparison. Notebook 3D starts at radius 4 for camera verification; the standalone server uses its default framing, so do not attribute cross-context differences solely to transport.

| Stack / dimension | Node roundtrip p95 ms | Edge roundtrip p95 ms | Echo p95 ms | 100 ms edit goal met? |
| --- | --- | --- | --- | --- |
| Minimum / 2D | 234.71 | 254.77 | 60.06 | No |
| Minimum / 3D | 233.34 | 246.10 | 59.81 | No |
| Current / 2D | 216.40 | 237.02 | 62.26 | No |
| Current / 3D | 244.95 | 298.92 | 56.73 | No |

Both live notebooks also passed the actual 3D radius 4 → two rapid ArrowRight steps → native radius 4.2 → real edge-palette edit check with a 10-second camera wait and unchanged tolerance. All four notebook GUI closures reported closed/detached instrumentation. There were no page or console errors. This is native comm/display evidence in addition to kernel-only state checks; it is not another heap/GPU memory pass.

Three initial current-stack automation attempts produced no timing samples: two reached no cell execution, and the third executed cells but selected the outer dimension wrapper by a nonexistent ARIA tab role. The corrected probe waits for the exact kernel and notebook command activation, then selects the wrapper's visible label. Those attempts are retained as startup/locator failures, not discarded timing/camera failures or successful qualification. No production script, timeout or provider was patched to obtain notebook measurements. Viewer-owned control tabs continue to use their separately tested semantics; generic outer Panel Tabs semantics are not an accessibility claim from this check.

To reproduce, open the verification notebook on the selected stack, choose that environment's kernel, run all cells, and use the three named probe buttons in each visible dimension. Save the raw JSON before closing the viewer. Keep the notebook visible and heavy work idle, as in the standalone protocol. Generated Jupyter reports and executed copies are stored with the other ignored evidence.

## Browser attribution and memory

Separate 15-sample CPU profiles, with two additional warmups, captured anonymous callback source locations. Across each complete diagnostic recording:

| Stack / dimension | Sampled recording ms | Viewport-helper self samples ms | WebGL readPixels self samples ms |
| --- | --- | --- | --- |
| Minimum / 2D | 2392.8 | 2.4 | 0.0 |
| Minimum / 3D | 2881.9 | 2.4 | 1551.4 |
| Current / 2D | 2282.1 | 3.3 | 0.0 |
| Current / 3D | 3057.6 | 3.4 | 1573.0 |

The wrapper's inclusive stack includes the native renderer it calls; it is not observer overhead. The helper's own sampled instructions are small here. No accessibility callback source appeared among sampled frames: this means no detected contribution at this sampling resolution, not zero calls or a general observer-cost bound. Software WebGL readback is the largest sampled 3D cost. Samples at a native API can include driver/blocking time; they are not a GPU execution-time measurement. It does not by itself establish an upstream defect or a physical-GPU result. Preserve rendering and camera behavior; do not disable readback, interaction or quality merely to improve this benchmark.

Five warmed optimized close cycles per core case retained zero tracked owned objects, with final traced deltas at 1,000 nodes:

| Stack / dimension | Final traced retained bytes | Tracked survivors across five cycles |
| --- | --- | --- |
| Minimum / 2D | 205134 | 0, 0, 0, 0, 0 |
| Minimum / 3D | 202423 | 0, 0, 0, 0, 0 |
| Current / 2D | 202439 | 0, 0, 0, 0, 0 |
| Current / 3D | 194673 | 0, 0, 0, 0, 0 |

All remain below the predeclared 1 MiB investigation threshold. Three separate post-warmup browser close cycles per dimension/stack all reported closed, detached probe hooks and zero visible canvases. RSS/forced-GC heap observations include allocator/framework behavior; neither these observations nor weak references prove native GPU reclamation. Retain the physical-GPU/platform release gate.

## Reproduction and evidence

Use the installed root project and pinned constraints from [compatibility guidance](viewer-compatibility.md). The existing [performance protocol](viewer-performance.md) describes the harness and memory limits. For each stack, run these independently and serially:

    python scripts/benchmark_viewer.py --nodes 100 1000 --dimensions 2 3 --styles 8 --repetitions 15 --memory-cycles 5 --revision YOUR_COMMIT --output build/quality/performance-camera/core.json
    python scripts/benchmark_viewer_browser.py --operation edge_edit --nodes 1000 --styles 8 --samples 30 --memory-cycles 3 --revision YOUR_COMMIT --output build/quality/performance-camera/browser-edge.json
    python scripts/benchmark_viewer_browser.py --nodes 1000 --styles 8 --samples 30 --memory-cycles 0 --revision YOUR_COMMIT --output build/quality/performance-camera/browser-node.json
    python scripts/benchmark_viewer_browser.py --profile --nodes 1000 --styles 8 --samples 15 --memory-cycles 0 --revision YOUR_COMMIT --output build/quality/performance-camera/profile.json
    python -m pytest tests/browser/test_controls.py --ui --browser chromium --browser webkit -k "explicit_camera_command_survives_following_style_publication or bulk_edge_alpha_palette_reselection_preserves_exact_colors_and_camera"

The opt-in profile saves CPU samples and referenced script sources after sampling; compare ordinary timing runs separately. The notebook runs 15 warm core samples per dimension inside the kernel and provides 30-sample live node/edge/echo buttons. A kernel benchmark is not a fresh-process comparison, and a committed camera assertion is not a native browser assertion.

Generated evidence stays under ignored build/quality/performance-camera/: core-baseline/core-final reports, edge-baseline/edge-final reports, preliminary optimized five-cycle memory and three-cycle browser memory reports, sampled profiles/source catalogs, exact-kernel executed notebooks, failing-before/passing-after logs, native batches and qualification reports. Reports preserve raw samples, data/configuration hashes, launch settings and installed module hashes. The added color-module receipt prevents attributing color measurements to an unidentified implementation. The final source-pinned timing receipts include that field and committed LF bytes; metadata/provenance collection is outside the warm timing loop.

## Camera investigation and remaining reliability limit

Five predetermined native batches per stack exercised the existing explicit command → radius 4 → two rapid ArrowRight steps → native radius 4.2 → style publication interaction. Each batch covers initial 2D and 3D on Chromium and WebKit. All 40 camera cases passed with the unchanged target/tolerance and existing waits. The new alpha palette/reselection interaction contributed eight more passing native cases, including 3D camera retention. All 48 frontend receipts were closed/error-free; ten owned server logs passed the fixture's lifecycle checks. The fixed batches took 136.4 seconds on current and 132.9 seconds on minimum, within the one-hour investigation ceiling.

There was no retry-until-green, added stabilization sleep, weakened expectation, expanded camera deadline or speculative production camera change. Existing per-view diagnostic observers and revision/sequence evidence remain available for a failure. The historical rare current-stack WebKit 2D-to-3D timeout was not reproduced or localized here. Passing later samples does not establish its repair: retain it as an open reliability limit and collect the owned slider/model/native-camera timeline if it recurs on the original environment.

The plan's bounded investigation is complete, not a declaration that all camera failures or performance goals are solved. The useful next performance step is a matched native-GPU run with the same graph, samples, rendering semantics and source receipts; determine whether the readback/frame cost persists before proposing a provider change. Retain the independent Windows/macOS controls, spoken screen-reader and physical-GPU lifecycle release gates. Labels/arrows, denser styles and other graph sizes need separately declared performance workloads rather than extrapolation from this matrix.

## Rating

Overall rating remains **4.7/5**. The optimization has measured benefit, exact-output regressions, explicit memory observations and reproducible browser attribution without another production compatibility hack. A higher rating needs a qualified exact-head CI result, evidence meeting or revising the latency goal on representative native hardware, resolution of the retained camera failure, and the remaining platform/accessibility/GPU release checks. More speculative camera guards or repeated passing samples would not earn that increase.


## Local regression qualification

Both complete Python/core suites pass: **2,996 tests per stack**, with no failures or skips. All **1,076 JavaScript regressions** pass. The notebook executed all four code cells on each exact stack; additional live notebook transport measurements are recorded separately. The affected native controls passed the 48-case fixed matrix described above. No dependency floor, CI classification policy or global browser scheduler was changed.

A new full hosted qualification must run after publication. The green predecessor Actions results above and local verification do not substitute for the new head's gate; do not skip CI or publish another commit while that qualification is active.
