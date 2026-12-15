# Camera preservation during signal refresh

Signal reversal and visibility changes now retain a camera dragged in the cached
renderer pane. Deliberate camera changes still take precedence. The returned pane
remains a `pn.pane.Plotly` subclass with the existing object/config API.

## Cause and fix

In the running notebook, the visible WebGL camera moved while Python's
`relayout_data` stayed empty. Reading Python's stored figure camera therefore
could not preserve the view. Reading the live camera while building the next
layout was also too late for some update sequences. Notebook embedding did not
reliably emit DocumentReady before the first interaction.

`CameraPreservingPlotly` adds a zero-size Panel ReactiveHTML lifecycle component
beside its plot model. Its after-layout script initializes the adapter on the
existing plot view before interaction. This adds no visible controls, new network
resources, runtime compiler, or global camera store. Node is needed only for the
JavaScript development tests, not notebook execution.

The adapter captures the live scene camera on mouse/pointer release and after
wheel interaction. It substitutes that snapshot in subsequent style-only layouts.
State belongs to each plot view, including independent views of the same pane.
Installation is idempotent. Removing a view removes its listeners and cancels its
pending animation-frame callback. Python pane cleanup releases the associated
lifecycle component. A serialization regression checks that its data-model definition reaches the
browser; an unregistered definition would prevent notebook output from rendering.

An explicit incoming camera change or scene/global `uirevision` change clears the
retained drag snapshot. Use a changed scene revision to deliberately reset to the
same requested camera, as demonstrated by the notebook's Reset view button.

A separate aliasing issue affected explicit camera publication: Panel's shallow
layout snapshot shared nested scene dictionaries with the mutable Python figure.
The pane now copies the layout snapshot, so changes remain detectable. It copies
the layout, not graph coordinate/color arrays or the whole figure. An explicit
`refresh_display()` triggers object publication even when the figure identity is
unchanged. [GUI callback ownership](viewer-gui-updates.md) now uses the same camera-preserving
pane with explicit, unlinked publication and lightweight relayout transport.

## Compatibility boundary

The adapter localizes its use of Panel's `_layout_data` and child-view access and
Plotly's scene `getCamera` method. Keep the JavaScript regression suite and live
notebook check when changing Panel/Bokeh/Plotly versions. The current browser run
used Panel 1.11.2, Bokeh 3.10.2, Python Plotly 6.9.0, and Panel's bundled Plotly.js
resource. Legacy view-index traversal has unit coverage, not a claim that every
permitted dependency version has been browser-tested.

## Verification

Run from the root:

```text
python -m pytest alg_graphs/tests tests
node --test alg_graphs/tests/camera_pane.test.cjs
python scripts/check_notebooks.py --execute
python -m build
```

The Python regressions cover lifecycle model wiring/serialization/cleanup,
independent roots, explicit same-figure publication, and layout snapshot ownership.
The JavaScript suite executes the shipped callback source and covers drag capture,
the first refresh, repeated signal/range changes, explicit camera and revision
requests, key ordering, independent views, wheel completion, cleanup/cancellation,
legacy traversal and render-time initialization before global view registration.
The GitLab pipeline runs the JavaScript suite in a separate Node 22 job.

The live [signal notebook](../notebooks/viewer_step3_signals.ipynb) was restarted
and run from a fresh kernel. Browser verification covered a drag before any
control click, repeated endpoint and full-signal hide/show, signal reversal,
deliberate Reset view, and a second drag followed by further signal changes.
The dragged orientation remained stable, and the deliberate reset restored the
initial view. This is a manual browser integration check; it does not establish
browser latency budgets or GUI-wide update ownership.


Final local results: **525 Python tests** on Windows ARM64 and Linux, **15
JavaScript tests** on Node 25.2.1, five executed notebooks on both platforms,
and a successful source/wheel build. The wheel was checked to contain the exact
verified Python and JavaScript resources. Remote CI results are not established
by these local checks.

The Windows notebook run completed all lessons with a ZeroMQ socket diagnostic
during kernel shutdown. Linux headless checks use clean copies under ignored
`build/camera-notebook-check/`, preserving the live notebook's autosaved outputs.
Existing Panel parameter deprecation warnings remain unrelated to this fix.
