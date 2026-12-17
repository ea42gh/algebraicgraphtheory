# Viewer boundary remediation: R26–R32

The subsequent [boundary review](viewer-boundary-review.md) records remaining
findings R33–R38, including gaps in the broader step-1 and step-4 contracts.
The implementation and verification results below are preserved as historical evidence.

Created 2026-12-16 against `615312b`, following [the review](viewer-followup-review.md).
Implement in order. Each step requires a regression exposing the defect,
relevant unit/JavaScript checks, executed cumulative notebook cells, real Chromium
verification, a results entry, and its own commit and push. Preserve public APIs,
explicit ordering, scalar/vector semantics and the existing publication owner.
Commit cleared notebook sources; generated output/logs remain under `build/`.

| Step | Finding | Design and acceptance |
| --- | --- | --- |
| 1 | R26: camera intent | Carry view-owned interaction provenance and command revision through settled camera events. Accept a genuine new drag immediately after a command without accepting old transport snapshots. Test command/drag/SAVE/RESTORE/style histories and stale acknowledgements; avoid replacing the guard with another timeout. |
| 2 | R27: pane ownership | Keep Panel's reusable model consistent with the returned pane component. Parent append/replace/remove must retain the camera service and close must remove the owned plot/toolbar while preserving caller content, in 2D and 3D. Verify minimum/current compatibility. |
| 3 | R28: cleanup defaults | Release mutable input references using detached reset values. After close, mutating retained renderer dictionaries must not change class defaults or later renderer/GUI instances. Retain idempotence and collection checks. |
| 4 | R29: canonical controls | Synchronize representable scalar styles through the existing GUI commit owner without callback loops or extra publications. Define truthful presentation for vector/mapping/callable sources; preserve canonical data. Test public edits -> controls -> next keyboard edit, transactions and failure recovery. |
| 5 | R30: scalar serialization | Convert supported NumPy scalars explicitly into finite native JSON values; reject unsupported/unrepresentable values with fielded ValueErrors. Cover wider scalars/arrays and dictionary/file/download/load routes on both dtype implementations. |
| 6 | R31: arrow sizing | Validate float conversion and derived annotation/cone sizing before commitment. Overflow retains last valid figure/derived state and supports recovery. Test wider dtype and ordinary finite-product overflow in 2D/3D. |
| 7 | R32: camera norms | Use scaled finite norms, validate camera candidates before adoption, preserve tiny/large representable radii and reject genuinely unrepresentable norms clearly. Test SAVE/RESTORE/settings/recovery and normal browser controls. |

Use existing test modules and one new cumulative verification notebook. At the
end run complete Python/JavaScript checks, supported endpoint checks appropriate
to the pane adapter, and notebook/browser queues. Package/import smoke accompanies
pane changes. Hosted CI quota, physical GPU measurement, target hardware latency,
other browser engines/screen readers and licensing remain explicit release gates;
this queue does not change billing, dependencies, licenses or release status.

## Results

Per-step implementation evidence is recorded below. Final cross-stack checks follow step 7.

### Step 1 — R26 complete

Three new Python histories and the new JavaScript intent case failed before the
fix. Settled frontend interactions now carry owned Plotly model ID, command
revision and monotonic sequence. Current intents bypass the legacy untagged-event
time guard; old revisions, foreign sources and replayed sequences are rejected.
The per-view ledger is pruned to mounted models and cleared on close. No new timer
or permanent polling task was added. Existing untagged compatibility events keep
their previous guard policy; they do not acquire trusted interaction provenance.
All 38 selected camera/SAVE/relayout Python cases and 24 camera JavaScript cases
pass. Six Chromium first-drag/stale-event/rapid genuine-drag workflows pass, with
the rapid test also checking RESTORE and a following style edit. The cumulative
boundary notebook executes in the current Linux container. Source outputs cleared.

### Step 2 — R27 complete

Both reusable-wrapper regressions failed on the previous implementation. Panel's
model cache now stores the returned wrapper; a separate explicit inner-model map
routes Plotly updates, relayout, benchmark targeting and dispatch cleanup. Private
model-inspection tests were updated to inspect that inner model, retaining their
original data/array assertions. Eighty-two selected Windows pane/mount/lifecycle
cases pass. Minimum passes 37 selected Python cases and four browser cases;
current passes six composition/first-drag/rapid-drag browser cases. Both source /
isolated wheel package smoke checks pass. The cumulative notebook and existing
lifecycle/accessibility notebooks execute. A notebook initially attempted to remount
a closed pane; it now displays the retained caller legend instead, keeping the
terminal API contract. No caller parent is emptied or patched globally.

### Step 3 — R28 complete

Four renderer/GUI × 2D/3D default-isolation regressions failed before the fix.
Cleanup now deep-copies the small Param defaults instead of exposing the class
objects. Seventeen selected close/collection cases pass. Both Chromium fresh-view
checks render the original font after closed dictionaries are mutated and remain
editable. The cumulative notebook executes successfully, checking identities and
future defaults without changing global class state.

### Step 4 — R29 complete

Both canonical-control regressions failed before the fix. `gui_styles` now
projects committed base inputs through the existing publication owner. Owned
callbacks are paused only during this projection; Panel model updates and external
observers remain active. Scalar styles, fonts, palettes, visibility and cumulative
arrow opacity synchronize without another figure publication. Numeric multiple /
automatic values remain blank/editable; data-driven colors require an explicit
uniform-color action. Font edits preserve unrelated vector fields and projection
never executes callables. Five focused scalar/mixed/model tests, 40 selected style
cases and 48 selected font/lifecycle cases pass. Four current and four minimum
Chromium scalar/mixed-font/color workflows pass; six real font-error cases also
passed during this step. The cumulative notebook executes successfully.

Browser verification caught Panel's None -> NaN conversion. A small documented
FloatInput subclass preserves Bokeh Spinner's supported null value; no DOM patch
or renderer-data coercion hides the issue. The new model regression checks this.

### Step 5 — R30 complete

Two valid wider-value round trips and the complex wider-scalar case reproduced
recursion before the fix. Supported NumPy bool/integer/floating/string scalars
now convert explicitly; other scalar families reject with fielded ValueErrors.
Floating conversion checks native finiteness and nonzero-to-zero underflow.
Seven focused conversion/file-preflight cases pass on Windows. The cumulative
notebook and two real Chromium wider NumPy download/edit/upload cases pass in
current Linux, exercising the wider dtype implementation. Existing files are
preserved on preflight failure. Test diagnostics now serialize numeric size
arrays explicitly rather than raising from their unrelated JSON observer.

### Step 6 — R31 complete

Both ordinary finite-product cases failed on Windows; all four conversion/product
cases failed on wider-float Linux before the fix. Canonical arrow patches now
validate the converted float. Shared finite-sizing checks run before 2D annotations,
3D sizing diagnostics or cones can commit; normal formulas remain unchanged.
Seventy selected arrow tests pass on Windows and all four overflow/recovery cases
pass on current Linux. Two Chromium invalid/valid upload workflows retain the
last display on failure and restore actual finite arrows. The cumulative notebook
executes both dimensions, retaining figure/spec on overflow and rendering recovery.

### Step 7 — R32 complete

All three new norm/settings regressions failed before the fix. Both radius paths
now share `math.hypot`, finite validation and bounded asin input. Camera mappings
preflight before settings assignments; invalid native camera candidates are ignored
before adoption. Forty-one selected Windows camera/SAVE/relayout cases pass. Four
Chromium invalid-norm/recovery and genuine rapid-drag cases pass, and the cumulative
notebook executes all seven sections. Tiny/large backend values are tested without
claiming WebGL renders every float64 magnitude. Final full-suite results follow.


## Final verification — 2026-12-16

All seven steps were implemented in order. Each step added reproducing regression
coverage, executed its cumulative notebook cells, exercised affected real Chromium
interactions, and was committed/pushed separately. Final checks use the complete
implementation, including the shared style projection module and nullable widget.

| Environment/check | Result |
| --- | --- |
| Windows Python 3.14.2, Panel 1.11.2 / Param 2.5 / Plotly 6.9 | `python -m pytest tests alg_graphs/tests`: 1,431 passed, 3,824 warnings, 182.17 s |
| Current Linux ARM64 Python 3.15.3, Panel 1.11.2 / Param 2.5 / Plotly 7.2 | Same complete Python suite: 1,431 passed, 3,820 warnings, 140.14 s |
| Minimum Linux ARM64 Python 3.11.18, Panel 1.7.5 / Param 2.1 / Plotly 5.24 | Same complete Python suite: 1,431 passed, 13 warnings, 231.71 s |
| JavaScript model/camera/accessibility suite | 39 passed; zero skipped |
| Current Chromium full browser suite | 95 passed, 1 warning, 295.54 s |
| Minimum Chromium affected boundary cases | 16 passed, 79 deselected, 1 warning, 52.46 s |
| Current notebook queue | All 32 course/viewer notebooks executed; template validated; cleared sources retained |
| Minimum cumulative boundary notebook | All seven sections executed |
| Both Linux endpoints: fresh source/wheel builds and isolated core-only imports | Passed editable/source and isolated wheel asset, 2D/3D model and cleanup smoke checks |

Raw logs, built distributions and executed notebooks remain untracked under
`build/boundaries/` (container logs are copied there for local inspection). Python
checks emit dependency deprecation/runtime warnings; these are reported rather
than suppressed by new skips. Notebook kernels also report their existing local
TCP transport warning. Browser verification uses software Chromium/WebGL in the
containers. The minimum stack ran the 16 affected browser cases and cumulative
boundary notebook, not the entire browser/notebook queues.

## Remaining release limits

The fixes close R26–R32 within the tested boundaries. They do not establish
physical GPU/VRAM reclamation, other browser engines, full screen-reader behavior,
or target-hardware performance. Existing matched latency measurements remain
152.97 ms in 2D and 246.55 ms in 3D, above the 100 ms goal; this queue makes no new
performance improvement claim. The browser suite includes benchmark-driver smoke
coverage, not a fresh matched latency study. Legacy untagged camera events retain
the documented compatibility guard, and backend finite camera support does not
promise WebGL rendering throughout float64's range. Licensing and release remain
author decisions. Hosted CI status is recorded after pushing this implementation;
local endpoint checks do not substitute for a green hosted pipeline.


## Commit and hosted CI record

| Work | Pushed commit |
| --- | --- |
| Plan and review record | `d25036c` |
| Step 1: interaction provenance | `aad8ff4` |
| Step 2: reusable pane ownership | `28e27e0` |
| Step 3: detached cleanup defaults | `f114378` |
| Step 4: canonical style projection | `36f08bd` |
| Step 5: NumPy scalar conversion | `9f4a5dc` |
| Step 6: finite arrow sizes | `7047a60` |
| Step 7: finite camera norms and final verification | `d145f62` |

[Hosted pipeline 3210740963](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210740963)
for implementation commit `d145f62c0252cf0f93443c5fbc1b902776f25010` reports all
five jobs failed before execution with `ci_quota_exceeded`: JavaScript, both
compatibility endpoints and both browser endpoints. This is a hosted quota block,
not a passing pipeline or a test failure observed during execution. No billing,
runner, CI rules or dependency changes were made to bypass it. The final docs-only
commit records this observed result. Temporary compatibility/proxy containers were
returned to their initial stopped state; the running course container was retained.
