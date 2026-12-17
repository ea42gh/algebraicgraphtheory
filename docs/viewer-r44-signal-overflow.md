# R44: bounded Signal-tab scrolling

The Signal tab now scrolls inside the existing sidebar rather than drawing over
following application controls. This addresses the Signal overflow recorded in
[R42](viewer-r42-platform-verification.md) and retained as a limitation in
[R43](viewer-r43-keyboard-focus.md).

## Cause and implementation

The minimum-stack reproduction at viewer height 500 had approximately 1,231px of
Signal content in a 532px tab sidebar. The final Show signal checkbox was around
y=1,294 while the application's next button began around y=598. The child Column
had visible overflow, so its controls could overlap unrelated application content.

The Signal Column now uses Panel's public `scroll=True` and `stretch_width`
settings. Its height follows the existing viewer height. Initial sizing and pane
publication both call the same `_refresh_controls()` helper, which already owns
the sidebar size; it now sizes the Signal viewport too. The tab strip keeps its
existing header allowance. Other tab layouts and renderer APIs are unchanged.

A stretch-only scrolling child was insufficient at short heights because its
intrinsic content minimum could still exceed the sidebar. A real bounded height
is necessary. The final implementation does not calculate browser header heights,
measure the DOM in production, add resize observers/watchers, rebuild widgets,
intercept keyboard/wheel events or introduce another update owner. Scrolling
uses the native Panel/browser viewport and does not publish a figure update.

## Regression coverage

The original code fails the new browser regression with `overflow-y: visible`.
The baseline was run in the isolated minimum container and the candidate source
restored in a `finally` block. Raw before/after geometry and logs are retained only
under ignored `build/quality/`.

Four browser cases cover 2D and 3D at heights 180 and 500. They check:

- A positive scroll viewport bounded inside the sidebar, with following host
  controls below it.
- Pointer-wheel scrolling to the bottom without moving the tab header or
  publishing a figure update.
- Real hit testing and complete visible bounds for Signal edge scalefactor and
  Show signal, not merely a DOM `visible` predicate.
- A single committed numeric edit and Space toggling actual rendered signal bars.
- Reverse Tab traversal back to Allow signal, which scrolls into view.
- Resizing to height 100 and restoring saved settings while retaining the same
  panel DOM identity, values and accessible lower controls.

Assertions wait for Panel's scroll stylesheet to apply and for wheel movement to
reach the end. They retain the strict containment and hit-testing checks rather
than using fixed sleeps or accepting overflow during startup.

Two Python cases check stable Bokeh models, canonical lower-control values,
settings restoration, one publication for a renderer edit and inert retained
controls after repeated close. Kernel checks use the public renderer API:
minimum Panel's throttled input `value` assignment alone is not a committed user
edit. Browser cases exercise actual keyboard commits instead of simulating a
write to a read-only throttled property.

The cleared [verification notebook](../notebooks/viewer_r44_signal_overflow.ipynb)
checks the same mounted controls through heights 100, 500 and 800, settings load
and repeated cleanup in both dimensions. Browser interaction remains independent
of these kernel/model checks.

## Tested platforms and results

Minimum: Python 3.11.18, Panel 1.7.5, Param 2.1.0, Plotly 5.24.0, Bokeh 3.5.2.
Current: Python 3.15.3, Panel 1.11.2, Param 2.5.0, Plotly 7.2.0, Bokeh 3.10.2.
WebKit is Playwright 1.66 WebKit 27.2/WPE build 2405 on Linux ARM64. Native
headed Edge 159 runs on Windows ARM64 against each actual pinned Linux server
through a task-owned loopback bridge; the driver environment is separate.

Both endpoints pass the final **22-case native Edge selection**, including all
four new scroll/resize/load histories. The final four-case WebKit scroll
selection passes on each endpoint too. All **1,538 Python tests** pass on minimum,
current and Windows; all **52 shipped JavaScript tests** pass. All **39 cleared
notebook/template sources** validate on Windows and both pinned stacks. The new
notebook executes successfully in fresh kernels on both endpoints and the
running course container's `graph-gsp-colors` kernel.

Both complete WebKit suites pass **159 cases** each, covering the new Signal
cases plus existing camera, settings, dynamic-view and disposal histories.

| Final check | Minimum | Current | Windows/project environment |
| --- | --- | --- | --- |
| Complete Python suite | 1,538 passed | 1,538 passed | 1,538 passed |
| Complete WebKit suite | 159 passed | 159 passed | Not run |
| Native Edge control selection against actual server | 22 passed | 22 passed | Same Windows host |
| Final focused WebKit scroll cases | 4 passed | 4 passed | Not run |
| Cleared notebook/template sources | 39 passed | 39 passed | 39 passed |
| New notebook fresh execution | Passed | Passed | Course project kernel passed |
| Shipped JavaScript | — | — | 52 passed |

No failing cases remain in these final runs. The native counts are selected
interaction coverage, not a complete native suite; kernel checks are not browser
rendering evidence. Raw correctness-run durations are not latency benchmarks.

## Reproduction and limits

In each pinned project environment:

```sh
python -m pytest tests alg_graphs/tests
python -m pytest tests/browser --ui --browser webkit
python scripts/check_notebooks.py
```

Execute the new notebook in a fresh installed project kernel. Native Edge checks
borrow a Panel server running `tests/browser/app.py` on the selected stack:

```powershell
python -m pytest tests/browser --ui --browser chromium --browser-channel msedge --headed --native-gpu --viewer-url http://127.0.0.1:8897/app -k "signal_tab_contains_scroll or tab_has_no_wcag or tabs_support or signal_visibility_bars or settings_download_upload"
```

The native selection covers the four new cases, twelve tab inventories, two
keyboard-tab histories, two signal-display cases and two settings histories. It
is a selected control regression suite, not a complete native suite. Full WebKit
runs also cover camera, dynamic views and disposal. Correctness-run durations
are not viewer latency benchmarks. WebKit/WPE does not certify Safari/macOS;
actual spoken screen-reader output, hosted CI execution and the separate graphics
and latency release gates remain independently qualified.


Cleanup: task-owned Panel servers, native browser instances and loopback bridges
were closed; both compatibility containers returned to their initial stopped
state. The running course container and existing user kernels remain running.
Only curated documentation and the cleared notebook source are committed; raw
logs, traces, generated outputs and reproduction artifacts stay ignored.


Post-push hosted result: implementation `9fd8d06bf2d70948a11c6cb9da49bfa3f190d899`
created [pipeline 3215277429](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3215277429).
All seven required jobs failed before runner startup with `ci_quota_exceeded`;
none had an assigned runner or start time. No hosted tests executed. Restoring
quota or an eligible runner remains a project-owner action; the required checks
and billing/runner configuration were not changed.
