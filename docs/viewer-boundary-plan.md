# Viewer boundary remediation: R26–R32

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

Implementation pending; record exact evidence and limitations per step below.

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
