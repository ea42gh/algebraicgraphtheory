# Current setup validation

Development now uses an isolated checkout of remote `current` at `47a006f`, with
root packaging/course scaffolding retained from the earlier snapshot. Library and
GUI source is the newer implementation; no older renderer or state-machine files
were substituted.

On Windows ARM64/Python 3.14.2, editable root installation with development and
notebook extras succeeded. The pre-change library/course baseline was 448 passing
tests. After lifecycle disposal, all 591 library/course tests pass on Windows and
Linux, and all eight course notebooks execute successfully on both platforms. A live
Jupyter browser check exercised the numeric scales and GUI palette controls.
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
JavaScript adapter also has 18 passing Node regression tests.

The [GUI ownership notebook](../notebooks/viewer_step4_gui_updates.ipynb) verifies
counted publications, signal/settings routes and live camera-preserving controls.

The [layer/subscription notebook](../notebooks/viewer_step5_layers_subscriptions.ipynb)
checks renamed layers, colliding overlays, reconnects and signed bars. See the
[ownership contract and browser evidence](viewer-layers-subscriptions.md).

The [lifecycle notebook](../notebooks/viewer_step6_lifecycle.ipynb) verifies
terminal `close()`, shared-parent isolation and collection with retained caller
objects. See the [API/cleanup contract](viewer-lifecycle.md).
