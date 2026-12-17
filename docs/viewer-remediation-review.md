# Review of the completed viewer remediation

Date: 2026-12-16. Reviewed HEAD: `5fb0068`; implementation checkpoint `51e219a`.
This review compares the implementation with `viewer-remediation-plan.md` and
independently probes update histories, public Param actions, composition,
numeric conversion, accessibility and palette ownership. Production code was
not changed. This document records new findings, not proposed completed fixes.

## Assessment

**Overall: 3/5 stars.** The remediation substantially improves ordinary signal
visibility, color-domain arithmetic, host throttling, label compatibility and
verification. Nevertheless, eight remaining findings include reproducible
camera-ordering regressions, broken custom-palette controls, unbounded GUI
palette history, a real browser keyboard failure and accepted nonfinite signal
state after conversion. No critical security or catastrophic data-loss defect
was established. These findings do not invalidate the passing baseline; they
identify histories and input types missing from its coverage.

The rating uses common software-quality criteria, not a certification or a
formula prescribed by a standard. The release limitations are evaluated
separately from confirmed code defects.

| Criterion | Stars / 5 | Reason |
| --- | ---: | --- |
| Functional correctness | 3 | Broad normal-path coverage; custom palette reselection, public camera Events and wide numeric signals still fail. |
| Reliability/lifecycle | 3 | Explicit disposal and staged commits remain strong; camera capture ordering, invalid accepted signal state and unsynchronized initializer ownership remain gaps. |
| Performance efficiency | 3 | Native numeric marker path, reused snapshots and bounded compiled palettes help; GUI palette options grow without a bound and the browser latency target remains unmet. |
| Maintainability | 3.5 | Shared settings/label helpers are improvements; the large GUI, manual model-tree injection and private frontend/message hooks remain fragile. |
| Verification | 4 | Fresh 1,372 Python and 36 JavaScript cases pass; independent browser/input-history probes expose missing cases. |
| Compatibility | 3 | Prior pinned endpoints/package checks are useful; a Linux-only wider-float failure survives the matrix and hosted CI remains blocked. |
| Interaction/accessibility | 3 | Normal controls and static label association work; layout composition removes keyboard behavior and batching loses error association. |

## Findings

### R18 — P2: custom palette options are unusable and accumulate indefinitely

Sources: `graphvisualization_gui.py:1417–1419`, `:1606–1608`, `:1937–1950`,
`:2076`, `:2132`.

The renderer and settings schema accept typed custom palette stops. GUI loading
converts those stops to `str(...)`, adds that string as a Select option and
selects it. The node/edge callbacks also convert every selected value to a
string. The string representation of a palette is not a registered palette name.

Reproduction with numeric node colors:

1. Set `node_cmap=[[0, 'black'], [1, 'white']]`, save and load settings.
2. The dropdown contains the string `"[[0, 'black'], [1, 'white']]"`.
3. Choose `hot`, then choose the displayed custom option again.
4. Rendering raises `ColorValidationError: node_cmap: Colormap ... not found`.

The first load renders correctly because the renderer receives the typed
settings value; the subsequent widget edit loses that type. The edge path has
the same conversion, although the independent reselection probe used nodes.

There is also a retention/performance problem: `_set_select_value_silent`
appends each previously unseen string and never replaces earlier custom entries.
Twelve distinct custom-palette loads increased the node options from **9 to 21**.
The growth is proportional to load history and palette representation size;
sorting the expanding list also adds work. The bounded 64-entry compiled-palette
LRU does not bound this separate GUI history. Font-family choices use the same
append mechanism and merit an explicit history policy too.

Use stable display labels mapped to typed/canonical palette values, or bounded
tokens whose values remain owned by the GUI. Replace the current custom slot
unless a bounded saved-palette library is an intentional feature. Test the
actual load -> named palette -> custom palette cycle and repeated distinct loads,
including large permitted palettes. Fixed trace/watcher counts miss this leak.

### R19 — P2: SAVE bypasses camera event acceptance and can store a rejected pose

Sources: `graphvisualization_gui.py:2373–2397`, `:2509–2524`, camera event guards
in `_on_relayout`.

`_on_relayout` correctly rejects stale foreign camera events during an explicit
command's guard interval. However, the event has already populated the pane's
raw `relayout_data`. `_get_live_pane_camera` now prefers that raw cache, and SAVE
uses this reader without checking the accepted camera revision/state.

An independent transport-history probe accepted a camera of radius **4**, then
supplied a stale event of radius **1.8** during the guard. `camera_params` stayed
at radius 4, confirming rejection. SAVE nevertheless stored radius 1.8. Another
probe showed a prior drag snapshot being saved immediately after a newer
explicit command. This is a regression in the new raw-cache preference.

SAVE must use the last accepted settled snapshot belonging to the current
command generation, not simply the last received raw event. Test rejected late
events and command -> SAVE -> RESTORE ordering. This finding is a deterministic
Python protocol/history reproduction, not a claim that every ordinary browser
click sequence fails.

### R20 — P2: pending camera capture can resurrect a pose after an explicit reset

Source: `camera_pane.js:40–63`, `:87–99`.

The new bounded settling callback retains a scheduled animation frame. A camera
revision change clears `live` but does not cancel/invalidate the pending capture.
Its callback can read the previous native scene before the explicit render
finishes and repopulate `live` under the new requested revision.

A probe against the shipped JavaScript fixture performed:

1. Drag capture; flush one frame so settling work remains pending.
2. Supply explicit eye `(4, 0, 2)` with a new revision. The first `_layout_data`
   correctly returns that explicit pose.
3. Flush the pending capture while the native scene still has the preceding
   dragged eye `(-2, 1, 1)`.
4. A second layout read returns the old dragged pose instead of the explicit one.

The same task may publish an obsolete snapshot back through `relayout_data`.
This is a demonstrated protocol interleaving; this review did not reproduce that
precise timing in a live browser. Cancel pending settling on intent changes and
use a generation token to reject obsolete reads/publications. Keep the existing
first-drag, bounded-task and disposal behavior while adding overlapping-command
interleavings; removing capture entirely would reintroduce earlier failures.

### R21 — P2: public SAVE and RESTORE Param events have no action owner

Sources: `graphvisualization_gui.py:123–124`, imperative subscription installation
around `:770–801`.

The class advertises public `param.Event` actions, and the settings inventory
calls them transient camera actions. Only the custom buttons are subscribed.
`gui.param.trigger('SAVE')` and `gui.param.trigger('RESTORE')` do not invoke the
corresponding camera operations.

At radius 3, triggering SAVE left the stored radius at its initial 2; clicking
the actual SAVE button stored 3. At radius 4, triggering RESTORE left it at 4;
the corresponding button restored 2 in a separate probe. Thus the Param-facing
API and widget-facing API disagree. This appears to be inherited incompleteness,
not a newly introduced regression; no intentional no-op contract was found.

Delegate both Param actions and buttons to the same owned command path, or
explicitly deprecate reserved aliases with a migration policy. Add public
`param.trigger` tests; button-only browser checks cannot establish this API.

### R22 — P2: normal Panel row mutation removes the accessibility service

Source: `accessibility.py:60–83`, especially direct `model.children` assignment.

`gui.view()` returns a mutable Panel Row. The hidden initializer is appended to
the Bokeh model's children but is absent from the Python Row's synchronized
objects. An application calling `gui.view().append(pn.pane.Markdown(...))` after
mounting causes Panel to replace the children from its object list, dropping the
initializer and disposing its frontend observer/listeners.

The structural probe found the initializer in `root.references()` before append
and absent afterward, while the Python initializer cache still retained it.
Two independent real Chromium cases, in **2D and 3D**, confirmed the consequence:
after adding an application legend, ArrowRight from General no longer activated
Signal (`aria-selected` stayed false). This is an actual browser failure, not
just an inferred ownership concern.

Put the service in the synchronized owned component tree, or provide an explicit
stable inner component and supported outer composition boundary. Cover adding,
removing and replacing ordinary application children after mounting, independent
viewers, keyboard/error routing afterward, and final disposal. Wrapping a viewer
in an outer layout works; that does not make mutation of the returned public Row
safe today.

### R23 — P2: finite wider-float signals become accepted Inf/NaN state

Sources: `graphvisualization.py:390–393`; derived geometry in
`graphvisualization_helpers.py:212–221`.

`set_signal` verifies finiteness in the incoming dtype, then casts to float64 and
stores it without validating the converted result. Linux NumPy longdouble can
represent finite values outside float64's range.

On the pinned current Linux stack, `np.array(['1e400']*3, dtype=np.longdouble)`
passes the first check. The copy overflows to Inf, `signal_max_value` becomes Inf,
and endpoint normalization produces NaN. Both 2D and 3D calls returned without an
exception and committed `[nan, nan, nan]` signal endpoint coordinates; JSON
exports contain null coordinates. Runtime warnings do not enforce the advertised
finite-vector contract. Windows longdouble has a different range, explaining
why an ordinary Windows test does not cover this branch.

Prepare the owned float64 candidate, validate representability/finiteness, then
commit input state and derived geometry. Test wider dtype conversion and recovery
without platform skips: unrepresentable source/converted values should reject
cleanly on both dtype implementations and retain the prior valid state.

### R24 — P2: batched font validation loses field association

Sources: `graphvisualization_gui.py:1225–1231`, `:1254–1255`, `:2797–2835`.

The immediate helper temporarily stores `_gui_input_field`. A GUI transaction
defers rendering until after that scope restores the previous field. Plotly font
validation then raises an unstructured ValueError, so the persistent alert has
`data-gv-field=""`. Registering the correct widget IDs cannot associate a field
that has been lost.

Both a batched helper edit and the public pattern below reproduced the gap:

```python
with gui.transaction():
    gui.vis.node_textfont = {'color': 'bad-color'}
    gui.update(nodes=True, edges=False, arrows=False, signal=False)
```

The last figure survives, but no font input receives this error's invalid state
or description. The immediate single-field test passes; the seeded browser
alerts verify identity routing once a field is supplied, not this provenance.
Retain field metadata with pending work or attach structured group/subfield
provenance at the rendering validation boundary. Test immediate, nested/batched,
public direct assignments and multi-field failures with real validation errors.

### R25 — P3: constructor still forces global notification policy

Source: `graphvisualization_gui.py:153`.

Removing `pn.config.throttled=True` fixed the reviewed throttling leak. However,
`pn.extension(notifications=True)` still changes application-wide notification
configuration. A probe set notifications false, constructed and closed a viewer,
and observed true both after construction and after close.

This is an inherited remaining modularity issue, rather than a failure of the
narrow throttling acceptance test. Let the embedding application own extension/
notification policy; retain the viewer's persistent in-panel message fallback.
Do not blindly restore a captured global value during close, which is unsafe
with overlapping viewers and later application changes.

## Hack/workaround audit

- **Confirmed fragile workaround:** adding the accessibility bootstrap directly
  to Bokeh children outside the Panel object tree. R22 demonstrates broken
  normal composition and keyboard behavior.
- **Misleading conversion shortcut:** stringifying a complex palette into a
  selector and appending options until the display looks restored. R18 shows
  why display labels cannot substitute for typed values or bounded ownership.
- **Justified but fragile compatibility adapter:** per-view replacement of
  `_layout_data`/`remove` and access to Plotly `_fullLayout.scene._scene`. It is
  scoped and disposed rather than global. Bounded settling improves capture,
  but intent generations are incomplete (R19/R20).
- **Private performance integration:** Plotly message-hook suppression and trace
  `_validate` trust remain localized and restored in finally. Prevalidation,
  derived-state rollback and guarded native-palette updates are useful. Their
  documented synchronous boundary is not a general transport/callback rollback.
- **Good compatibility design:** `widget_compat` checks public label capability
  rather than version strings, and centralizes existing Param widget access
  without constructing replacement linked widgets. Warning reduction is real;
  button_type/color deprecations remain explicitly visible.
- **Reasonable rendering choices:** explicit orbit initialization and bounded
  numeric rendering coordinates/raw hover/export metadata address observed
  framework behavior. They are documented choices, not hidden approximations.
- Private disabled camera-bridge helpers, broad legacy fallback handlers and the
  large GUI remain cleanup debt. No evidence was found of hidden job skipping,
  timing thresholds relaxed to pass, or blanket warning suppression.

## Comparison with the six-step remediation plan

| Step | Review conclusion |
| --- | --- |
| 1 — signal gate | Implemented and covered; no new failure established for the declared retained-payload/base-style contract. |
| 2 — finite colors | The reviewed opposite-extreme color arithmetic and native marker path are addressed. R18 exposes a separate unclosed GUI palette conversion/history issue; R23 exposes another numeric conversion boundary. |
| 3 — host policy/camera | The explicit throttling requirement is met. R19/R20 reopen camera ordering, R21 exposes missing public action ownership, and R25 remains a broader host-policy issue. |
| 4 — error identities | Explicit identity routing improves immediate/static cases. R24 reopens deferred provenance; R22 shows that ordinary layout mutation removes the service. |
| 5 — release evidence | Substantially delivered and appropriately qualified. Local endpoint evidence is not hosted success, GPU-process RSS is not VRAM, and latency remains outside target. The memory workload did not exercise accumulating custom-palette option history. |
| 6 — maintenance | Shared label/widget boundaries and stable identities are real improvements. They do not remove the manual model-tree integration or the palette string-conversion shortcut. Further decomposition should follow ownership boundaries, not merely reduce line counts. |

The queue is implemented in substantial scope, but some acceptance claims are
broader than the exercised histories. Reopen these specific boundaries; another
wholesale rewrite is not justified.

## Verification and release limits

Fresh review checks:

- Windows project environment: **1,372 Python tests passed**, 3,535 warnings,
  231.96 seconds. No production changes were made to obtain this result.
- Shipped JavaScript suites: **36 passed**, zero skipped.
- New ignored browser probes: **two failed**, one each in 2D/3D after row append.
- Deterministic Python probes establish stale/guard-rejected SAVE state, Param
  action/button mismatch, custom palette reselection/history growth, batch error
  provenance and notification side effects.
- The shipped JavaScript fixture establishes the pending-capture interleaving.
- The pinned current Linux environment establishes wide-float accepted Inf/NaN
  signal state in both dimensions.

Saved probes/logs are under ignored `build/review2/`. The prior full minimum/
current runs, 30-notebook executions and 57 browser cases per endpoint were
inspected as earlier evidence; they were not rerun wholesale in this review.
No notebook execution or performance timing was rerun. The fresh browser work
was the targeted composition failure, not another full interaction matrix.
The review's compatibility container was stopped afterward; the running course
container and unrelated user files were left untouched.

Hosted status was checked afresh: [pipeline 3210393685](https://gitlab.com/ea42gh/algebraicgraphtheory/-/pipelines/3210393685)
for `5fb0068` failed all five jobs before runner startup with `ci_quota_exceeded`.
No hosted artifacts establish success. The recorded 1,000-node/eight-style
headless browser p95 remains 152.97 ms (2D) and 246.55 ms (3D), above the 100 ms
target; those are prior measurements, not new review timings. Physical GPU
allocation, longer native-memory trends, other engines/platforms and real screen
readers remain unverified. These are explicit gates, distinct from R18–R25.

## Recommended priority

First fix typed/bounded palette selections and camera acceptance/generation
ownership. Restore public Param action parity, then integrate accessibility with
the owned component tree. Validate converted signal buffers before commitment
and retain deferred validation provenance. Move optional notification policy to
the host. Add the independently failing histories before closing those items;
retain the current semantic, lifecycle and browser coverage throughout.
