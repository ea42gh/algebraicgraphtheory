# R168–R171 validation results

Implementation and qualification are in progress. Follow the [ordered plan](viewer-r168-r171-plan.md) and [independent findings](viewer-r166-r167-review.md). The successful predecessor Actions run at 379554d does not qualify new changes.

## R168 — completed local step

Failed publication remains pending until success. Size deduplication now checks retained figure and pane dimensions as well as the last successful tuple; reentrant cached-target receipts queue repair even while publication is in progress. Actual-size snapshots and source-specific widget guards are preserved.

All 24 new Python regressions pass per stack; restoring only the three preceding size/publication handlers in an isolated process makes all 24 fail. The earlier 63-case R164/R166/R168 focus set also passes both stacks. Final native validation passes 28 cases per stack (16 new R168 histories, eight R166 histories and four size/close checks), with zero failures/errors/skips, closed/error-free frontends and clean acknowledged connections=0 backend shutdown. Both core kernels execute the cleared companion and inspect 16 fresh R168 packets.

An existing R166 current-stack Chromium 3D width witness initially sampled 621 before Plotly completed the requested 622 layout; later samples were 622. It now waits for the requested native layout before taking its baseline. This adds no gesture retry, forced state or timeout increase. The corrected complete 28-case run passes both stacks. Generated diagnostics remain ignored.

R169–R171 and final qualification are still in progress.
