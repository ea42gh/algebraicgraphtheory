# R40: surface projection failures

Projection uses one assignment through the existing per-widget feedback scope.
External observers remain active, and their exceptions propagate without retrying,
forcing a second notification or publishing an unrelated fallback. Reassigning an
unchanged value is not a fabricated edit. Symbol and camera suppression restore
the caller's prior state with try/finally, including nested suppression and errors.

Removed swallowed/retry paths from slider/settings projection, symbol filtering,
arrow/style synchronization, numeric/symbol normalization, display controls,
camera availability/SAVE feedback, figure-camera/revision projection and the
legacy camera-preservation helper. Display synchronization now obtains the actual
Param widgets rather than looking for obsolete manual widget attributes.
Best-effort diagnostics remain separate. Existing numeric input parsing and
render-validation recovery retain their documented behavior.

Render validation and committed publication have separate exception boundaries.
An observer ValueError or TypeError during publication now propagates even in a
frontend callback; it is not misclassified as invalid render input. Expected
render-input failures still retain the previous display and named validation
recovery. There is one GUI publication owner and no new cache or state machine.

An observer may fail after accepted state or a widget value has changed. This is
not rollback of application observers or public assignments. The caller must
remove/correct the failing observer and explicitly reproject/update. Scopes are
restored so subsequent real controls remain usable; close remains idempotent.

## Regressions and verification

New tests cover six projection routes, unchanged-value notification/publication
counts, RuntimeError/ValueError/TypeError provenance, nested camera suppression,
invalid numeric presentation and recovery. The corrected baseline run reproduces
12 failures; the existing RuntimeError-publication case already propagated.
A test initially assumed slider display bounds constrained its Param value; the
invalid-presentation probe was corrected to an invalid numeric type, without
changing product validation. An intermediate edit omitted symbol flag restoration;
focused existing tests caught it and the final code retains try/finally.

Eight new real-browser cases (four routes in 2D and 3D) install an application
observer, require exactly one visible exception at the application boundary,
remove that observer, recover explicitly, and exercise the actual camera, symbol,
size and display controls. Both endpoints pass these and execute the updated
quality notebook. The running course executes the same notebook in a fresh
project kernel; existing user kernels are preserved. Source notebook outputs are
cleared. Complete endpoint results follow below.


Windows Python 3.14 and both pinned dependency stacks pass all 1,520 Python tests.
All 50 shipped JavaScript tests pass. Both endpoints pass fresh source/wheel
builds and isolated editable/wheel imports, shipped assets, 2D/3D models/settings
and cleanup smoke. The full browser/notebook results are recorded after completion.


The first minimum full-browser run exposed a fixture issue: adding four global
probe buttons lengthened the document's tab cycle beyond an existing small-panel
keyboard test's navigation budget. Those developer probes now render only for
an explicit projection=1 fixture query used by the new recovery tests. Ordinary
control/focus coverage is unchanged; no keyboard assertion or timeout was relaxed.
Both full browser queues are repeated after that fixture-only correction.


Both pinned stacks pass all 144 Chromium browser cases, including eight new
application-observer/recovery cases plus existing keyboard/axe, validation,
settings, publication-count, camera, remount and teardown coverage. Both execute
all 35 notebook/template checks. No cases were skipped, assertions weakened,
publication budgets increased or session-expiry timers changed. The new notebook
also passes in the running course's fresh project kernel. Raw logs remain ignored
under build/quality and each endpoint container's /work/build directory.

R40 is resolved. R41 performance targets and R42 hosted/deployed platform gates
remain separate work; no performance or star-rating increase is claimed here.
