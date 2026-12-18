# Minimum-stack WebKit tab reliability

Baseline: 618169c. The preceding audit retained two intermittent native failures:
Nodes selection after mixed-style publication and Viewer remount after Away.

## Ordered work

1. Instrument native pointer/model/header/child events; reproduce the failures
   and distinguish model selection, hit testing, header replacement and asynchronous
   child construction. Add deterministic regressions that fail before the fix.
2. Correct the responsible ownership/framework boundary. Preserve native pointer
   and keyboard behavior, caller tabs, focus, camera, disposal and public APIs.
   Avoid sleeps, retries, synthetic clicks and raised assertion timeouts.
3. Extend the cleared verification notebook; run Python/frontend regressions and
   affected pointer, keyboard, rapid-update and dynamic-host interactions on both
   pinned stacks in WebKit and Chromium. Run broad WebKit validation on minimum.
4. Record results and remaining limits, commit and push. Recheck hosted CI and
   restore task-started compatibility containers; preserve the course container.

Raw diagnostic data and executed notebook copies belong under ignored build/.


## Cause and implementation

A pre-fix repeated-remount run captured pointer-down on Viewer node 145 and
pointer-up on replacement Viewer node 146, with no following native click. Panel
replaces TabPanel models during dynamic child updates; Bokeh's _update_headers
recreates header DOM even when titles, disabled/closable state and tooltips are
unchanged. WebKit cancels the gesture when its target is replaced. The earlier
mixed-style trace lacks node identity, but the same controlled header-refresh
interleaving reproduces lost control-tab selection. Both new real-pointer
regressions fail on 618169c, without longer timeouts or retry clicks.

The adapter preserves native header elements only while their container, array,
attachment and complete handler metadata remain unchanged. Native handlers retain
the correct index and metadata; child identity is deliberately not a header key.
Changed metadata, a new container or detached headers delegate to native rendering.
The adapter neither dispatches clicks nor sets selection in response to pointer
input. Native keyboard operation, disabled/closable controls and caller changes
remain framework-owned.

Legacy child construction is also serialized through the native method's returned
promise, matching the current endpoint's existing queue. The current native queue
is left untouched by capability detection. Each caller still receives its build
failure; the private tail drains only to allow later calls to recover. Unstarted
work is cancelled when its record is retired.

## Ownership

Only the viewer's descendant Tabs and its containing Tabs acquire an instance
adapter. Sibling tabs and global classes are untouched. A shared record on each
native tab view counts per-root owners and restores prototype/instance methods
only when the last owner retires and the method is still the owned wrapper.
Native ancestor removal clears its owners' ledgers. Record factories receive only the native tab view, not a separate GUI owner
reference.

A small root-owned ColumnDataSource cleanup signal survives temporary GUI view
removal. A real document-ready CustomJS callback anchors and initializes it;
there is no extra document/display root, always-on document input listener, polling timer or
graph-buffer copy. The callback stores the owner model ID, not the owner model.
The ordinary per-view initializer also acquires bindings after notebook/remount
layout. Native child removal releases child records while containing records
survive until close or ancestor removal.

Closing the GUI publishes disposal even when hidden, removes only its root
callback, and restores native caller hooks. Independent document mounts have
independent signals. Failed service construction rolls back the newly attached
root callback. The new lifetime retains the existing finish-all-cleanup contract:
a raising observer does not prevent callback/subscription release, and the error
is still reported. Browser hidden-close, Python root/caller isolation, and Node
shared-owner/queue/failure tests exercise these boundaries.

## Verification

The cleared notebook notebooks/viewer_webkit_tab_reliability.ipynb displays a
native dynamic host, projects mixed styles, repeats host/control selection,
checks accepted camera state and closes while hidden. Browser tests put a native
header refresh between actual pointer-down/up, retain the earlier camera-history
and mixed-style cases, and perform twelve publication/remount/edit cycles in each
dimension. Native tab order, keyboard focus, true session expiration and backend
cleanup guards remain enabled. Package smoke explicitly checks tab_headers.js
inside the source and isolated wheel installations on both pinned endpoints.

Final counts and remaining release gates are recorded after validation below.
Raw evidence is ignored under build/quality/tab-headers-* and tab-dynamic-*.


### Owned DOM-order repair

The stricter repeated 3D WebKit run exposed a second mechanism after header
identity was fixed: accessibility can itself detach the same pressed header when
repairing native DOM order. A deterministic real-pointer test inserts a child
panel before the header without moving the header, flushes the normal mutation
frames while pressed, and then releases. Before correction, Nodes stays
unselected. That regression retains the existing selection timeout.

DOM-order repair now waits for the active header gesture to end. Temporary
pointer-up/cancel listeners on the owner document follow release outside the
component; a temporary window-blur listener handles loss of the gesture. They
are removed on completion, cancellation, retirement and disposal. Input is not
captured or retargeted, and the existing frame performs deferred repair after
native activation. Multiple active pointer IDs are accounted for.

Repeated after_layout callbacks reuse the live owner's accessibility service;
they no longer dispose/restore/reparent its headers during a press. A different
owner still disposes the prior observer/listeners before initialization. Node
regressions cover outside release, wrong IDs, cancellation, blur, root retirement,
disposal and layout callbacks during a press. Retired native wrappers also become
transparent when a caller retained/composed them; two strengthened tests failed
before those pass-through guards.

The initial broad minimum job passed 202 cases, but a separate stricter stress
run caught the remaining reparenting defect. It is superseded, not treated as
final evidence. Fresh complete WebKit runs on both stacks include the new
reparenting regression (203 cases), followed by affected Chromium controls.


## Reproduction and release limits

Use the root editable installation and ci/constraints-minimum.txt or
ci/constraints-current.txt. No dependency bounds or pins changed. The endpoints
remain Python 3.11.18 / Panel 1.7.5 / Param 2.1.0 / Plotly 5.24.0 / Bokeh 3.5.2;
and Python 3.15.3 / Panel 1.11.2 / Param 2.5.0 / Plotly 7.2.0 / Bokeh 3.10.2.

```text
python -m pytest tests alg_graphs/tests -q
node --test alg_graphs/tests/accessibility.test.cjs alg_graphs/tests/camera_pane.test.cjs alg_graphs/tests/benchmark_browser.test.cjs alg_graphs/tests/slider_commits.test.cjs
python scripts/check_notebooks.py
python scripts/check_notebooks.py --execute
python -m pytest tests/browser --ui --browser webkit -v
python -m pytest tests/browser --ui --browser chromium -k "unchanged_tab_headers or hidden_viewer_close or repeated_publication_and_dynamic_remount or control_header_reordering or dynamic_host_tabs_retain_camera or mixed_styles_remain_truthful or tab_order or tabs_support_arrow or server_driven_tab_changes or session_expiration" -v
python -m build --no-isolation --outdir build/quality/tab-headers-dist
python scripts/check_package.py --constraints ci/constraints-minimum.txt --dist-dir build/quality/tab-headers-dist --output build/quality/tab-package-minimum
```

Substitute current constraints/output paths for current-stack package verification.
The complete browser audits use separate test/artifact directories while importing
the unchanged installed /work production source; no import path is overridden.
Timing is correctness-suite duration, not a latency or performance claim.

The native instance methods are localized compatibility boundaries with metadata,
error propagation, caller composition and cleanup regressions. Prefer upstream
stable-header and construction guarantees, then retire adapters when both supported
endpoints provide them. Existing hosted-CI quota, 100 ms browser p95, spoken
screen-reader, physical GPU allocation and actual Safari/macOS/deployed-platform
release gates remain separate. No billing, runner, required-check or skip settings
are changed by this fix.


## Results

| Check | Minimum | Current |
| --- | --- | --- |
| Complete Python suite | 1,734 passed | 1,734 passed |
| Complete WebKit job | 203 passed | 203 passed |
| Focused pointer WebKit job | 6 passed | 6 passed |
| Final affected Chromium controls | 19 passed | 19 passed |
| Executed notebook sequence | 42 passed | 42 passed |
| Final explicit-3D verification notebook | Passed | Passed |
| Notebook/template source checks | 43 passed | 43 passed |
| Editable/isolated wheel smoke and pip check | Passed | Passed |

All 79 shipped frontend tests pass on the host. This change adds four Python cases, eleven frontend cases and six browser cases
beyond 618169c, plus the cleared verification notebook. The listener inventory
asserts exactly the owned click/keydown/pointerdown delegates and zero after
cleanup; document/window listeners exist only during an active header gesture.
The final notebook uses an independent deep camera snapshot, with explicit 3D.

Final raw evidence: tab-headers-python-final-*, tab-headers-frontend-final.log,
tab-headers-release-*, tab-headers-notebooks-*, tab-headers-notebook-final-*, and
tab-headers-package-release-* under build/quality/. tab-headers-final-source.json
records source hashes. Initial red pointer/reparenting/fault/composition runs and
the superseded stress failure remain separate; no failure log was overwritten
as a passing result. No timeout or assertion threshold was relaxed, no retry-click
fallback was added, and backend lifecycle guards stayed enabled.

All four ordered work items are complete locally. Each final full WebKit job is
an independent 203/203 pass, not a combination of passing subsets. The affected
Chromium job is 19/19 on each endpoint. WebKit suite durations are minimum
1083.35 s / current 963.16 s; Chromium targeted durations are minimum 308.85 s /
current 261.08 s. These are suite durations, not viewer-update benchmarks.

The preceding baseline pipeline (618169c, 3216181336) failed all seven jobs before
start with ci_quota_exceeded. The final pushed SHA is rechecked separately, with
API metadata retained in build/quality/tab-headers-hosted-final.json. Local passes
do not replace hosted CI or the other platform/release gates listed above.

Task-started minimum/current compatibility containers were returned to their
initial stopped state after evidence collection. The course container/kernels
and buildx helper remained running. Generated notebooks, logs, traces and wheel
artifacts stay ignored; only cleared notebook source and curated results are
committed.


Supported-floor update: [R85](viewer-r82-r85-plan.md) removes the historical
legacy child-update queue backport after the Python 3.12 / Panel 1.11 floor
change. Native Panel now owns serialization and retained update promises.
Header identity, per-root ownership, shared-host cleanup and exact caller-hook
restoration remain; the historical backport evidence above is not a current
custom-view queue guarantee.
