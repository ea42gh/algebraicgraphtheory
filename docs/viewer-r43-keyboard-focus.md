# R43: WebKit keyboard color editing and native focus

This change addresses the four WebKit keyboard-inventory failures and fourteen
native Edge focus-outline failures recorded in the [R42 platform report](viewer-r42-platform-verification.md).
Hosted execution and actual screen-reader speech remain separate release gates.

## Design and cause

Linux WebKit/WPE skips native `input[type=color]` during Tab traversal even when
`tabindex=0` is explicit. Programmatic focus succeeds, which does not establish a
usable keyboard route. Each Node color, Text color and Edge color picker now has
an ordinary Panel TextInput labeled **Node color hex**, **Text color hex** or
**Edge color hex**. The pickers retain their existing types, values and pointer
behavior. The text entries commit through the same existing color callbacks;
canonical projection updates both representations. Both become read-only for
data-color sources until the existing **Use uniform color** action is chosen.
Settings continue to serialize committed renderer state; there is no second
persisted color state, new dependency or replacement native widget.

Per-mount accessibility metadata pairs each native picker with its actual owned
text-entry model. Only while that companion view exists, the picker becomes a
supplemental pointer control (`tabindex=-1`, `aria-hidden=true`). Keyboard and AT
users receive the complete editable text route. The keyboard inventory includes
all three replacement entry routes, and new browser regressions assert their
actual Tab reachability, names, focus, exact publication count, rendered colors,
invalid-input feedback and recovery in 2D and 3D. Native controls are not simply
removed from the inventory without an equivalent editing function.

Subscriptions use the existing owner ledger and scoped projection guard. The
frontend retains original native attributes and restores them on pair retirement
or disposal. No document-global event handler, Tab interception, browser/version
sniff, synthetic focus emulation or imperative native-input type replacement was
introduced. The existing per-view compatibility adapter still depends on localized
Panel/Bokeh view discovery; that pre-existing compatibility debt remains.

Native headed Edge had real focus and `:focus-visible=true`, but reported a
computed outline of approximately **1.78571px** for the previous 2px declaration.
Headless Edge reported 2px for the same declaration. Document focus, effective
CSS zoom and viewport scale were also recorded; the failure was the strict width
threshold after native rasterization, rather than a missing keyboard destination.
The viewer now uses a stronger **3px blue focus ring** on all platforms. Existing
browser assertions still require a visible solid ring of at least **2px**; their
threshold and full control inventory were not weakened. Native Windows tests now
pass those original assertions.

## Verification

The pinned minimum endpoint uses Python 3.11.18, Panel 1.7.5, Param 2.1.0,
Plotly 5.24.0 and Bokeh 3.5.2. Current uses Python 3.15.3, Panel 1.11.2,
Param 2.5.0, Plotly 7.2.0 and Bokeh 3.10.2. Browser WebKit is Playwright 1.66
WebKit 27.2/WPE build 2405 on Linux ARM64. Native Edge 159 runs headed on Windows
11 ARM64 against each actual pinned Linux server via a task-owned loopback bridge.
This does not relabel the Windows Python driver environment as a pinned server.

Both endpoints pass **22 targeted native Edge cases**: the twelve complete tab
inventories, two tab navigation/focus histories, six new color-editing cases and
two sidebar-bounds cases.
The original native 14 failing focus assertions are included. These selected
runs do not claim a new full native suite pass. Browser tests use real public
controls and inspect rendered Plotly state. No cases are marked skip or xfail.
The generic Tab inventory excludes supplemental `aria-hidden` picker inputs and
includes the paired text entries instead; six new cases explicitly verify that
replacement route and its shared state.

The cleared [verification notebook](../notebooks/viewer_r43_keyboard_focus.ipynb)
executes successfully in fresh kernels on both pinned endpoints and the running
course container's `graph-gsp-colors` kernel. It mounts 2D/3D controls, checks
picker/text/settings synchronization and model-identity pairing for all three
colors, then closes and cleans up twice. Python regressions also cover exact
publication counts, mixed-data read-only state, uniform replacement and inert
retained widgets after close. JavaScript regressions cover live companion
requirements and restoring native attributes when retired or disposed.

A final geometric bounds check found that stacking each new entry below its
picker within the same row pushed the palette beyond the fixed-width sidebar.
The entries now occupy a separate row below the original picker/palette row.
New browser regressions measure actual input bounds against the sidebar in both
dimensions. The eight editing/layout cases pass together on current WebKit, and both native
selections pass for this final layout. Full suites are rerun after the correction.

Final Python results: **1,536 passed** on Windows, minimum and current stacks.
Shipped JavaScript: **52 passed**, including both pair-ownership/retirement tests.
All **38 notebook/template sources** validate on Windows and both pinned stacks.
The final notebook execution passes all six mounted color/settings checks on
each pinned endpoint and the fresh running-course project kernel.

Both final complete WebKit suites pass **155 cases** each, including camera,
settings, dynamic-view and cleanup histories plus all new color/focus and sidebar
checks. Current completed in 571s and minimum in 635s; these are correctness-run
durations under concurrent validation, not viewer performance measurements.

| Final check | Minimum | Current | Windows driver/environment |
| --- | --- | --- | --- |
| Complete Python suite | 1,536 passed | 1,536 passed | 1,536 passed |
| Complete WebKit suite | 155 passed | 155 passed | Not run |
| Native Edge focus/color/bounds selection against actual server | 22 passed | 22 passed | Same physical Windows host |
| Notebook/template source validation | 38 passed | 38 passed | 38 passed |
| New notebook fresh execution | Passed | Passed | Course project kernel passed |
| Shipped JavaScript | — | — | 52 passed |

No failing cases remain in these runs. This table distinguishes complete suites
from the selected native scope and kernel checks from browser interaction. Raw logs and
executed notebook output remain under ignored `build/quality/`; only this curated
report and cleared notebook source are committed.

## Reproduction

Run in each pinned environment:

```sh
python -m pytest tests alg_graphs/tests
python -m pytest tests/browser --ui --browser webkit
python scripts/check_notebooks.py
```

Execute the new notebook in a fresh installed project kernel. For native Edge,
start `tests/browser/app.py` using the selected server stack, expose it only on
loopback and run from Windows (the caller owns server shutdown):

```powershell
python -m pytest tests/browser --ui --browser chromium --browser-channel msedge --headed --native-gpu --viewer-url http://127.0.0.1:8897/app -k "tab_has_no_wcag or tabs_support or keyboard_color_entry or palettes_fit"
```

The native selection intentionally covers all previously failing assertions plus
the new color and bounds regressions; it is not the full browser suite. The
complete WebKit runs also include camera, settings, dynamic-view and cleanup
histories. Use the existing four-file Node test command for shipped JavaScript.
Do not change browser zoom or system preferences merely to obtain passing focus
assertions.

## Remaining limitations

This fixes the measured keyboard/focus failures, not all R42 release gates.
GitLab hosted execution previously failed before runner startup because of
`ci_quota_exceeded`; check the pushed candidate pipeline independently. Actual
Narrator spoken announcements remain unverified because system audio capture
requires an audio-capable session. Axe, UIA and visible keyboard tests do not
certify speech. Long-tab overflow observed in R42 and viewer-exclusive graphics
allocation evidence remain separate follow-up work. WebKit/WPE coverage is not
Safari/macOS certification, and the residual performance target remains open.


Verification cleanup: task-owned Panel servers, native browser instances and
loopback bridges were closed; both compatibility containers returned to their
initial stopped state. The course container and existing user kernels remain
running. No generated traces, logs, executed outputs or screenshots are committed.


Post-push hosted result: implementation `ff2293c63ff1e4c37cacd9a80f6cc2b1618f3404`
created [pipeline 3214972117](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3214972117).
All seven jobs failed before runner startup with `ci_quota_exceeded`; none was
assigned a runner or started. The keyboard/focus repair passes the local matched
stack verification above, but this pipeline supplies no hosted test execution.
Restoring quota or an eligible runner remains a project-owner action; required
checks were not weakened and billing/runner configuration was not changed.


R44 follow-up: the [Signal viewport repair](viewer-r44-signal-overflow.md) addresses
the Signal overflow retained above, with native scrolling and explicit bounds,
keyboard, resize and settings regressions on both dependency stacks. Other
independent release gates remain qualified.
