# Viewer browser and accessibility coverage

Step 11, 2026-12-16. The viewer has automated interaction checks against the
[minimum and current compatibility endpoints](viewer-compatibility.md), alongside
independent Python rendering tests. These checks cover desktop Chromium; they
are not a complete WCAG conformance assessment or screen-reader certification.

## Control coverage and ownership

The production GUI request/flush/publish path remains the sole update owner.
The [control matrix](viewer-control-matrix.md) and
[settings inventory](viewer-settings-inventory.md) specify data applicability, dirty layers
and persistence. Browser tests drive actual widgets and inspect actual Plotly
traces/cameras; a collapsed test-only diagnostic reports acknowledgements and
publication counts, never drives controls. The seeded directed three-node graph
has mixed labels, explicit node order, numeric signals and a volts legend.

| Tab / surface | Automated interaction and observable result |
| --- | --- |
| General | Keyboard Layout selection changes coordinates with entity order intact; switch dimensions changes actual trace types and camera availability; settings keyboard download, upload, rejected schema, persistent alert and valid recovery. Height/Width sliders have names and keyboard reachability. |
| Signal | Keyboard palette preset changes the real numeric scale without changing raw values/units; vertical bars have literal color and no unrelated scale; endpoint parser and renderer errors name the field, retain the last figure, and recover. |
| Camera | First pointer drag, including orbit inertia, survives a subsequent style publication; keyboard SAVE, radius ArrowRight and RESTORE compare numerical camera coordinates. Camera fields are disabled and excluded from keyboard order in 2D; dimension switching re-enables them. |
| Nodes | Keyboard visibility toggle, numeric size/opacity/outline/text size commits, and symbol selection affect actual traces once. |
| Edges | Width and arrow controls affect real line/annotation/cone layers in both dimensions. |
| Dense | Enable/stride changes retain exactly the expected rendered edges. |
| Every tab | Nonempty active tabpanel, labels, enabled critical controls reachable by native Tab with visible focus; WCAG 2 A/AA and 2.1 A/AA axe scans with no rule exclusions. Tab arrows, Home/End and roving focus activate the selected controls. |
| Plotly modebar | Named controls enter keyboard order; Enter downloads a real PNG with its signature verified. |

Coverage is representative per ownership route, not every possible control/value
combination. Graph-dependent controls remain subject to the applicability rules
in the matrix. Tests assert enabled/disabled semantics rather than treating an
inapplicable input as missing. Existing numerical tests retain broader semantic,
settings/history, atomicity and lifecycle coverage independently.

## Implementation boundary

A zero-size `AccessibilityInitializer` mounts inside each owned viewer row.
It names native inputs/sliders and spinner buttons, associates visible labels,
adds tab/tablist/tabpanel relationships and roving keyboard operation, names plot
canvases/modebar controls, and adds a scoped blue 2 px `:focus-visible` outline.
Panel's nested FileDownload anchor receives Enter/Space from its containing
button, preserving the original download callback. No new rendering watcher or
always-on global DOM hook is installed. Native header gestures temporarily follow
pointer release/cancel on their owner document and blur on its window; these
listeners are removed on release, retirement or disposal.

Each mount owns one MutationObserver, coalesces reconciliation through one
requestAnimationFrame, and observes only its current view roots. Replaced roots
lose their delegated listeners, styles and metadata. Repeated layout callbacks reuse the live owner. Owner replacement, model
cleanup and idempotent close release these resources. Reconciliation does not
copy graph buffers or poll for changes; these structural properties have Node
regressions. They do not establish an end-to-end latency budget (step 12).

Validation errors produce an escaped, persistent `role="alert"` with the offending
field, `aria-invalid` and an accessible description. Literal parser errors explain
quoted strings. A successful edit clears the error. Direct Python calls still
raise validation exceptions. While a *displayed widget* is processing a frontend
event, the GUI records the error and lets the callback complete: raising at that
boundary interrupts Jupyter's normal patch delivery. This is intentionally scoped
to the owned widget's Panel `_in_process__events` document entry, not all calls
made under a Bokeh document. Regression tests exercise actual stored widgets'
frontend events and direct calls under the same document. No global exception
handler is replaced.

The first-drag browser test found late orbit updates after mouse release. The
camera adapter now listens to its own Plotly `plotly_relayouting` and
`plotly_relayout` emitter events for scene-camera keys and removes those exact
listeners on disposal. Existing explicit-camera/reset priority remains tested.
The minimum endpoint also exposed Bokeh destroying ReactiveHTML data before
session callbacks; cleanup now handles that specific `UnsetValueError` and still
releases ownership. These are compatibility boundaries, not broad exception
suppression.

## Reproduction and artifacts

Normal course execution needs no browser download. Install the optional browser
extra and explicitly request the real-browser suite; CI has two required browser
jobs sharing the compatibility image/constraint matrix, with no allowed failures.
For the minimum endpoint (substitute `current` for the other):

```text
python -m pip install -c ci/constraints-minimum.txt setuptools wheel
python -m pip install --no-build-isolation -c ci/constraints-minimum.txt -c ci/constraints-browser.txt -e ".[dev,notebooks,browser]"
python -m pip check
python -m playwright install --with-deps chromium --only-shell
python -m pytest tests/browser --ui --browser chromium --tracing retain-on-failure --screenshot only-on-failure --output build/browser --junitxml=build/browser.xml
node --test alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/accessibility.test.cjs
```

Linux images install `libatomic1` before invoking Playwright's Node runtime.
`ci/constraints-browser.txt` pins tooling separately from core/notebook snapshots.
The browser job archives versions, JUnit, axe JSON under
`build/browser-accessibility`, legend screenshots under `build/browser-proof`,
server logs, and failure traces/screenshots under `build/browser`. Raw reports,
executed notebooks and downloaded files are not committed. Tests start an
independent loopback Panel server and terminate it in fixture cleanup.

## Dated verification

Results are recorded against the pinned Linux ARM64 compatibility images using
Playwright 1.66.0, pytest-playwright 0.10.0 and axe-playwright-python 0.1.10
(axe-core 4.14.1; Chromium 160.0.8195.19).
Chromium uses a 1440 x 1100 viewport and SwiftShader software WebGL. Each endpoint
passes **40 browser cases**, including all 12 tab/dimension axe scans with zero
violations in the requested rule tags. After the notebook callback correction,
the four settings/error workflows pass again on each endpoint.

Initial semantic baselines reproduced unnamed sliders, upload and checkboxes,
keyboard-inoperable tabs, unnamed spinner buttons and an inoperable keyboard
settings download. A camera test reproduced the late-orbit snapshot defect.
Minimum-version execution required the older `.bk-header` tab markup and robust
destroyed-model cleanup. Fixture corrections (hidden prewarm selector, callable
layout diagnostics, actual Text size label, one GUI bar trace and quoted literal
syntax) were corrected without weakening production semantic assertions.

The cleared [verification notebook](../notebooks/viewer_review_step11_accessibility.ipynb)
executes in the running course container's project kernel. Interactive Jupyter
checks confirm named/keyboard tabs, focus, numeric style edits, persistent input
error and correction, disabled 2D camera controls, first-drag 3D style retention,
keyboard camera SAVE/radius/RESTORE, and keyboard settings download followed by
upload of the downloaded file. The notebook check specifically reproduced and
verified the Jupyter error-delivery correction; server tests alone missed it.

Both endpoint environments pass the final **1,309 Python cases**, execute all
**28 notebooks**, and pass fresh source-distribution/wheel builds plus installed
source and isolated core-only wheel smoke checks. Source/wheel core dependency
versions agree, all three JavaScript assets are present, and 2D/3D model creation,
numeric markers, settings and cleanup pass. All **33 shipped JavaScript tests**
pass on the host. A Windows source-notebook validation also passes with cleared
outputs. Existing dependency deprecation/kernel warnings remain visible.

The first full Python runs each passed 1,308 cases and failed only the historical
assertion requiring an unnamed settings upload. After requiring its meaningful
name, both complete reruns pass without skips or relaxed assertions. Raw local
logs and reports are under ignored `build/review/step11-*`. After implementation commit `a4d891e` was pushed,
[GitLab pipeline 3209654898](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3209654898)
accepted the YAML (`yaml_errors=null`) and expanded both compatibility jobs,
both browser jobs and the JavaScript job. All five failed before a runner
started with `failure_reason=ci_quota_exceeded`; no hosted tests or artifacts
were produced. Restore available quota or an eligible runner, then retry. No
skip, allowed failure or pipeline suppression was introduced.

## Limits and next gates

Axe can identify only some accessibility barriers. No claims are made here about
all screen readers, contrast in arbitrary user palettes, meaningful nonvisual
interpretation of arbitrary graph geometry, touch/mobile, all operating systems,
or other browser engines. Focus and actual interactions supplement axe, but do
not replace user accessibility assessment. Software WebGL results do not prove
hardware GPU behavior. Two pinned stacks do not cover every dependency mix.

The overall recorded rating remains **3/5**, pending the broader release audit.
Step 12 must measure remaining performance/memory costs after these correctness
changes; step 13 must complete maintainability and release evidence. Hosted CI
execution remains a separate gate if the project's runner quota is unavailable.


## R42 deployed-platform follow-up

The [R42 platform report](viewer-r42-platform-verification.md) records broader
WebKit and native Edge coverage on both pinned servers. It includes a real native
primary-button contrast regression and correction, exact diagnostic-message
synchronization, remaining native focus/color-picker failures and the concrete
speech-capture blocker. Automated/browser/UIA observations are not spoken-output
acceptance. The seven required hosted jobs include both engines per stack.

To borrow a separately owned deployment, use `--viewer-url http://host:port/app`.
For Windows Edge hardware verification also use `--browser chromium
--browser-channel msedge --headed --native-gpu`. Only the caller stops that
server. Default Chromium CI continues to use the reproducible SwiftShader backend.


## R43 keyboard color routes and focus

[The R43 report](viewer-r43-keyboard-focus.md) addresses the WebKit native-color
Tab failures with **Node color hex**, **Text color hex** and **Edge color hex**
entries. Each uses the existing color callback and settings projection; the native
picker remains supplemental for pointer input. The adapter hides it from keyboard
and AT only while the matching owned entry view exists and restores prior
attributes on retirement/close. Native focus rings are 3px before rasterization;
browser checks still require at least 2px of visible solid focus. Bounds checks
keep the entries and palettes within the fixed-width sidebar. These browser
results do not certify actual spoken screen-reader output.


## R44 Signal viewport

The [R44 repair](viewer-r44-signal-overflow.md) bounds Signal-tab content and uses
Panel's native scrolling. Lower controls remain reachable with the wheel and Tab,
and following application controls remain separate. Browser regressions check
actual hit testing, keyboard signal toggles, settings restoration and live resize
at short and normal viewer heights in 2D and 3D. Scrolling itself does not publish
a figure update. This evidence does not establish spoken accessibility.


## Renderer and script failure diagnostics

The [R88 guard](viewer-r86-r88-plan.md) observes both `pageerror` and `crash` for
all existing/new pages through owned context closure. Reports in
`build/browser-proof/` distinguish those event types and retain JavaScript stacks.
Run `python -m pytest tests/browser --ui --browser chromium -k
"frontend_guard_rejects or owned_chromium_crash_probe"` for native negative probes.
The renderer probe launches isolated Chromium via CDP, even in a WebKit matrix
job, and verifies that a real crash is rejected after cleanup. Its UUID reports
are retained in the existing always-uploaded browser-proof CI artifact. WebKit
script-error checks and crash-event ownership regressions remain separate from
Chromium-only crash injection; these do not establish deployed Safari or physical
GPU lifecycle behavior.
